"""Public interface of the export of a client's month (NUC-06, EXP-01).

Provides readiness evaluation (`check_readiness`), immutable snapshot generation
(`generate_export`), history listing (`list_exports`, `last_export`) and mediated
download (`export_file`). Member names come from `access.service.member_names`.
"""

import hashlib
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Literal, cast
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access import service as access
from lastro.core.money import format_brl
from lastro.export import repository, spreadsheet
from lastro.export.contracts import (
    BankAccountLedger,
    ExportFile,
    ExportNotReadyError,
    ExportReadiness,
    ExportSummary,
)
from lastro.export.models import ExportRecord
from lastro.registry import service as registry
from lastro.registry.contracts import ClassificationContext, LedgerAccountSummary
from lastro.review import service as review
from lastro.review.contracts import ReviewItem, ReviewState
from lastro.uploads import service as uploads
from lastro.uploads.contracts import StoredTransaction

__all__ = [
    "check_readiness",
    "export_file",
    "generate_export",
    "last_export",
    "list_exports",
]

_FORMAT_SPREADSHEET: Literal["planilha_dominio"] = "planilha_dominio"


def _period(month: date) -> str:
    return f"{month.month:02d}/{month.year:04d}"


def _day(day: date) -> str:
    return f"{day.day:02d}/{day.month:02d}/{day.year:04d}"


def _summary(row: ExportRecord, names: dict[str, str]) -> ExportSummary:
    return ExportSummary(
        export_id=str(row.id),
        month=row.mes,
        format=cast(Literal["planilha_dominio", "txt_dominio"], row.formato),
        filename=row.nome_arquivo,
        lines=row.linhas,
        transitory_lines=row.linhas_transitoria,
        inflow_cents=row.entradas_centavos,
        outflow_cents=row.saidas_centavos,
        sha256=row.sha256,
        generated_at=row.gerada_em,
        generated_by_name=names.get(str(row.gerada_por), ""),
    )


@dataclass(frozen=True, slots=True)
class _PreparedMonth:
    """Data gathered once and shared between readiness check and export generation."""

    readiness: ExportReadiness
    context: ClassificationContext
    bank_codes: dict[str, str]
    analytic_by_code: dict[str, LedgerAccountSummary]
    transactions: tuple[StoredTransaction, ...]
    items_by_id: dict[str, ReviewItem]


async def _evaluate_month(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    month: date,
    layout_path: Path | None = None,
) -> _PreparedMonth:
    """Evaluate readiness of `month` by combining review state, uploads and registry."""
    ctx = await registry.classification_context(db, firm_id, client_id)
    bank_codes = await registry.bank_account_ledger_codes(db, firm_id, client_id)
    bank_accounts = tuple(
        BankAccountLedger(
            account_id=account.account_id,
            nickname=account.nickname,
            ledger_code=bank_codes.get(account.account_id),
        )
        for account in ctx.bank_accounts
    )
    analytic_by_code = {
        account.classification: account
        for account in ctx.accounts
        if account.kind == "A"
    }

    board = await review.get_board(db, firm_id, client_id, month)
    transactions = tuple(
        await uploads.list_transactions(db, firm_id, client_id, month=month)
    )
    if not board.statements or not transactions:
        readiness = ExportReadiness(
            ready=False,
            to_review=0,
            missing=(f"Nenhum extrato recebido em {_period(month)}.",),
            bank_accounts=bank_accounts,
        )
        return _PreparedMonth(
            readiness=readiness,
            context=ctx,
            bank_codes=bank_codes,
            analytic_by_code=analytic_by_code,
            transactions=(),
            items_by_id={},
        )

    items_by_id = {
        item.transaction_id: item
        for item in (*board.ready, *board.client_confirmed, *board.pending)
    }
    missing: list[str] = []
    require_reduced = (
        spreadsheet.load_layout(layout_path).account_code_rule == "reduced_only"
    )
    no_reduced: set[str] = set()

    to_review = sum(
        1
        for tx in transactions
        if (item := items_by_id.get(tx.transaction_id)) is None
        or item.state is ReviewState.TO_REVIEW
    )
    if to_review == 1:
        missing.append(f"Falta 1 movimentação para revisar em {_period(month)}.")
    elif to_review > 1:
        missing.append(f"Faltam {to_review} movimentações para revisar em {_period(month)}.")

    if ctx.transitory_code is None or ctx.transitory_code not in analytic_by_code:
        missing.append("Indique a conta transitória deste cliente.")

    # D1: require a ledger account only for bank accounts with a statement in the month.
    active_bank_ids = {statement.bank_account_id for statement in board.statements}
    for account in ctx.bank_accounts:
        if account.account_id in active_bank_ids and bank_codes.get(account.account_id) is None:
            missing.append(
                f"Indique a conta contábil da conta bancária {account.nickname}."
            )

    for tx in transactions:
        item = items_by_id.get(tx.transaction_id)
        if item is None or item.state is ReviewState.TO_REVIEW:
            continue
        if item.state is ReviewState.PENDING:
            effective_code = ctx.transitory_code
        else:
            effective_code = item.account_code
            if effective_code is None or effective_code not in analytic_by_code:
                missing.append(
                    f"A conta {effective_code} não está mais no plano. "
                    f"Revise a movimentação de {_day(tx.posted_on)} "
                    f"({format_brl(tx.amount_cents)})."
                )
                continue
        if (
            require_reduced
            and effective_code in analytic_by_code
            and not analytic_by_code[effective_code].reduced_code
        ):
            no_reduced.add(effective_code)
        bank_code = bank_codes.get(tx.bank_account_id)
        if (
            require_reduced
            and bank_code in analytic_by_code
            and not analytic_by_code[bank_code].reduced_code
        ):
            no_reduced.add(bank_code)
        if (
            bank_code is not None
            and effective_code is not None
            and effective_code == bank_code
        ):
            missing.append(
                f"A movimentação de {_day(tx.posted_on)} ({format_brl(tx.amount_cents)}) "
                "está na conta do próprio banco. Troque a conta."
            )

    missing.extend(
        f"A conta {code} não tem código reduzido. O Domínio importa só pelo reduzido. "
        "Carregue de novo o plano de contas com o código reduzido dessa conta."
        for code in sorted(no_reduced)
    )
    readiness = ExportReadiness(
        ready=not missing,
        to_review=to_review,
        missing=tuple(missing),
        bank_accounts=bank_accounts,
    )
    return _PreparedMonth(
        readiness=readiness,
        context=ctx,
        bank_codes=bank_codes,
        analytic_by_code=analytic_by_code,
        transactions=transactions,
        items_by_id=items_by_id,
    )


