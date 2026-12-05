"""Public question contract; PER-01 will replace the 501 bodies."""

from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.api.problems import Problem, problem
from lastro.api.public_routes import live_scope
from lastro.api.routes import get_clock
from lastro.core.db import get_session

router = APIRouter()
UNAVAILABLE = {501: {"model": Problem}}
PUBLIC_ERRORS = {404: {"model": Problem}, 429: {"model": Problem}, **UNAVAILABLE}


class AnswerOptionResponse(BaseModel):
    """One fixed option shown to the client."""

    kind: str
    label: str


class PublicQuestionLineResponse(BaseModel):
    """One statement line belonging to a question."""

    posted_on: date
    amount_cents: int
    description: str
    bank_account_nickname: str


class PublicQuestionResponse(BaseModel):
    """A question grouping unresolved lines of the same type."""

    question_id: str
    description: str
    total_cents: int
    lines: list[PublicQuestionLineResponse]
    options: list[AnswerOptionResponse]


class QuestionsViewResponse(BaseModel):
    """Open questions or the classification waiting state."""

    status: Literal["classificando", "pronto"]
    questions: list[PublicQuestionResponse]


class AnswerRequest(BaseModel):
    """A fixed answer; free text is outside the current contract."""

    kind: Literal[
        "receita", "despesa", "socio", "transferencia", "emprestimo", "nao_sei"
    ]


class AnswerResponse(BaseModel):
    """Number of statement lines updated by an answer."""

    updated: int


async def _check_link(
    request: Request, code: str, db: AsyncSession, now: datetime
) -> JSONResponse | None:
    scope = await live_scope(request, code, db, now)
    return scope if isinstance(scope, JSONResponse) else None


@router.get(
    "/publico/{code}/questions",
    response_model=QuestionsViewResponse,
    responses=PUBLIC_ERRORS,
)
async def list_questions(
    request: Request,
    code: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> QuestionsViewResponse | JSONResponse:
    """Expose the authenticated link contract until PER-01 implements the listing."""
    refused = await _check_link(request, code, db, now)
    return refused or problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.post(
    "/publico/{code}/questions/{question_id}/answer",
    response_model=AnswerResponse,
    responses=PUBLIC_ERRORS,
)
async def answer_question(
    request: Request,
    code: str,
    question_id: str,
    body: AnswerRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> AnswerResponse | JSONResponse:
    """Expose the authenticated answer contract until PER-01 implements it."""
    refused = await _check_link(request, code, db, now)
    return refused or problem(501, "Ainda não disponível", "Ainda não disponível.")
