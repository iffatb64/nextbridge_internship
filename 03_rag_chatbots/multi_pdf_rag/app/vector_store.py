from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config import (
    CHROMA_DIRECTORY,
    COLLECTION_NAME,
)
from app.embeddings import get_embedding_model
from app.schemas import DocumentChunk


@lru_cache(maxsize=1)
def load_vector_store() -> Chroma:
    return Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(
            CHROMA_DIRECTORY
        ),
        embedding_function=(
            get_embedding_model()
        ),
        collection_metadata={
            "hnsw:space": "cosine"
        },
    )


def index_document_chunks(
    chunks: list[DocumentChunk],
) -> int:
    """
    Add one uploaded PDF's chunks to Chroma.
    """

    if not chunks:
        raise ValueError(
            "No chunks were supplied for indexing."
        )

    documents: list[Document] = []
    ids: list[str] = []

    for chunk in chunks:
        documents.append(
            Document(
                page_content=chunk.text,
                metadata={
                    "document_id": (
                        chunk.document_id
                    ),
                    "document_name": (
                        chunk.document_name
                    ),
                    "page_number": (
                        chunk.page_number
                    ),
                    "chunk_number": (
                        chunk.chunk_number
                    ),
                    "chunk_id": chunk.chunk_id,
                },
            )
        )

        ids.append(
            chunk.chunk_id
        )

    vector_store = load_vector_store()

    vector_store.add_documents(
        documents=documents,
        ids=ids,
    )

    return len(documents)