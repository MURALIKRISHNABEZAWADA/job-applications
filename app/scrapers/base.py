from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from pydantic import AnyUrl


@dataclass(slots=True)
class JobLead:
    source: str
    company: str
    title: str
    location: str | None
    remote: bool
    job_url: str
    apply_url: str | None
    posted_at: datetime
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    recruiter_profile_url: str | None = None


@dataclass(slots=True)
class DescriptionResult:
    description: str
    apply_url: str | None = None
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    recruiter_profile_url: str | None = None


class JobScraper(ABC):
    source_name: str

    @abstractmethod
    async def search(self) -> list[JobLead]:
        """Find fresh remote jobs for the configured titles."""

    @abstractmethod
    async def fetch_description(self, job_url: str | AnyUrl) -> DescriptionResult:
        """Fetch the full job description and related application metadata."""
