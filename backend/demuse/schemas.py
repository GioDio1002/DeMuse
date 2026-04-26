from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalysisJobCreate(BaseModel):
    song_name: str = Field(min_length=1, max_length=255)
    singer: str | None = Field(default=None, max_length=255)
    writer: str | None = Field(default=None, max_length=255)

    @field_validator("song_name", mode="before")
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("song_name must not be blank")
        return value

    @field_validator("singer", "writer", mode="before")
    @classmethod
    def trim_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class AnalysisJobCreateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: UUID
    status: Literal["queued"]
    llm_provider: Literal["mock", "ollama"]
    llm_model: str | None = None
    song_name: str
    singer: str | None = None
    writer: str | None = None


class AnalysisJobStatusResponse(BaseModel):
    job_id: UUID
    status: Literal["queued", "running", "completed", "failed"]
    status_reason: str | None = None
    report_available: bool
    llm_provider: str
    llm_model: str | None = None
    warnings: list[dict[str, str]] = Field(default_factory=list)
    report: dict[str, Any] | None = None
