from datetime import UTC, datetime, timedelta
from string import Template

from playwright.async_api import Browser, Locator

from app.config import Settings
from app.scrapers.base import DescriptionResult, JobLead, JobScraper
from app.scrapers.browser import new_page
from app.scrapers.parsing import extract_email, is_remote, make_absolute_url, parse_posted_at, title_allowed


class SelectorSearchScraper(JobScraper):
    """Configurable Playwright scraper for job boards and company career pages."""

    def __init__(
        self,
        *,
        settings: Settings,
        browser: Browser,
        source_name: str,
        search_url_template: str,
        list_item_selector: str,
        title_selector: str,
        company_selector: str | None,
        location_selector: str | None,
        posted_selector: str | None,
        link_selector: str,
        description_selector: str,
        apply_selector: str | None = None,
        recruiter_selector: str | None = None,
        wait_selector: str | None = None,
    ) -> None:
        self.settings = settings
        self.browser = browser
        self.source_name = source_name
        self.search_url_template = search_url_template
        self.list_item_selector = list_item_selector
        self.title_selector = title_selector
        self.company_selector = company_selector
        self.location_selector = location_selector
        self.posted_selector = posted_selector
        self.link_selector = link_selector
        self.description_selector = description_selector
        self.apply_selector = apply_selector
        self.recruiter_selector = recruiter_selector
        self.wait_selector = wait_selector or list_item_selector

    async def search(self) -> list[JobLead]:
        leads: list[JobLead] = []
        for title in self.settings.allowed_job_titles:
            url = Template(self.search_url_template).safe_substitute(query=title.replace(" ", "+"))
            leads.extend(await self._search_url(url))
            if len(leads) >= self.settings.max_jobs_per_source:
                break
        return leads[: self.settings.max_jobs_per_source]

    async def _search_url(self, url: str) -> list[JobLead]:
        page = await new_page(self.browser, self.settings)
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_selector(self.wait_selector)
            items = await page.locator(self.list_item_selector).all()
            leads: list[JobLead] = []
            for item in items:
                lead = await self._parse_item(item, url)
                if lead:
                    leads.append(lead)
            return leads
        finally:
            await page.context.close()

    async def _parse_item(self, item: Locator, base_url: str) -> JobLead | None:
        title = await _text(item, self.title_selector)
        if not title or not title_allowed(title, self.settings.allowed_job_titles):
            return None

        company = await _text(item, self.company_selector) or "Unknown"
        location = await _text(item, self.location_selector)
        raw_posted = await _text(item, self.posted_selector)
        posted_at = parse_posted_at(raw_posted)
        if not posted_at:
            return None

        cutoff = datetime.now(UTC) - timedelta(hours=self.settings.job_posted_window_hours)
        if posted_at < cutoff:
            return None

        href = await _attribute(item, self.link_selector, "href")
        job_url = make_absolute_url(base_url, href)
        if not job_url:
            return None

        remote = is_remote(title, location)
        if not remote:
            return None

        return JobLead(
            source=self.source_name,
            company=company,
            title=title,
            location=location,
            remote=remote,
            job_url=job_url,
            apply_url=job_url,
            posted_at=posted_at,
        )

    async def fetch_description(self, job_url: str) -> DescriptionResult:
        page = await new_page(self.browser, self.settings)
        try:
            await page.goto(job_url, wait_until="domcontentloaded")
            await page.wait_for_selector(self.description_selector)
            description = await page.locator(self.description_selector).inner_text()
            apply_href = await _attribute(page.locator("body"), self.apply_selector, "href") if self.apply_selector else None
            recruiter_text = await _text(page.locator("body"), self.recruiter_selector) if self.recruiter_selector else None
            return DescriptionResult(
                description=description.strip(),
                apply_url=make_absolute_url(job_url, apply_href),
                recruiter_email=extract_email(recruiter_text or description),
            )
        finally:
            await page.context.close()


async def _text(scope: Locator, selector: str | None) -> str | None:
    if not selector:
        return None
    locator = scope.locator(selector).first
    if await locator.count() == 0:
        return None
    text = await locator.inner_text()
    return text.strip() or None


async def _attribute(scope: Locator, selector: str | None, name: str) -> str | None:
    if not selector:
        return None
    locator = scope.locator(selector).first
    if await locator.count() == 0:
        return None
    value = await locator.get_attribute(name)
    return value.strip() if value else None
