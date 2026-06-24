from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from urllib.parse import quote_plus

from playwright.async_api import BrowserContext, Locator, Page

from app.config import Settings
from app.scrapers.base import (
    JobLead,
    absolute_url,
    extract_email,
    keep_candidate,
    normalize_space,
    parse_relative_posted_at,
)

logger = logging.getLogger(__name__)


async def _safe_text(locator: Locator, timeout: int = 1500) -> str:
    try:
        return normalize_space(await locator.first.text_content(timeout=timeout))
    except Exception:
        return ""


async def _safe_attr(locator: Locator, name: str, timeout: int = 1500) -> str | None:
    try:
        return await locator.first.get_attribute(name, timeout=timeout)
    except Exception:
        return None


async def _fetch_description(page: Page, url: str, selectors: list[str]) -> str:
    try:
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=5000)
    except Exception as exc:
        logger.info("Description page did not fully settle for %s: %s", url, exc)

    for selector in selectors:
        text = await _safe_text(page.locator(selector), timeout=2500)
        if len(text) > 200:
            return text
    return normalize_space(await page.locator("body").text_content(timeout=2500))


class BasePlaywrightScraper:
    source_name: str

    def __init__(self, context: BrowserContext, settings: Settings):
        self.context = context
        self.settings = settings

    async def _pause(self) -> None:
        await asyncio.sleep(self.settings.source_delay_seconds)


class LinkedInScraper(BasePlaywrightScraper):
    source_name = "linkedin"
    base_url = "https://www.linkedin.com"

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        page = await self.context.new_page()
        detail_page = await self.context.new_page()
        leads: list[JobLead] = []
        try:
            for target in target_titles:
                url = (
                    "https://www.linkedin.com/jobs/search/"
                    f"?keywords={quote_plus(target)}&location=Remote&f_TPR=r259200&f_WT=2"
                )
                await page.goto(url, wait_until="domcontentloaded")
                cards = page.locator("ul.jobs-search__results-list li, .base-card")
                count = min(await cards.count(), max_jobs)
                for index in range(count):
                    card = cards.nth(index)
                    title = await _safe_text(card.locator(".base-search-card__title, h3"))
                    company = await _safe_text(card.locator(".base-search-card__subtitle, h4"))
                    location = await _safe_text(card.locator(".job-search-card__location"))
                    date_text = await _safe_text(card.locator("time, .job-search-card__listdate"))
                    href = await _safe_attr(card.locator("a.base-card__full-link, a"), "href")
                    job_url = absolute_url(self.base_url, href)
                    if not title or not company or not job_url:
                        continue
                    posted_at = parse_relative_posted_at(date_text)
                    if posted_at is None:
                        date_time = await _safe_attr(card.locator("time"), "datetime")
                        if date_time:
                            posted_at = datetime.fromisoformat(date_time).replace(tzinfo=timezone.utc)
                    description = await _fetch_description(
                        detail_page,
                        job_url,
                        [".description__text", ".show-more-less-html__markup", "main"],
                    )
                    lead = JobLead(
                        source=self.source_name,
                        source_job_id=job_url.split("/")[-1].split("?")[0],
                        company=company,
                        title=title,
                        location=location,
                        job_url=job_url,
                        posted_at=posted_at,
                        full_description=description,
                        recruiter_email=extract_email(description),
                    )
                    if keep_candidate(lead, target_titles, posted_within_hours):
                        leads.append(lead)
                await self._pause()
        finally:
            await detail_page.close()
            await page.close()
        return leads[:max_jobs]


class IndeedScraper(BasePlaywrightScraper):
    source_name = "indeed"
    base_url = "https://www.indeed.com"

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        page = await self.context.new_page()
        detail_page = await self.context.new_page()
        leads: list[JobLead] = []
        try:
            for target in target_titles:
                url = f"https://www.indeed.com/jobs?q={quote_plus(target)}&l=Remote&fromage=3&sort=date"
                await page.goto(url, wait_until="domcontentloaded")
                cards = page.locator("div.job_seen_beacon, a[data-jk]")
                count = min(await cards.count(), max_jobs)
                for index in range(count):
                    card = cards.nth(index)
                    title = await _safe_text(card.locator("h2.jobTitle, [data-testid='jobTitle']"))
                    company = await _safe_text(card.locator("[data-testid='company-name'], .companyName"))
                    location = await _safe_text(card.locator("[data-testid='text-location'], .companyLocation"))
                    date_text = await _safe_text(card.locator("[data-testid='myJobsStateDate'], .date"))
                    href = await _safe_attr(card.locator("a[data-jk], h2 a"), "href")
                    job_url = absolute_url(self.base_url, href)
                    source_job_id = await _safe_attr(card.locator("a[data-jk]"), "data-jk")
                    if not title or not company or not job_url:
                        continue
                    description = await _fetch_description(detail_page, job_url, ["#jobDescriptionText", "main"])
                    lead = JobLead(
                        source=self.source_name,
                        source_job_id=source_job_id,
                        company=company,
                        title=title,
                        location=location,
                        job_url=job_url,
                        posted_at=parse_relative_posted_at(date_text),
                        full_description=description,
                        recruiter_email=extract_email(description),
                    )
                    if keep_candidate(lead, target_titles, posted_within_hours):
                        leads.append(lead)
                await self._pause()
        finally:
            await detail_page.close()
            await page.close()
        return leads[:max_jobs]


