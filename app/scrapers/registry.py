from pathlib import Path
from typing import Any

import yaml
from playwright.async_api import Browser

from app.config import Settings
from app.scrapers.generic import SelectorSearchScraper


DEFAULT_SOURCES: list[dict[str, Any]] = [
    {
        "name": "linkedin",
        "enabled": True,
        "search_url_template": "https://www.linkedin.com/jobs/search/?keywords=${query}&location=Remote&f_TPR=r259200",
        "list_item_selector": ".jobs-search__results-list li",
        "title_selector": "h3",
        "company_selector": "h4",
        "location_selector": ".job-search-card__location",
        "posted_selector": "time",
        "link_selector": "a.base-card__full-link",
        "description_selector": ".description__text",
        "apply_selector": ".jobs-apply-button a, a.apply-button",
    },
    {
        "name": "indeed",
        "enabled": True,
        "search_url_template": "https://www.indeed.com/jobs?q=${query}&l=Remote&fromage=3",
        "list_item_selector": ".job_seen_beacon, .jobsearch-ResultsList > li",
        "title_selector": "h2 a span, .jobTitle span",
        "company_selector": "[data-testid='company-name'], .companyName",
        "location_selector": "[data-testid='text-location'], .companyLocation",
        "posted_selector": "[data-testid='myJobsStateDate'], .date",
        "link_selector": "h2 a, a.jcs-JobTitle",
        "description_selector": "#jobDescriptionText, .jobsearch-JobComponent-description",
        "apply_selector": "#indeedApplyButton, a[href*='apply']",
    },
    {
        "name": "glassdoor",
        "enabled": True,
        "search_url_template": "https://www.glassdoor.com/Job/remote-${query}-jobs-SRCH_IL.0,6_IS11047_KO7,${query}.htm",
        "list_item_selector": "[data-test='jobListing'], li[class*='JobsList_jobListItem']",
        "title_selector": "[data-test='job-title'], a[class*='JobCard_jobTitle']",
        "company_selector": "[data-test='employer-name'], span[class*='EmployerProfile']",
        "location_selector": "[data-test='emp-location'], div[class*='JobCard_location']",
        "posted_selector": "[data-test='job-age'], div[class*='JobCard_listingAge']",
        "link_selector": "a",
        "description_selector": "[data-test='jobDescriptionContent'], .JobDetails_jobDescription",
        "apply_selector": "a[href*='apply'], button[data-test='applyButton']",
    },
    {
        "name": "jobright-ai",
        "enabled": True,
        "search_url_template": "https://jobright.ai/jobs/recommend?location=Remote&keyword=${query}",
        "list_item_selector": "[data-testid='job-card'], .job-card",
        "title_selector": "[data-testid='job-title'], .job-title",
        "company_selector": "[data-testid='company-name'], .company",
        "location_selector": "[data-testid='job-location'], .location",
        "posted_selector": "[data-testid='posted-date'], .posted-date",
        "link_selector": "a[href*='/jobs/']",
        "description_selector": "[data-testid='job-description'], .job-description",
        "apply_selector": "a[href*='apply']",
    },
]


def load_source_configs(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return DEFAULT_SOURCES
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    sources = data.get("sources", [])
    company_pages = data.get("company_career_pages", [])
    return [*sources, *company_pages] or DEFAULT_SOURCES


def build_scrapers(settings: Settings, browser: Browser) -> list[SelectorSearchScraper]:
    configs = load_source_configs(settings.scraper_config_path)
    scrapers: list[SelectorSearchScraper] = []
    for config in configs:
        if not config.get("enabled", True):
            continue
        scrapers.append(
            SelectorSearchScraper(
                settings=settings,
                browser=browser,
                source_name=config["name"],
                search_url_template=config["search_url_template"],
                list_item_selector=config["list_item_selector"],
                title_selector=config["title_selector"],
                company_selector=config.get("company_selector"),
                location_selector=config.get("location_selector"),
                posted_selector=config.get("posted_selector"),
                link_selector=config.get("link_selector", "a"),
                description_selector=config["description_selector"],
                apply_selector=config.get("apply_selector"),
                recruiter_selector=config.get("recruiter_selector"),
                wait_selector=config.get("wait_selector"),
            )
        )
    return scrapers
