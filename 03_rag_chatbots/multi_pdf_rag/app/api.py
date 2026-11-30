from pathlib import Path
from typing import Annotated
from fastapi.openapi.utils import get_openapi

from fastapi import (
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.document_service import (
    ingest_uploaded_pdfs,
)
from app.graph import answer_with_graph
from app.schemas import (
    ChatbotResponse,
    HealthResponse,
    QueryRequest,
    UploadResponse,
)
from app.vector_store import load_vector_store


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIRECTORY = PROJECT_ROOT / "frontend"
INDEX_FILE = FRONTEND_DIRECTORY / "index.html"


app = FastAPI(
    title="Multi-PDF RAG Chatbot",
    description=(
        "Upload one or more PDFs and ask questions "
        "using information retrieved from the "
        "selected documents."
    ),
    version="3.0.0",
)


@app.get(
    "/health",
    response_model=HealthResponse,
)
def health_check() -> HealthResponse:
    """
    Check whether the API and vector database
    are available.
    """

    try:
        vector_store = load_vector_store()

        vector_records = (
            vector_store
            ._collection
            .count()
        )

        return HealthResponse(
            status="ok",
            vector_records=vector_records,
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The vector database could not "
                f"be loaded: {error}"
            ),
        ) from error


@app.post(
    "/upload",
    response_model=list[UploadResponse],
    status_code=201,
)
async def upload_pdfs(
    files: Annotated[
        list[UploadFile],
        File(
            description=(
                "Select one or more PDF files."
            )
        ),
    ],
) -> list[UploadResponse]:
    """
    Upload and index multiple PDF files.
    """

    try:
        return await ingest_uploaded_pdfs(
            uploaded_files=files
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The PDFs could not be processed: "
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
    Ask a question across the selected uploaded PDFs.
    """

    try:
        return answer_with_graph(
            request=request
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "The chatbot could not process "
                f"the request: {error}"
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

def custom_openapi() -> dict:
    """
    Correct the Swagger schema for multiple PDF uploads.
    """

    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    upload_content = (
        openapi_schema["paths"]
        ["/upload"]
        ["post"]
        ["requestBody"]
        ["content"]
        ["multipart/form-data"]
    )

    request_schema = upload_content["schema"]

    # FastAPI often stores the upload body schema
    # inside components and references it with $ref.
    if "$ref" in request_schema:
        reference_name = request_schema[
            "$ref"
        ].split("/")[-1]

        target_schema = (
            openapi_schema["components"]
            ["schemas"]
            [reference_name]
        )
    else:
        target_schema = request_schema

    target_schema.clear()

    target_schema.update(
        {
            "type": "object",
            "properties": {
                "files": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "format": "binary",
                    },
                }
            },
            "required": ["files"],
        }
    )

    app.openapi_schema = openapi_schema

    return app.openapi_schema


app.openapi = custom_openapi