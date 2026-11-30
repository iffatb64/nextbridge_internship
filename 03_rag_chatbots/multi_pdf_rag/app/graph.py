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
    "Relevant information was found in the "
    "uploaded PDF, but the system could not "
    "produce a validated answer. Please try again."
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
    Retrieve the top three chunks from the selected PDFs.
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
    Decide whether the question is supported by the selected PDFs.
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
    Construct the grounded prompt.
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
    Call the local Ollama model and record any error in the terminal.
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

def normalize_source_label(
    label: str,
) -> str:
    """
    Normalize harmless source-label formatting differences.

    Examples:
    [SOURCE_1] -> SOURCE_1
    source 1   -> SOURCE_1
    SOURCE-1   -> SOURCE_1
    """

    normalized = (
        label.strip()
        .upper()
        .replace("[", "")
        .replace("]", "")
        .replace("-", "_")
        .replace(" ", "_")
    )

    return normalized


def select_cited_sources(
    cited_labels: list[str],
    available_sources: list[SourceReference],
) -> list[SourceReference]:
    """
    Match model citation labels against
    retrieved source references.
    """

    sources_by_label = {
        normalize_source_label(source.label): source
        for source in available_sources
    }

    selected_sources: list[SourceReference] = []
    seen_labels: set[str] = set()

    for label in cited_labels:
        normalized_label = normalize_source_label(
            label
        )

        if normalized_label in seen_labels:
            continue

        source = sources_by_label.get(
            normalized_label
        )

        if source is not None:
            selected_sources.append(source)
            seen_labels.add(normalized_label)

    return selected_sources

def finalize_node(
    state: RAGState,
) -> dict:
    """
    Convert the generated output into the final
    validated chatbot response.
    """

    scope_decision = ScopeDecision.model_validate(
        state["scope_decision"]
    )

    # Ollama/API/structured-output failure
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

    # Retrieved context does not contain enough information
    if not generated_answer.has_sufficient_context:
        response = ChatbotResponse(
            answer=(
                "The selected PDF does not contain enough "
                "information to provide a reliable answer "
                "to this question."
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

    print("\n" + "=" * 70)
    print("FINALIZATION DEBUG")
    print(
        "Generated answer:",
        generated_answer.answer,
    )
    print(
        "Has sufficient context:",
        generated_answer.has_sufficient_context,
    )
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
    print(
        "Matched sources:",
        [
            source.label
            for source in cited_sources
        ],
    )
    print("=" * 70 + "\n")

    # Small local models sometimes omit citation labels.
    # Always return a controlled response.
    if not cited_sources:
        if prompt_package.sources:
            cited_sources = prompt_package.sources
        else:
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
    Build and compile the complete multi-PDF RAG workflow.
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
    document_ids_input = input(
        "Enter document IDs separated by commas: "
    ).strip()

    document_ids = [
        document_id.strip()
        for document_id in document_ids_input.split(",")
        if document_id.strip()
    ]

    question = input(
        "Ask a question about the uploaded PDFs: "
    ).strip()

    request = QueryRequest(
        document_ids=document_ids,
        question=question,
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