from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Evidence-Based AI Resume Auditor"
    ollama_base_url: str = "http://localhost:11434"

    ollama_llm_model: str = "qwen2.5:7b"
    ollama_extraction_model: str = "qwen2.5:1.5b"
    ollama_embedding_model: str = "embeddinggemma:latest"


@lru_cache
def get_settings() -> Settings:
    return Settings()