"""Accountant question contract; REV-02 will implement cancellation."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem

router = APIRouter()


@router.post(
    "/clients/{client_id}/questions/{question_id}/cancel",
    status_code=204,
    responses={501: {"model": Problem}},
)
async def cancel_question(question_id: str, access: AuthorizedClient) -> JSONResponse:
    """Reserve the cancellation route after authorizing the responsible member."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")
