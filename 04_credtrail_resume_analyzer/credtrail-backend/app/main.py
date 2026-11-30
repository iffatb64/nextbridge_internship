import httpx
from fastapi import FastAPI, HTTPException

from app.api.analysis import router as analysis_router
from app.api.jobs import router as jobs_router
from app.api.matching import router as matching_router
from app.api.resumes import router as resumes_router
from app.config import get_settings
from app.services.ollama_service import check_ollama_connection
# for frontend
from fastapi.middleware.cors import CORSMiddleware

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Evidence-based resume auditing, job matching and AI-assisted improvement.",
    version="0.1.0",
)
# for frontend

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(resumes_router)
app.include_router(jobs_router)
app.include_router(matching_router)
app.include_router(analysis_router)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": f"{settings.app_name} API is running"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/health/ollama")
async def ollama_health_check() -> dict:
    try:
        return await check_ollama_connection()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Ollama is unavailable. Ensure that Ollama is running.",
        ) from exc


