from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
import hashlib
import json
from time import perf_counter
from typing import Any, Protocol
from uuid import UUID, uuid4

from sqlalchemy import delete, update
from sqlalchemy.orm import Session, sessionmaker

from demuse.database import SessionLocal
from demuse.logging import log_event
from demuse.models import AnalysisJob, AnalysisReport, EvidenceItem, LLMCallLog
from demuse.services.audio import skipped_audio_analysis
from demuse.services.evidence import NormalizedEvidenceItem
from demuse.services.llm import LLMProvider, LLMProviderError, MockLLMProvider
from demuse.services.reports import build_report_json, render_markdown_report
from demuse.services.search import SearchOrchestrator

AUDIO_SKIPPED_REASON = "audio upload or source URL not provided in MVP"


@dataclass
class LLMCallRecord:
    provider: str
    model: str | None
    request_hash: str
    status: str
    duration_ms: int | None = None
    error_message: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class JobRecord:
    id: UUID
    song_name: str
    singer: str | None
    writer: str | None
    status: str
    llm_provider: str
    llm_model: str | None = None
    status_reason: str | None = None
    evidence: list[NormalizedEvidenceItem] = field(default_factory=list)
    warnings: list[dict[str, str]] = field(default_factory=list)
    report: dict[str, Any] | None = None
    markdown_report: str | None = None
    llm_call_logs: list[LLMCallRecord] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def report_available(self) -> bool:
        return self.status == "completed" and self.report is not None

    def song_payload(self) -> dict[str, str | None]:
        return {"song_name": self.song_name, "singer": self.singer, "writer": self.writer}


class JobStorage(Protocol):
    def create_job(
        self,
        *,
        song_name: str,
        singer: str | None,
        writer: str | None,
        llm_provider: str,
        llm_model: str | None,
    ) -> JobRecord: ...

    def get_job(self, job_id: UUID) -> JobRecord | None: ...

    def claim_job(self, job_id: UUID, *, reason: str) -> JobRecord | None: ...

    def save_job(self, job: JobRecord) -> JobRecord: ...


class InMemoryJobStorage:
    def __init__(self) -> None:
        self._jobs: dict[UUID, JobRecord] = {}

    def create_job(
        self,
        *,
        song_name: str,
        singer: str | None,
        writer: str | None,
        llm_provider: str,
        llm_model: str | None,
    ) -> JobRecord:
        job = JobRecord(
            id=uuid4(),
            song_name=song_name,
            singer=singer,
            writer=writer,
            status="queued",
            llm_provider=llm_provider,
            llm_model=llm_model,
        )
        self._jobs[job.id] = job
        return job

    def get_job(self, job_id: UUID) -> JobRecord | None:
        return self._jobs.get(job_id)

    def claim_job(self, job_id: UUID, *, reason: str) -> JobRecord | None:
        job = self._jobs.get(job_id)
        if job is None or job.status != "queued":
            return None
        job.status = "running"
        job.status_reason = reason
        return self.save_job(job)

    def save_job(self, job: JobRecord) -> JobRecord:
        job.updated_at = datetime.now(UTC)
        self._jobs[job.id] = job
        return job


