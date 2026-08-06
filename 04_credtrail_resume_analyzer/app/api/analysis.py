"""API endpoint for complete resume-to-job analysis."""

from typing import Annotated

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from app.models.analysis import ResumeJobAnalysisResponse
from app.services.analysis_service import (
    analyze_resume_against_job,
)
from app.services.file_validator import validate_resume_file


router = APIRouter(
    prefix="/api/analysis",
    tags=["Complete Analysis"],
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

    if not resume_file.filename:
        raise HTTPException(
            status_code=422,
            detail="The uploaded resume has no filename.",
        )

    file_content = await resume_file.read()

    if not file_content:
        raise HTTPException(
            status_code=422,
            detail="The uploaded resume is empty.",
        )

    return await analyze_resume_against_job(
        file_content=file_content,
        filename=resume_file.filename,
        job_description=job_description,
    )