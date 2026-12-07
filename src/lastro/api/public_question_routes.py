"""The client's questions through the public link (NUC-07 contract, PER-01 bodies)."""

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
from lastro.questions import service as questions
from lastro.questions.contracts import (
    AnswerKind,
    InvalidAnswerError,
    QuestionClosedError,
    QuestionNotFoundError,
)
from lastro.review.service import reviewed_transaction_ids

router = APIRouter()
PUBLIC_ERRORS = {404: {"model": Problem}, 429: {"model": Problem}, 503: {"model": Problem}}
ANSWER_ERRORS = {**PUBLIC_ERRORS, 409: {"model": Problem}, 422: {"model": Problem}}

# Plan PER-01, question 1: what happened and what to do (RF-AVI-02).
NOT_FOUND = (
    "Pergunta não encontrada",
    "Esta pergunta não está mais disponível. Abra o link de novo para ver as que faltam.",
)
CLOSED = ("Pergunta já respondida", "Esta pergunta já foi respondida. Obrigado!")
INVALID = ("Opção inválida", "Escolha uma das opções da lista.")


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


# The body is read by hand, after the link: an unknown code answers the 404 of the link even
# with a bad body, and a bad body answers the 422 in Portuguese (RFC 9457), not FastAPI's.
_ANSWER_OPENAPI = {
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "title": "AnswerRequest",
                    "type": "object",
                    "required": ["kind"],
                    "properties": {
                        "kind": {
                            "type": "string",
                            "enum": [kind.value for kind in AnswerKind],
                        }
                    },
                }
            }
        },
    }
}


class AnswerResponse(BaseModel):
    """Number of statement lines updated by an answer."""

    updated: int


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
    """Open questions of the link's client and period, or `classificando` (RF-PER-03)."""
    scope = await live_scope(request, code, db, now)
    if isinstance(scope, JSONResponse):
        return scope
    view = await questions.list_public_questions(db, scope, reviewed_transaction_ids)
    return QuestionsViewResponse(
        status=view.status,
        questions=[
            PublicQuestionResponse(
                question_id=item.question_id,
                description=item.description,
                total_cents=item.total_cents,
                lines=[
                    PublicQuestionLineResponse(
                        posted_on=line.posted_on,
                        amount_cents=line.amount_cents,
                        description=line.description,
                        bank_account_nickname=line.bank_account_nickname,
                    )
                    for line in item.lines
                ],
                options=[
                    AnswerOptionResponse(kind=option.kind.value, label=option.label)
                    for option in item.options
                ],
            )
            for item in view.questions
        ],
    )


@router.post(
    "/publico/{code}/questions/{question_id}/answer",
    response_model=AnswerResponse,
    responses=ANSWER_ERRORS,
    openapi_extra=_ANSWER_OPENAPI,
)
async def answer_question(
    request: Request,
    code: str,
    question_id: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> AnswerResponse | JSONResponse:
    """Record the client's answer once (RF-PER-04, RF-PER-05)."""
    scope = await live_scope(request, code, db, now)
    if isinstance(scope, JSONResponse):
        return scope
    try:
        updated = await questions.answer_question(
            db, scope, question_id, await _read_kind(request), now, reviewed_transaction_ids
        )
    except QuestionNotFoundError:
        return problem(404, *NOT_FOUND)
    except QuestionClosedError:
        return problem(409, *CLOSED)
    except InvalidAnswerError:
        return problem(422, *INVALID)
    return AnswerResponse(updated=updated)


async def _read_kind(request: Request) -> str:
    """The `kind` of the JSON body; anything else reads "", which the service refuses (422)."""
    try:
        body = await request.json()
    except ValueError:
        return ""
    kind = body.get("kind") if isinstance(body, dict) else None
    return kind if isinstance(kind, str) else ""
