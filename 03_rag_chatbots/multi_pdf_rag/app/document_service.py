import json
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.chunker import build_document_chunks
from app.config import (
    MAX_UPLOAD_SIZE_BYTES,
    MAX_UPLOAD_SIZE_MB,
    UPLOAD_DIRECTORY,
)
from app.pdf_loader import load_pdf_pages
from app.schemas import UploadResponse
from app.vector_store import index_document_chunks


def get_metadata_path(
    document_id: str,
) -> Path:
    """
    Return the metadata file path for an uploaded PDF.
    """

    return (
        UPLOAD_DIRECTORY
        / f"{document_id}.json"
    )


def document_exists(
    document_id: str,
) -> bool:
    """
    Check whether metadata for the uploaded PDF exists.
    """

    return get_metadata_path(
        document_id
    ).exists()


async def ingest_uploaded_pdf(
    uploaded_file: UploadFile,
) -> UploadResponse:
    """
    Validate, save, extract, chunk and index
    an uploaded PDF.
    """

    original_name = Path(
        uploaded_file.filename or ""
    ).name

    if not original_name:
        raise ValueError(
            "The uploaded file has no filename."
        )

    if not original_name.lower().endswith(".pdf"):
        raise ValueError(
            "Only PDF files are supported."
        )

    file_bytes = await uploaded_file.read(
        MAX_UPLOAD_SIZE_BYTES + 1
    )

    if not file_bytes:
        raise ValueError(
            "The uploaded PDF is empty."
        )

    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise ValueError(
            f"PDF size must not exceed "
            f"{MAX_UPLOAD_SIZE_MB} MB."
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise ValueError(
            "The uploaded file is not a valid PDF."
        )

    document_id = uuid4().hex

    pdf_path = (
        UPLOAD_DIRECTORY
        / f"{document_id}.pdf"
    )

    metadata_path = get_metadata_path(
        document_id
    )

    try:
        pdf_path.write_bytes(
            file_bytes
        )

        pages = load_pdf_pages(
            pdf_path
        )

        chunks = build_document_chunks(
            pages=pages,
            document_id=document_id,
            document_name=original_name,
        )

        indexed_count = index_document_chunks(
            chunks
        )

        metadata = {
            "document_id": document_id,
            "filename": original_name,
            "page_count": len(pages),
            "chunk_count": indexed_count,
        }

        metadata_path.write_text(
            json.dumps(
                metadata,
                indent=2,
            ),
            encoding="utf-8",
        )

        return UploadResponse(
            document_id=document_id,
            filename=original_name,
            page_count=len(pages),
            chunk_count=indexed_count,
            status="indexed",
        )

    except Exception:
        pdf_path.unlink(
            missing_ok=True
        )

        metadata_path.unlink(
            missing_ok=True
        )

        raise

async def ingest_uploaded_pdfs(
    uploaded_files: list[UploadFile],
) -> list[UploadResponse]:
    """
    Process and index multiple uploaded PDFs.
    """

    if not uploaded_files:
        raise ValueError(
            "Please select at least one PDF."
        )

    if len(uploaded_files) > 10:
        raise ValueError(
            "A maximum of 10 PDFs can be uploaded "
            "at one time."
        )

    results: list[UploadResponse] = []

    for uploaded_file in uploaded_files:
        result = await ingest_uploaded_pdf(
            uploaded_file=uploaded_file
        )

        results.append(result)

    return results