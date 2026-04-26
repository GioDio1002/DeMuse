from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from demuse.main import app
from demuse.services.jobs import InMemoryJobStorage, JobService
from demuse.services.llm import LLMProviderError, MockLLMProvider
from demuse.services.search import ManualStubAdapter, SearchAdapter, SearchOrchestrator


class BrokenAdapter(SearchAdapter):
    source_platform = "broken_stub"

    def search(
        self,
        *,
        song_name: str,
        singer: str | None = None,
        writer: str | None = None,
    ) -> list[dict]:
        raise RuntimeError("adapter exploded")


class FailingProvider:
    provider = "mock"
    model = "failing"

    async def analyze(self, song, evidence):
        raise LLMProviderError("Ollama unavailable", error_code="unavailable")


@pytest.mark.asyncio
async def test_job_service_completes_with_mock_provider() -> None:
    service = JobService(llm_provider=MockLLMProvider(), storage=InMemoryJobStorage())

    job = await service.create_job(song_name="Test Song", singer="Singer", writer=None)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert loaded.report is not None
    assert loaded.markdown_report is not None
    assert loaded.report["song"]["song_name"] == "Test Song"
    assert loaded.report["audio_analysis"]["status"] == "skipped"
    assert loaded.report["evidence_summary"]["evidence_count"] > 0
    assert loaded.llm_call_logs[0].status == "completed"
    assert len(loaded.llm_call_logs[0].request_hash) == 64


@pytest.mark.asyncio
async def test_adapter_failure_completes_with_warning_and_low_confidence() -> None:
    service = JobService(
        llm_provider=MockLLMProvider(),
        storage=InMemoryJobStorage(),
        search_orchestrator=SearchOrchestrator(adapters=[BrokenAdapter(), ManualStubAdapter()]),
    )

    job = await service.create_job(song_name="Warning Song", singer=None, writer=None)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert loaded.warnings == [
        {"adapter": "broken_stub", "error": "adapter exploded", "error_type": "RuntimeError"}
    ]
    assert loaded.report is not None
    assert loaded.report["evidence_summary"]["confidence"] == "low"
    assert "Search adapter broken_stub failed: adapter exploded" in loaded.report[
        "evidence_summary"
    ]["limitations"]


@pytest.mark.asyncio
async def test_provider_failure_marks_job_failed_with_actionable_reason() -> None:
    service = JobService(llm_provider=FailingProvider(), storage=InMemoryJobStorage())

    job = await service.create_job(song_name="Failure Song", singer=None, writer=None)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "failed"
    assert loaded.report is None
    assert loaded.status_reason is not None
    assert "LLM provider failed" in loaded.status_reason
    assert "Ollama unavailable" in loaded.status_reason
    assert loaded.llm_call_logs[0].status == "failed"
    assert loaded.llm_call_logs[0].error_message == "Ollama unavailable"


@pytest.mark.asyncio
async def test_no_adapter_no_evidence_completes_with_low_confidence_limitation() -> None:
    service = JobService(
        llm_provider=MockLLMProvider(),
        storage=InMemoryJobStorage(),
        search_orchestrator=SearchOrchestrator(adapters=[]),
    )

    job = await service.create_job(song_name="Unknown Song", singer=None, writer=None)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert loaded.evidence == []
    assert loaded.report is not None
    assert loaded.report["evidence_summary"]["confidence"] == "low"
    assert "No external evidence was available for this report." in loaded.report[
        "evidence_summary"
    ]["limitations"]


