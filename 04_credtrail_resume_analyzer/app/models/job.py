from typing import Literal

from pydantic import BaseModel, Field


class JobRequirement(BaseModel):
    """A job requirement represented independently of its wording or layout."""

    original_text: str
    category: Literal[
        "technical_skill",
        "soft_skill",
        "responsibility",
        "experience",
        "education",
        "other",
    ]
    importance: Literal["required", "preferred", "unspecified"]


class JobDescriptionRequest(BaseModel):
    job_description: str = Field(min_length=30)


class ParsedJobDescription(BaseModel):
    job_title: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    experience_requirements: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    technical_keywords: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    requirements: list[JobRequirement] = Field(default_factory=list)


class ClassifiedJobDescription(BaseModel):
    """Intermediate semantic representation returned by the language model."""

    job_title: str | None = None
    requirements: list[JobRequirement] = Field(default_factory=list)
