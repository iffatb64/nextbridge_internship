from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.graph import answer_with_graph
from app.schemas import (
    ChatbotResponse,
    HealthResponse,
    QueryRequest,
)
from app.vector_store import load_vector_store


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIRECTORY = PROJECT_ROOT / "frontend"
INDEX_FILE = FRONTEND_DIRECTORY / "index.html"

LAW_NAME = "The Prevention of Electronic Crimes Act, 2016"


app = FastAPI(
    title="PECA Legal RAG Chatbot",
    description=(
        "A RAG-based chatbot that answers questions "
        "using the statutory text of PECA."
    ),
    version="1.0.0",
)


@app.get(
    "/health",
    response_model=HealthResponse,
)
def health_check() -> HealthResponse:
    """
    Check whether the API and vector database are available.
    """

    try:
        vector_store = load_vector_store()

        vector_records = (
            vector_store._collection.count()
        )

        return HealthResponse(
            status="ok",
            law=LAW_NAME,
            vector_records=vector_records,
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The vector database could not be loaded: "
                f"{error}"
            ),
        ) from error


@app.post(
    "/ask",
    response_model=ChatbotResponse,
)
def ask_question(
    request: QueryRequest,
) -> ChatbotResponse:
    """
    Process a user question through the LangGraph
    PECA RAG workflow.
    """

    try:
        return answer_with_graph(
            request=request
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The chatbot could not process the request: "
                f"{error}"
            ),
        ) from error


@app.get(
    "/",
    include_in_schema=False,
)
def frontend_home() -> FileResponse:
    """
    Serve the chatbot frontend.
    """

    if not INDEX_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail=(
                "Frontend index.html was not found."
            ),
        )

    return FileResponse(
        path=INDEX_FILE
    )


app.mount(
    "/static",
    StaticFiles(
        directory=FRONTEND_DIRECTORY
    ),
    name="static",
)