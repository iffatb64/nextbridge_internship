import re
from collections.abc import Iterable
from typing import Any

from app.models.analysis import (
    FeedbackSummary,
    ImprovementFeedbackItem,
    KeywordGapItem,
    StrengthFeedbackItem,
)
from app.models.job import ParsedJobDescription
from app.models.matching import ResumeJobMatchResponse, SemanticMatchItem
from app.models.resume import ParsedResume

_DIGIT_RE = re.compile(r"\d")


def _normalize(text: str) -> str:
    return text.strip().lower()


def _unique_by(items: Iterable[Any], key: str | None = None) -> list[Any]:
    seen = set()
    unique_items = []

    for item in items:
        value = getattr(item, key) if key else item
        normalized = _normalize(value) if isinstance(value, str) else value
        if normalized not in seen:
            seen.add(normalized)
            unique_items.append(item)

    return unique_items


def _field_has_text(value: str | None) -> bool:
    return bool(value and value.strip())


def _any_text(values: Iterable[str | None]) -> bool:
    return any(_field_has_text(value) for value in values)


def _format_evidence(evidence: list[str]) -> list[str]:
    return [item.strip() for item in evidence if _field_has_text(item)]


def _missing_keywords(
    parsed_job: ParsedJobDescription,
    missing_items: list[SemanticMatchItem],
) -> list[KeywordGapItem]:
    missing_texts = {
        _normalize(item.job_requirement)
        for item in missing_items
    }

    results: list[KeywordGapItem] = []
    for keyword in parsed_job.required_skills:
        if _normalize(keyword) in missing_texts:
            results.append(
                KeywordGapItem(
                    keyword=keyword.strip(),
                    importance="required",
                )
            )
    for keyword in parsed_job.preferred_skills:
        if _normalize(keyword) in missing_texts:
            results.append(
                KeywordGapItem(
                    keyword=keyword.strip(),
                    importance="preferred",
                )
            )

    return _unique_by(results, key="keyword")


def _build_strengths(
    matched_items: list[SemanticMatchItem],
) -> list[StrengthFeedbackItem]:
    strengths: list[StrengthFeedbackItem] = []

    for item in matched_items:
        evidence = _format_evidence(item.matched_resume_content)
        if not evidence:
            continue

        strengths.append(
            StrengthFeedbackItem(
                requirement=item.job_requirement,
                resume_evidence=_unique_by(evidence),
                message=(
                    "The resume provides supporting evidence for this requirement."
                ),
            )
        )

    return _unique_by(strengths, key="requirement")


def _build_improvements(
    parsed_resume: ParsedResume,
    parsed_job: ParsedJobDescription,
    match_result: ResumeJobMatchResponse,
) -> list[ImprovementFeedbackItem]:
    improvements: list[ImprovementFeedbackItem] = []
    required = {_normalize(item) for item in parsed_job.required_skills}
    preferred = {_normalize(item) for item in parsed_job.preferred_skills}

    for item in match_result.partially_matched_requirements:
        if not item.job_requirement.strip():
            continue

        importance = (
            "high"
            if _normalize(item.job_requirement) in required
            else "medium"
        )
        improvements.append(
            ImprovementFeedbackItem(
                area=item.job_requirement,
                suggestion=(
                    "Related evidence exists, but this requirement should be "
                    "described more explicitly or with more detail."
                ),
                priority=importance,
            )
        )

    for item in match_result.missing_requirements:
        keyword = _normalize(item.job_requirement)
        if not item.job_requirement.strip():
            continue

        priority = "high" if keyword in required else "medium"
        improvements.append(
            ImprovementFeedbackItem(
                area=item.job_requirement,
                suggestion=(
                    "If you have this experience, include a clear example or "
                    "relevant project, coursework, or skill on your resume."
                ),
                priority=priority,
            )
        )

    # Resume quality checks based only on parsed resume fields.
    contact = parsed_resume.contact_information
    contact_fields = [
        contact.email,
        contact.phone,
        contact.location,
    ]
    if sum(bool(field and field.strip()) for field in contact_fields) < 2:
        improvements.append(
            ImprovementFeedbackItem(
                area="Contact information",
                suggestion=(
                    "Make sure your resume includes complete contact details such "
                    "as email, phone, and location so recruiters can reach you."
                ),
                priority="medium",
            )
        )

    if not _field_has_text(parsed_resume.professional_summary):
        improvements.append(
            ImprovementFeedbackItem(
                area="Professional summary",
                suggestion=(
                    "Add a concise professional summary that highlights your most "
                    "relevant experience and skills."
                ),
                priority="medium",
            )
        )

    if not parsed_resume.technical_skills:
        improvements.append(
            ImprovementFeedbackItem(
                area="Technical skills",
                suggestion=(
                    "Include a technical skills section with tools, languages, "
                    "and frameworks you have used."
                ),
                priority="medium",
            )
        )

    if parsed_resume.projects:
        if all(
            not _field_has_text(project.summary) and not project.details
            for project in parsed_resume.projects
        ):
            improvements.append(
                ImprovementFeedbackItem(
                    area="Project details",
                    suggestion=(
                        "Add summaries or specific details for your projects so "
                        "their scope and your role are clear."
                    ),
                    priority="medium",
                )
            )

    if parsed_resume.experience:
        has_achievements = any(
            item.achievements for item in parsed_resume.experience
        )
        if not has_achievements:
            improvements.append(
                ImprovementFeedbackItem(
                    area="Experience achievements",
                    suggestion=(
                        "Add achievement statements under your experience entries "
                        "to show concrete outcomes and impact."
                    ),
                    priority="medium",
                )
            )
        else:
            all_achievements = [
                achievement
                for item in parsed_resume.experience
                for achievement in item.achievements
                if _field_has_text(achievement)
            ]
            if all_achievements and not any(_DIGIT_RE.search(text) for text in all_achievements):
                improvements.append(
                    ImprovementFeedbackItem(
                        area="Achievement metrics",
                        suggestion=(
                            "Where possible, include measurable figures in your "
                            "achievement statements, such as percentages, counts, "
                            "or timeframes."
                        ),
                        priority="medium",
                    )
                )

    suggestions = _unique_by(improvements, key="suggestion")
    return suggestions


def build_feedback(
    parsed_resume: ParsedResume,
    parsed_job: ParsedJobDescription,
    match_result: ResumeJobMatchResponse,
) -> FeedbackSummary:
    strengths = _build_strengths(match_result.matched_requirements)
    improvements = _build_improvements(parsed_resume, parsed_job, match_result)
    keyword_gaps = _missing_keywords(parsed_job, match_result.missing_requirements)

    return FeedbackSummary(
        strengths=strengths,
        improvements=improvements,
        keyword_gaps=keyword_gaps,
    )
