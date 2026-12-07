"""Routes of the accountant's review (REV-01): the board of the month and the actions on it.

Every route takes `{client_id}` and authorizes by `AuthorizedClient` (P-09): 401, 404 and 403
come before the body. The body is permissive and checked by the service, so the 422 comes in
Portuguese (plan REV-01, D8).
"""

import re
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access.service import INVALID_PERIOD_MESSAGE
from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.routes import (
    EXCEPTION_HANDLERS,
    INVALID_DATA_TITLE,
    UNAUTHORIZED_RESPONSES,
    get_clock,
)
from lastro.core.db import get_session
from lastro.registry.contracts import ClientNotFoundError
from lastro.review import service as review
from lastro.review.contracts import (
    ReviewBoard,
    ReviewItem,
    ReviewRefusedError,
    TransactionNotFoundError,
)

_PERIOD_PATTERN = re.compile(r"(\d{2})/(\d{4})")


class ClientAnswerResponse(BaseModel):
    """The answer associated with the transaction, even after the accountant reviews it."""

    kind: str
    label: str
    answered_at: datetime


class ReviewItemResponse(BaseModel):
    """One transaction on the board."""

    transaction_id: str
    posted_on: date
    amount_cents: int
    description: str
    bank_account_nickname: str
    account_code: str | None
    account_name: str | None
    source: str
    confidence: str
    state: str
    client_answer: ClientAnswerResponse | None = None
    open_question_id: str | None = None


class ReviewGroupResponse(BaseModel):
    """One group of the board."""

    count: int
    items: list[ReviewItemResponse]


class ReviewGroupsResponse(BaseModel):
    """The three groups; each transaction is in exactly one."""

    ready: ReviewGroupResponse
    client_confirmed: ReviewGroupResponse
    pending: ReviewGroupResponse


class ReviewStatementResponse(BaseModel):
    """A statement received in the month. The closing balance is only what the bank says
    (D-G): there is no "balance matches" here."""

    statement_id: str
    bank_account_nickname: str
    origin: str
    received_at: datetime
    transaction_count: int
    closing_balance_cents: int | None
    classification: str
    ai_enabled: bool | None


class AccountOptionResponse(BaseModel):
    """Analytic account of the current chart, for the change."""

    code: str
    name: str


class ReviewBoardResponse(BaseModel):
    """The month of the client for the accountant's review."""

    period: str
    statements: list[ReviewStatementResponse]
    groups: ReviewGroupsResponse
    accounts: list[AccountOptionResponse]
    reviewed_count: int
    total_count: int
    notices: list[str]


class ReviewActionRequest(BaseModel):
    """`aceitar`, `trocar` (with `account_code`) or `pendente`; checked by the service."""

    action: str | None = None
    account_code: str | None = None


class AcceptManyRequest(BaseModel):
    """Transactions to accept at once; checked by the service."""

    transaction_ids: list[str] | None = None


class AcceptManyResponse(BaseModel):
    """How many transactions were accepted."""

    accepted: int


async def _review_refused(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, ReviewRefusedError)
    return problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


router = APIRouter()
# A transaction not of the client answers with the very body of a client not found (P-01).
ERROR_HANDLERS: dict[
    type[Exception], Callable[[Request, Exception], Awaitable[JSONResponse]]
] = {
    ReviewRefusedError: _review_refused,
    TransactionNotFoundError: EXCEPTION_HANDLERS[ClientNotFoundError],
}

_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
}


def _month(period: str | None) -> date:
    """First day of "MM/AAAA"; anything else is a 422 with the message of ACE-05."""
    match = _PERIOD_PATTERN.fullmatch((period or "").strip())
    if match is None or not 1 <= int(match[1]) <= 12 or int(match[2]) < 1:
        raise ReviewRefusedError(INVALID_PERIOD_MESSAGE)
    return date(int(match[2]), int(match[1]), 1)


def _item_response(item: ReviewItem) -> ReviewItemResponse:
    return ReviewItemResponse(
        transaction_id=item.transaction_id,
        posted_on=item.posted_on,
        amount_cents=item.amount_cents,
        description=item.description,
        bank_account_nickname=item.bank_account_nickname,
        account_code=item.account_code,
        account_name=item.account_name,
        source=item.source,
        confidence=item.confidence,
        state=item.state.value,
        client_answer=(
            ClientAnswerResponse(
                kind=item.client_answer.kind.value,
                label=item.client_answer.label,
                answered_at=item.client_answer.answered_at,
            )
            if item.client_answer is not None
            else None
        ),
        open_question_id=item.open_question_id,
    )


def _group_response(items: tuple[ReviewItem, ...]) -> ReviewGroupResponse:
    return ReviewGroupResponse(
        count=len(items), items=[_item_response(item) for item in items]
    )


def _board_response(board: ReviewBoard) -> ReviewBoardResponse:
    return ReviewBoardResponse(
        period=f"{board.period.month:02d}/{board.period.year:04d}",
        statements=[
            ReviewStatementResponse(
                statement_id=statement.statement_id,
                bank_account_nickname=statement.nickname,
                origin=statement.origin.value,
                received_at=statement.received_at,
                transaction_count=statement.transaction_count,
                closing_balance_cents=statement.closing_balance_cents,
                classification=statement.classification,
                ai_enabled=statement.ai_enabled,
            )
            for statement in board.statements
        ],
        groups=ReviewGroupsResponse(
            ready=_group_response(board.ready),
            client_confirmed=_group_response(board.client_confirmed),
            pending=_group_response(board.pending),
        ),
        accounts=[
            AccountOptionResponse(code=account.classification, name=account.name)
            for account in board.accounts
        ],
        reviewed_count=board.reviewed_count,
        total_count=board.total_count,
        notices=list(board.notices),
    )


@router.get(
    "/clients/{client_id}/review",
    response_model=ReviewBoardResponse,
    responses=_RESPONSES,
)
async def get_review_board(
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    period: str | None = None,
) -> ReviewBoardResponse:
    """The month of the client in three groups, with statements, accounts and notices
    (REV-01, c1, c8)."""
    board = await review.get_board(db, access.firm_id, access.client_id, _month(period))
    return _board_response(board)


@router.post(
    "/clients/{client_id}/transactions/{transaction_id}/review",
    response_model=ReviewItemResponse,
    responses=_RESPONSES,
)
async def review_transaction(
    transaction_id: str,
    body: ReviewActionRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> ReviewItemResponse:
    """Accept, change or leave one transaction pending; accept and change teach the history
    (REV-01, c2, c3, c4, c6)."""
    item = await review.review_transaction(
        db,
        access.firm_id,
        access.client_id,
        transaction_id,
        body.action,
        body.account_code,
        access.member_id,
        now,
    )
    return _item_response(item)


@router.post(
    "/clients/{client_id}/review/accept",
    response_model=AcceptManyResponse,
    responses=_RESPONSES,
)
async def accept_many(
    body: AcceptManyRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> AcceptManyResponse:
    """Accept several transactions at once, all or nothing (REV-01, c5, c7)."""
    accepted = await review.accept_many(
        db,
        access.firm_id,
        access.client_id,
        body.transaction_ids,
        access.member_id,
        now,
    )
    return AcceptManyResponse(accepted=accepted)
