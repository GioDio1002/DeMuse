from uuid import UUID

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import Response

from demuse.config import get_settings
from demuse.database import init_db
from demuse.schemas import AnalysisJobCreate, AnalysisJobCreateResponse, AnalysisJobStatusResponse
from demuse.services.jobs import JobRecord, JobService
from demuse.services.llm import MockLLMProvider, OllamaLLMProvider

app = FastAPI(title="DeMuse API")


@app.post("/api/analysis-jobs", response_model=AnalysisJobCreateResponse)
async def create_analysis_job(
    payload: AnalysisJobCreate,
    background_tasks: BackgroundTasks,
) -> AnalysisJobCreateResponse:
    service = get_job_service()
    job = await service.create_job(
        song_name=payload.song_name,
        singer=payload.singer,
        writer=payload.writer,
    )
    background_tasks.add_task(service.process_job, job.id)
    return AnalysisJobCreateResponse(
        job_id=job.id,
        status="queued",
        llm_provider=job.llm_provider,
        llm_model=job.llm_model,
        song_name=job.song_name,
        singer=job.singer,
        writer=job.writer,
    )


@app.get("/api/analysis-jobs/{job_id}", response_model=AnalysisJobStatusResponse)
def get_analysis_job(job_id: UUID) -> AnalysisJobStatusResponse:
    job = _load_job_or_404(job_id)
    return _job_status_response(job)


@app.get("/api/analysis-jobs/{job_id}/report.json")
def get_analysis_report_json(job_id: UUID) -> dict:
    job = _load_job_or_404(job_id)
    _ensure_report_available(job)
    return job.report or {}


@app.get("/api/analysis-jobs/{job_id}/report.md")
def get_analysis_report_markdown(job_id: UUID) -> Response:
    job = _load_job_or_404(job_id)
    _ensure_report_available(job)
    return Response(content=job.markdown_report or "", media_type="text/markdown")


def get_job_service() -> JobService:
    if not hasattr(app.state, "job_service"):
        init_db()
        app.state.job_service = JobService(llm_provider=_build_llm_provider())
    return app.state.job_service


def _build_llm_provider() -> MockLLMProvider | OllamaLLMProvider:
    settings = get_settings()
    if settings.llm_provider == "mock":
        return MockLLMProvider()
    return OllamaLLMProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout=settings.ollama_timeout_seconds,
    )


def _load_job_or_404(job_id: UUID) -> JobRecord:
    job = get_job_service().get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    return job


def _ensure_report_available(job: JobRecord) -> None:
    if not job.report_available:
        raise HTTPException(
            status_code=409,
            detail="Report is not available until the job completes.",
        )


def _job_status_response(job: JobRecord) -> AnalysisJobStatusResponse:
    return AnalysisJobStatusResponse(
        job_id=job.id,
        status=job.status,
        status_reason=job.status_reason,
        report_available=job.report_available,
        llm_provider=job.llm_provider,
        llm_model=job.llm_model,
        warnings=job.warnings,
        report=job.report if job.report_available else None,
    )
