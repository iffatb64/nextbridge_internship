"""Models for complete resume and job analysis."""

from pydantic import BaseModel

from app.models.job import ParsedJobDescription
from app.models.matching import ResumeJobMatchResponse
from app.models.resume import ParsedResume


class ResumeJobAnalysisResponse(BaseModel):
    """
    Final response returned after parsing the resume,
    parsing the job description, and calculating the match.
    """

    parsed_resume: ParsedResume
    parsed_job: ParsedJobDescription
    match_result: ResumeJobMatchResponse
