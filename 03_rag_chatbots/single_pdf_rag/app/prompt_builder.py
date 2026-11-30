from app.retriever import retrieve
from app.schemas import (
    PromptPackage,
    QueryRequest,
    RetrievalResult,
    SourceReference,
)


SYSTEM_PROMPT = """
You are a legal information assistant that answers questions only
about the Prevention of Electronic Crimes Act, 2016.

Rules:

1. Answer only using the supplied context.
2. Do not use general knowledge or information from another law.
3. Do not invent sections, penalties, definitions or interpretations.
4. If the context does not contain enough information, clearly state:
   "The provided PECA context does not contain enough information
   to answer this question."
5. Cite only the source labels that directly support the answer.
6. Keep the answer clear and factual.
7. Do not provide personal legal advice.
""".strip()


def build_prompt_package(
    retrieval_result: RetrievalResult,
) -> PromptPackage:
    """
    Convert validated retrieval results into a grounded
    prompt package for the LLM.
    """

    if not retrieval_result.chunks:
        raise ValueError(
            "Cannot build a prompt because no chunks "
            "were retrieved."
        )

    context_blocks: list[str] = []
    source_references: list[SourceReference] = []

    for rank, chunk in enumerate(
        retrieval_result.chunks,
        start=1,
    ):
        label = f"SOURCE_{rank}"

        context_block = (
            f"[{label}]\n"
            f"Section: {chunk.section_number}\n"
            f"Title: {chunk.section_title}\n"
            f"Chunk ID: {chunk.chunk_id}\n"
            f"Relevance score: "
            f"{chunk.relevance_score:.4f}\n"
            f"Legal text:\n{chunk.text}"
        )

        context_blocks.append(context_block)

        source_references.append(
            SourceReference(
                label=label,
                chunk_id=chunk.chunk_id,
                section_number=chunk.section_number,
                section_title=chunk.section_title,
                source=chunk.source,
                relevance_score=chunk.relevance_score,
            )
        )

    context = "\n\n".join(context_blocks)

    user_prompt = (
        f"Question:\n"
        f"{retrieval_result.question}\n\n"
        f"Retrieved PECA context:\n"
        f"{context}\n\n"
        f"Answer using only the retrieved context. "
        f"Cite supporting source labels such as "
        f"[SOURCE_1]."
    )

    return PromptPackage(
        question=retrieval_result.question,
        context=context,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        sources=source_references,
    )


def main() -> None:
    request = QueryRequest(
        question="What is cyber stalking under PECA?"
    )

    retrieval_result = retrieve(
        request=request,
        top_k=3,
    )

    prompt_package = build_prompt_package(
        retrieval_result
    )

    print("=" * 70)
    print("SYSTEM PROMPT")
    print("=" * 70)
    print(prompt_package.system_prompt)

    print("\n" + "=" * 70)
    print("USER PROMPT")
    print("=" * 70)
    print(prompt_package.user_prompt)

    print("\n" + "=" * 70)
    print("VALIDATED SOURCES")
    print("=" * 70)

    for source in prompt_package.sources:
        print(
            f"{source.label}: "
            f"Section {source.section_number} — "
            f"{source.section_title}"
        )


if __name__ == "__main__":
    main()