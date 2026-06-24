import json
from dataclasses import dataclass

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.config import Settings


class JobAnalysis(BaseModel):
    match_score: int = Field(ge=0, le=100)
    missing_skills: list[str] = Field(default_factory=list)
    ats_suggestions: list[str] = Field(default_factory=list)
    tailored_resume_markdown: str
    recruiter_email_draft: str | None = None

    @field_validator("missing_skills", "ats_suggestions", mode="before")
    @classmethod
    def ensure_list(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item) for item in value]
        return [str(value)]


@dataclass(slots=True)
class JobAnalysisRequest:
    company: str
    title: str
    job_description: str
    master_resume: str
    recruiter_name: str | None = None
    recruiter_email: str | None = None


class OpenAIJobAnalyzer:
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for job analysis.")
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key)

    def analyze(self, request: JobAnalysisRequest) -> JobAnalysis:
        recruiter_instruction = (
            "Generate a concise recruiter outreach email because recruiter contact information exists."
            if request.recruiter_email
            else "Set recruiter_email_draft to null because no recruiter contact information exists."
        )
        response = self.client.chat.completions.create(
            model=self.settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert resume strategist and ATS analyst. Return strict JSON only. "
                        "Tailor resumes truthfully: do not invent employers, degrees, dates, certifications, "
                        "metrics, tools, or responsibilities not supported by the master resume. You may reorder, "
                        "summarize, and emphasize existing truthful experience to match the job description."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Analyze this job against the candidate's master resume and return JSON with keys: "
                        "match_score (0-100 integer), missing_skills (array of strings), ats_suggestions "
                        "(array of strings), tailored_resume_markdown (string), recruiter_email_draft "
                        "(string or null).\n\n"
                        f"Company: {request.company}\n"
                        f"Job title: {request.title}\n"
                        f"Recruiter name: {request.recruiter_name or 'unknown'}\n"
                        f"Recruiter email: {request.recruiter_email or 'none'}\n"
                        f"{recruiter_instruction}\n\n"
                        "Job description:\n"
                        f"{request.job_description}\n\n"
                        "Master resume:\n"
                        f"{request.master_resume}"
                    ),
                },
            ],
        )
        content = response.choices[0].message.content or "{}"
        try:
            return JobAnalysis.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"OpenAI response did not match the expected JSON contract: {exc}") from exc
