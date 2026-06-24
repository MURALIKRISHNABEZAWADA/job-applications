from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol
from urllib.parse import urljoin


REMOTE_TERMS = ("remote", "work from home", "wfh", "anywhere")


@dataclass(slots=True)
class JobLead:
    source: str
    company: str
    title: str
    location: str | None
    job_url: str
    source_job_id: str | None = None
    posted_at: datetime | None = None
    full_description: str = ""
    recruiter_name: str | None = None
    recruiter_email: str | None = None

    @property
    def remote(self) -> bool:
        combined = f"{self.location or ''} {self.title} {self.full_description[:500]}".lower()
        return any(term in combined for term in REMOTE_TERMS)

    @property
    def description_hash(self) -> str:
        return hashlib.sha256(self.full_description.encode("utf-8")).hexdigest()


class JobSourceScraper(Protocol):
    source_name: str

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        ...


def absolute_url(base_url: str, href: str | None) -> str | None:
    if not href:
        return None
    return urljoin(base_url, href)


def normalize_space(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def title_matches(title: str, target_titles: list[str]) -> bool:
    normalized = title.lower()
    return any(target.lower() in normalized for target in target_titles)


def is_recent(posted_at: datetime | None, posted_within_hours: int) -> bool:
    if posted_at is None:
        return False
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    return posted_at >= datetime.now(timezone.utc) - timedelta(hours=posted_within_hours)


def parse_relative_posted_at(text: str | None) -> datetime | None:
    """Parse common job-board relative timestamps such as '2 days ago'."""

    value = normalize_space(text).lower()
    if not value:
        return None
    now = datetime.now(timezone.utc)
    if any(token in value for token in ("today", "just posted", "new", "moments ago")):
        return now
    if "yesterday" in value:
        return now - timedelta(days=1)

    match = re.search(r"(\d+)\s*(minute|hour|day|week)s?\s+ago", value)
    if not match:
        match = re.search(r"posted\s+(\d+)\s*(minute|hour|day|week)s?", value)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2)
    if unit == "minute":
        return now - timedelta(minutes=amount)
    if unit == "hour":
        return now - timedelta(hours=amount)
    if unit == "day":
        return now - timedelta(days=amount)
    if unit == "week":
        return now - timedelta(weeks=amount)
    return None


def extract_email(text: str) -> str | None:
    match = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.IGNORECASE)
    return match.group(0) if match else None


def keep_candidate(lead: JobLead, target_titles: list[str], posted_within_hours: int) -> bool:
    return lead.remote and title_matches(lead.title, target_titles) and is_recent(lead.posted_at, posted_within_hours)
