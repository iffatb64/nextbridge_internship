from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)

from app.cleaner import clean_page_text
from app.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
)
from app.schemas import DocumentChunk


def build_document_chunks(
    pages: list[dict],
    document_id: str,
    document_name: str,
) -> list[DocumentChunk]:
    """
    Create generic page-aware chunks from an uploaded PDF.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            "",
        ],
    )

    chunks: list[DocumentChunk] = []

    for page in pages:
        page_number = page["page_number"]

        cleaned_text = clean_page_text(
            page["text"]
        )

        if not cleaned_text:
            continue

        page_chunks = splitter.split_text(
            cleaned_text
        )

        for chunk_number, text in enumerate(
            page_chunks,
            start=1,
        ):
            chunk_id = (
                f"{document_id}"
                f"_page_{page_number}"
                f"_chunk_{chunk_number}"
            )

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_name=document_name,
                    page_number=page_number,
                    chunk_number=chunk_number,
                    text=text,
                    character_count=len(text),
                )
            )

    if not chunks:
        raise ValueError(
            "No searchable chunks could be created "
            "from the uploaded PDF."
        )

    return chunks