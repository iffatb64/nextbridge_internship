"""API endpoint for complete resume-to-job analysis."""

from typing import Annotated, Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from pydantic import BaseModel

from app.models.analysis import ResumeJobAnalysisResponse
import app.services.analysis_service
from app.services.file_validator import validate_resume_file
from app.services.job_progress import job_progress_store


router = APIRouter(
    prefix="/api/analysis",
    tags=["Complete Analysis"],
)


class ResumeJobStatusResponse(BaseModel):
    job_id: str
    status: str
    current_stage: str
    message: str
    progress_percentage: int
    error: str | None = None
    result: dict[str, Any] | None = None
    created_at: float
    updated_at: float
    elapsed_seconds: int


def _safe_error_message(exc: Exception) -> str:
    if isinstance(exc, HTTPException):
        detail = exc.detail
        if isinstance(detail, str):
            return detail
        return "The analysis request failed due to invalid input."
    return "Analysis failed due to an unexpected error."


async def _run_analysis_background(
    job_id: str,
    file_content: bytes,
    filename: str,
    job_description: str,
) -> None:
    def progress_callback(stage: str, message: str) -> None:
        try:
            job_progress_store.mark_running(
                job_id,
                stage_id=stage,
                message=message,
            )
        except Exception:
            pass

    try:
        result = await app.services.analysis_service.analyze_resume_against_job(
            file_content=file_content,
            filename=filename,
            job_description=job_description,
            progress_callback=progress_callback,
        )
        job_progress_store.mark_completed(job_id, result=result.model_dump())
    except Exception as exc:
        job_progress_store.mark_failed(
            job_id,
            error=_safe_error_message(exc),
        )


@router.post("/resume-job/start")
async def start_resume_job(
    background_tasks: BackgroundTasks,
    resume_file: Annotated[
        UploadFile,
        File(...),
    ],
    job_description: Annotated[
        str,
        Form(min_length=30),
    ],
) -> dict[str, str]:
    file_content, _ = await validate_resume_file(resume_file)
    job = job_progress_store.create_job(
        stage_id="resume_uploaded",
        status="running",
        message="Resume uploaded.",
    )
    background_tasks.add_task(
        _run_analysis_background,
        job["job_id"],
        file_content,
        resume_file.filename,
        job_description,
    )
    return {"job_id": job["job_id"]}


@router.get(
    "/resume-job/{job_id}/status",
    response_model=ResumeJobStatusResponse,
)
async def get_resume_job_status(job_id: str) -> dict[str, Any]:
    try:
        return job_progress_store.get_job(job_id)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )


@router.post(
    "/resume-job",
    response_model=ResumeJobAnalysisResponse,
)
async def analyze_resume_job(
    resume_file: Annotated[
        UploadFile,
        File(...),
    ],
    job_description: Annotated[
        str,
        Form(min_length=30),
    ],
) -> ResumeJobAnalysisResponse:
    """
    Upload a resume and compare it against
    a job description.
    """

    file_content, _ = await validate_resume_file(resume_file)

    return await app.services.analysis_service.analyze_resume_against_job(
        file_content=file_content,
        filename=resume_file.filename,
        job_description=job_description,
    )