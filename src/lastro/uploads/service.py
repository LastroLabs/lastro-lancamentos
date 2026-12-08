"""Public interface of uploaded statements (ENV-01)."""

import asyncio
import calendar
import hashlib
from collections import Counter
from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.core.config import Settings
from lastro.parsing.contracts import UnreadableStatementError
from lastro.parsing.service import read_statement
from lastro.registry import service as registry
from lastro.uploads import repository
from lastro.uploads.contracts import (
    ReceivedStatement,
    RefusalKind,
    StatementRefusedError,
    StoredTransaction,
    UploadOrigin,
    UploadScope,
    UploadSummary,
)

BRAZIL = ZoneInfo("America/Sao_Paulo")
WRONG_ACCOUNT = "Escolha uma das contas bancárias da lista."
MISSING_BANK_WARNING = (
    "O arquivo não diz de que banco é. Conferimos só o mês e as movimentações."
)
ALL_FITIDS_RECEIVED = (
    "As movimentações deste arquivo já foram recebidas. Nada foi duplicado."
)


def _period(month: date) -> str:
    return f"{month.month:02d}/{month.year:04d}"


def _day(day: date) -> str:
    return f"{day.day:02d}/{day.month:02d}/{day.year:04d}"


def _month_bounds(month: date) -> tuple[date, date]:
    last_day = calendar.monthrange(month.year, month.month)[1]
    return month.replace(day=1), month.replace(day=last_day)


def _short(day: date) -> str:
    return f"{day.day:02d}/{day.month:02d}"


def _coverage_warning(month: date, start: date | None, end: date | None) -> str | None:
    """At most one warning from the declared period only (plan §5); None when covered."""
    if start is None and end is None:
        return None
    first, last = _month_bounds(month)
    shown_start, shown_end = start or first, end or last
    gaps = []
    if start is not None and start > first:
        gaps.append((first, min(start - timedelta(days=1), last)))
    if end is not None and end < last:
        gaps.append((max(end + timedelta(days=1), first), last))
    overflows = shown_start < first or shown_end > last
    if not gaps and not overflows:
        return None
    text = f"O extrato vai de {_day(shown_start)} a {_day(shown_end)}"
    if overflows:
        text += f", mas o envio é para {_period(month)}"
    text += "."
    if gaps:
        spans = " e ".join(f"de {_short(a)} a {_short(b)}" for a, b in gaps)
        what = "esses períodos" if len(gaps) > 1 else "esse período"
        return f"{text} Se houve movimentação {spans}, envie também {what}."
    return (
        f"{text} Confira se exportou o período certo: de {_day(first)} a {_day(last)}."
    )


def _already_received(month: date, nickname: str) -> StatementRefusedError:
    return StatementRefusedError(
        RefusalKind.ALREADY_RECEIVED,
        f"Já recebemos o extrato de {_period(month)} da {nickname}. Se precisar trocar, fale com o seu contador.",
    )


async def receive_statement(
    db: AsyncSession,
    scope: UploadScope,
    bank_account_id: str,
    filename: str,
    data: bytes,
    now: datetime,
) -> ReceivedStatement:
    """Validate and receive one file atomically."""
    limit_mb = Settings(database_url="").upload_max_mb
    if len(data) > limit_mb * 1024 * 1024:
        raise StatementRefusedError(
            RefusalKind.TOO_LARGE,
            f"O arquivo passa de {limit_mb} MB. Exporte um período menor.",
        )

    account = await registry.find_client_bank_account(
        db, scope.firm_id, scope.client_id, bank_account_id
    )
    month_key = scope.month.strftime("%Y-%m")
    if account is None or (
        (account.first_month is not None and account.first_month > month_key)
        or (account.last_month is not None and account.last_month < month_key)
    ):
        raise StatementRefusedError(RefusalKind.WRONG_ACCOUNT, WRONG_ACCOUNT)

    try:
        # In a thread: reading a PDF takes CPU time and would stop the whole API meanwhile
        # (NUC-05). `read_statement` is pure: no database and no shared state.
        parsed = await asyncio.to_thread(read_statement, data)
    except UnreadableStatementError as error:
        raise StatementRefusedError(RefusalKind.UNREADABLE, error.message) from error

    warnings: list[str] = []
    if parsed.bank_code is None:
        warnings.append(MISSING_BANK_WARNING)
    elif parsed.bank_code != account.bank:
        raise StatementRefusedError(
            RefusalKind.WRONG_BANK,
            f"Este extrato é do banco {parsed.bank_code}, mas a conta escolhida é do banco {account.bank}. Escolha a conta certa.",
        )

    outside = Counter(
        (item.posted_on.year, item.posted_on.month)
        for item in parsed.transactions
        if (item.posted_on.year, item.posted_on.month)
        != (scope.month.year, scope.month.month)
    )
    if outside:
        (year, month), _ = outside.most_common(1)[0]
        first, last = _month_bounds(scope.month)
        raise StatementRefusedError(
            RefusalKind.WRONG_PERIOD,
            f"Este extrato tem movimentações de {month:02d}/{year:04d}, mas o envio é para {_period(scope.month)}. Exporte de {_day(first)} a {_day(last)}.",
        )
    coverage = _coverage_warning(scope.month, parsed.start_date, parsed.end_date)
    if coverage is not None:
        warnings.append(coverage)

    firm, client, account_id, period_id = (
        UUID(scope.firm_id),
        UUID(scope.client_id),
        UUID(bank_account_id),
        UUID(scope.period_id),
    )
    digest = hashlib.sha256(data).hexdigest()
    received_at = await repository.find_duplicate_upload(db, firm, account_id, digest)
    if received_at is not None:
        brazil_time = received_at.astimezone(BRAZIL).strftime("%d/%m/%Y às %H:%M")
        raise StatementRefusedError(
            RefusalKind.DUPLICATE_FILE,
            f"Este arquivo já foi recebido em {brazil_time}. Nada foi duplicado.",
        )
    if await repository.has_statement_for_month(db, firm, account_id, scope.month):
        raise _already_received(scope.month, account.nickname)

    existing = await repository.existing_external_ids(
        db,
        firm,
        account_id,
        {
            item.external_id
            for item in parsed.transactions
            if item.external_id is not None
        },
    )
    seen = set(existing)
    fresh = []
    ignored = 0
    for item in parsed.transactions:
        if item.external_id is not None and item.external_id in seen:
            ignored += 1
            continue
        fresh.append(item)
        if item.external_id is not None:
            seen.add(item.external_id)
    if not fresh:
        raise StatementRefusedError(RefusalKind.DUPLICATE_FILE, ALL_FITIDS_RECEIVED)
    if ignored:
        warnings.append(
            f"{ignored} movimentações já tinham sido recebidas e foram ignoradas."
        )

    dates = [item.posted_on for item in fresh]
    try:
        upload_id, statement_id = await repository.insert_received(
            db,
            firm_id=firm,
            client_id=client,
            period_id=period_id,
            account_id=account_id,
            origin=scope.origin.value,
            link_id=UUID(scope.link_id) if scope.link_id is not None else None,
            member_id=UUID(scope.member_id) if scope.member_id is not None else None,
            filename=filename,
            data=data,
            digest=digest,
            now=now,
            month=scope.month,
            bank=parsed.bank_code,
            start=parsed.start_date or min(dates),
            end=parsed.end_date or max(dates),
            closing_balance_cents=parsed.closing_balance_cents,
            transactions=tuple(fresh),
        )
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint == "uq_extrato_conta_bancaria_mes":
            raise _already_received(scope.month, account.nickname) from error
        if constraint == "uq_movimentacao_conta_bancaria_id_externo":
            raise StatementRefusedError(
                RefusalKind.DUPLICATE_FILE, ALL_FITIDS_RECEIVED
            ) from error
        raise
    except BaseException:
        await db.rollback()
        raise

    count = len(fresh)
    noun = "movimentação" if count == 1 else "movimentações"
    return ReceivedStatement(
        upload_id=str(upload_id),
        statement_id=str(statement_id),
        bank_account_nickname=account.nickname,
        month=scope.month,
        new_count=count,
        closing_balance_cents=parsed.closing_balance_cents,
        message=f"Recebemos o extrato da {account.nickname} de {_period(scope.month)}: {count} {noun}. Obrigado!",
        warnings=tuple(warnings),
    )


