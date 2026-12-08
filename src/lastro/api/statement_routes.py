"""Routes of the statements for the accountant (INT-01): list the month and classify again."""

import re
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.ai.contracts import NameProtectionLevel
from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.statement_flow import classify_statement
from lastro.core.db import get_session
from lastro.registry.contracts import ClientNotFoundError
from lastro.uploads import service as uploads

router = APIRouter()
ERROR_HANDLERS: dict[
    type[Exception], Callable[[Request, Exception], Awaitable[JSONResponse]]
] = {}

PERIOD_DETAIL = "Informe a competência no formato MM/AAAA."
CLASSIFY_FAILED_TITLE = "Não conseguimos classificar este extrato"
CLASSIFY_FAILED_DETAIL = "Tente classificar de novo em alguns minutos."
_PERIOD = re.compile(r"(\d{2})/(\d{4})")


class StatementItem(BaseModel):
    upload_id: str
    bank_account_id: str
    nickname: str
    origin: str
    received_at: str
    statement_id: str
    closing_balance_cents: int | None
    transaction_count: int
    classification: str
    ai_enabled: bool | None


class ClassifyResponse(BaseModel):
    regra: int
    historico: int
    parecidas: int
    ia: int
    nenhuma: int
    cliente: int


def _month(period: str | None) -> date | None:
    match = _PERIOD.fullmatch((period or "").strip())
    if match is None or not 1 <= int(match[1]) <= 12 or int(match[2]) < 1:
        return None
    return date(int(match[2]), int(match[1]), 1)


@router.get(
    "/clients/{client_id}/statements",
    response_model=list[StatementItem],
    responses={401: {"model": Problem}, 403: {"model": Problem}, 404: {"model": Problem}, 422: {"model": Problem}},
)
async def list_statements(
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    period: str | None = None,
) -> list[StatementItem] | JSONResponse:
    month = _month(period)
    if month is None:
        return problem(422, "Competência inválida", PERIOD_DETAIL)
    found = await uploads.list_uploads(db, access.firm_id, access.client_id, month)
    return [
        StatementItem(
            **{
                **asdict(item),
                "origin": str(item.origin),
                "received_at": item.received_at.isoformat(),
            }
        )
        for item in found
    ]


@router.post(
    "/clients/{client_id}/statements/{statement_id}/classify",
    response_model=ClassifyResponse,
    responses={
        401: {"model": Problem},
        403: {"model": Problem},
        404: {"model": Problem},
        500: {"model": Problem},
    },
)
async def classify(
    request: Request,
    access: AuthorizedClient,
    statement_id: str,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ClassifyResponse | JSONResponse:
    lines = await uploads.list_transactions(
        db, access.firm_id, access.client_id, statement_id=statement_id
    )
    if not lines:
        raise ClientNotFoundError
    state = request.app.state
    level: NameProtectionLevel | None = state.name_protection_level
    counts = await classify_statement(
        state.database,
        state.llm_client,
        level,
        access.firm_id,
        access.client_id,
        lines[0].statement_id,
    )
    if counts is None:  # already logged (error type only) and marked `falhou`
        return problem(500, CLASSIFY_FAILED_TITLE, CLASSIFY_FAILED_DETAIL)
    return ClassifyResponse(**counts)
