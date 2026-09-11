import asyncio
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.analysis import router as analysis_router
from app.services.file_validator import validate_resume_file
from app.services.job_progress import job_progress_store
from app.services.analysis_service import analyze_resume_against_job
from app.services.text_extractor import extract_resume_text
from app.services.resume_parser import parse_resume_with_ollama
from app.services.job_parser import parse_job_description_with_ollama
from app.services.matching_service import match_parsed_resume_to_job

app = FastAPI()
app.include_router(analysis_router)

client = TestClient(app)


def test_resume_job_start_returns_job_id():
    resume_path = Path(__file__).parent.parent / "sample_job_description.txt"
    with open(resume_path, "rb") as fh:
        response = client.post(
            "/api/analysis/resume-job/start",
            files={"resume_file": ("dummy.pdf", fh, "application/pdf")},
            data={"job_description": "A job description that is long enough to pass validation."},
        )
    assert response.status_code == 200
    assert "job_id" in response.json()


def test_status_endpoint_404_for_unknown_job():
    response = client.get("/api/analysis/resume-job/unknown/status")
    assert response.status_code == 404
    assert response.json()["detail"] == "Job not found."
