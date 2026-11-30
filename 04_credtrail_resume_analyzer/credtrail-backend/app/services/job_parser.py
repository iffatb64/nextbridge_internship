"""Semantic job-description parsing."""

import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from app.config import get_settings
from app.models.job import ClassifiedJobDescription, ParsedJobDescription
from app.services.ollama_service import build_chat_payload


SYSTEM_PROMPT = """
You extract candidate requirements from job descriptions by meaning and context.

The posting may use prose, bullets, tables, unfamiliar headings, or no headings.
Do not rely on exact keywords, fixed phrases, section order, or a template.

For each candidate requirement, preserve its original factual wording and assign:
- category: technical_skill, soft_skill, responsibility, experience, education,
  or other;
- importance: required when mandatory, preferred when optional/desirable, or
  unspecified when the posting states the item without a reliable priority.

Interpret modality semantically. Different expressions can communicate an
obligation or preference. Do not classify company descriptions, benefits,
equal-opportunity language, or marketing copy as candidate requirements.
Technologies and technical work must never be classified as soft skills.
Extract the job title only when the posting supports it. Never invent missing
requirements. Return only data matching the supplied JSON schema.
"""


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value.strip() for value in values if value.strip()))


def _to_parsed_job(
    classified: ClassifiedJobDescription,
) -> ParsedJobDescription:
    requirements = classified.requirements

    required_skills = _unique(
        item.original_text
        for item in requirements
        if item.category in {"technical_skill", "soft_skill"}
        and item.importance == "required"
    )
    preferred_skills = _unique(
        item.original_text
        for item in requirements
        if item.category in {"technical_skill", "soft_skill"}
        and item.importance == "preferred"
    )
    responsibilities = _unique(
        item.original_text
        for item in requirements
        if item.category == "responsibility"
    )
    experience = _unique(
        item.original_text
        for item in requirements
        if item.category == "experience"
    )
    education = _unique(
        item.original_text
        for item in requirements
        if item.category == "education"
    )
    technical = _unique(
        item.original_text
        for item in requirements
        if item.category == "technical_skill"
    )
    soft = _unique(
        item.original_text
        for item in requirements
        if item.category == "soft_skill"
    )

    return ParsedJobDescription(
        job_title=classified.job_title,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        responsibilities=responsibilities,
        experience_requirements=experience,
        education_requirements=education,
        technical_keywords=technical,
        soft_skills=soft,
        requirements=requirements,
    )


async def parse_job_description_with_ollama(
    job_description: str,
) -> ParsedJobDescription:
    settings = get_settings()
    payload = build_chat_payload(
        model=settings.ollama_llm_model,
        schema=ClassifiedJobDescription.model_json_schema(),
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": f"JOB DESCRIPTION:\n{job_description}",
            },
        ],
        options={"temperature": 0},
    )

    try:
        timeout = httpx.Timeout(
            connect=20.0,
            read=600.0,
            write=60.0,
            pool=20.0,
        )
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()

        content = response.json()["message"]["content"]
        classified = ClassifiedJobDescription.model_validate_json(content)
        return _to_parsed_job(classified)

    except httpx.HTTPError as exc:
        print("JD OLLAMA ERROR:", type(exc).__name__, str(exc))

        raise HTTPException(
            status_code=503,
            detail=(
                f"Ollama JD error: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc
    except (KeyError, ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Ollama returned invalid job-description data.",
        ) from exc
