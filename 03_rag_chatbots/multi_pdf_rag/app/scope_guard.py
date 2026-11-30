import re

from app.config import (
    HIGH_CONFIDENCE_THRESHOLD,
    SCOPE_THRESHOLD,
)
from app.schemas import (
    RetrievalResult,
    ScopeDecision,
)


DECLINE_MESSAGE = (
    "I can only answer questions supported by the "
    "currently selected PDF documents. I could not "
    "find enough relevant information for this question."
)


STOP_WORDS = {
    "a",
    "about",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "give",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "of",
    "on",
    "or",
    "please",
    "tell",
    "the",
    "this",
    "to",
    "under",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "you",
    "your",
}


GREETING_TERMS = {
    "hello",
    "hey",
    "hi",
    "thanks",
    "thank",
    "bye",
}


def extract_meaningful_terms(
    text: str,
) -> set[str]:
    """
    Extract important searchable words.
    """

    words = re.findall(
        r"[a-zA-Z0-9]+",
        text.lower(),
    )

    return {
        word
        for word in words
        if (
            len(word) >= 3
            and word not in STOP_WORDS
        )
    }


def decide_scope(
    retrieval_result: RetrievalResult,
) -> ScopeDecision:
    """
    Stop unrelated questions before calling Ollama.
    """

    top_score = retrieval_result.top_score

    if not retrieval_result.chunks:
        return ScopeDecision(
            is_scope=False,
            reason=(
                "No chunks were retrieved from the "
                "selected PDF documents."
            ),
            top_score=None,
            threshold=SCOPE_THRESHOLD,
        )

    question_terms = extract_meaningful_terms(
        retrieval_result.question
    )

    # Reject greetings and empty/non-document questions.
    if (
        not question_terms
        or question_terms.issubset(
            GREETING_TERMS
        )
    ):
        return ScopeDecision(
            is_scope=False,
            reason=(
                "The question does not contain a "
                "searchable document-related topic."
            ),
            top_score=top_score,
            threshold=SCOPE_THRESHOLD,
        )

    context_text = " ".join(
        chunk.text
        for chunk in retrieval_result.chunks
    )

    context_terms = extract_meaningful_terms(
        context_text
    )

    overlapping_terms = (
        question_terms & context_terms
    )

    overlap_ratio = (
        len(overlapping_terms)
        / len(question_terms)
    )

    # First guard: semantic similarity score.
    if (
        top_score is None
        or top_score < SCOPE_THRESHOLD
    ):
        return ScopeDecision(
            is_scope=False,
            reason=(
                f"Top retrieval score "
                f"{top_score or 0:.4f} is below "
                f"the required threshold "
                f"{SCOPE_THRESHOLD:.2f}."
            ),
            top_score=top_score,
            threshold=SCOPE_THRESHOLD,
        )

    # Second guard: question terms must be supported
    # by the retrieved PDF passages.
    minimum_overlap = (
        1
        if len(question_terms) <= 3
        else 2
    )

    enough_term_overlap = (
        len(overlapping_terms)
        >= minimum_overlap
        and overlap_ratio >= 0.25
    )

    # Very high semantic confidence may allow synonyms
    # even when exact words differ.
    high_semantic_confidence = (
        top_score
        >= HIGH_CONFIDENCE_THRESHOLD
    )

    if not (
        enough_term_overlap
        or high_semantic_confidence
    ):
        return ScopeDecision(
            is_scope=False,
            reason=(
                "The retrieved passages do not "
                "sufficiently match the important "
                "terms in the question."
            ),
            top_score=top_score,
            threshold=SCOPE_THRESHOLD,
        )

    return ScopeDecision(
        is_scope=True,
        reason=(
            f"Relevant PDF context found. "
            f"Top score: {top_score:.4f}. "
            f"Matching terms: "
            f"{sorted(overlapping_terms)}."
        ),
        top_score=top_score,
        threshold=SCOPE_THRESHOLD,
    )