from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from app.models import JobCreate
from app.core.executor import job_manager
from app.core.tools import ensure_tools_ready

router = APIRouter()


@router.post("/tools/check-install")
async def api_check_install():
    ok = await ensure_tools_ready()
    return JSONResponse({"ok": ok})


@router.post("/jobs")
async def create_job(payload: JobCreate):
    if not payload.urls:
        raise HTTPException(400, "Provide at least one URL")
    job_id = await job_manager.create_and_start_job(payload.urls, payload.model)
    return JSONResponse({"job_id": job_id})


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    status = job_manager.get_status(job_id)
    if not status:
        raise HTTPException(404, "Job not found")
    return JSONResponse(status)


@router.get("/jobs/{job_id}/download/pdf")
async def download_pdf(job_id: str):
    pdf_path = job_manager.get_pdf_path(job_id)
    if not pdf_path:
        raise HTTPException(404, "PDF not available yet")
    return FileResponse(pdf_path, media_type="application/pdf", filename=f"{job_id}.pdf")
