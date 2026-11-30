"""Regression tests for semantic parsing and matching."""

import asyncio

from app.models.job import ClassifiedJobDescription, JobRequirement
from app.models.resume import (
    ContactInformation,
    EducationItem,
    ParsedResume,
    ProjectItem,
)
from app.services import matching_service
from app.services.job_parser import _to_parsed_job
from app.services.ollama_service import build_chat_payload


def test_semantic_comparison_uses_one_batch_and_selects_paraphrase(
    monkeypatch,
) -> None:
    calls: list[list[str]] = []
    vectors = {
        "Experience developing RESTful backend services": [1.0, 0.0],
        "Created web APIs using FastAPI and PostgreSQL": [0.95, 0.05],
        "Designed interfaces with HTML and CSS": [0.0, 1.0],
    }

    async def fake_embeddings(texts: list[str]) -> list[list[float]]:
        calls.append(texts)
        return [vectors[text] for text in texts]

    monkeypatch.setattr(
        matching_service,
        "generate_embeddings",
        fake_embeddings,
    )
    result = asyncio.run(
        matching_service.compare_requirement(
            "Experience developing RESTful backend services",
            [
                "Created web APIs using FastAPI and PostgreSQL",
                "Designed interfaces with HTML and CSS",
            ],
        )
    )

    assert len(calls) == 1
    assert result.status == "matched"
    assert result.matched_resume_content == [
        "Created web APIs using FastAPI and PostgreSQL"
    ]


def test_job_requirements_are_derived_without_keyword_rules() -> None:
    classified = ClassifiedJobDescription(
        job_title="Junior Backend Developer",
        requirements=[
            JobRequirement(
                original_text="build and maintain Python web services",
                category="technical_skill",
                importance="required",
            ),
            JobRequirement(
                original_text="containerized deployment",
                category="technical_skill",
                importance="preferred",
            ),
            JobRequirement(
                original_text="writing automated tests",
                category="responsibility",
                importance="unspecified",
            ),
        ],
    )

    parsed = _to_parsed_job(classified)
    assert parsed.required_skills == [
        "build and maintain Python web services"
    ]
    assert parsed.preferred_skills == ["containerized deployment"]
    assert parsed.responsibilities == ["writing automated tests"]


def test_supplied_resume_fields_create_matchable_evidence() -> None:
    resume = ParsedResume(
        contact_information=ContactInformation(email="test@example.com"),
        professional_summary="BSCS student experienced in practical projects.",
        education=[
            EducationItem(
                degree="Bachelor of Science in Computer Science",
                institution="COMSATS University, Lahore",
                graduation_date="2023 - 2027",
            )
        ],
        projects=[
            ProjectItem(
                name="YouTube Video Summarizer",
                description="Created an AI tool using Python and Flask.",
                technologies=["Python", "Flask", "NLP APIs"],
            )
        ],
        technical_skills=["Python", "MySQL"],
    )

    statements = matching_service.build_resume_statements(resume)
    assert any("YouTube Video Summarizer" in item for item in statements)
    assert "Python" in statements
    assert any("2023 - 2027" in item for item in statements)


def test_prompts_explicitly_require_semantic_understanding() -> None:
    from app.services.job_parser import SYSTEM_PROMPT as job_prompt
    from app.services.resume_parser import SYSTEM_PROMPT as resume_prompt

    assert "meaning and surrounding context" in resume_prompt.lower()
    assert "fixed template" in resume_prompt.lower()
    assert "do not rely on exact keywords" in job_prompt.lower()


def test_build_chat_payload_preserves_multiline_job_description() -> None:
    job_description = 'Senior Backend Engineer\n\nResponsibilities:\n- build APIs with "FastAPI"'

    payload = build_chat_payload(
        model="llama3",
        messages=[
            {
                "role": "system",
                "content": "You extract job requirements.",
            },
            {
                "role": "user",
                "content": f"JOB DESCRIPTION:\n{job_description}",
            },
        ],
        schema={"type": "object"},
    )

    assert isinstance(payload, dict)
    assert payload["stream"] is False
    assert payload["messages"][1]["content"].count("\n") >= 2
    assert '"FastAPI"' in payload["messages"][1]["content"]
    assert payload["messages"][1]["content"].startswith("JOB DESCRIPTION:\n")