async def list_transactions(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    *,
    statement_id: str | None = None,
    month: date | None = None,
) -> list[StoredTransaction]:
    """List bank movements in file order for one statement or month."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
        statement = UUID(statement_id) if statement_id is not None else None
    except ValueError:
        return []
    rows = await repository.list_transactions(db, firm, client, statement, month)
    return [
        StoredTransaction(
            transaction_id=str(row.id),
            statement_id=str(row.extrato_id),
            bank_account_id=str(row.conta_bancaria_id),
            posted_on=row.data,
            amount_cents=row.valor_centavos,
            description=row.descricao,
            external_id=row.id_externo,
        )
        for row in rows
    ]


async def list_uploads(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> list[UploadSummary]:
    """List uploaded statements for a client and month."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except ValueError:
        return []
    rows = await repository.list_uploads(db, firm, client, month)
    summaries = []
    for upload, statement, count in rows:
        account = await registry.find_client_bank_account(
            db, firm_id, client_id, str(upload.conta_bancaria_id)
        )
        summaries.append(
            UploadSummary(
                upload_id=str(upload.id),
                bank_account_id=str(upload.conta_bancaria_id),
                nickname=account.nickname if account is not None else "",
                origin=UploadOrigin(upload.origem),
                received_at=upload.recebido_em,
                statement_id=str(statement.id),
                closing_balance_cents=statement.saldo_final_centavos,
                transaction_count=count,
                classification=statement.classificacao,
                ai_enabled=statement.ia_ligada,
                start_date=statement.inicio,
                end_date=statement.fim,
            )
        )
    return summaries


async def set_classification_state(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    state: str,
    ai_enabled: bool | None,
) -> None:
    """Record the classification outcome for an uploaded statement."""
    if state not in ("aguardando", "concluida", "falhou"):
        raise ValueError("invalid classification state")
    await repository.set_classification_state(
        db, UUID(firm_id), UUID(client_id), UUID(statement_id), state, ai_enabled
    )
    await db.commit()


async def statement_period(
    db: AsyncSession, firm_id: str, client_id: str, statement_id: str
) -> tuple[str, date] | None:
    """Period id (as text) and month of a statement, for a caller that authorized the client.

    `create_questions` (PER-01) and `generate_export` (EXP-01) need the period id, which no
    other public read returns (NUC-06). A malformed id, or a statement of another client,
    reads None. Nothing is written.
    """
    try:
        firm, client, statement = UUID(firm_id), UUID(client_id), UUID(statement_id)
    except TypeError, ValueError, AttributeError:
        return None
    found = await repository.find_statement_period(db, firm, client, statement)
    return None if found is None else (str(found[0]), found[1])


async def month_period(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> str | None:
    """Period id (as text) of the client's month with a received statement, or None (NUC-06).

    A malformed id, or a month without statements, reads None. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return None
    found = await repository.find_month_period(db, firm, client, month)
    return None if found is None else str(found)
