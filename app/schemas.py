from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models import ApplicationStatus


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    company: str
    title: str
    location: str | None
    remote: bool
    job_url: str
    apply_url: str | None
    posted_at: datetime
    discovered_at: datetime
    recruiter_name: str | None
    recruiter_email: str | None
    match_score: int | None
    missing_skills: list[str] | None
    ats_suggestions: list[str] | None
    tailored_resume: str | None
    recruiter_email_draft: str | None
    application_status: ApplicationStatus


class JobListResponse(BaseModel):
    jobs: list[JobRead]


class ManualCompanyTarget(BaseModel):
    name: str
    careers_url: HttpUrl
    list_item_selector: str
    title_selector: str
    company_selector: str | None = None
    location_selector: str | None = None
    posted_selector: str | None = None
    link_selector: str = "a"
    description_selector: str
    apply_selector: str | None = None


class RunResponse(BaseModel):
    sources_checked: int
    jobs_seen: int
    jobs_saved: int
    jobs_analyzed: int
    errors: list[str] = Field(default_factory=list)
