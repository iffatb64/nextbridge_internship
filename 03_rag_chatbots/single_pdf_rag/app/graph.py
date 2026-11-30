from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.llm_service import generate_answer
from app.prompt_builder import build_prompt_package
from app.retriever import retrieve
from app.schemas import (
    ChatbotResponse,
    GeneratedAnswer,
    PromptPackage,
    QueryRequest,
    RetrievalResult,
    ScopeDecision,
    SourceReference,
)
from app.scope_guard import (
    DECLINE_MESSAGE,
    decide_scope,
)


GENERATION_ERROR_MESSAGE = (
    "Relevant PECA information was found, but the system "
    "could not produce a validated answer. Please try again."
)


class RAGState(TypedDict, total=False):
    """
    Shared state moving through the LangGraph workflow.

    Values stored at each important boundary are validated
    Pydantic objects.
    """

    request: QueryRequest
    retrieval_result: RetrievalResult
    scope_decision: ScopeDecision
    prompt_package: PromptPackage
    generated_answer: GeneratedAnswer
    response: ChatbotResponse
    error: str


def retrieve_node(
    state: RAGState,
) -> dict:
    """
    Retrieve the top three PECA chunks.
    """

    request = QueryRequest.model_validate(
        state["request"]
    )

    retrieval_result = retrieve(
        request=request,
        top_k=3,
    )

    return {
        "retrieval_result": retrieval_result
    }


def scope_node(
    state: RAGState,
) -> dict:
    """
    Decide whether the question belongs to PECA.
    """

    retrieval_result = (
        RetrievalResult.model_validate(
            state["retrieval_result"]
        )
    )

    scope_decision = decide_scope(
        retrieval_result
    )

    return {
        "scope_decision": scope_decision
    }


def route_after_scope(
    state: RAGState,
) -> Literal["decline", "build_prompt"]:
    """
    Route the workflow according to the scope decision.
    """

    scope_decision = ScopeDecision.model_validate(
        state["scope_decision"]
    )

    if scope_decision.is_scope:
        return "build_prompt"

    return "decline"


def decline_node(
    state: RAGState,
) -> dict:
    """
    Return an out-of-scope response without calling Gemini.
    """

    scope_decision = ScopeDecision.model_validate(
        state["scope_decision"]
    )

    response = ChatbotResponse(
        answer=DECLINE_MESSAGE,
        sources=[],
        is_scope=False,
        has_sufficient_context=False,
        status="out_of_scope",
        scope_reason=scope_decision.reason,
    )

    return {
        "response": response
    }

def build_prompt_node(
    state: RAGState,
) -> dict:
    """
    Construct the grounded PECA prompt.
    """

    retrieval_result = (
        RetrievalResult.model_validate(
            state["retrieval_result"]
        )
    )

    prompt_package = build_prompt_package(
        retrieval_result
    )

    return {
        "prompt_package": prompt_package
    }


def generate_node(
    state: RAGState,
) -> dict:
    """
    Call Gemini and record the actual error in the terminal.
    """

    prompt_package = PromptPackage.model_validate(
        state["prompt_package"]
    )

    try:
        generated_answer = generate_answer(
            prompt_package
        )

        return {
            "generated_answer": generated_answer
        }

    except Exception as error:
        error_message = (
            f"{type(error).__name__}: {error}"
        )

        print("\n" + "=" * 70)
        print("GENERATION ERROR")
        print(error_message)
        print("=" * 70 + "\n")

        return {
            "error": error_message
        }

