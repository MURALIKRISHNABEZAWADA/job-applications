from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import ApplicationStatus, Job
from app.repository import approve_job, mark_ready_to_apply
from app.security import require_dashboard_auth
from app.services.job_pipeline import run_job_search


router = APIRouter(dependencies=[Depends(require_dashboard_auth)])
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
def dashboard(request: Request, db: Annotated[Session, Depends(get_db)]):
    jobs = db.scalars(select(Job).order_by(desc(Job.match_score).nullslast(), desc(Job.discovered_at))).all()
    return templates.TemplateResponse("dashboard.html", {"request": request, "jobs": jobs})


@router.post("/run")
async def run_from_dashboard(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    await run_job_search(db, settings)
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/jobs/{job_id}")
def job_detail(job_id: UUID, request: Request, db: Annotated[Session, Depends(get_db)]):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return templates.TemplateResponse("job_detail.html", {"request": request, "job": job})


@router.post("/jobs/{job_id}/approve")
def approve_from_dashboard(job_id: UUID, db: Annotated[Session, Depends(get_db)]):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    approve_job(db, job)
    db.commit()
    return RedirectResponse(url=f"/jobs/{job_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/jobs/{job_id}/apply")
def apply_redirect(job_id: UUID, db: Annotated[Session, Depends(get_db)]):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.application_status == ApplicationStatus.pending_review:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Human approval is required before opening the application link.",
        )
    if not job.apply_url:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No application URL found")
    mark_ready_to_apply(db, job)
    db.commit()
    return RedirectResponse(url=job.apply_url, status_code=status.HTTP_302_FOUND)
