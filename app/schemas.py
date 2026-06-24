from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models import JobStatus


class JobAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    match_score: int = Field(ge=0, le=100)
    missing_skills: list[str]
    ats_suggestions: list[str]
    tailored_resume: str
    recruiter_email_draft: str | None
    model: str
    created_at: datetime
    updated_at: datetime


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    company: str
    title: str
    location: str | None
    remote: bool
    job_url: HttpUrl | str
    posted_at: datetime | None
    discovered_at: datetime
    recruiter_name: str | None
    recruiter_email: str | None
    status: JobStatus
    analysis: JobAnalysisRead | None = None


class IngestionRunRead(BaseModel):
    collected: int
    inserted: int
    updated: int
    analyzed: int
    skipped: int
    errors: list[str]
