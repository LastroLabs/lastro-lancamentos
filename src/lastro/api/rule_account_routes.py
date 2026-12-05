"""Account configuration contracts; CAD-09 will replace the 501 bodies."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem

router = APIRouter()
UNAVAILABLE = {501: {"model": Problem}}


class AccountCodeRequest(BaseModel):
    """Code selected from the client's current chart."""

    account_code: str


class AccountSelectionResponse(BaseModel):
    """Selected account as shown to the accountant."""

    account_code: str
    account_name: str


class RuleAccountResponse(BaseModel):
    """One configurable rule, including a code missing from the current chart."""

    kind: str
    account_code: str | None
    account_name: str | None
    missing_code: str | None


class PartnerAccountsResponse(BaseModel):
    """Configured partner inflow and outflow codes."""

    inflow: str | None
    outflow: str | None


class RuleAccountsResponse(BaseModel):
    """All configured rule and partner accounts for the client."""

    rules: list[RuleAccountResponse]
    partner_accounts: PartnerAccountsResponse


@router.get(
    "/clients/{client_id}/rule-accounts",
    response_model=RuleAccountsResponse,
    responses=UNAVAILABLE,
)
async def get_rule_accounts(
    access: AuthorizedClient,
) -> RuleAccountsResponse | JSONResponse:
    """Reserve the read route for CAD-09."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.put(
    "/clients/{client_id}/rule-accounts/{kind}",
    response_model=AccountSelectionResponse,
    responses=UNAVAILABLE,
)
async def put_rule_account(
    kind: str, body: AccountCodeRequest, access: AuthorizedClient
) -> AccountSelectionResponse | JSONResponse:
    """Reserve the rule-account write route for CAD-09."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.put(
    "/clients/{client_id}/partner-accounts/{direction}",
    response_model=AccountSelectionResponse,
    responses=UNAVAILABLE,
)
async def put_partner_account(
    direction: str, body: AccountCodeRequest, access: AuthorizedClient
) -> AccountSelectionResponse | JSONResponse:
    """Reserve the partner-account write route for CAD-09."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")
