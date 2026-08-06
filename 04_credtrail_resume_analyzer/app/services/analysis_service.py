"""Coordinate complete resume and job analysis."""

from pathlib import Path

from fastapi import HTTPException

from app.models.analysis import ResumeJobAnalysisResponse
from app.models.matching import ResumeJobMatchResponse
from app.models.resume import ParsedResume
from app.services.job_parser import (
    parse_job_description_with_ollama,
)
from app.services.matching_service import match_parsed_resume_to_job
from app.services.resume_parser import (
    parse_resume_with_ollama,
)
from app.services.text_extractor import (
    extract_resume_text,
)

async def analyze_resume_against_job(
    file_content: bytes,
    filename: str,
    job_description: str,
) -> ResumeJobAnalysisResponse:
    """
    Extract and parse a resume, parse a job description,
    and calculate their match.
    """

    extension = Path(
        filename
    ).suffix.lower()

    if extension not in {
        ".pdf",
        ".docx",
    }:
        raise HTTPException(
            status_code=415,
            detail=(
                "Only PDF and DOCX resumes "
                "are currently supported."
            ),
        )

    if len(job_description.strip()) < 30:
        raise HTTPException(
            status_code=422,
            detail=(
                "The job description must contain "
                "at least 30 characters."
            ),
        )

    # Step 1: Extract plain text from the resume file.
    resume_text = extract_resume_text(
        file_content=file_content,
        extension=extension,
    )
    
    # Step 2: Ask Ollama to classify the original resume semantically.
    parsed_resume = await parse_resume_with_ollama(
        resume_text
    )

    # Step 3: Ask Ollama to structure the job description.
    parsed_job = (
        await parse_job_description_with_ollama(
            job_description
        )
    )

    # Step 4: Compare meanings with embeddings.
    try:
        match_result: ResumeJobMatchResponse = (
            await match_parsed_resume_to_job(
                resume=parsed_resume,
                job=parsed_job,
            )
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    # Step 6: Return everything in one response.
    return ResumeJobAnalysisResponse(
        parsed_resume=parsed_resume,
        parsed_job=parsed_job,
        match_result=match_result,
    )
