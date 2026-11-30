"""Models for complete resume and job analysis."""

from typing import Literal

from pydantic import BaseModel, Field

from app.models.job import ParsedJobDescription
from app.models.matching import ResumeJobMatchResponse
from app.models.resume import ParsedResume


class StrengthFeedbackItem(BaseModel):
    requirement: str
    resume_evidence: list[str] = Field(default_factory=list)
    message: str


class ImprovementFeedbackItem(BaseModel):
    area: str
    suggestion: str
    priority: Literal["high", "medium"]


class KeywordGapItem(BaseModel):
    keyword: str
    importance: Literal["required", "preferred"]


class FeedbackSummary(BaseModel):
    strengths: list[StrengthFeedbackItem] = Field(default_factory=list)
    improvements: list[ImprovementFeedbackItem] = Field(default_factory=list)
    keyword_gaps: list[KeywordGapItem] = Field(default_factory=list)


class ResumeJobAnalysisResponse(BaseModel):
    """
    Final response returned after parsing the resume,
    parsing the job description, and calculating the match.
    """

    parsed_resume: ParsedResume
    parsed_job: ParsedJobDescription
    match_result: ResumeJobMatchResponse
    feedback: FeedbackSummary
