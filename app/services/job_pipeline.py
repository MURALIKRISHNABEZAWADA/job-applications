import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Job
from app.repository import mark_job_analyzed, upsert_job
from app.schemas import RunResponse
from app.scrapers.browser import managed_browser
from app.scrapers.registry import build_scrapers
from app.services.openai_service import JobAnalysisRequest, OpenAIJobAnalyzer
from app.services.resume_store import ResumeStore

logger = logging.getLogger(__name__)


async def run_job_search(db: Session, settings: Settings) -> RunResponse:
    jobs_seen = 0
    jobs_saved = 0
    jobs_analyzed = 0
    errors: list[str] = []

    try:
        master_resume = ResumeStore(settings.master_resume_path).load_master_resume()
        analyzer = OpenAIJobAnalyzer(settings)
    except Exception as exc:
        logger.exception("Job analysis prerequisites failed")
        return RunResponse(sources_checked=0, jobs_seen=0, jobs_saved=0, jobs_analyzed=0, errors=[str(exc)])

    async with managed_browser(settings) as browser:
        scrapers = build_scrapers(settings, browser)
        for scraper in scrapers:
            try:
                leads = await scraper.search()
                jobs_seen += len(leads)
            except Exception as exc:
                message = f"{scraper.source_name} search failed: {exc}"
                logger.exception(message)
                errors.append(message)
                continue

            for lead in leads:
                try:
                    job, created = upsert_job(db, lead)
                    db.commit()
                    if created:
                        jobs_saved += 1
                    if await _enrich_and_analyze_job(db, scraper, job, master_resume, analyzer, settings):
                        jobs_analyzed += 1
                except Exception as exc:
                    db.rollback()
                    message = f"{scraper.source_name} job processing failed for {lead.job_url}: {exc}"
                    logger.exception(message)
                    errors.append(message)

        return RunResponse(
            sources_checked=len(scrapers),
            jobs_seen=jobs_seen,
            jobs_saved=jobs_saved,
            jobs_analyzed=jobs_analyzed,
            errors=errors,
        )


async def _enrich_and_analyze_job(
    db: Session,
    scraper,
    job: Job,
    master_resume: str,
    analyzer: OpenAIJobAnalyzer,
    settings: Settings,
) -> bool:
    if not job.description:
        description_result = await scraper.fetch_description(job.job_url)
        job.description = description_result.description
        job.description_fetched_at = datetime.now(UTC)
        job.apply_url = description_result.apply_url or job.apply_url
        job.recruiter_name = description_result.recruiter_name or job.recruiter_name
        job.recruiter_email = description_result.recruiter_email or job.recruiter_email
        job.recruiter_profile_url = description_result.recruiter_profile_url or job.recruiter_profile_url
        db.add(job)
        db.commit()

    if job.analyzed_at or not job.description:
        return False

    analysis = analyzer.analyze(
        JobAnalysisRequest(
            company=job.company,
            title=job.title,
            job_description=job.description,
            master_resume=master_resume,
            recruiter_name=job.recruiter_name,
            recruiter_email=job.recruiter_email,
        )
    )
    mark_job_analyzed(
        db,
        job,
        match_score=analysis.match_score,
        missing_skills=analysis.missing_skills,
        ats_suggestions=analysis.ats_suggestions,
        tailored_resume=analysis.tailored_resume_markdown,
        recruiter_email_draft=analysis.recruiter_email_draft,
        model=settings.openai_model,
    )
    db.commit()
    return True
