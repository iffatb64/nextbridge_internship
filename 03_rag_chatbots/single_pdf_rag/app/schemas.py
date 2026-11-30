from pydantic import BaseModel, Field

from typing import Literal

class LegalChunk(BaseModel):
    """
    A validated piece of legal text stored in the vector database.
    """

    chunk_id: str = Field(min_length=1)
    section_number: str = Field(min_length=1)
    section_title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    source: str = Field(min_length=1)

    part_number: int = Field(default=1, ge=1)
    character_count: int = Field(ge=1)

from pydantic import BaseModel, Field


class LegalChunk(BaseModel):
    chunk_id: str = Field(min_length=1)
    section_number: str = Field(min_length=1)
    section_title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    source: str = Field(min_length=1)
    part_number: int = Field(default=1, ge=1)
    character_count: int = Field(ge=1)


class QueryRequest(BaseModel):
    """
    Validated question received from the user.
    """

    question: str = Field(
        min_length=3,
        max_length=1000,
    )


class RetrievedChunk(BaseModel):
    """
    A chunk returned by semantic search.
    """

    chunk_id: str
    section_number: str
    section_title: str
    text: str
    source: str
    part_number: int
    relevance_score: float


class RetrievalResult(BaseModel):
    """
    Complete validated output of the retrieval stage.
    """

    question: str
    chunks: list[RetrievedChunk]
    top_score: float | None = None

class SourceReference(BaseModel):
    """
    Source metadata included with the generated answer.
    """

    label: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    section_number: str = Field(min_length=1)
    section_title: str = Field(min_length=1)
    source: str = Field(min_length=1)
    relevance_score: float


class PromptPackage(BaseModel):
    """
    Validated data passed from prompt construction
    to the LLM generation stage.
    """

    question: str = Field(min_length=3)
    context: str = Field(min_length=1)
    system_prompt: str = Field(min_length=1)
    user_prompt: str = Field(min_length=1)
    sources: list[SourceReference]

class ScopeTestCase(BaseModel):
    question: str = Field(min_length=3)
    expected_in_scope: bool


class ScopeEvaluationRecord(BaseModel):
    question: str
    expected_in_scope: bool
    top_score: float | None
    top_section: str | None
    top_title: str | None

class ScopeDecision(BaseModel):
    """
    Validated result produced by the scope guard.
    """

    is_scope: bool
    reason: str = Field(min_length=1)
    top_score: float | None = None
    threshold: float

class GeneratedAnswer(BaseModel):
    """
    Structured response expected directly from Gemini.
    """

    answer: str = Field(min_length=1)

    cited_source_labels: list[str] = Field(
        default_factory=list
    )

    has_sufficient_context: bool


class ChatbotResponse(BaseModel):
    """
    Final response returned by LangGraph and FastAPI.
    """

    answer: str = Field(min_length=1)

    sources: list[SourceReference] = Field(
        default_factory=list
    )

    is_scope: bool

    has_sufficient_context: bool

    status: Literal[
        "answered",
        "out_of_scope",
        "insufficient_context",
        "generation_error",
    ]

    scope_reason: str = Field(min_length=1)

class HealthResponse(BaseModel):
    """
    Response returned by the health-check endpoint.
    """

    status: str = Field(min_length=1)
    law: str = Field(min_length=1)
    vector_records: int = Field(ge=0)