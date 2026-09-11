"""Coordinate complete resume and job analysis."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.models.analysis import ResumeJobAnalysisResponse
from app.models.matching import ResumeJobMatchResponse
from app.models.resume import ParsedResume
from app.services.feedback_service import build_feedback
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

ProgressCallback = Callable[[str, str], None]


async def analyze_resume_against_job(
    file_content: bytes,
    filename: str,
    job_description: str,
    progress_callback: ProgressCallback | None = None,
) -> ResumeJobAnalysisResponse:
    """
    Extract and parse a resume, parse a job description,
    and calculate their match.
    """

    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".docx"}:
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

    def update_stage(stage: str, message: str) -> None:
        if progress_callback is not None:
            progress_callback(stage, message)

    update_stage("text_extracted", "Extracting text from resume.")
    resume_text = extract_resume_text(
        file_content=file_content,
        extension=extension,
    )

    update_stage("parsing_resume", "Parsing resume information...")
    parsed_resume = await parse_resume_with_ollama(resume_text)

    update_stage("parsing_job", "Parsing job description.")
    parsed_job = await parse_job_description_with_ollama(job_description)

    update_stage(
        "matching",
        "Comparing skills and requirements.",
    )
    try:
        match_result: ResumeJobMatchResponse = await match_parsed_resume_to_job(
            resume=parsed_resume,
            job=parsed_job,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    update_stage("preparing_result", "Preparing final analysis.")

    feedback = build_feedback(
        parsed_resume=parsed_resume,
        parsed_job=parsed_job,
        match_result=match_result,
    )

    return ResumeJobAnalysisResponse(
        parsed_resume=parsed_resume,
        parsed_job=parsed_job,
        match_result=match_result,
        feedback=feedback,
    )
