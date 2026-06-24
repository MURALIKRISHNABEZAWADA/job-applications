from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import Job
from app.repository import approve_job
from app.schemas import JobListResponse, JobRead, RunResponse
from app.security import require_dashboard_auth
from app.services.job_pipeline import run_job_search


router = APIRouter(prefix="/api", tags=["api"], dependencies=[Depends(require_dashboard_auth)])


@router.get("/jobs", response_model=JobListResponse)
def list_jobs(db: Annotated[Session, Depends(get_db)]) -> JobListResponse:
    jobs = db.scalars(select(Job).order_by(desc(Job.discovered_at))).all()
    return JobListResponse(jobs=[JobRead.model_validate(job) for job in jobs])


@router.post("/jobs/{job_id}/approve", response_model=JobRead)
def approve(job_id: UUID, db: Annotated[Session, Depends(get_db)]) -> JobRead:
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    approve_job(db, job)
    db.commit()
    db.refresh(job)
    return JobRead.model_validate(job)


@router.post("/run", response_model=RunResponse)
async def run_now(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RunResponse:
    return await run_job_search(db, settings)
