"""Meaning-based, source-grounded resume parsing."""

import asyncio
import json

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.models.resume import ParsedResume



# These describe output categories semantically.
# They are not exact resume headings or keyword-matching rules.

SYSTEM_PROMPT = """
You are a source-grounded resume information extraction system.

The resume may use unfamiliar headings, no headings, unusual ordering,
different layouts, or mixed sections. Classify information using meaning and surrounding context. Never require exact headings, keyword lists, a fixed template, or a particular section order.

Extract only information explicitly present in the source resume. Never invent,
correct, summarize beyond the source, or move information into an unrelated
field.

Field rules:
1. contact_information.name is the candidate's personal name, normally shown
   at the beginning of the resume. Do not leave it null if an explicit name is
   present.
2. professional_summary contains an objective, profile, career summary, or
   introductory narrative.
3. experience contains employment, internships, freelancing, or formal work
   roles only. Do not treat projects as employment.
4. education contains every degree, diploma, school, college, university,
   qualification, institution, and its dates. Never put education in
   certifications.
5. certifications contains only explicitly named professional certificates,
   courses, badges, or credentials. Degrees, FSC, matriculation, schools, and
   universities are not certifications.
6. projects contains every distinct personal, academic, freelance, or
   portfolio project. Put the main project description in summary, remaining
   source-grounded project information in details, named tools in technologies,
   and explicit URLs in links.
7. technical_skills contains programming languages, frameworks, databases,
   platforms, tools, APIs, engineering disciplines, and technical methods.
8. soft_skills contains interpersonal or behavioural skills only.
9. languages contains human languages only, such as English or Urdu. Never put
   programming languages, databases, tools, or technical skills in languages.
10. Preserve dates exactly as written and never reverse date ranges.
11. Use null for missing scalar values and empty lists for missing collections.
12. Return only data matching the supplied JSON schema.
"""




def _prepare_resume_text(resume_text: str, max_chars: int = 12000) -> str:
    """Trim oversized resume text before sending it to the model."""

    normalized = resume_text.strip()
    if len(normalized) <= max_chars:
        return normalized

    midpoint = max_chars // 2
    head = normalized[:midpoint]
    tail = normalized[-midpoint:]
    return (
        f"{head}\n\n[truncated: original resume was too long for the model]\n\n{tail}"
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