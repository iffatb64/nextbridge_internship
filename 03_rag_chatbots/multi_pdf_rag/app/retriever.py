from app.config import TOP_K
from app.document_service import document_exists
from app.schemas import (
    QueryRequest,
    RetrievedChunk,
    RetrievalResult,
)
from app.vector_store import load_vector_store


def retrieve(
    request: QueryRequest,
    top_k: int = TOP_K,
) -> RetrievalResult:
    """
    Search across all currently selected PDFs.
    """

    validated_request = QueryRequest.model_validate(
        request
    )

    missing_document_ids = [
        document_id
        for document_id
        in validated_request.document_ids
        if not document_exists(document_id)
    ]

    if missing_document_ids:
        raise ValueError(
            "One or more selected documents no longer "
            "exist. Please upload the PDFs again."
        )

    vector_store = load_vector_store()

    results = (
        vector_store
        .similarity_search_with_relevance_scores(
            query=validated_request.question,
            k=top_k,
            filter={
                "document_id": {
                    "$in": (
                        validated_request.document_ids
                    )
                }
            },
        )
    )

    chunks: list[RetrievedChunk] = []

    for document, score in results:
        metadata = document.metadata

        chunks.append(
            RetrievedChunk(
                chunk_id=metadata["chunk_id"],
                document_id=metadata[
                    "document_id"
                ],
                document_name=metadata[
                    "document_name"
                ],
                page_number=int(
                    metadata["page_number"]
                ),
                chunk_number=int(
                    metadata["chunk_number"]
                ),
                text=document.page_content,
                relevance_score=float(score),
            )
        )

    top_score = (
        chunks[0].relevance_score
        if chunks
        else None
    )

    return RetrievalResult(
        document_ids=(
            validated_request.document_ids
        ),
        question=validated_request.question,
        chunks=chunks,
        top_score=top_score,
    )