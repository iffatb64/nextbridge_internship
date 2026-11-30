from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.models.resume import (
    ClaimExtractionResponse,
    ParsedResume,
    ResumeUploadResponse,
)
from app.services.claim_extractor import extract_claims_with_ollama
from app.services.file_validator import validate_resume_file
from app.services.resume_parser import parse_resume_with_ollama
from app.services.text_extractor import extract_resume_text

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
) -> ResumeUploadResponse:
    file_content, extension = await validate_resume_file(file)
    extracted_text = extract_resume_text(file_content, extension)

    words = extracted_text.split()

    return ResumeUploadResponse(
        filename=Path(file.filename or "resume").name,
        file_type=extension.removeprefix("."),
        character_count=len(extracted_text),
        word_count=len(words),
        text_preview=extracted_text[:1000],
    )
    
@router.post("/parse", response_model=ParsedResume)
async def parse_resume(
    file: UploadFile = File(...),
) -> ParsedResume:
    file_content, extension = await validate_resume_file(file)

    extracted_text = extract_resume_text(
        file_content,
        extension,
    )

    parsed_resume = await parse_resume_with_ollama(
        extracted_text,
    )

    return parsed_resume

@router.post("/claims", response_model=ClaimExtractionResponse)
async def extract_resume_claims(
    file: UploadFile = File(...),
) -> ClaimExtractionResponse:
    file_content, extension = await validate_resume_file(file)
    extracted_text = extract_resume_text(file_content, extension)

    return await extract_claims_with_ollama(extracted_text)
