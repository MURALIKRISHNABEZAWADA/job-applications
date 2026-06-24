import asyncio
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import Settings
from app.database import SessionLocal
from app.services.job_pipeline import run_job_search

logger = logging.getLogger(__name__)


def start_scheduler(settings: Settings) -> BackgroundScheduler | None:
    if not settings.scheduler_enabled:
        logger.info("Scheduler disabled by SCHEDULER_ENABLED=false")
        return None

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        _run_scheduled_search,
        trigger=IntervalTrigger(hours=settings.search_interval_hours),
        args=[settings],
        id="job-search",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info("Started job-search scheduler with %s hour interval", settings.search_interval_hours)
    return scheduler


def _run_scheduled_search(settings: Settings) -> None:
    db = SessionLocal()
    try:
        result = asyncio.run(run_job_search(db, settings))
        logger.info("Scheduled job search complete: %s", result.model_dump())
    finally:
        db.close()
