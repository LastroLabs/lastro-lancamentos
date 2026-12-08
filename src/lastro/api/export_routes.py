"""Export routes: bank ledger account, readiness, generation, history and file download (EXP-01).

Every route authorizes by `AuthorizedClient` (P-09) before validating the body or reading data.
"""

import re
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse, Response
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
from lastro.api.rule_account_routes import AccountCodeRequest, AccountSelectionResponse
from lastro.core.db import get_session
from lastro.export import service as export_service
from lastro.export.contracts import (
    ExportNotFoundError,
    ExportNotReadyError,
    ExportReadiness,
    ExportSummary,
)
from lastro.registry import service as registry
from lastro.registry.contracts import ClientNotFoundError, InvalidRuleAccountError

_PERIOD_PATTERN = re.compile(r"(\d{2})/(\d{4})")
_XLSX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
# Must match `encoding` in layouts/dominio.yaml; without an explicit charset Starlette
# would append "charset=utf-8" to a cp1252 file.
_CSV_MEDIA_TYPE = "text/csv; charset=windows-1252"
EXPORT_NOT_READY_TITLE = "Exportação não disponível"


class _InvalidExportPeriodError(Exception):
    """The period query or body field is not in MM/AAAA format (422)."""


async def _invalid_rule_account(
    _request: Request, error: Exception
) -> JSONResponse:
    assert isinstance(error, InvalidRuleAccountError)
    return problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


async def _invalid_export_period(
    _request: Request, _error: Exception
) -> JSONResponse:
    return problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        INVALID_DATA_TITLE,
        INVALID_PERIOD_MESSAGE,
    )


async def _export_not_ready(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, ExportNotReadyError)
    return problem(
        status.HTTP_409_CONFLICT, EXPORT_NOT_READY_TITLE, error.message
    )


router = APIRouter()
ERROR_HANDLERS: dict[
    type[Exception], Callable[[Request, Exception], Awaitable[JSONResponse]]
] = {
    InvalidRuleAccountError: _invalid_rule_account,
    _InvalidExportPeriodError: _invalid_export_period,
    ExportNotReadyError: _export_not_ready,
    ExportNotFoundError: EXCEPTION_HANDLERS[ClientNotFoundError],
}

_CLIENT_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
}
_VALIDATED_RESPONSES = {
    **_CLIENT_RESPONSES,
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
}


class ExportRequest(BaseModel):
    """Month selected by the accountant."""

    period: str


class BankExportAccountResponse(BaseModel):
    """Bank account and its current ledger-account code."""

    bank_account_id: str
    nickname: str
    account_code: str | None


class ExportReadinessResponse(BaseModel):
    """Checks shown before the accountant creates an export."""

    ready: bool
    to_review: int
    missing: list[str]
    bank_accounts: list[BankExportAccountResponse]


class ExportSummaryResponse(BaseModel):
    """Immutable export metadata, excluding the file content."""

    export_id: str
    month: str
    format: str
    filename: str
    lines: int
    transitory_lines: int
    inflow_cents: int
    outflow_cents: int
    sha256: str
    generated_at: datetime
    generated_by_name: str


def _month(period: str | None) -> date:
    """First day of 'MM/AAAA', or 422 with the standard period message."""
    match = _PERIOD_PATTERN.fullmatch((period or "").strip())
    if match is None or not 1 <= int(match[1]) <= 12 or int(match[2]) < 1:
        raise _InvalidExportPeriodError
    return date(int(match[2]), int(match[1]), 1)


def _period_text(month: date) -> str:
    return f"{month.month:02d}/{month.year:04d}"


def _readiness_response(readiness: ExportReadiness) -> ExportReadinessResponse:
    return ExportReadinessResponse(
        ready=readiness.ready,
        to_review=readiness.to_review,
        missing=list(readiness.missing),
        bank_accounts=[
            BankExportAccountResponse(
                bank_account_id=account.account_id,
                nickname=account.nickname,
                account_code=account.ledger_code,
            )
            for account in readiness.bank_accounts
        ],
    )


def _summary_response(summary: ExportSummary) -> ExportSummaryResponse:
    return ExportSummaryResponse(
        export_id=summary.export_id,
        month=_period_text(summary.month),
        format=summary.format,
        filename=summary.filename,
        lines=summary.lines,
        transitory_lines=summary.transitory_lines,
        inflow_cents=summary.inflow_cents,
        outflow_cents=summary.outflow_cents,
        sha256=summary.sha256,
        generated_at=summary.generated_at,
        generated_by_name=summary.generated_by_name,
    )


@router.put(
    "/clients/{client_id}/bank-accounts/{account_id}/ledger-account",
    response_model=AccountSelectionResponse,
    responses=_VALIDATED_RESPONSES,
)
async def put_bank_ledger_account(
    account_id: str,
    body: AccountCodeRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AccountSelectionResponse:
    """Set the analytic ledger account of one bank account (EXP-01, c10)."""
    selected = await registry.set_bank_ledger_account(
        db,
        access.firm_id,
        access.client_id,
        account_id,
        body.account_code,
        access.member_id,
    )
    return AccountSelectionResponse(
        account_code=selected.classification,
        account_name=selected.name,
    )


@router.get(
    "/clients/{client_id}/exports/readiness",
    response_model=ExportReadinessResponse,
    responses=_VALIDATED_RESPONSES,
)
async def get_export_readiness(
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    period: str | None = None,
) -> ExportReadinessResponse:
    """Check whether the month is ready to export and list bank ledger accounts (EXP-01)."""
    readiness = await export_service.check_readiness(
        db, access.firm_id, access.client_id, _month(period)
    )
    return _readiness_response(readiness)


@router.post(
    "/clients/{client_id}/exports",
    status_code=status.HTTP_201_CREATED,
    response_model=ExportSummaryResponse,
    responses={
        **_VALIDATED_RESPONSES,
        status.HTTP_409_CONFLICT: {"model": Problem},
    },
)
async def create_export(
    body: ExportRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> ExportSummaryResponse:
    """Generate and persist the immutable Domínio spreadsheet for the month (EXP-01)."""
    summary = await export_service.generate_export(
        db,
        access.firm_id,
        access.client_id,
        _month(body.period),
        access.member_id,
        now,
    )
    return _summary_response(summary)


@router.get(
    "/clients/{client_id}/exports",
    response_model=list[ExportSummaryResponse],
    responses=_VALIDATED_RESPONSES,
)
async def list_exports(
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    period: str | None = None,
) -> list[ExportSummaryResponse]:
    """List previously generated exports of the client's month (EXP-01)."""
    exports = await export_service.list_exports(
        db, access.firm_id, access.client_id, _month(period)
    )
    return [_summary_response(item) for item in exports]


@router.get(
    "/clients/{client_id}/exports/{export_id}/file",
    response_class=Response,
    responses={
        200: {
            "content": {
                _XLSX_MEDIA_TYPE: {
                    "schema": {"type": "string", "format": "binary"}
                },
                "text/csv": {"schema": {"type": "string", "format": "binary"}},
            }
        },
        **_CLIENT_RESPONSES,
    },
)
async def download_export(
    export_id: str,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    """Download the immutable exported spreadsheet through the API (EXP-01, I-8, I-10)."""
    exported = await export_service.export_file(
        db, access.firm_id, access.client_id, export_id
    )
    if exported is None:
        raise ExportNotFoundError
    return Response(
        content=exported.content,
        media_type=(
            _CSV_MEDIA_TYPE if exported.filename.endswith(".csv") else _XLSX_MEDIA_TYPE
        ),
        headers={
            "Content-Disposition": f'attachment; filename="{exported.filename}"'
        },
    )
