from app.schemas import (
    QueryRequest,
    RetrievedChunk,
    RetrievalResult,
)
from app.vector_store import load_vector_store


DEFAULT_TOP_K = 3


def retrieve(
    request: QueryRequest,
    top_k: int = DEFAULT_TOP_K,
) -> RetrievalResult:
    """
    Retrieve the most relevant PECA chunks for a
    validated user question.
    """

    if top_k < 1:
        raise ValueError(
            "top_k must be at least 1."
        )

    vector_store = load_vector_store()

    search_results = (
        vector_store
        .similarity_search_with_relevance_scores(
            query=request.question,
            k=top_k,
        )
    )

    retrieved_chunks: list[RetrievedChunk] = []

    for document, relevance_score in search_results:
        metadata = document.metadata

        retrieved_chunk = RetrievedChunk(
            chunk_id=str(metadata["chunk_id"]),
            section_number=str(
                metadata["section_number"]
            ),
            section_title=str(
                metadata["section_title"]
            ),
            text=document.page_content,
            source=str(metadata["source"]),
            part_number=int(
                metadata["part_number"]
            ),
            relevance_score=float(
                relevance_score
            ),
        )

        retrieved_chunks.append(
            retrieved_chunk
        )

    top_score = (
        retrieved_chunks[0].relevance_score
        if retrieved_chunks
        else None
    )

    return RetrievalResult(
        question=request.question,
        chunks=retrieved_chunks,
        top_score=top_score,
    )


def main() -> None:
    test_questions = [
        "What is cyber stalking under PECA?",
        "To whom does PECA apply?",
        "What is unauthorized access to an information system?",
    ]

    for question in test_questions:
        request = QueryRequest(
            question=question
        )

        result = retrieve(
            request=request,
            top_k=3,
        )

        print("\n" + "=" * 75)
        print(f"QUESTION: {result.question}")
        print("=" * 75)

        if not result.chunks:
            print("No relevant chunks found.")
            continue

        for position, chunk in enumerate(
            result.chunks,
            start=1,
        ):
            print(f"\nResult {position}")
            print(
                f"Score: "
                f"{chunk.relevance_score:.4f}"
            )
            print(
                f"Section: "
                f"{chunk.section_number}"
            )
            print(
                f"Title: "
                f"{chunk.section_title}"
            )
            print(
                f"Chunk ID: "
                f"{chunk.chunk_id}"
            )
            print(
                f"Text: "
                f"{chunk.text[:300]}"
            )


if __name__ == "__main__":
    main()