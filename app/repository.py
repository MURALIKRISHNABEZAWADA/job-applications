import hashlib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ApplicationStatus, Job
from app.scrapers.base import JobLead


def build_job_hash(lead: JobLead) -> str:
    stable = "|".join(
        [
            lead.source.strip().lower(),
            lead.company.strip().lower(),
            lead.title.strip().lower(),
            str(lead.job_url).strip().lower().split("?")[0],
        ]
    )
    return hashlib.sha256(stable.encode("utf-8")).hexdigest()


def upsert_job(db: Session, lead: JobLead) -> tuple[Job, bool]:
    job_hash = build_job_hash(lead)
    existing = db.scalar(select(Job).where(Job.job_hash == job_hash))
    if existing:
        existing.apply_url = lead.apply_url or existing.apply_url
        existing.location = lead.location or existing.location
        existing.recruiter_name = lead.recruiter_name or existing.recruiter_name
        existing.recruiter_email = lead.recruiter_email or existing.recruiter_email
        existing.recruiter_profile_url = lead.recruiter_profile_url or existing.recruiter_profile_url
        return existing, False

    job = Job(
        job_hash=job_hash,
        source=lead.source,
        company=lead.company,
        title=lead.title,
        location=lead.location,
        remote=lead.remote,
        job_url=str(lead.job_url),
        apply_url=str(lead.apply_url) if lead.apply_url else None,
        posted_at=lead.posted_at,
        recruiter_name=lead.recruiter_name,
        recruiter_email=lead.recruiter_email,
        recruiter_profile_url=str(lead.recruiter_profile_url) if lead.recruiter_profile_url else None,
    )
    db.add(job)
    return job, True


def mark_job_analyzed(
    db: Session,
    job: Job,
    *,
    match_score: int,
    missing_skills: list[str],
    ats_suggestions: list[str],
    tailored_resume: str,
    recruiter_email_draft: str | None,
    model: str,
) -> None:
    job.match_score = match_score
    job.missing_skills = missing_skills
    job.ats_suggestions = ats_suggestions
    job.tailored_resume = tailored_resume
    job.recruiter_email_draft = recruiter_email_draft
    job.analysis_model = model
    job.analyzed_at = datetime.now(UTC)
    db.add(job)


def approve_job(db: Session, job: Job) -> Job:
    job.application_status = ApplicationStatus.approved
    job.approved_at = datetime.now(UTC)
    db.add(job)
    return job


def mark_ready_to_apply(db: Session, job: Job) -> Job:
    job.application_status = ApplicationStatus.ready_to_apply
    db.add(job)
    return job
