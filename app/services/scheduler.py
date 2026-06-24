from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import Settings
from app.services.orchestrator import run_ingestion

logger = logging.getLogger(__name__)


class JobSearchScheduler:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.scheduler = AsyncIOScheduler(timezone="UTC")

    def start(self) -> None:
        if not self.settings.scheduler_enabled:
            logger.info("Job search scheduler disabled.")
            return

        self.scheduler.add_job(
            self._run_once,
            trigger="interval",
            hours=self.settings.search_interval_hours,
            id="job-search-ingestion",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("Job search scheduler started on %s-hour interval.", self.settings.search_interval_hours)

        if self.settings.run_ingestion_on_startup:
            asyncio.create_task(self._run_once())

    async def _run_once(self) -> None:
        logger.info("Starting scheduled job search ingestion.")
        summary = await run_ingestion(self.settings)
        logger.info("Finished job search ingestion: %s", summary)

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
