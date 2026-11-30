from typing import Literal

from pydantic import BaseModel, Field

from app.models.job import ParsedJobDescription
from app.models.resume import ParsedResume


class ResumeJobMatchRequest(BaseModel):
    resume: ParsedResume
    job: ParsedJobDescription


class SemanticComparisonRequest(BaseModel):
    job_requirement: str = Field(min_length=2)
    resume_statements: list[str] = Field(min_length=1)


class SemanticMatchItem(BaseModel):
    job_requirement: str
    matched_resume_content: list[str] = Field(default_factory=list)
    similarity_score: float = Field(ge=0, le=1)
    status: Literal["matched", "partial", "missing"]
    explanation: str


class ResumeJobMatchResponse(BaseModel):
    overall_match_score: float = Field(ge=0, le=100)
    required_skills_score: float = Field(ge=0, le=100)
    preferred_skills_score: float = Field(ge=0, le=100)
    responsibility_score: float = Field(ge=0, le=100)
    experience_score: float = Field(ge=0, le=100)
    education_score: float = Field(ge=0, le=100)

    matched_requirements: list[SemanticMatchItem] = Field(
        default_factory=list
    )
    partially_matched_requirements: list[SemanticMatchItem] = Field(
        default_factory=list
    )
    missing_requirements: list[SemanticMatchItem] = Field(
        default_factory=list
    )

    transferable_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
