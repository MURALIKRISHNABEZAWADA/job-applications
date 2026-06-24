from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Job Application Agent"
    environment: str = Field(default="development", alias="ENVIRONMENT")
    database_url: str = Field(
        default="postgresql+psycopg://job_agent:job_agent@postgres:5432/job_agent",
        alias="DATABASE_URL",
    )
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    master_resume_path: Path = Field(default=Path("data/master_resume.md"), alias="MASTER_RESUME_PATH")
    scraper_config_path: Path = Field(default=Path("scraper_sources.yml"), alias="SCRAPER_CONFIG_PATH")
    search_interval_hours: int = Field(default=6, ge=1, alias="SEARCH_INTERVAL_HOURS")
    job_posted_window_hours: int = Field(default=72, ge=1, alias="JOB_POSTED_WINDOW_HOURS")
    max_jobs_per_source: int = Field(default=25, ge=1, alias="MAX_JOBS_PER_SOURCE")
    playwright_headless: bool = Field(default=True, alias="PLAYWRIGHT_HEADLESS")
    scheduler_enabled: bool = Field(default=True, alias="SCHEDULER_ENABLED")
    user_agent: str = Field(
        default=(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
        ),
        alias="USER_AGENT",
    )
    dashboard_username: str | None = Field(default=None, alias="DASHBOARD_USERNAME")
    dashboard_password: str | None = Field(default=None, alias="DASHBOARD_PASSWORD")
    allowed_job_titles_csv: str = Field(
        default="Data Analyst,Data Scientist,Business Analyst,Analytics Engineer",
        alias="ALLOWED_JOB_TITLES",
    )

    @computed_field
    @property
    def allowed_job_titles(self) -> tuple[str, ...]:
        return tuple(title.strip() for title in self.allowed_job_titles_csv.split(",") if title.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
