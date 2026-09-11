"""Meaning-based, source-grounded resume parsing."""

import asyncio
import json
import logging

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.models.resume import ParsedResume

logger = logging.getLogger(__name__)


# These describe output categories semantically.
# They are not exact resume headings or keyword-matching rules.

SYSTEM_PROMPT = """
You are a source-grounded resume information extraction system.

The resume may use unfamiliar headings, no headings, unusual ordering,
different layouts, or mixed sections. Classify information using meaning and surrounding context. Never require exact headings, keyword lists, a fixed template, or a particular section order.
This must work for any resume text and should not be tuned to a single resume example or format.

Extract only information explicitly present in the source resume. Never invent, correct, summarize beyond the source, or move information into an unrelated field.

Return only valid JSON matching the supplied schema. Do not include any prose, markdown, explanation, or extra fields.
Return exactly these top-level fields:
  contact_information, professional_summary, experience, education, projects, technical_skills, soft_skills, certifications, languages.
Use null for missing scalar values and empty lists [] for missing collections.
If the resume text is truncated or incomplete, still return every field with null or [] values rather than omitting them.

Field details:
- contact_information: object containing name, email, phone, location, linkedin, github, portfolio.
  - name: candidate's full name.
  - email: personal or professional email address.
  - phone: phone or mobile number.
  - location: city, region, state, country, or address text.
  - linkedin: LinkedIn profile URL.
  - github: GitHub profile URL.
  - portfolio: personal website or portfolio URL.
- professional_summary: a concise resume profile, objective, or summary statement.
- experience: list of employment, internships, freelancing, or formal work roles.
  Each item should have job_title, company, location, start_date, end_date, responsibilities, achievements.
- education: list of degrees, diplomas, certificates, or academic programs with institution, location, start_date, end_date, and details.
- projects: list of personal, academic, freelance, or portfolio projects with name, summary, details, technologies, and links.
- technical_skills: list of technical skills, programming languages, frameworks, tools, platforms, and technologies.
- soft_skills: list of interpersonal or behavioural skills.
- certifications: list of explicit certificates, credentials, courses, badges, or professional qualifications.
- languages: list of human languages only.

Field rules:
1. contact_information.name is the candidate's personal name, normally shown at the beginning of the resume.
2. professional_summary contains an objective, profile, career summary, or introductory narrative.
3. experience contains only employment, internships, freelancing, or formal work roles; do not treat projects or academic programs as experience.
4. education contains every degree, diploma, school, college, university, qualification, institution, and its dates.
5. certifications contains only explicitly named professional certificates, courses, badges, or credentials.
6. projects contains every distinct personal, academic, freelance, or portfolio project.
7. technical_skills contains programming languages, frameworks, databases, platforms, tools, APIs, engineering disciplines, and technical methods.
8. soft_skills contains interpersonal or behavioural skills only.
9. languages contains human languages only, such as English or Urdu.
10. Preserve dates exactly as written and never reverse date ranges.
11. Use null for missing scalar values and empty lists for missing collections.
12. Return only data matching the supplied JSON schema.
"""




def _prepare_resume_text(resume_text: str, max_chars: int = 12000) -> str:
    """Trim oversized resume text before sending it to the model."""

    normalized = resume_text.strip()
    if len(normalized) <= max_chars:
        return normalized
                # issue here --character-based truncation
    head_chars = max_chars - 3000
    head = normalized[:head_chars]
    tail = normalized[-3000:]
    return (
        f"{head}\n\n"
        "[[TRUNCATED: the middle portion of the resume was omitted because the document was too long for the model.]]\n\n"
        f"{tail}"
    )


async def _request_structured(
    schema: type[BaseModel],
    messages: list[dict[str, str]],
) -> BaseModel:
    """Request schema-constrained JSON from Ollama and validate it."""

    settings = get_settings()
    payload = {
        "model": settings.ollama_extraction_model,
        "stream": False,
        "format": schema.model_json_schema(),
        "messages": messages,
        "options": {
            "temperature": 0,
            "num_ctx": 8192,
            "num_predict": 1500,
        },
        "keep_alive": "10m",
    }

    timeout = httpx.Timeout(connect=20.0, read=600.0, write=60.0, pool=20.0)
    last_error: Exception | None = None

    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{settings.ollama_base_url}/api/chat",
                    json=payload,
                )
                response.raise_for_status()
            break
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
            if attempt == 2:
                raise
            await asyncio.sleep(2 ** attempt)
        except httpx.RequestError as exc:
            last_error = exc
            if attempt == 2:
                raise
            await asyncio.sleep(2 ** attempt)
    else:
        if last_error is not None:
            raise last_error

    data = response.json()
    content = data.get("message", {}).get("content", "").strip()
    logger.debug("Ollama parser response: %s", content[:2000])
    if not content:
        raise ValueError("Ollama returned an empty response.")

    try:
        return schema.model_validate_json(content)
    except ValidationError:
        # Some models wrap otherwise valid JSON in markdown fences.
        cleaned = content
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]
            cleaned = cleaned.rsplit("```", 1)[0].strip()
        return schema.model_validate_json(cleaned)


async def parse_resume_with_ollama(
    resume_text: str,
) -> ParsedResume:
    """Extract a structured resume in one LLM request."""

    try:
        prepared_resume_text = _prepare_resume_text(resume_text)
        parsed = await _request_structured(
            ParsedResume,
            [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": (
                        "Extract all structured information "
                        "from this resume.\n\n"
                        "SOURCE RESUME:\n"
                        f"{prepared_resume_text}"
                    ),
                },
            ],
        )
                    # *** extra safety check to ensure the model returned the correct type ***
        if not isinstance(parsed, ParsedResume):
            raise ValueError(
                "The model returned the wrong resume structure."
            )

        return parsed

    except httpx.HTTPStatusError as exc:
        error_text = exc.response.text[:1000]

        raise HTTPException(
            status_code=503,
            detail=(
                f"Ollama returned HTTP "
                f"{exc.response.status_code}: "
                f"{error_text}"
            ),
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Ollama request failed before receiving "
                f"a response: {type(exc).__name__}: {exc}"
            ),
        ) from exc

    except (
        KeyError,
        ValidationError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "Ollama returned invalid or incomplete "
                "resume data."
            ),
        ) from exc