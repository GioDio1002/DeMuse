from uuid import uuid4

from fastapi import FastAPI

from demuse.config import get_settings
from demuse.schemas import AnalysisJobCreate, AnalysisJobCreateResponse

app = FastAPI(title="DeMuse API")


@app.post("/api/analysis-jobs", response_model=AnalysisJobCreateResponse)
def create_analysis_job(payload: AnalysisJobCreate) -> AnalysisJobCreateResponse:
    settings = get_settings()
    return AnalysisJobCreateResponse(
        job_id=uuid4(),
        status="queued",
        llm_provider=settings.llm_provider,
        song_name=payload.song_name,
        singer=payload.singer,
        writer=payload.writer,
    )
