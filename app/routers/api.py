from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import Settings, get_settings
from app.database import get_session
from app.models import Job, JobStatus
from app.schemas import IngestionRunRead, JobRead
from app.services.orchestrator import run_ingestion

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/jobs", response_model=list[JobRead])
def list_jobs(session: Session = Depends(get_session)) -> list[Job]:
    return list(
        session.scalars(
            select(Job).options(joinedload(Job.analysis)).order_by(Job.discovered_at.desc()).limit(500)
        ).all()
    )


@router.get("/jobs/{job_id}", response_model=JobRead)
def get_job(job_id: int, session: Session = Depends(get_session)) -> Job:
    job = session.scalar(select(Job).options(joinedload(Job.analysis)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/jobs/{job_id}/approve", response_model=JobRead)
def approve_job(job_id: int, session: Session = Depends(get_session)) -> Job:
    job = session.scalar(select(Job).options(joinedload(Job.analysis)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.APPROVED_TO_APPLY
    session.commit()
    session.refresh(job)
    return job


@router.post("/jobs/{job_id}/reject", response_model=JobRead)
def reject_job(job_id: int, session: Session = Depends(get_session)) -> Job:
    job = session.scalar(select(Job).options(joinedload(Job.analysis)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.REJECTED
    session.commit()
    session.refresh(job)
    return job


@router.post("/ingest", status_code=202)
def ingest(background_tasks: BackgroundTasks, settings: Settings = Depends(get_settings)) -> dict[str, str]:
    background_tasks.add_task(run_ingestion, settings)
    return {"status": "queued"}


@router.post("/ingest/sync", response_model=IngestionRunRead)
async def ingest_sync(settings: Settings = Depends(get_settings)) -> IngestionRunRead:
    summary = await run_ingestion(settings)
    return IngestionRunRead(**summary.__dict__)
