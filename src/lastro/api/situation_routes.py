"""Portfolio situation contract; ENV-06 will replace the 501 body."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from lastro.access.contracts import SignedInMember
from lastro.api.problems import Problem, problem
from lastro.api.routes import require_signed_in_member

router = APIRouter()


class MonthSituationResponse(BaseModel):
    """One visible client's progress for a month."""

    client_id: str
    month: str
    stage: str
    statements_received: int
    bank_accounts: int
    coverage_partial: bool
    open_questions: int
    reviewed: int
    total: int
    exported_at: datetime | None


@router.get(
    "/portfolio/situation",
    response_model=list[MonthSituationResponse],
    responses={501: {"model": Problem}},
)
async def get_portfolio_situation(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)], period: str
) -> list[MonthSituationResponse] | JSONResponse:
    """Reserve the session-scoped portfolio status for ENV-06."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")
