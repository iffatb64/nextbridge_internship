from fastapi import APIRouter

from app.models.job import (
    JobDescriptionRequest,
    ParsedJobDescription,
)
from app.services.job_parser import parse_job_description_with_ollama

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.post("/parse", response_model=ParsedJobDescription)
async def parse_job_description(
    request: JobDescriptionRequest,
) -> ParsedJobDescription:
    return await parse_job_description_with_ollama(
        request.job_description
    )