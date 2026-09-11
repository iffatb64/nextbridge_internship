"""Semantic resume-to-job matching with reused batch embeddings."""

import re

from app.models.job import JobRequirement, ParsedJobDescription
from app.models.matching import ResumeJobMatchResponse, SemanticMatchItem
from app.models.resume import ParsedResume
from app.services.embedding_service import cosine_similarity, generate_embeddings


# Provisional thresholds: calibrate with a labelled evaluation set before
# presenting the result as a validated ATS score.
FULL_MATCH_THRESHOLD = 0.62
PARTIAL_MATCH_THRESHOLD = 0.48


def _unique_nonempty(values) -> list[str]:
    return list(dict.fromkeys(value.strip() for value in values if value.strip()))


def _split_summary(summary: str) -> list[str]:
    """Split a summary so generic wording cannot dominate every comparison."""

    clauses = re.split(r"[.;]|\band\b|,", summary)
    return [
        clause.strip()
        for clause in clauses
        if len(clause.strip().split()) > 2
    ]


def build_resume_statements(resume: ParsedResume) -> list[str]:
    """Create evidence-bearing statements from every parsed resume category."""

    statements = [*resume.technical_skills, *resume.soft_skills]
    if resume.professional_summary:
        statements.extend(_split_summary(resume.professional_summary))

    for item in resume.experience:
        context = " at ".join(
            value for value in (item.job_title, item.company) if value
        )
        if context:
            statements.append(context)
        statements.extend(item.responsibilities)

    for item in resume.education:
        date_range = " - ".join(
            value
            for value in (
                item.start_date,
                item.end_date,
            )
            if value
        )

        text = " | ".join(
            value
            for value in (
                item.degree,
                item.institution,
                item.location,
                date_range,
            )
            if value
        )

        if text:
            statements.append(text)

        statements.extend(item.details)

    for project in resume.projects:
        text = " | ".join(
            value
            for value in (
                project.name,
                project.summary,
            )
            if value
        )

        if text:
            statements.append(text)

        statements.extend(project.details)
        statements.extend(project.technologies)
    statements.extend(resume.certifications)
    statements.extend(resume.languages)
    return _unique_nonempty(statements)


def _match_item(
    requirement: str,
    statements: list[str],
    requirement_embedding: list[float],
    statement_embeddings: list[list[float]],
) -> SemanticMatchItem:
    comparisons = [
        (statement, cosine_similarity(requirement_embedding, embedding))
        for statement, embedding in zip(
            statements, statement_embeddings, strict=True
        )
    ]
    best_statement, best_score = max(comparisons, key=lambda item: item[1])

    if best_score >= FULL_MATCH_THRESHOLD:
        status = "matched"
        explanation = "The resume provides semantically relevant evidence."
    elif best_score >= PARTIAL_MATCH_THRESHOLD:
        status = "partial"
        explanation = "The resume provides related but incomplete evidence."
    else:
        status = "missing"
        explanation = "No sufficiently related resume evidence was found."

    return SemanticMatchItem(
        job_requirement=requirement,
        matched_resume_content=[best_statement] if status != "missing" else [],
        similarity_score=round(best_score, 3),
        status=status,
        explanation=explanation,
    )


async def compare_requirement(
    requirement: str,
    resume_statements: list[str],
) -> SemanticMatchItem:
    """Public single-requirement comparison used by the diagnostic endpoint."""

    statements = _unique_nonempty(resume_statements)
    if not statements:
        return SemanticMatchItem(
            job_requirement=requirement,
            matched_resume_content=[],
            similarity_score=0.0,
            status="missing",
            explanation="No resume evidence was available for comparison.",
        )

    embeddings = await generate_embeddings([requirement, *statements])
    return _match_item(
        requirement,
        statements,
        embeddings[0],
        embeddings[1:],
    )


def _requirement_groups(job: ParsedJobDescription) -> dict[str, list[str]]:
    if job.requirements:
        return {
            "required": _unique_nonempty(
                item.original_text
                for item in job.requirements
                if item.category in {"technical_skill", "soft_skill"}
                and item.importance == "required"
            ),
            "preferred": _unique_nonempty(
                item.original_text
                for item in job.requirements
                if item.category in {"technical_skill", "soft_skill"}
                and item.importance == "preferred"
            ),
            "responsibility": _unique_nonempty(
                item.original_text
                for item in job.requirements
                if item.category == "responsibility"
            ),
            "experience": _unique_nonempty(
                item.original_text
                for item in job.requirements
                if item.category == "experience"
            ),
            "education": _unique_nonempty(
                item.original_text
                for item in job.requirements
                if item.category == "education"
            ),
        }

    return {
        "required": _unique_nonempty(job.required_skills),
        "preferred": _unique_nonempty(job.preferred_skills),
        "responsibility": _unique_nonempty(job.responsibilities),
        "experience": _unique_nonempty(job.experience_requirements),
        "education": _unique_nonempty(job.education_requirements),
    }


def _score(items: list[SemanticMatchItem]) -> float:
    if not items:
        return 0.0
    return round(sum(item.similarity_score for item in items) / len(items) * 100, 1)


async def match_parsed_resume_to_job(
    resume: ParsedResume,
    job: ParsedJobDescription,
) -> ResumeJobMatchResponse:
    statements = build_resume_statements(resume)
    groups = _requirement_groups(job)
    requirements = _unique_nonempty(
        requirement for values in groups.values() for requirement in values
    )

    if not requirements:
        raise ValueError("The job parser produced no matchable requirements.")
    if not statements:
        raise ValueError("The resume parser produced no matchable evidence.")

    # One Ollama request embeds all unique requirements and resume evidence.
    embeddings = await generate_embeddings([*requirements, *statements])
    requirement_vectors = dict(
        zip(requirements, embeddings[: len(requirements)], strict=True)
    )
    statement_vectors = embeddings[len(requirements) :]

    items_by_text = {
        requirement: _match_item(
            requirement,
            statements,
            requirement_vectors[requirement],
            statement_vectors,
        )
        for requirement in requirements
    }
    categorized = {
        name: [items_by_text[text] for text in values]
        for name, values in groups.items()
    }
    all_items = [items_by_text[text] for text in requirements]

    scores = {name: _score(items) for name, items in categorized.items()}
    weights = {
        "required": 0.40,
        "preferred": 0.10,
        "responsibility": 0.25,
        "experience": 0.15,
        "education": 0.10,
    }
    active = [name for name, items in categorized.items() if items]
    active_weight = sum(weights[name] for name in active)
    overall = (
        sum(scores[name] * weights[name] for name in active) / active_weight
        if active_weight
        else 0.0
    )

    return ResumeJobMatchResponse(
        overall_match_score=round(overall, 1),
        required_skills_score=scores["required"],
        preferred_skills_score=scores["preferred"],
        responsibility_score=scores["responsibility"],
        experience_score=scores["experience"],
        education_score=scores["education"],
        matched_requirements=[item for item in all_items if item.status == "matched"],
        partially_matched_requirements=[
            item for item in all_items if item.status == "partial"
        ],
        missing_requirements=[item for item in all_items if item.status == "missing"],
        transferable_skills=[],
        strengths=[item.job_requirement for item in all_items if item.status == "matched"],
        gaps=[item.job_requirement for item in all_items if item.status == "missing"],
    )