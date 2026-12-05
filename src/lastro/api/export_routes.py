"""Export contracts; EXP-01 will replace the 501 bodies."""

from datetime import datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.rule_account_routes import AccountCodeRequest, AccountSelectionResponse

router = APIRouter()
UNAVAILABLE = {501: {"model": Problem}}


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


@router.put(
    "/clients/{client_id}/bank-accounts/{account_id}/ledger-account",
    response_model=AccountSelectionResponse,
    responses=UNAVAILABLE,
)
async def put_bank_ledger_account(
    account_id: str, body: AccountCodeRequest, access: AuthorizedClient
) -> AccountSelectionResponse | JSONResponse:
    """Reserve bank ledger-account selection for EXP-01."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.get(
    "/clients/{client_id}/exports/readiness",
    response_model=ExportReadinessResponse,
    responses=UNAVAILABLE,
)
async def get_export_readiness(
    access: AuthorizedClient, period: str
) -> ExportReadinessResponse | JSONResponse:
    """Reserve the readiness check for EXP-01."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.post(
    "/clients/{client_id}/exports",
    status_code=201,
    response_model=ExportSummaryResponse,
    responses=UNAVAILABLE,
)
async def create_export(
    body: ExportRequest, access: AuthorizedClient
) -> ExportSummaryResponse | JSONResponse:
    """Reserve export generation for EXP-01."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.get(
    "/clients/{client_id}/exports",
    response_model=list[ExportSummaryResponse],
    responses=UNAVAILABLE,
)
async def list_exports(
    access: AuthorizedClient, period: str
) -> list[ExportSummaryResponse] | JSONResponse:
    """Reserve export history for EXP-01."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.get(
    "/clients/{client_id}/exports/{export_id}/file",
    response_class=Response,
    responses={
        200: {
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                }
            }
        },
        **UNAVAILABLE,
    },
)
async def download_export(export_id: str, access: AuthorizedClient) -> Response:
    """Reserve the immutable export download for EXP-01."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")
