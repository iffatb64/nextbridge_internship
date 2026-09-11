import pytest

from app.models.job import ParsedJobDescription
from app.models.matching import (
    ResumeJobMatchResponse,
    SemanticMatchItem,
)
from app.models.resume import (
    ContactInformation,
    EducationItem,
    ExperienceItem,
    ParsedResume,
    ProjectItem,
)
from app.services.feedback_service import build_feedback


def make_match_item(requirement, status, evidence=None):
    return SemanticMatchItem(
        job_requirement=requirement,
        matched_resume_content=evidence or [],
        similarity_score=0.7 if status != "missing" else 0.0,
        status=status,
        explanation="",
    )


def test_matched_requirement_creates_strength_with_evidence():
    resume = ParsedResume(
        technical_skills=["Python"],
    )
    job = ParsedJobDescription(required_skills=["Python"])
    match = ResumeJobMatchResponse(
        overall_match_score=90.0,
        required_skills_score=90.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[
            make_match_item("Python", "matched", evidence=["Python"]),
        ],
        partially_matched_requirements=[],
        missing_requirements=[],
    )

    feedback = build_feedback(resume, job, match)

    assert len(feedback.strengths) == 1
    assert feedback.strengths[0].requirement == "Python"
    assert feedback.strengths[0].resume_evidence == ["Python"]
    assert "supporting evidence" in feedback.strengths[0].message.lower()


def test_partial_match_creates_improvement():
    resume = ParsedResume(technical_skills=["AWS"])
    job = ParsedJobDescription(required_skills=["AWS"])
    match = ResumeJobMatchResponse(
        overall_match_score=50.0,
        required_skills_score=50.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[],
        partially_matched_requirements=[
            make_match_item("AWS", "partial", evidence=["AWS"]),
        ],
        missing_requirements=[],
    )

    feedback = build_feedback(resume, job, match)

    assert any(item.area == "AWS" for item in feedback.improvements)
    assert any(item.priority == "high" for item in feedback.improvements)
    assert any("more explicitly" in item.suggestion for item in feedback.improvements)


def test_missing_required_skill_creates_high_priority_improvement_and_keyword_gap():
    resume = ParsedResume(technical_skills=["Docker"])
    job = ParsedJobDescription(required_skills=["Kubernetes"])
    match = ResumeJobMatchResponse(
        overall_match_score=0.0,
        required_skills_score=0.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[],
        partially_matched_requirements=[],
        missing_requirements=[
            make_match_item("Kubernetes", "missing"),
        ],
    )

    feedback = build_feedback(resume, job, match)

    assert any(item.area == "Kubernetes" for item in feedback.improvements)
    assert any(item.priority == "high" for item in feedback.improvements)
    assert any(item.keyword == "Kubernetes" and item.importance == "required" for item in feedback.keyword_gaps)


def test_preferred_missing_skill_is_marked_preferred():
    resume = ParsedResume(technical_skills=["GraphQL"])
    job = ParsedJobDescription(preferred_skills=["GraphQL"])
    match = ResumeJobMatchResponse(
        overall_match_score=0.0,
        required_skills_score=0.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[],
        partially_matched_requirements=[],
        missing_requirements=[
            make_match_item("GraphQL", "missing"),
        ],
    )

    feedback = build_feedback(resume, job, match)

    assert any(item.keyword == "GraphQL" and item.importance == "preferred" for item in feedback.keyword_gaps)


def test_duplicate_items_are_removed():
    resume = ParsedResume(technical_skills=["Python"])
    job = ParsedJobDescription(required_skills=["Python", "Python"])
    match = ResumeJobMatchResponse(
        overall_match_score=80.0,
        required_skills_score=80.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[
            make_match_item("Python", "matched", evidence=["Python"]),
            make_match_item("Python", "matched", evidence=["Python"]),
        ],
        partially_matched_requirements=[],
        missing_requirements=[],
    )

    feedback = build_feedback(resume, job, match)

    assert len(feedback.strengths) == 1


def test_no_fabricated_strength_generated():
    resume = ParsedResume(technical_skills=["SQL"])
    job = ParsedJobDescription(required_skills=["Cloud architecture"])
    match = ResumeJobMatchResponse(
        overall_match_score=0.0,
        required_skills_score=0.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[],
        partially_matched_requirements=[],
        missing_requirements=[
            make_match_item("Cloud architecture", "missing"),
        ],
    )

    feedback = build_feedback(resume, job, match)

    assert all(item.requirement != "Cloud architecture" for item in feedback.strengths)


def test_incomplete_resume_fields_generate_quality_improvements():
    resume = ParsedResume(
        contact_information=ContactInformation(email="test@example.com"),
        professional_summary=None,
        experience=[ExperienceItem(job_title="Engineer", company="Acme", achievements=[])],
        education=[EducationItem(degree="BS", institution="University")],
        projects=[ProjectItem(name="Test Project", summary=None, details=[])],
        technical_skills=[],
    )
    job = ParsedJobDescription(required_skills=["Python"])
    match = ResumeJobMatchResponse(
        overall_match_score=0.0,
        required_skills_score=0.0,
        preferred_skills_score=0.0,
        responsibility_score=0.0,
        experience_score=0.0,
        education_score=0.0,
        matched_requirements=[],
        partially_matched_requirements=[],
        missing_requirements=[make_match_item("Python", "missing")],
    )

    feedback = build_feedback(resume, job, match)

    assert any("professional summary" in item.area.lower() or "professional summary" in item.suggestion.lower() for item in feedback.improvements)
    assert any("technical skills" in item.area.lower() or "technical skills" in item.suggestion.lower() for item in feedback.improvements)
    assert any("project details" in item.area.lower() or "project details" in item.suggestion.lower() for item in feedback.improvements)
    assert any("experience achievements" in item.area.lower() or "achievement" in item.suggestion.lower() for item in feedback.improvements)
