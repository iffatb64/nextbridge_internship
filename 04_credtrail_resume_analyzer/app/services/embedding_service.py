"""Batch embedding utilities for Ollama."""

import math

import httpx
from fastapi import HTTPException

from app.config import get_settings


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Embed an ordered text batch in one Ollama request."""

    cleaned = [" ".join(text.split()) for text in texts]
    if not cleaned or any(not text for text in cleaned):
        raise ValueError("Every embedding input must contain text.")

    settings = get_settings()
    payload = {
        "model": settings.ollama_embedding_model,
        "input": cleaned,
    }

    try:
        async with httpx.AsyncClient(timeout=240.0) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/embed",
                json=payload,
            )
            response.raise_for_status()

        embeddings = response.json().get("embeddings", [])
        if len(embeddings) != len(cleaned):
            raise HTTPException(
                status_code=502,
                detail="Ollama returned an incomplete embedding batch.",
            )
        return embeddings

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Ollama could not generate embeddings.",
        ) from exc


async def generate_embedding(text: str) -> list[float]:
    """Compatibility wrapper for callers that embed one value."""

    return (await generate_embeddings([text]))[0]


def cosine_similarity(
    first_embedding: list[float],
    second_embedding: list[float],
) -> float:
    if not first_embedding or not second_embedding:
        return 0.0
    if len(first_embedding) != len(second_embedding):
        raise ValueError("Embedding dimensions do not match.")

    dot_product = sum(
        first * second
        for first, second in zip(
            first_embedding, second_embedding, strict=True
        )
    )
    first_magnitude = math.sqrt(sum(value * value for value in first_embedding))
    second_magnitude = math.sqrt(sum(value * value for value in second_embedding))
    if first_magnitude == 0 or second_magnitude == 0:
        return 0.0

    similarity = dot_product / (first_magnitude * second_magnitude)
    return max(0.0, min(1.0, similarity))
