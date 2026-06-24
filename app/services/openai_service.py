from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

from app.config import Settings
from app.scrapers.base import extract_email


class MissingOpenAIKey(RuntimeError):
    pass


class JobFitAnalysis(BaseModel):
    match_score: int = Field(ge=0, le=100)
    missing_skills: list[str] = Field(default_factory=list)
    ats_suggestions: list[str] = Field(default_factory=list)
    tailored_resume: str
    recruiter_email_draft: str | None = None


class OpenAIJobAnalyzer:
    def __init__(self, settings: Settings):
        if not settings.openai_api_key:
            raise MissingOpenAIKey("OPENAI_API_KEY is required to analyze jobs.")
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key)

    def analyze(self, *, job_title: str, company: str, description: str, recruiter_email: str | None) -> JobFitAnalysis:
        resume = read_master_resume(self.settings.master_resume_path)
        prompt = build_analysis_prompt(
            resume=resume,
            job_title=job_title,
            company=company,
            description=description,
            recruiter_email=recruiter_email or extract_email(description),
        )
        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert resume strategist. You must keep every generated resume "
                        "truthful and grounded only in the supplied master resume. Never invent employers, "
                        "degrees, dates, metrics, tools, certifications, or experience."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content or "{}"
        try:
            payload = json.loads(content)
            return JobFitAnalysis.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"OpenAI returned an invalid analysis payload: {exc}") from exc


def read_master_resume(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(
            f"Master resume not found at {path}. Set MASTER_RESUME_PATH or mount a resume file."
        )
    return path.read_text(encoding="utf-8")


def build_analysis_prompt(
    *, resume: str, job_title: str, company: str, description: str, recruiter_email: str | None
) -> str:
    recruiter_instruction = (
        "Generate a concise recruiter outreach email draft addressed to the recruiter."
        if recruiter_email
        else "Set recruiter_email_draft to null because no recruiter contact exists."
    )
    return f"""
Compare this job description against the master resume and return only valid JSON.

Required JSON shape:
{{
  "match_score": 0-100,
  "missing_skills": ["skill or experience gap"],
  "ats_suggestions": ["specific keyword or phrasing suggestion"],
  "tailored_resume": "A complete tailored resume in Markdown, using only truthful facts from the master resume.",
  "recruiter_email_draft": "Email draft or null"
}}

Rules:
- The tailored resume may reorder, emphasize, and rephrase content from the master resume.
- Do not add responsibilities, skills, tools, dates, titles, employers, education, or metrics that are not present.
- If a job requirement is not supported by the master resume, list it in missing_skills instead of inventing it.
- ATS suggestions should be practical edits the user can make truthfully.
- {recruiter_instruction}
- The output must be parseable JSON with no markdown fence.

Company: {company}
Job title: {job_title}
Recruiter email: {recruiter_email or "none"}

Master resume:
---
{resume}
---

Job description:
---
{description}
---
""".strip()
