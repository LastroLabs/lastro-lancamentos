"""Routes of the accounts of the rules and of the partners (NUC-07 contracts, CAD-09 bodies).

Every route takes `{client_id}` and authorizes by `AuthorizedClient` (P-09): 401, 404 and 403
come before the body and before the kind or direction of the path is checked. The 422 comes
in Portuguese (plan CAD-09, D3); the service refuses a code that is not an analytic account
of the current chart.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.routes import INVALID_DATA_TITLE, UNAUTHORIZED_RESPONSES, get_clock
from lastro.core.db import get_session
from lastro.registry import service as registry
from lastro.registry.contracts import InvalidRuleAccountError, RuleKind

router = APIRouter()
_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
}
PARTNER_DIRECTIONS = ("entrada", "saida")
UNKNOWN_KIND_DETAIL = "Escolha um dos tipos da lista."
UNKNOWN_DIRECTION_DETAIL = "Escolha entrada ou saída."
BLANK_CODE_DETAIL = "Escolha uma conta do plano."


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


def _refused(detail: str) -> JSONResponse:
    return problem(status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, detail)


@router.get(
    "/clients/{client_id}/rule-accounts",
    response_model=RuleAccountsResponse,
    responses=_RESPONSES,
)
async def get_rule_accounts(
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> RuleAccountsResponse:
    """Read the nine rule accounts and the two partner accounts of the client (D4).

    A saved rule code that is no longer an analytic account of the current chart comes back
    as `missing_code`, with no account, so the screen can say that it left the chart.
    """
    saved = await registry.get_configured_rule_codes(
        db, access.firm_id, access.client_id
    )
    chart = {
        account.classification: account
        for account in await registry.list_ledger_accounts(
            db, access.firm_id, access.client_id
        )
        if account.kind == "A"
    }
    rules = []
    for kind in RuleKind:
        code = saved.get(kind)
        account = chart.get(code) if code is not None else None
        rules.append(
            RuleAccountResponse(
                kind=kind.value,
                account_code=account.classification if account else None,
                account_name=account.name if account else None,
                missing_code=code if code is not None and account is None else None,
            )
        )
    partners = await registry.get_partner_accounts(db, access.firm_id, access.client_id)
    return RuleAccountsResponse(
        rules=rules,
        partner_accounts=PartnerAccountsResponse(
            inflow=partners.inflow_code, outflow=partners.outflow_code
        ),
    )


@router.put(
    "/clients/{client_id}/rule-accounts/{kind}",
    response_model=AccountSelectionResponse,
    responses=_RESPONSES,
)
async def put_rule_account(
    kind: str,
    body: AccountCodeRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> AccountSelectionResponse | JSONResponse:
    """Choose the account of one kind of rule; the kind and the code are checked after access."""
    try:
        rule_kind = RuleKind(kind)
    except ValueError:
        return _refused(UNKNOWN_KIND_DETAIL)
    code = body.account_code.strip()
    if not code:
        return _refused(BLANK_CODE_DETAIL)
    try:
        selected = await registry.set_rule_account(
            db, access.firm_id, access.client_id, rule_kind, code, access.member_id, now
        )
    except InvalidRuleAccountError as error:
        return _refused(error.message)
    return AccountSelectionResponse(
        account_code=selected.classification, account_name=selected.name
    )


@router.put(
    "/clients/{client_id}/partner-accounts/{direction}",
    response_model=AccountSelectionResponse,
    responses=_RESPONSES,
)
async def put_partner_account(
    direction: str,
    body: AccountCodeRequest,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> AccountSelectionResponse | JSONResponse:
    """Choose the account for money a partner put in (`entrada`) or took out (`saida`)."""
    if direction not in PARTNER_DIRECTIONS:
        return _refused(UNKNOWN_DIRECTION_DETAIL)
    code = body.account_code.strip()
    if not code:
        return _refused(BLANK_CODE_DETAIL)
    try:
        selected = await registry.set_partner_account(
            db, access.firm_id, access.client_id, direction, code, access.member_id, now
        )
    except InvalidRuleAccountError as error:
        return _refused(error.message)
    return AccountSelectionResponse(
        account_code=selected.classification, account_name=selected.name
    )
