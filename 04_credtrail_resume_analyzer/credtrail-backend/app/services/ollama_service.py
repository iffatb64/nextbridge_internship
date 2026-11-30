import httpx

from app.config import get_settings


def build_chat_payload(
    *,
    model: str,
    messages: list[dict[str, str]],
    schema: dict | None = None,
    options: dict | None = None,
    stream: bool = False,
    **extra: object,
) -> dict:
    """Build a JSON-safe payload for Ollama chat requests."""

    payload: dict[str, object] = {
        "model": model,
        "stream": stream,
        "messages": messages,
        "options": options or {"temperature": 0},
    }

    if schema is not None:
        payload["format"] = schema

    payload.update(extra)
    return payload


async def check_ollama_connection() -> dict:
    settings = get_settings()
    url = f"{settings.ollama_base_url}/api/tags"

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()

    data = response.json()
    available_models = [
        model.get("name", "unknown")
        for model in data.get("models", [])
    ]

    return {
        "connected": True,
        "llm_model": settings.ollama_llm_model,
        "embedding_model": settings.ollama_embedding_model,
        "available_models": available_models,
    }