async def check_readiness(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    month: date,
    *,
    layout_path: Path | None = None,
) -> ExportReadiness:
    """Evaluate whether `month` is ready for export, returning blocking issues and bank accounts.

    `layout_path` must be the one `generate_export` will use, so both read the same
    account-code rule (default: `layouts/dominio.yaml`).
    """
    prepared = await _evaluate_month(db, firm_id, client_id, month, layout_path)
    return prepared.readiness


async def generate_export(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    month: date,
    member_id: str,
    now: datetime,
    *,
    layout_path: Path | None = None,
) -> ExportSummary:
    """Lock the client, re-check readiness, build the Domínio file and store it immutably."""
    firm, client, author = UUID(firm_id), UUID(client_id), UUID(member_id)
    try:
        await registry.lock_client(db, firm_id, client_id)
        prepared = await _evaluate_month(db, firm_id, client_id, month, layout_path)
        if not prepared.readiness.ready:
            raise ExportNotReadyError(prepared.readiness.missing)

        period_id = await uploads.month_period(db, firm_id, client_id, month)
        if period_id is None:
            raise ExportNotReadyError((f"Nenhum extrato recebido em {_period(month)}.",))

        layout = spreadsheet.load_layout(layout_path)
        journal_lines: list[spreadsheet.JournalLine] = []
        transitory_lines = 0
        inflow_cents = 0
        outflow_cents = 0
        transitory_class = prepared.context.transitory_code
        assert transitory_class is not None

        for tx in prepared.transactions:
            item = prepared.items_by_id[tx.transaction_id]
            is_pending = item.state is ReviewState.PENDING
            if is_pending:
                transitory_lines += 1
                tx_class = transitory_class
            else:
                assert item.account_code is not None
                tx_class = item.account_code

            bank_class = prepared.bank_codes[tx.bank_account_id]
            tx_account = prepared.analytic_by_code[tx_class]
            bank_account = prepared.analytic_by_code[bank_class]

            tx_code = spreadsheet.resolve_account_code(
                tx_class, tx_account.reduced_code, layout.account_code_rule
            )
            bank_code = spreadsheet.resolve_account_code(
                bank_class, bank_account.reduced_code, layout.account_code_rule
            )

            if tx.amount_cents < 0:
                debit_account, credit_account = tx_code, bank_code
                outflow_cents += -tx.amount_cents
            else:
                debit_account, credit_account = bank_code, tx_code
                inflow_cents += tx.amount_cents

            journal_lines.append(
                spreadsheet.JournalLine(
                    posted_on=tx.posted_on,
                    debit_account=debit_account,
                    credit_account=credit_account,
                    amount_cents=tx.amount_cents,
                    description=tx.description,
                    is_pending=is_pending,
                )
            )

        content = spreadsheet.render(journal_lines, layout)
        digest = hashlib.sha256(content).hexdigest()
        filename = f"lancamentos_{month.year:04d}-{month.month:02d}.{layout.extension}"

        record = await repository.insert_export(
            db,
            firm_id=firm,
            client_id=client,
            period_id=UUID(period_id),
            month=month,
            fmt=_FORMAT_SPREADSHEET,
            filename=filename,
            content=content,
            sha256=digest,
            lines=len(journal_lines),
            transitory_lines=transitory_lines,
            inflow_cents=inflow_cents,
            outflow_cents=outflow_cents,
            generated_by=author,
            generated_at=now,
        )
        names = await access.member_names(db, firm_id, [member_id])
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return _summary(record, names)


async def last_export(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> ExportSummary | None:
    """The most recent export of the client's month (day 1), or None, for an authorized caller.

    A malformed id reads None. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return None
    row = await repository.find_last_export(db, firm, client, month)
    if row is None:
        return None
    names = await access.member_names(db, firm_id, [str(row.gerada_por)])
    return _summary(row, names)


async def list_exports(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> list[ExportSummary]:
    """List every export of the client's month, newest first, without loading the file."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return []
    rows = await repository.list_exports(db, firm, client, month)
    if not rows:
        return []
    names = await access.member_names(
        db, firm_id, [str(row.gerada_por) for row in rows]
    )
    return [_summary(row, names) for row in rows]


async def export_file(
    db: AsyncSession, firm_id: str, client_id: str, export_id: str
) -> ExportFile | None:
    """Return the immutable file bytes of one export for an authorized caller, or None."""
    try:
        firm, client, target = UUID(firm_id), UUID(client_id), UUID(export_id)
    except TypeError, ValueError, AttributeError:
        return None
    found = await repository.find_export_file(db, firm, client, target)
    if found is None:
        return None
    return ExportFile(filename=found[0], content=found[1], sha256=found[2])