class GlassdoorScraper(BasePlaywrightScraper):
    source_name = "glassdoor"
    base_url = "https://www.glassdoor.com"

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        page = await self.context.new_page()
        detail_page = await self.context.new_page()
        leads: list[JobLead] = []
        try:
            for target in target_titles:
                url = f"https://www.glassdoor.com/Job/remote-{quote_plus(target).replace('+', '-')}-jobs-SRCH_IL.0,6_IS11047.htm"
                await page.goto(url, wait_until="domcontentloaded")
                cards = page.locator("[data-test='jobListing'], li.react-job-listing, article")
                count = min(await cards.count(), max_jobs)
                for index in range(count):
                    card = cards.nth(index)
                    title = await _safe_text(card.locator("[data-test='job-title'], a.JobCard_jobTitle__GLyJ1, a"))
                    company = await _safe_text(card.locator("[data-test='employer-name'], .EmployerProfile_compactEmployerName__LE242"))
                    location = await _safe_text(card.locator("[data-test='emp-location'], .JobCard_location__Ds1fM"))
                    date_text = await _safe_text(card.locator("[data-test='job-age'], .JobCard_listingAge__jJsuc"))
                    href = await _safe_attr(card.locator("a[href*='/job-listing/'], a"), "href")
                    job_url = absolute_url(self.base_url, href)
                    if not title or not company or not job_url:
                        continue
                    description = await _fetch_description(detail_page, job_url, ["#JobDescriptionContainer", "main"])
                    lead = JobLead(
                        source=self.source_name,
                        source_job_id=job_url.split(".htm")[0].split("-")[-1],
                        company=company,
                        title=title,
                        location=location,
                        job_url=job_url,
                        posted_at=parse_relative_posted_at(date_text),
                        full_description=description,
                        recruiter_email=extract_email(description),
                    )
                    if keep_candidate(lead, target_titles, posted_within_hours):
                        leads.append(lead)
                await self._pause()
        finally:
            await detail_page.close()
            await page.close()
        return leads[:max_jobs]


class JobRightScraper(BasePlaywrightScraper):
    source_name = "jobright"
    base_url = "https://jobright.ai"

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        page = await self.context.new_page()
        detail_page = await self.context.new_page()
        leads: list[JobLead] = []
        try:
            for target in target_titles:
                url = f"https://jobright.ai/jobs/recommend?search={quote_plus(target)}&location=Remote"
                await page.goto(url, wait_until="domcontentloaded")
                cards = page.locator("[data-testid='job-card'], article, a[href*='/jobs/']")
                count = min(await cards.count(), max_jobs)
                for index in range(count):
                    card = cards.nth(index)
                    title = await _safe_text(card.locator("[data-testid='job-title'], h2, h3"))
                    company = await _safe_text(card.locator("[data-testid='company-name'], h4, p"))
                    location = await _safe_text(card.locator("[data-testid='job-location'], .location"))
                    date_text = await _safe_text(card.locator("time, [data-testid='job-age'], .date"))
                    href = await _safe_attr(card.locator("a[href*='/jobs/'], a"), "href")
                    job_url = absolute_url(self.base_url, href)
                    if not title or not company or not job_url:
                        continue
                    description = await _fetch_description(detail_page, job_url, ["[data-testid='job-description']", "main"])
                    lead = JobLead(
                        source=self.source_name,
                        source_job_id=job_url.rstrip("/").split("/")[-1],
                        company=company,
                        title=title,
                        location=location,
                        job_url=job_url,
                        posted_at=parse_relative_posted_at(date_text),
                        full_description=description,
                        recruiter_email=extract_email(description),
                    )
                    if keep_candidate(lead, target_titles, posted_within_hours):
                        leads.append(lead)
                await self._pause()
        finally:
            await detail_page.close()
            await page.close()
        return leads[:max_jobs]


class CompanyCareerScraper(BasePlaywrightScraper):
    source_name = "company"

    async def search(self, target_titles: list[str], posted_within_hours: int, max_jobs: int) -> list[JobLead]:
        if not self.settings.company_career_urls:
            return []

        page = await self.context.new_page()
        detail_page = await self.context.new_page()
        leads: list[JobLead] = []
        try:
            for career_url in self.settings.company_career_urls:
                base_url = str(career_url)
                await page.goto(base_url, wait_until="domcontentloaded")
                cards = page.locator(
                    "[data-testid='job-card'], .job, .opening, .posting, a[href*='job'], a[href*='career']"
                )
                count = min(await cards.count(), max_jobs)
                for index in range(count):
                    card = cards.nth(index)
                    title = await _safe_text(card.locator("h1, h2, h3, .title, [data-testid='job-title'], a"))
                    company = await _safe_text(page.locator("meta[property='og:site_name']"))
                    if not company:
                        company = base_url.split("//")[-1].split("/")[0]
                    location = await _safe_text(card.locator(".location, [data-testid='job-location']"))
                    date_text = await _safe_text(card.locator("time, .date, [data-testid='posted-at']"))
                    href = await _safe_attr(card.locator("a"), "href")
                    job_url = absolute_url(base_url, href)
                    if not title or not job_url:
                        continue
                    description = await _fetch_description(
                        detail_page,
                        job_url,
                        [".job-description", "[data-testid='job-description']", "main"],
                    )
                    lead = JobLead(
                        source=self.source_name,
                        source_job_id=job_url.rstrip("/").split("/")[-1],
                        company=company,
                        title=title,
                        location=location,
                        job_url=job_url,
                        posted_at=parse_relative_posted_at(date_text),
                        full_description=description,
                        recruiter_email=extract_email(description),
                    )
                    if keep_candidate(lead, target_titles, posted_within_hours):
                        leads.append(lead)
                await self._pause()
        finally:
            await detail_page.close()
            await page.close()
        return leads[:max_jobs]


SCRAPER_TYPES = {
    "linkedin": LinkedInScraper,
    "indeed": IndeedScraper,
    "glassdoor": GlassdoorScraper,
    "jobright": JobRightScraper,
    "company": CompanyCareerScraper,
}