def select_cited_sources(
    cited_labels: list[str],
    available_sources: list[SourceReference],
) -> list[SourceReference]:
    """
    Select only sources explicitly cited by Gemini.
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


def finalize_node(
    state: RAGState,
) -> dict:
    """
    Convert Gemini output into the final validated
    ChatbotResponse.
    """

    scope_decision = ScopeDecision.model_validate(
        state["scope_decision"]
    )

    # Gemini, API or validation failure
    if state.get("error"):
        response = ChatbotResponse(
            answer=GENERATION_ERROR_MESSAGE,
            sources=[],
            is_scope=True,
            has_sufficient_context=False,
            status="generation_error",
            scope_reason=scope_decision.reason,
        )

        return {
            "response": response
        }

    generated_answer = GeneratedAnswer.model_validate(
        state["generated_answer"]
    )

    prompt_package = PromptPackage.model_validate(
        state["prompt_package"]
    )

    # PECA-related question, but context is insufficient
    if not generated_answer.has_sufficient_context:
        response = ChatbotResponse(
            answer=(
                "This question concerns PECA, but the provided "
                "Act does not contain enough information to "
                "answer it. This chatbot uses only the statutory "
                "text and does not use external commentary."
            ),
            sources=[],
            is_scope=True,
            has_sufficient_context=False,
            status="insufficient_context",
            scope_reason=scope_decision.reason,
        )

        return {
            "response": response
        }

    cited_sources = select_cited_sources(
        cited_labels=(
            generated_answer.cited_source_labels
        ),
        available_sources=prompt_package.sources,
    )

    # A grounded answer must cite at least one valid source
    if not cited_sources:
        print("\n" + "=" * 70)
        print("CITATION VALIDATION ERROR")

        print(
            "Generated labels:",
            generated_answer.cited_source_labels,
        )

        print(
            "Available labels:",
            [
                source.label
                for source in prompt_package.sources
            ],
        )

        print("=" * 70 + "\n")

        response = ChatbotResponse(
            answer=GENERATION_ERROR_MESSAGE,
            sources=[],
            is_scope=True,
            has_sufficient_context=False,
            status="generation_error",
            scope_reason=scope_decision.reason,
        )

        return {
            "response": response
        }

    # Successful grounded answer
    response = ChatbotResponse(
        answer=generated_answer.answer,
        sources=cited_sources,
        is_scope=True,
        has_sufficient_context=True,
        status="answered",
        scope_reason=scope_decision.reason,
    )

    return {
        "response": response
    }
def build_rag_graph():
    """
    Build and compile the complete PECA RAG workflow.
    """

    workflow = StateGraph(RAGState)

    # Register workflow nodes
    workflow.add_node(
        "retrieve",
        retrieve_node,
    )

    workflow.add_node(
        "scope",
        scope_node,
    )

    workflow.add_node(
        "decline",
        decline_node,
    )

    workflow.add_node(
        "build_prompt",
        build_prompt_node,
    )

    workflow.add_node(
        "generate",
        generate_node,
    )

    workflow.add_node(
        "finalize",
        finalize_node,
    )

    # Starting flow
    workflow.add_edge(
        START,
        "retrieve",
    )

    workflow.add_edge(
        "retrieve",
        "scope",
    )

    # Conditional routing after scope checking
    workflow.add_conditional_edges(
        "scope",
        route_after_scope,
        {
            "decline": "decline",
            "build_prompt": "build_prompt",
        },
    )

    # Out-of-scope path
    workflow.add_edge(
        "decline",
        END,
    )

    # In-scope generation path
    workflow.add_edge(
        "build_prompt",
        "generate",
    )

    workflow.add_edge(
        "generate",
        "finalize",
    )

    workflow.add_edge(
        "finalize",
        END,
    )

    return workflow.compile()


# Compile once when this module is imported.
rag_graph = build_rag_graph()
    
def answer_with_graph(
    request: QueryRequest,
) -> ChatbotResponse:
    """
    Execute the compiled LangGraph workflow.
    """

    validated_request = QueryRequest.model_validate(
        request
    )

    result = rag_graph.invoke(
        {
            "request": validated_request
        }
    )

    response = result.get("response")

    if response is None:
        raise RuntimeError(
            "LangGraph completed without producing "
            "a ChatbotResponse."
        )

    return ChatbotResponse.model_validate(
        response
    )


def main() -> None:
    question = input(
        "Ask a question about PECA: "
    ).strip()

    request = QueryRequest(
        question=question
    )

    response = answer_with_graph(
        request
    )

    print("\nLANGGRAPH RESPONSE")
    print("=" * 70)

    print(
        response.model_dump_json(
            indent=2
        )
    )


if __name__ == "__main__":
    main()