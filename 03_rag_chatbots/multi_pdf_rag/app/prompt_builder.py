from pathlib import Path

from app.schemas import (
    PromptPackage,
    RetrievalResult,
    SourceReference,
)


PROJECT_ROOT = (
    Path(__file__).resolve().parent.parent
)

SYSTEM_PROMPT_PATH = (
    PROJECT_ROOT
    / "prompts"
    / "system_prompt.txt"
)


def load_system_prompt() -> str:
    prompt = SYSTEM_PROMPT_PATH.read_text(
        encoding="utf-8"
    ).strip()

    if not prompt:
        raise ValueError(
            "System prompt is empty."
        )

    return prompt


SYSTEM_PROMPT = load_system_prompt()


def build_prompt_package(
    retrieval_result: RetrievalResult,
) -> PromptPackage:
    context_parts: list[str] = []
    sources: list[SourceReference] = []

    for index, chunk in enumerate(
        retrieval_result.chunks,
        start=1,
    ):
        label = f"SOURCE_{index}"

        context_parts.append(
            "\n".join(
                [
                    f"[{label}]",
                    (
                        f"Document: "
                        f"{chunk.document_name}"
                    ),
                    (
                        f"Page: "
                        f"{chunk.page_number}"
                    ),
                    f"Text: {chunk.text}",
                ]
            )
        )

        sources.append(
            SourceReference(
                label=label,
                chunk_id=chunk.chunk_id,
                document_id=(
                    chunk.document_id
                ),
                document_name=(
                    chunk.document_name
                ),
                page_number=(
                    chunk.page_number
                ),
                relevance_score=(
                    chunk.relevance_score
                ),
            )
        )

    context = "\n\n".join(
        context_parts
    )

    user_prompt = (
        f"Question:\n"
        f"{retrieval_result.question}\n\n"
        f"PDF context:\n"
        f"{context}"
    )

    return PromptPackage(
        document_ids=(
            retrieval_result.document_ids
        ),
        question=retrieval_result.question,
        context=context,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        sources=sources,
    )