def test_api_job_and_report_routes_for_missing_running_and_completed_jobs() -> None:
    service = JobService(llm_provider=MockLLMProvider(), storage=InMemoryJobStorage())
    app.state.job_service = service
    client = TestClient(app)
    missing_id = uuid4()

    missing_job = client.get(f"/api/analysis-jobs/{missing_id}")
    assert missing_job.status_code == 404

    missing_report = client.get(f"/api/analysis-jobs/{missing_id}/report.json")
    assert missing_report.status_code == 404

    missing_markdown_report = client.get(f"/api/analysis-jobs/{missing_id}/report.md")
    assert missing_markdown_report.status_code == 404

    response = client.post("/api/analysis-jobs", json={"song_name": "API Song"})
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    job_response = client.get(f"/api/analysis-jobs/{job_id}")
    assert job_response.status_code == 200
    job_payload = job_response.json()
    assert job_payload["job_id"] == job_id
    assert job_payload["status"] == "completed"
    assert job_payload["report_available"] is True

    json_report = client.get(f"/api/analysis-jobs/{job_id}/report.json")
    assert json_report.status_code == 200
    assert json_report.json()["song"]["song_name"] == "API Song"

    markdown_report = client.get(f"/api/analysis-jobs/{job_id}/report.md")
    assert markdown_report.status_code == 200
    assert markdown_report.headers["content-type"].startswith("text/markdown")
    assert "# DeMuse Report: API Song" in markdown_report.text

    queued = service.storage.create_job(
        song_name="Queued Song",
        singer=None,
        writer=None,
        llm_provider="mock",
        llm_model="deterministic-mock",
    )
    queued_report = client.get(f"/api/analysis-jobs/{queued.id}/report.json")
    assert queued_report.status_code == 409
    assert queued_report.json()["detail"] == "Report is not available until the job completes."

    queued_markdown_report = client.get(f"/api/analysis-jobs/{queued.id}/report.md")
    assert queued_markdown_report.status_code == 409
    assert (
        queued_markdown_report.json()["detail"]
        == "Report is not available until the job completes."
    )

    running = service.storage.create_job(
        song_name="Running Song",
        singer=None,
        writer=None,
        llm_provider="mock",
        llm_model="deterministic-mock",
    )
    running.status = "running"
    running.status_reason = "normalizing evidence"
    service.storage.save_job(running)

    running_response = client.get(f"/api/analysis-jobs/{running.id}")
    assert running_response.status_code == 200
    running_payload = running_response.json()
    assert running_payload["status"] == "running"
    assert running_payload["status_reason"] == "normalizing evidence"
    assert running_payload["report_available"] is False
    assert running_payload["report"] is None

    running_markdown_report = client.get(f"/api/analysis-jobs/{running.id}/report.md")
    assert running_markdown_report.status_code == 409
    assert (
        running_markdown_report.json()["detail"]
        == "Report is not available until the job completes."
    )

@pytest.fixture
def sqlalchemy_storage():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from demuse.database import Base
    from demuse.services.jobs import SQLAlchemyJobStorage

    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    return SQLAlchemyJobStorage(SessionFactory)


@pytest.mark.asyncio
async def test_sqlalchemy_storage_persists_completed_job(sqlalchemy_storage) -> None:
    service = JobService(llm_provider=MockLLMProvider(), storage=sqlalchemy_storage)

    job = await service.create_job(song_name="Persisted Song", singer="Singer", writer=None)
    await service.process_job(job.id)

    reloaded = service.get_job(job.id)
    assert reloaded is not None
    assert reloaded.status == "completed"
    assert reloaded.report is not None
    assert reloaded.markdown_report is not None
    assert reloaded.evidence
    assert reloaded.llm_call_logs
    assert reloaded.llm_call_logs[0].request_hash
    assert reloaded.report["song"]["song_name"] == "Persisted Song"


@pytest.mark.asyncio
async def test_sqlalchemy_storage_persists_warnings(sqlalchemy_storage) -> None:
    service = JobService(
        llm_provider=MockLLMProvider(),
        storage=sqlalchemy_storage,
        search_orchestrator=SearchOrchestrator(adapters=[BrokenAdapter(), ManualStubAdapter()]),
    )

    job = await service.create_job(song_name="Warning Persistence", singer=None, writer=None)
    await service.process_job(job.id)

    reloaded = service.get_job(job.id)
    assert reloaded is not None
    assert reloaded.warnings == [
        {"adapter": "broken_stub", "error": "adapter exploded", "error_type": "RuntimeError"}
    ]


