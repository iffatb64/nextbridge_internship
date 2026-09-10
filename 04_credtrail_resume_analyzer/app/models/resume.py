from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class ResumeUploadResponse(StrictModel):
    filename: str = Field(
        description="The name of the uploaded resume file.",
    )
    file_type: str = Field(
        description="The detected resume file type, such as pdf or docx.",
    )
    character_count: int = Field(
        ge=1,
        description="The number of characters extracted from the resume text.",
    )
    word_count: int = Field(
        ge=1,
        description="The number of words extracted from the resume text.",
    )
    text_preview: str = Field(
        description="A preview of the extracted resume text.",
    )


class ContactInformation(StrictModel):
    name: str | None = Field(
        default=None,
        description="The candidate's full name, usually shown at the top of the resume.",
    )
    email: str | None = Field(
        default=None,
        description="The candidate's email address.",
    )
    phone: str | None = Field(
        default=None,
        description="The candidate's phone number or mobile contact.",
    )
    location: str | None = Field(
        default=None,
        description="The candidate's location, such as city, region, state, country, or address text.",
    )
    linkedin: str | None = Field(
        default=None,
        description="LinkedIn profile URL if provided.",
    )
    github: str | None = Field(
        default=None,
        description="GitHub profile URL if provided.",
    )
    portfolio: str | None = Field(
        default=None,
        description="Personal website or portfolio URL if provided.",
    )


class ExperienceItem(StrictModel):
    job_title: str | None = Field(
        default=None,
        description="The role title held by the candidate for an employment or internship entry.",
    )
    company: str | None = Field(
        default=None,
        description="The employer, organization, or client associated with the experience entry.",
    )
    location: str | None = Field(
        default=None,
        description="The location of the role or employer, such as city or region.",
    )
    start_date: str | None = Field(
        default=None,
        description="The resume date when this role began.",
    )
    end_date: str | None = Field(
        default=None,
        description="The resume date when this role ended, or present if still active.",
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        description="A list of key job duties or responsibilities performed in this role.",
    )
    achievements: list[str] = Field(
        default_factory=list,
        description="A list of specific accomplishments or outcomes from this role.",
    )


class EducationItem(StrictModel):
    degree: str | None = Field(
        default=None,
        description="The name of the degree, diploma, or academic qualification.",
    )
    institution: str | None = Field(
        default=None,
        description="The school, college, university, or institution name.",
    )
    location: str | None = Field(
        default=None,
        description="The location of the educational institution.",
    )
    start_date: str | None = Field(
        default=None,
        description="The resume date when the education program started.",
    )
    end_date: str | None = Field(
        default=None,
        description="The resume date when the education program ended or is expected to end.",
    )
    details: list[str] = Field(
        default_factory=list,
        description="Additional details about the education entry, such as coursework or honors.",
    )

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_graduation_date(cls, value: Any) -> Any:
        if isinstance(value, dict) and value.get("graduation_date"):
            value = dict(value)
            legacy = value.pop("graduation_date")
            value.setdefault("end_date", legacy)
        return value


class ProjectItem(StrictModel):
    name: str | None = Field(
        default=None,
        description="The project name or title.",
    )
    summary: str | None = Field(
        default=None,
        description="A concise description of the project and its purpose.",
    )
    details: list[str] = Field(
        default_factory=list,
        description="A list of specific project details, features, or responsibilities.",
    )
    technologies: list[str] = Field(
        default_factory=list,
        description="A list of tools, frameworks, languages, and technologies used in the project.",
    )
    links: list[str] = Field(
        default_factory=list,
        description="A list of URLs related to the project, such as demos, repos, or portfolios.",
    )

    @model_validator(mode="before")
    @classmethod
    def accept_legacy_description(cls, value: Any) -> Any:
        if isinstance(value, dict) and value.get("description"):
            value = dict(value)
            value.setdefault("summary", value.pop("description"))
        return value


class ParsedResume(StrictModel):
    contact_information: ContactInformation = Field(
        default_factory=ContactInformation,
        description="Candidate contact details including name, email, phone, location, and optional profile links.",
    )
    professional_summary: str | None = Field(
        default=None,
        description="A concise resume profile, objective, or summary statement.",
    )
    experience: list[ExperienceItem] = Field(
        default_factory=list,
        description="A list of employment, internship, or freelance roles, each with role details and achievements.",
    )
    education: list[EducationItem] = Field(
        default_factory=list,
        description="A list of academic qualifications, degrees, and institution details.",
    )
    projects: list[ProjectItem] = Field(
        default_factory=list,
        description="A list of project entries with summaries, technologies, and links.",
    )
    technical_skills: list[str] = Field(
        default_factory=list,
        description="A list of technical skills, programming languages, tools, and technologies.",
    )
    soft_skills: list[str] = Field(
        default_factory=list,
        description="A list of interpersonal and behavioural skills.",
    )
    certifications: list[str] = Field(
        default_factory=list,
        description="A list of certificates, credentials, courses, or badges.",
    )
    languages: list[str] = Field(
        default_factory=list,
        description="A list of spoken or written human languages.",
    )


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
