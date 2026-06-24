from __future__ import annotations

import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import Settings, get_settings
from app.database import get_session
from app.models import Job, JobStatus
from app.services.orchestrator import analyze_pending_jobs, run_ingestion

router = APIRouter()


@router.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard")


@router.get("/dashboard")
def dashboard(request: Request, session: Session = Depends(get_session)):
    jobs = session.scalars(
        select(Job).options(joinedload(Job.analysis)).order_by(Job.discovered_at.desc()).limit(250)
    ).all()
    return request.app.state.templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "jobs": jobs, "title": "AI Job Application Agent"},
    )


@router.get("/jobs/{job_id}")
def job_detail(job_id: int, request: Request, session: Session = Depends(get_session)):
    job = session.scalar(select(Job).options(joinedload(Job.analysis)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return request.app.state.templates.TemplateResponse(
        "job_detail.html",
        {"request": request, "job": job, "title": f"{job.title} at {job.company}"},
    )


@router.post("/jobs/{job_id}/approve")
def approve_job(job_id: int, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.APPROVED_TO_APPLY
    session.commit()
    return RedirectResponse(url=f"/jobs/{job_id}", status_code=303)


@router.post("/jobs/{job_id}/applied")
def mark_applied(job_id: int, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.APPLIED
    session.commit()
    return RedirectResponse(url=f"/jobs/{job_id}", status_code=303)


@router.post("/jobs/{job_id}/reject")
def reject_job(job_id: int, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = JobStatus.REJECTED
    session.commit()
    return RedirectResponse(url="/dashboard", status_code=303)


@router.get("/jobs/{job_id}/tailored-resume.txt")
def tailored_resume(job_id: int, session: Session = Depends(get_session)) -> PlainTextResponse:
    job = session.scalar(select(Job).options(joinedload(Job.analysis)).where(Job.id == job_id))
    if job is None or job.analysis is None:
        raise HTTPException(status_code=404, detail="Tailored resume not found")
    filename = f"{job.company}-{job.title}-tailored-resume.md".replace(" ", "-").lower()
    return PlainTextResponse(
        job.analysis.tailored_resume,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/admin/ingest")
def trigger_ingestion(background_tasks: BackgroundTasks, settings: Settings = Depends(get_settings)):
    background_tasks.add_task(lambda: asyncio.run(run_ingestion(settings)))
    return RedirectResponse(url="/dashboard", status_code=303)


@router.post("/admin/analyze")
def trigger_analysis(
    settings: Settings = Depends(get_settings), session: Session = Depends(get_session)
):
    analyze_pending_jobs(session, settings)
    session.commit()
    return RedirectResponse(url="/dashboard", status_code=303)
