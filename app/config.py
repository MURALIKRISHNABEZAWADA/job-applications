from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import AnyHttpUrl, BeforeValidator, Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


def _split_csv(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [item.strip() for item in value.split(",") if item.strip()]


CsvList = Annotated[list[str], BeforeValidator(_split_csv)]
UrlCsvList = Annotated[list[AnyHttpUrl], BeforeValidator(_split_csv)]


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Job Application Agent"
    environment: str = "development"
    database_url: PostgresDsn = Field(
        default="postgresql+psycopg://job_agent:job_agent@db:5432/job_agent"
    )
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    master_resume_path: Path = Path("master_resume.md")

    search_interval_hours: int = 6
    job_posted_within_hours: int = 72
    scheduler_enabled: bool = True
    run_ingestion_on_startup: bool = False
    auto_create_tables: bool = True

    browser_headless: bool = True
    scrape_timeout_ms: int = 30_000
    max_jobs_per_source: int = 25
    source_delay_seconds: float = 1.5

    target_titles: CsvList = Field(
        default_factory=lambda: [
            "Data Analyst",
            "Data Scientist",
            "Business Analyst",
            "Analytics Engineer",
        ]
    )
    enabled_sources: CsvList = Field(
        default_factory=lambda: ["linkedin", "jobright", "indeed", "glassdoor", "company"]
    )
    company_career_urls: UrlCsvList = Field(default_factory=list)

    @property
    def database_url_string(self) -> str:
        return str(self.database_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()
