import httpx
from fastapi import HTTPException
from pydantic import ValidationError

from app.config import get_settings
from app.models.resume import ClaimExtractionResponse

CLAIM_EXTRACTION_PROMPT = """
You are a strict resume claim extraction system.

Identify factual claims made by the candidate, including:
- skills
- employment experience
- projects
- achievements
- education
- certifications

For every claim:
- preserve its original wording;
- identify the action, technologies and outcome when present;
- extract numerical claims exactly as written;
- identify reasonable evidence that could support the claim.

Rules:
1. Do not invent claims.
2. Do not invent skills, technologies, metrics or results.
3. Do not combine unrelated resume statements.
4. Evidence requirements are suggestions, not proof.
5. Assign sequential IDs such as claim-001 and claim-002.
6. Return data matching the supplied JSON schema.
"""


async def extract_claims_with_ollama(
    resume_text: str,
) -> ClaimExtractionResponse:
    settings = get_settings()

    payload = {
        "model": settings.ollama_llm_model,
        "stream": False,
        "format": ClaimExtractionResponse.model_json_schema(),
        "messages": [
            {
                "role": "system",
                "content": CLAIM_EXTRACTION_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Extract all verifiable claims from this resume:\n\n"
                    f"{resume_text}"
                ),
            },
        ],
        "options": {
            "temperature": 0,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()

        content = response.json()["message"]["content"]
        return ClaimExtractionResponse.model_validate_json(content)

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Ollama could not extract resume claims.",
        ) from exc

    except (KeyError, ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Ollama returned invalid claim data.",
        ) from exc