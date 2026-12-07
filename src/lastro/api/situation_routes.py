"""Monthly portfolio situation route (ENV-06)."""

import calendar
import re
from datetime import date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access import service as access
from lastro.access.contracts import SignedInMember
from lastro.access.service import INVALID_PERIOD_MESSAGE
from lastro.api.problems import Problem, problem
from lastro.api.routes import (
    INVALID_DATA_TITLE,
    UNAUTHORIZED_RESPONSES,
    _membership,
    get_clock,
    require_signed_in_member,
)
from lastro.core.db import get_session
from lastro.export import service as export_service
from lastro.questions import service as questions
from lastro.registry import service as registry
from lastro.review import service as review
from lastro.uploads import service as uploads
from lastro.uploads.contracts import UploadSummary

_BRAZIL = ZoneInfo("America/Sao_Paulo")
_PERIOD_PATTERN = re.compile(r"(\d{2})/(\d{4})")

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
    text: str
    classification_failed: bool


def _previous_month(now: datetime) -> date:
    """First day of the month before `now` in America/Sao_Paulo."""
    local = now.astimezone(_BRAZIL).date()
    if local.month == 1:
        return date(local.year - 1, 12, 1)
    return date(local.year, local.month - 1, 1)


def _parse_period(period: str) -> date | None:
    """Parse `MM/AAAA` into the first day of that month, or None when invalid."""
    match = _PERIOD_PATTERN.fullmatch(period.strip())
    if match is None:
        return None
    month_num, year = int(match[1]), int(match[2])
    if not 1 <= month_num <= 12 or year < 1:
        return None
    return date(year, month_num, 1)


def _is_coverage_partial(month: date, statements: list[UploadSummary]) -> bool:
    """Whether any statement for `month` covers less than day 1 through the last day."""
    first = month.replace(day=1)
    last = month.replace(day=calendar.monthrange(month.year, month.month)[1])
    return any(
        (statement.start_date is not None and statement.start_date > first)
        or (statement.end_date is not None and statement.end_date < last)
        for statement in statements
    )


def _stage_and_text(
    *,
    exported_at: datetime | None,
    ready_for_export: bool,
    is_classifying: bool,
    statements_received: int,
    bank_accounts: int,
    reviewed: int,
    total: int,
    open_questions: int,
    coverage_partial: bool,
    classification_failed: bool,
    has_link: bool,
) -> tuple[str, str]:
    """Compute the stage and plain-Portuguese summary text by D2 precedence."""
    if exported_at is not None:
        brazil_dt = exported_at.astimezone(_BRAZIL)
        return "exportado", f"Exportado em {brazil_dt:%d/%m, %H:%M}"
    if ready_for_export:
        return "pronto_para_exportar", "Pronto para exportar"
    if is_classifying:
        text = "Lendo o extrato…"
        if 0 < statements_received < bank_accounts:
            text += f" · {statements_received} de {bank_accounts} contas"
        return "classificando", text
    if statements_received > 0:
        parts = [f"Em revisão: {reviewed} de {total}"]
        if open_questions == 1:
            parts.append("1 pergunta aberta")
        elif open_questions > 1:
            parts.append(f"{open_questions} perguntas abertas")
        if coverage_partial:
            parts.append("extrato parcial")
        if 0 < statements_received < bank_accounts:
            parts.append(f"{statements_received} de {bank_accounts} contas")
        if classification_failed:
            parts.append("classificação não terminou")
        return "em_revisao", " · ".join(parts)
    if has_link:
        if bank_accounts == 0:
            return "aguardando_extrato", "Aguardando extrato"
        if bank_accounts == 1:
            return "aguardando_extrato", "Aguardando extrato (0 de 1 conta)"
        return "aguardando_extrato", f"Aguardando extrato (0 de {bank_accounts} contas)"
    return "sem_link", "Link do mês não gerado"


async def _client_situation(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    month: date,
    month_label: str,
    has_link: bool,
) -> MonthSituationResponse:
    """Assemble the monthly situation of one visible client, short-circuiting queries."""
    accounts = await registry.list_client_bank_accounts(db, firm_id, client_id, month)
    statements = await uploads.list_uploads(db, firm_id, client_id, month)
    latest_export = await export_service.last_export(db, firm_id, client_id, month)

    bank_accounts = len(accounts)
    statements_received = len(statements)
    coverage_partial = _is_coverage_partial(month, statements)
    classification_failed = any(s.classification == "falhou" for s in statements)
    is_classifying = any(s.classification == "aguardando" for s in statements)

    if statements_received > 0:
        progress = await review.review_progress(db, firm_id, client_id, month)
        reviewed, total = progress.reviewed, progress.total
        open_questions = await questions.count_open(db, firm_id, client_id, month)
    else:
        reviewed, total = 0, 0
        open_questions = 0

    exported_at = latest_export.generated_at if latest_export is not None else None
    ready_for_export = False
    if (
        exported_at is None
        and statements_received > 0
        and not is_classifying
        and total > 0
        and reviewed == total
    ):
        readiness = await export_service.check_readiness(db, firm_id, client_id, month)
        ready_for_export = readiness.ready

    stage, text = _stage_and_text(
        exported_at=exported_at,
        ready_for_export=ready_for_export,
        is_classifying=is_classifying,
        statements_received=statements_received,
        bank_accounts=bank_accounts,
        reviewed=reviewed,
        total=total,
        open_questions=open_questions,
        coverage_partial=coverage_partial,
        classification_failed=classification_failed,
        has_link=has_link,
    )
    return MonthSituationResponse(
        client_id=client_id,
        month=month_label,
        stage=stage,
        statements_received=statements_received,
        bank_accounts=bank_accounts,
        coverage_partial=coverage_partial,
        open_questions=open_questions,
        reviewed=reviewed,
        total=total,
        exported_at=exported_at,
        text=text,
        classification_failed=classification_failed,
    )


@router.get(
    "/portfolio/situation",
    response_model=list[MonthSituationResponse],
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def get_portfolio_situation(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
    period: str | None = None,
) -> list[MonthSituationResponse] | JSONResponse:
    """Return the monthly situation of every client visible to the signed-in member."""
    if period is None:
        month = _previous_month(now)
    else:
        parsed = _parse_period(period)
        if parsed is None:
            return problem(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                INVALID_DATA_TITLE,
                INVALID_PERIOD_MESSAGE,
            )
        month = parsed

    clients = await registry.list_clients(
        db, _membership(member), access.responsible_member_ids
    )
    if not clients:
        return []

    month_label = f"{month.month:02d}/{month.year:04d}"
    with_link = await access.months_with_link(
        db, member.firm_id, [client.client_id for client in clients], month
    )
    return [
        await _client_situation(
            db,
            member.firm_id,
            client.client_id,
            month,
            month_label,
            client.client_id in with_link,
        )
        for client in clients
    ]
