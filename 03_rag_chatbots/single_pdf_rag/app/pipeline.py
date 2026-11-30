from app.llm_service import generate_answer
from app.prompt_builder import (
    build_prompt_package,
)
from app.schemas import (
    ChatbotResponse,
    QueryRequest,
    SourceReference,
)
from app.scope_guard import (
    DECLINE_MESSAGE,
    check_question_scope,
)


GENERATION_ERROR_MESSAGE = (
    "Relevant PECA information was found, but the "
    "system could not produce a validated answer. "
    "Please try the question again."
)


def select_cited_sources(
    cited_labels: list[str],
    available_sources: list[SourceReference],
) -> list[SourceReference]:
    """
    Return only the sources actually cited by Gemini.

    Unknown labels are rejected in llm_service.py.
    Duplicate labels are removed here.
    """

    sources_by_label = {
        source.label: source
        for source in available_sources
    }

    selected_sources: list[SourceReference] = []
    seen_labels: set[str] = set()

    for label in cited_labels:
        if label in seen_labels:
            continue

        source = sources_by_label.get(label)

        if source is not None:
            selected_sources.append(source)
            seen_labels.add(label)

    return selected_sources


def answer_question(
    request: QueryRequest,
) -> ChatbotResponse:
    """
    Execute the complete PECA chatbot pipeline.
    """

    scope_decision, retrieval_result = (
        check_question_scope(
            request=request,
            top_k=3,
        )
    )

    # Stop before Gemini for out-of-scope questions.
    if not scope_decision.is_scope:
        return ChatbotResponse(
            answer=DECLINE_MESSAGE,
            sources=[],
            is_scope=False,
            scope_reason=scope_decision.reason,
        )

    prompt_package = build_prompt_package(
        retrieval_result
    )

    try:
        generated_answer = generate_answer(
            prompt_package
        )

    except RuntimeError as error:
        print(
            "\n[LLM GENERATION ERROR]"
        )
        print(error)

        return ChatbotResponse(
            answer=GENERATION_ERROR_MESSAGE,
            sources=[],
            is_scope=True,
            scope_reason=scope_decision.reason,
        )

    if not generated_answer.has_sufficient_context:
        return ChatbotResponse(
            answer=generated_answer.answer,
            sources=[],
            is_scope=True,
            scope_reason=scope_decision.reason,
        )

    cited_sources = select_cited_sources(
        cited_labels=(
            generated_answer.cited_source_labels
        ),
        available_sources=prompt_package.sources,
    )

    return ChatbotResponse(
        answer=generated_answer.answer,
        sources=cited_sources,
        is_scope=True,
        scope_reason=scope_decision.reason,
    )


def main() -> None:
    """
    Temporary command-line interface.

    Later FastAPI will supply this same QueryRequest
    from the POST /ask request body.
    """

    question = input(
        "Ask a question about PECA: "
    ).strip()

    request = QueryRequest(
        question=question
    )

    response = answer_question(
        request
    )

    print("\nCHATBOT RESPONSE")
    print("=" * 70)
    print(
        response.model_dump_json(
            indent=2
        )
    )


if __name__ == "__main__":
    main()