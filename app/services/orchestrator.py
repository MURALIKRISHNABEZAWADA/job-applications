from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.config import Settings, get_settings
from app.database import SessionLocal
from app.models import Job, JobAnalysis
from app.scrapers.base import JobLead
from app.scrapers.playwright_client import browser_context
from app.scrapers.sources import SCRAPER_TYPES
from app.services.openai_service import MissingOpenAIKey, OpenAIJobAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class IngestionSummary:
    collected: int = 0
    inserted: int = 0
    updated: int = 0
    analyzed: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)


async def run_ingestion(settings: Settings | None = None) -> IngestionSummary:
    settings = settings or get_settings()
    summary = IngestionSummary()

    async with browser_context(settings) as context:
        for source_name in settings.enabled_sources:
            scraper_type = SCRAPER_TYPES.get(source_name)
            if scraper_type is None:
                summary.errors.append(f"Unknown source configured: {source_name}")
                continue

            scraper = scraper_type(context, settings)
            try:
                leads = await scraper.search(
                    settings.target_titles,
                    settings.job_posted_within_hours,
                    settings.max_jobs_per_source,
                )
                summary.collected += len(leads)
            except Exception as exc:
                logger.exception("Failed to scrape %s", source_name)
                summary.errors.append(f"{source_name}: {exc}")
                continue

            with SessionLocal() as session:
                for lead in leads:
                    created = upsert_job(session, lead)
                    if created is True:
                        summary.inserted += 1
                    elif created is False:
                        summary.updated += 1
                    else:
                        summary.skipped += 1
                session.commit()

    with SessionLocal() as session:
        summary.analyzed += analyze_pending_jobs(session, settings, summary)
        session.commit()

    return summary


def upsert_job(session: Session, lead: JobLead) -> bool | None:
    if not lead.full_description:
        return None

    conditions = [Job.job_url == lead.job_url]
    if lead.source_job_id:
        conditions.append((Job.source == lead.source) & (Job.source_job_id == lead.source_job_id))
    existing = session.scalar(select(Job).where(or_(*conditions)).limit(1))

    if existing is None:
        session.add(
            Job(
                source=lead.source,
                source_job_id=lead.source_job_id,
                company=lead.company,
                title=lead.title,
                location=lead.location,
                remote=lead.remote,
                job_url=lead.job_url,
                posted_at=lead.posted_at,
                full_description=lead.full_description,
                description_hash=lead.description_hash,
                recruiter_name=lead.recruiter_name,
                recruiter_email=lead.recruiter_email,
            )
        )
        return True

    changed = existing.description_hash != lead.description_hash
    existing.company = lead.company
    existing.title = lead.title
    existing.location = lead.location
    existing.remote = lead.remote
    existing.posted_at = lead.posted_at
    existing.full_description = lead.full_description
    existing.description_hash = lead.description_hash
    existing.recruiter_name = lead.recruiter_name
    existing.recruiter_email = lead.recruiter_email
    if changed and existing.analysis is not None:
        session.delete(existing.analysis)
    return False


def analyze_pending_jobs(session: Session, settings: Settings, summary: IngestionSummary | None = None) -> int:
    try:
        analyzer = OpenAIJobAnalyzer(settings)
    except MissingOpenAIKey as exc:
        message = str(exc)
        logger.warning(message)
        if summary is not None:
            summary.errors.append(message)
        return 0

    jobs = session.scalars(
        select(Job)
        .options(joinedload(Job.analysis))
        .where(Job.full_description != "")
        .where(Job.analysis == None)  # noqa: E711
        .order_by(Job.discovered_at.desc())
        .limit(settings.max_jobs_per_source * max(1, len(settings.enabled_sources)))
    ).all()

    analyzed = 0
    for job in jobs:
        try:
            result = analyzer.analyze(
                job_title=job.title,
                company=job.company,
                description=job.full_description,
                recruiter_email=job.recruiter_email,
            )
        except Exception as exc:
            logger.exception("Failed to analyze job %s", job.id)
            if summary is not None:
                summary.errors.append(f"analysis job {job.id}: {exc}")
            continue

        session.add(
            JobAnalysis(
                job_id=job.id,
                match_score=result.match_score,
                missing_skills=result.missing_skills,
                ats_suggestions=result.ats_suggestions,
                tailored_resume=result.tailored_resume,
                recruiter_email_draft=result.recruiter_email_draft,
                model=settings.openai_model,
                raw_response=result.model_dump(),
            )
        )
        analyzed += 1
    return analyzed
