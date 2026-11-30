from typing import Literal

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    chunk_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    document_name: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    chunk_number: int = Field(ge=1)
    text: str = Field(min_length=1)
    character_count: int = Field(ge=1)


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    page_count: int
    chunk_count: int
    status: Literal["indexed"]


class QueryRequest(BaseModel):
    document_ids: list[str] = Field(
        min_length=1,
        max_length=10,
        description=(
            "IDs of the uploaded PDFs that should "
            "be searched for this question."
        ),
    )

    question: str = Field(
        min_length=3,
        max_length=1000,
    )


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    chunk_number: int
    text: str
    relevance_score: float


class RetrievalResult(BaseModel):
    document_ids: list[str]
    question: str
    chunks: list[RetrievedChunk]
    top_score: float | None = None


class ScopeDecision(BaseModel):
    is_scope: bool
    reason: str
    top_score: float | None = None
    threshold: float


class SourceReference(BaseModel):
    label: str
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    relevance_score: float


class PromptPackage(BaseModel):
    document_ids: list[str]
    question: str
    context: str
    system_prompt: str
    user_prompt: str
    sources: list[SourceReference]


class GeneratedAnswer(BaseModel):
    answer: str = Field(
        min_length=1,
        description=(
            "Answer based only on the supplied "
            "PDF context."
        ),
    )

    cited_source_labels: list[str] = Field(
        default_factory=list,
        description=(
            "Supporting labels exactly as supplied, "
            "for example SOURCE_1."
        ),
    )

    has_sufficient_context: bool = Field(
        description=(
            "True only when the supplied PDF context "
            "contains enough information to answer."
        ),
    )


class ChatbotResponse(BaseModel):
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
    status: str
    vector_records: int