class SQLAlchemyJobStorage:
    def __init__(self, session_factory: sessionmaker[Session] | Callable[[], Session] = SessionLocal):
        self.session_factory = session_factory

    def create_job(
        self,
        *,
        song_name: str,
        singer: str | None,
        writer: str | None,
        llm_provider: str,
        llm_model: str | None,
    ) -> JobRecord:
        with self.session_factory() as session:
            row = AnalysisJob(
                song_name=song_name,
                singer=singer,
                writer=writer,
                status="queued",
                llm_provider=llm_provider,
                llm_model=llm_model,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return _job_from_row(row)

    def get_job(self, job_id: UUID) -> JobRecord | None:
        with self.session_factory() as session:
            row = session.get(AnalysisJob, job_id)
            if row is None:
                return None
            return _job_from_row(row)

    def claim_job(self, job_id: UUID, *, reason: str) -> JobRecord | None:
        with self.session_factory() as session:
            result = session.execute(
                update(AnalysisJob)
                .where(AnalysisJob.id == job_id, AnalysisJob.status == "queued")
                .values(status="running", status_reason=reason, updated_at=datetime.now(UTC))
            )
            if result.rowcount != 1:
                session.rollback()
                return None
            session.commit()
            row = session.get(AnalysisJob, job_id)
            if row is None:
                return None
            return _job_from_row(row)

    def save_job(self, job: JobRecord) -> JobRecord:
        with self.session_factory() as session:
            row = session.get(AnalysisJob, job.id)
            if row is None:
                row = AnalysisJob(id=job.id)
                session.add(row)

            row.song_name = job.song_name
            row.singer = job.singer
            row.writer = job.writer
            row.status = job.status
            row.status_reason = job.status_reason
            row.warnings = job.warnings
            row.llm_provider = job.llm_provider
            row.llm_model = job.llm_model
            row.updated_at = datetime.now(UTC)

            session.execute(delete(EvidenceItem).where(EvidenceItem.job_id == job.id))
            for item in job.evidence:
                session.add(
                    EvidenceItem(
                        job_id=job.id,
                        source_platform=item.source_platform,
                        source_url=item.url,
                        title=_metadata_text(item.metadata, "title"),
                        content=item.content,
                        evidence_type=item.evidence_type,
                        confidence=item.confidence,
                        item_metadata=dict(item.metadata),
                    )
                )

            session.execute(delete(AnalysisReport).where(AnalysisReport.job_id == job.id))
            if job.report is not None and job.markdown_report is not None:
                session.add(
                    AnalysisReport(
                        job_id=job.id,
                        report_json=job.report,
                        report_markdown=job.markdown_report,
                        audio_analysis=job.report.get("audio_analysis", {}) if job.report else {},
                    )
                )

            session.execute(delete(LLMCallLog).where(LLMCallLog.job_id == job.id))
            for call in job.llm_call_logs:
                session.add(
                    LLMCallLog(
                        job_id=job.id,
                        provider=call.provider,
                        model=call.model,
                        request_hash=call.request_hash,
                        response_status=call.status,
                        latency_ms=call.duration_ms,
                        error_message=call.error_message,
                        created_at=call.created_at,
                    )
                )

            session.commit()
            loaded = session.get(AnalysisJob, job.id)
            if loaded is None:
                raise RuntimeError("Saved job could not be reloaded")
            return _job_from_row(loaded)


class JobService:
    def __init__(
        self,
        *,
        llm_provider: LLMProvider | None = None,
        search_orchestrator: SearchOrchestrator | None = None,
        storage: JobStorage | None = None,
    ) -> None:
        self.llm_provider = llm_provider or MockLLMProvider()
        self.search_orchestrator = search_orchestrator or SearchOrchestrator()
        self.storage = storage or SQLAlchemyJobStorage()

    async def create_job(
        self,
        *,
        song_name: str,
        singer: str | None,
        writer: str | None,
    ) -> JobRecord:
        job = self.storage.create_job(
            song_name=song_name,
            singer=singer,
            writer=writer,
            llm_provider=self._provider_name,
            llm_model=self._provider_model,
        )
        log_event(
            "analysis_job.created",
            job_id=job.id,
            stage="queued",
            llm_provider=job.llm_provider,
            llm_model=job.llm_model,
        )
        return job

    def get_job(self, job_id: UUID) -> JobRecord | None:
        return self.storage.get_job(job_id)

    async def process_job(self, job_id: UUID) -> None:
        job = self.storage.claim_job(job_id, reason="searching evidence")
        if job is None:
            return

        try:
            search_result = self._search(job)
            job.evidence = search_result.evidence
            job.warnings = search_result.warnings
            self._set_reason(job, "normalizing evidence")
            log_event(
                "evidence.normalized",
                job_id=job.id,
                stage="normalizing evidence",
                evidence_count=len(job.evidence),
            )

            audio_analysis = skipped_audio_analysis(reason=AUDIO_SKIPPED_REASON)
            self._set_reason(job, "llm analysis")
            llm_result = await self._analyze(job)
            report = build_report_json(
                song=job.song_payload(),
                evidence=job.evidence,
                llm_result=llm_result,
                audio_analysis=audio_analysis,
            )
            _append_warning_limitations(report, job.warnings)
            self._set_reason(job, "rendering report")
            job.report = report
            job.markdown_report = render_markdown_report(report)
            log_event(
                "report.rendered",
                job_id=job.id,
                stage="rendering report",
                evidence_count=len(job.evidence),
            )
            self._transition(job, "completed", None)
            log_event(
                "analysis_job.completed",
                job_id=job.id,
                stage="completed",
                evidence_count=len(job.evidence),
            )
        except LLMProviderError as exc:
            self._fail(job, f"LLM provider failed: {exc}")
        except Exception as exc:
            self._fail(job, f"Analysis job failed unexpectedly: {exc}")

    def _search(self, job: JobRecord):
        for adapter in self.search_orchestrator.adapters:
            log_event(
                "search_adapter.started",
                job_id=job.id,
                stage="searching evidence",
                source_platform=getattr(adapter, "source_platform", adapter.__class__.__name__),
            )

        result = self.search_orchestrator.search(**job.song_payload())
        failed_adapters = {warning.get("adapter") for warning in result.warnings}

        for warning in result.warnings:
            log_event(
                "search_adapter.failed",
                job_id=job.id,
                stage="searching evidence",
                source_platform=warning.get("adapter"),
                error_message=warning.get("error"),
            )

        for adapter in self.search_orchestrator.adapters:
            source_platform = getattr(adapter, "source_platform", adapter.__class__.__name__)
            if source_platform not in failed_adapters:
                adapter_evidence_count = sum(
                    1 for item in result.evidence if item.source_platform == source_platform
                )
                log_event(
                    "search_adapter.completed",
                    job_id=job.id,
                    stage="searching evidence",
                    source_platform=source_platform,
                    evidence_count=adapter_evidence_count,
                )
        return result

    async def _analyze(self, job: JobRecord) -> dict[str, Any]:
        request_hash = _request_hash(job.song_payload(), job.evidence)
        log_event(
            "llm.request.started",
            job_id=job.id,
            stage="llm analysis",
            llm_provider=job.llm_provider,
            llm_model=job.llm_model,
            evidence_count=len(job.evidence),
        )
        started_at = perf_counter()
        try:
            result = await self.llm_provider.analyze(job.song_payload(), job.evidence)
        except LLMProviderError as exc:
            latency_ms = int((perf_counter() - started_at) * 1000)
            job.llm_call_logs.append(
                LLMCallRecord(
                    provider=job.llm_provider,
                    model=job.llm_model,
                    request_hash=request_hash,
                    status="failed",
                    duration_ms=latency_ms,
                    error_message=str(exc),
                )
            )
            self.storage.save_job(job)
            log_event(
                "llm.request.failed",
                job_id=job.id,
                stage="llm analysis",
                llm_provider=job.llm_provider,
                llm_model=job.llm_model,
                latency_ms=latency_ms,
                evidence_count=len(job.evidence),
                error_message=str(exc),
            )
            raise

        latency_ms = int((perf_counter() - started_at) * 1000)
        job.llm_call_logs.append(
            LLMCallRecord(
                provider=job.llm_provider,
                model=job.llm_model,
                request_hash=request_hash,
                status="completed",
                duration_ms=latency_ms,
            )
        )
        self.storage.save_job(job)
        log_event(
            "llm.request.completed",
            job_id=job.id,
            stage="llm analysis",
            llm_provider=job.llm_provider,
            llm_model=job.llm_model,
            latency_ms=latency_ms,
            evidence_count=len(job.evidence),
        )
        return result

    def _transition(self, job: JobRecord, status: str, reason: str | None) -> None:
        job.status = status
        job.status_reason = reason
        self.storage.save_job(job)

    def _set_reason(self, job: JobRecord, reason: str) -> None:
        job.status_reason = reason
        self.storage.save_job(job)

    def _fail(self, job: JobRecord, reason: str) -> None:
        job.status = "failed"
        job.status_reason = reason
        self.storage.save_job(job)
        log_event(
            "analysis_job.failed",
            job_id=job.id,
            stage="failed",
            llm_provider=job.llm_provider,
            llm_model=job.llm_model,
            evidence_count=len(job.evidence),
            error_message=reason,
        )

    @property
    def _provider_name(self) -> str:
        return str(getattr(self.llm_provider, "provider", self.llm_provider.__class__.__name__))

    @property
    def _provider_model(self) -> str | None:
        model = getattr(self.llm_provider, "model", None)
        return str(model) if model is not None else None


def _job_from_row(row: AnalysisJob) -> JobRecord:
    return JobRecord(
        id=row.id,
        song_name=row.song_name,
        singer=row.singer,
        writer=row.writer,
        status=row.status,
        status_reason=row.status_reason,
        llm_provider=row.llm_provider,
        llm_model=row.llm_model,
        evidence=[
            NormalizedEvidenceItem(
                source_platform=item.source_platform,
                evidence_type=item.evidence_type,
                content=item.content,
                url=item.source_url,
                confidence=item.confidence,
                metadata=dict(item.item_metadata or {}),
            )
            for item in row.evidence_items
        ],
        warnings=list(row.warnings or []),
        report=dict(row.report.report_json) if row.report is not None else None,
        markdown_report=row.report.report_markdown if row.report is not None else None,
        llm_call_logs=[
            LLMCallRecord(
                provider=call.provider,
                model=call.model,
                request_hash=call.request_hash,
                status=call.response_status,
                duration_ms=call.latency_ms,
                error_message=call.error_message,
                created_at=call.created_at,
            )
            for call in row.llm_call_logs
        ],
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _append_warning_limitations(report: dict[str, Any], warnings: list[dict[str, str]]) -> None:
    if not warnings:
        return
    evidence_summary = report.setdefault("evidence_summary", {})
    limitations = evidence_summary.setdefault("limitations", [])
    evidence_summary["warnings"] = warnings
    for warning in warnings:
        adapter = warning.get("adapter", "unknown")
        error = warning.get("error", "unknown error")
        limitations.append(f"Search adapter {adapter} failed: {error}")


def _request_hash(song: dict[str, Any], evidence: list[NormalizedEvidenceItem]) -> str:
    payload = {
        "song": song,
        "evidence": [
            {
                "source_platform": item.source_platform,
                "evidence_type": item.evidence_type,
                "content": item.content,
                "confidence": item.confidence,
                "url": item.url,
            }
            for item in evidence
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _metadata_text(metadata: dict[str, Any], key: str) -> str | None:
    value = metadata.get(key)
    return value if isinstance(value, str) and value.strip() else None
