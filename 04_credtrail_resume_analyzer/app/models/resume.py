from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class ResumeUploadResponse(StrictModel):
    filename: str
    file_type: str
    character_count: int = Field(ge=1)
    word_count: int = Field(ge=1)
    text_preview: str


class ContactInformation(StrictModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    github: str | None = None
    portfolio: str | None = None


class ExperienceItem(StrictModel):
    job_title: str | None = None
    company: str | None = None
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class EducationItem(StrictModel):
    degree: str | None = None
    institution: str | None = None
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    details: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_graduation_date(cls, value: Any) -> Any:
        if isinstance(value, dict) and value.get("graduation_date"):
            value = dict(value)
            legacy = value.pop("graduation_date")
            value.setdefault("end_date", legacy)
        return value


class ProjectItem(StrictModel):
    name: str | None = None
    summary: str | None = None
    details: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_description(cls, value: Any) -> Any:
        if isinstance(value, dict) and value.get("description"):
            value = dict(value)
            value.setdefault("summary", value.pop("description"))
        return value


class ParsedResume(StrictModel):
    contact_information: ContactInformation = Field(
        default_factory=ContactInformation
    )
    professional_summary: str | None = None
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    technical_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class ResumeContentBlock(StrictModel):
    block_id: str
    category: Literal[
        "contact", "profile", "experience", "education", "project",
        "technical_skills", "soft_skills", "certification", "language", "other",
    ]
    original_text: str
    confidence: float = Field(ge=0, le=1)


class ResumeBlockClassification(StrictModel):
    blocks: list[ResumeContentBlock] = Field(default_factory=list)


class ClaimType(str, Enum):
    SKILL = "skill"
    EXPERIENCE = "experience"
    PROJECT = "project"
    ACHIEVEMENT = "achievement"
    EDUCATION = "education"
    CERTIFICATION = "certification"


class ResumeClaim(StrictModel):
    claim_id: str
    claim_type: ClaimType
    source_section: str | None = None
    original_text: str
    action: str | None = None
    technologies: list[str] = Field(default_factory=list)
    claimed_outcome: str | None = None
    numerical_claims: list[str] = Field(default_factory=list)
    evidence_required: list[str] = Field(default_factory=list)


class ClaimExtractionResponse(StrictModel):
    claims: list[ResumeClaim] = Field(default_factory=list)