@pytest.mark.asyncio
async def test_process_job_claims_queued_job_once() -> None:
    service = JobService(llm_provider=MockLLMProvider(), storage=InMemoryJobStorage())

    job = await service.create_job(song_name="Single Claim", singer=None, writer=None)
    await service.process_job(job.id)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.llm_call_logs) == 1


@pytest.mark.asyncio
async def test_sqlalchemy_storage_claims_queued_job_once(sqlalchemy_storage) -> None:
    service = JobService(llm_provider=MockLLMProvider(), storage=sqlalchemy_storage)

    job = await service.create_job(song_name="SQL Single Claim", singer=None, writer=None)
    await service.process_job(job.id)
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.llm_call_logs) == 1


def test_default_job_service_bootstraps_schema_before_sql_storage(monkeypatch) -> None:
    from demuse import main

    if hasattr(main.app.state, "job_service"):
        delattr(main.app.state, "job_service")

    calls = []
    monkeypatch.setattr(main, "init_db", lambda: calls.append("init"))
    monkeypatch.setattr(main, "_build_llm_provider", MockLLMProvider)

    service = main.get_job_service()

    assert calls == ["init"]
    assert service.storage.__class__.__name__ == "SQLAlchemyJobStorage"

    delattr(main.app.state, "job_service")


@pytest.mark.asyncio
async def test_job_service_persists_running_stage_reasons(monkeypatch) -> None:
    service_ref = {}
    job_ref = {}
    mock_provider = MockLLMProvider()

    class InspectingProvider:
        provider = "mock"
        model = "inspecting"

        async def analyze(self, song, evidence):
            loaded = service_ref["service"].get_job(job_ref["job_id"])
            assert loaded is not None
            assert loaded.status == "running"
            assert loaded.status_reason == "llm analysis"
            return await mock_provider.analyze(song, evidence)

    service = JobService(llm_provider=InspectingProvider(), storage=InMemoryJobStorage())
    service_ref["service"] = service

    import demuse.services.jobs as jobs_module

    original_renderer = jobs_module.render_markdown_report

    def inspecting_renderer(report):
        loaded = service.get_job(job_ref["job_id"])
        assert loaded is not None
        assert loaded.status == "running"
        assert loaded.status_reason == "rendering report"
        return original_renderer(report)

    monkeypatch.setattr(jobs_module, "render_markdown_report", inspecting_renderer)

    job = await service.create_job(song_name="Stage Song", singer=None, writer=None)
    job_ref["job_id"] = job.id
    await service.process_job(job.id)

    loaded = service.get_job(job.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert loaded.status_reason is None


def test_persistence_models_match_approved_column_contract() -> None:
    from demuse.models import AnalysisJob, AnalysisReport, EvidenceItem, LLMCallLog

    assert {
        "id",
        "song_name",
        "singer",
        "writer",
        "status",
        "status_reason",
        "warnings",
        "llm_provider",
        "llm_model",
        "created_at",
        "updated_at",
    }.issubset(AnalysisJob.__table__.columns.keys())
    assert {
        "id",
        "job_id",
        "source_platform",
        "source_url",
        "title",
        "content",
        "evidence_type",
        "confidence",
        "metadata",
        "created_at",
    }.issubset(EvidenceItem.__table__.columns.keys())
    assert {
        "id",
        "job_id",
        "report_json",
        "report_markdown",
        "audio_analysis",
        "created_at",
    }.issubset(AnalysisReport.__table__.columns.keys())
    assert {
        "id",
        "job_id",
        "provider",
        "model",
        "request_hash",
        "response_status",
        "latency_ms",
        "error_message",
        "created_at",
    }.issubset(LLMCallLog.__table__.columns.keys())
