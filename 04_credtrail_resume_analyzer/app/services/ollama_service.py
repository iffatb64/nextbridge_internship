import httpx

from app.config import get_settings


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