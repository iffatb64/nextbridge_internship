from fastapi import APIRouter
from app.models.matching import SemanticComparisonRequest, SemanticMatchItem
from app.services.matching_service import compare_requirement


router = APIRouter(
    prefix="/api/matching",
    tags=["Matching"],
)


@router.post(
    "/compare",
    response_model=SemanticMatchItem,
)
async def compare_resume_content(
    request: SemanticComparisonRequest,
) -> SemanticMatchItem:
    return await compare_requirement(
        requirement=request.job_requirement,
        resume_statements=request.resume_statements,
    )
