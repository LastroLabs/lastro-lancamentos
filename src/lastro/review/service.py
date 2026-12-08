"""Public interface of the review module.

The seam of INT-01 and REV-01 lives here: `reviewed_transaction_ids` is the single answer to
"did the accountant already decide about this line?". REV-01 adds the board and the actions
next to it.
"""

from collections.abc import Iterable, Sequence
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.service import current_suggestions, learn
from lastro.core.money import format_brl
from lastro.questions.contracts import ClientAnswer
from lastro.questions.service import answers_for, open_questions_for
from lastro.registry.contracts import LedgerAccountSummary, RuleKind
from lastro.registry.service import (
    find_client_bank_account,
    list_ledger_accounts,
    lock_client,
)
from lastro.review import repository
from lastro.review.contracts import (
    ReviewAction,
    ReviewBoard,
    ReviewGroup,
    ReviewItem,
    ReviewProgress,
    ReviewRefusedError,
    ReviewState,
    TransactionNotFoundError,
)
from lastro.review.models import Review
from lastro.uploads.contracts import StoredTransaction, UploadSummary
from lastro.uploads.service import list_transactions, list_uploads


def _as_uuid(value: object) -> UUID | None:
    """The id as a UUID, or None when it is not one (never raises)."""
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str):
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


async def reviewed_transaction_ids(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transaction_ids: Iterable[str | UUID],
) -> set[str]:
    """Transactions of the client that the accountant already reviewed.

    "Reviewed" means at least one row in `revisao`, whatever the action, **including
    `pendente`**. INT-01 does not classify those lines again (c5); REV-01 counts them in
    `reviewed_count` (c1). Changing this meaning changes both features: open a `contrato:`
    issue first.

    Args:
        db: session already serving the firm (`core.db.use_firm`). Without it the RLS hides
            every row and the answer is an empty set.
        firm_id: firm of the caller, who already authorized the access to the client (R1).
        client_id: client that owns the transactions.
        transaction_ids: ids to look up, as text or UUID, in any spelling `uuid.UUID` reads;
            repeated, malformed and unknown ids, and ids of another client or firm, are
            ignored without error.

    Returns:
        The reviewed ids, as canonical lower-case text. Reads only: it never commits, so it
        also sees a review that the caller wrote and has not committed yet.
    """
    firm, client = _as_uuid(firm_id), _as_uuid(client_id)
    if firm is None or client is None:
        return set()
    wanted = {
        parsed for value in transaction_ids if (parsed := _as_uuid(value)) is not None
    }
    found = await repository.list_reviewed_transaction_ids(db, firm, client, wanted)
    return {str(transaction_id) for transaction_id in found}


async def review_progress(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> ReviewProgress:
    """Count reviewed and total transactions for a client's month (ENV-06).

    Reuses `uploads.list_transactions` and `reviewed_transaction_ids` (including `pendente`).
    Malformed ids read `ReviewProgress(0, 0)`. Nothing is written.
    """
    if _as_uuid(firm_id) is None or _as_uuid(client_id) is None:
        return ReviewProgress(reviewed=0, total=0)
    lines = await list_transactions(db, firm_id, client_id, month=month)
    if not lines:
        return ReviewProgress(reviewed=0, total=0)
    reviewed = await reviewed_transaction_ids(
        db, firm_id, client_id, [line.transaction_id for line in lines]
    )
    return ReviewProgress(reviewed=len(reviewed), total=len(lines))


# REV-01 · the board of the month and the actions on it. Texts from the plan (§5, D7) and
# from the feature card; no description of a transaction ever goes to a log (R9).
NO_ACCOUNT_MESSAGE = (
    "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente."
)
INVALID_ACTION_MESSAGE = "Escolha aceitar, trocar ou pendente."
MISSING_ACCOUNT_MESSAGE = "Escolha a conta para a troca."
EMPTY_BATCH_MESSAGE = "Escolha ao menos uma movimentação para aceitar."
AI_OFF_NOTICE = "A classificação automática da IA estava desligada neste extrato."
RUNNING_NOTICE = "A classificação deste extrato ainda está em andamento. Atualize em alguns segundos."
FAILED_NOTICE = "A classificação deste extrato não terminou. Use Classificar de novo."
# Order of the notices about rule accounts (plan D7).
_RULE_LABELS = {
    RuleKind.TAX: "imposto",
    RuleKind.BANK_FEE: "tarifa bancária",
    RuleKind.IOF: "IOF",
    RuleKind.INVESTMENT: "aplicação",
    # CAD-09 (plan D7): the five kinds of the final wave come after, so the order and the
    # text of the four notices above do not change.
    RuleKind.CARD_MACHINE: "vendas na maquininha de cartão",
    RuleKind.OWN_TRANSFER: "transferência entre contas da empresa",
    RuleKind.INCOME: "vendas e recebimentos de clientes",
    RuleKind.EXPENSE: "despesas gerais",
    RuleKind.LOAN: "empréstimos e financiamentos",
}
_CHOICES = (ReviewAction.ACCEPT.value, ReviewAction.CHANGE.value)
_STATE_OF_ACTION = {
    ReviewAction.ACCEPT.value: ReviewState.ACCEPTED,
    ReviewAction.CHANGE.value: ReviewState.CHANGED,
    ReviewAction.PENDING.value: ReviewState.PENDING,
}
_ORIGIN_OF_ACTION = {ReviewAction.ACCEPT: "aceite", ReviewAction.CHANGE: "correcao"}


async def get_board(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> ReviewBoard:
    """The month of the client in three groups, with the statements, accounts and notices.

    Args:
        db: session of the request, already serving the firm.
        firm_id: firm of the caller, who already authorized the client (P-09).
        client_id: client of the board.
        month: first day of the month.

    Returns:
        The board. Reads only.
    """
    statements = await list_uploads(db, firm_id, client_id, month)
    position = {summary.statement_id: index for index, summary in enumerate(statements)}
    nicknames = {summary.bank_account_id: summary.nickname for summary in statements}
    lines = sorted(
        await list_transactions(db, firm_id, client_id, month=month),
        key=lambda line: position.get(line.statement_id, len(position)),
    )
    ids = [line.transaction_id for line in lines]
    suggestions = await current_suggestions(db, firm_id, client_id, ids)
    chart = await list_ledger_accounts(db, firm_id, client_id)
    names = {account.classification: account.name for account in chart}
    firm, client = UUID(firm_id), UUID(client_id)
    wanted = [UUID(transaction_id) for transaction_id in ids]
    last = await repository.latest_reviews(db, firm, client, wanted)
    chosen = await repository.latest_reviews(db, firm, client, wanted, _CHOICES)
    answers = await answers_for(db, firm_id, client_id, ids)
    open_questions = await open_questions_for(db, firm_id, client_id, ids)

    groups: dict[ReviewGroup, list[ReviewItem]] = {group: [] for group in ReviewGroup}
    for line in lines:
        key = UUID(line.transaction_id)
        item = _item(
            line,
            nicknames.get(line.bank_account_id, ""),
            suggestions.get(line.transaction_id),
            _effective_account(chosen.get(key), suggestions.get(line.transaction_id)),
            _state(last.get(key)),
            names,
            answers.get(line.transaction_id),
            open_questions.get(line.transaction_id),
        )
        groups[_group(item)].append(item)

    reviewed = await reviewed_transaction_ids(db, firm_id, client_id, ids)
    return ReviewBoard(
        period=month,
        statements=tuple(statements),
        ready=tuple(groups[ReviewGroup.READY]),
        client_confirmed=tuple(groups[ReviewGroup.CLIENT_CONFIRMED]),
        pending=tuple(groups[ReviewGroup.PENDING]),
        accounts=tuple(account for account in chart if account.kind == "A"),
        reviewed_count=len(reviewed),
        total_count=len(lines),
        notices=_notices(statements, suggestions.values()),
    )


async def review_transaction(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transaction_id: str,
    action: str | None,
    account_code: str | None,
    member_id: str,
    now: datetime,
) -> ReviewItem:
    """Accept, change or leave one transaction pending; accept and change teach the history.

    The review and the learned rule are one transaction: on any error nothing is written.

    Args:
        db: session of the request, already serving the firm.
        firm_id: firm of the caller, who already authorized the client (P-09).
        client_id: client of the transaction.
        transaction_id: transaction to review, in any spelling `uuid.UUID` reads.
        action: `aceitar`, `trocar` or `pendente`, as typed by the caller.
        account_code: new account, required by `trocar`.
        member_id: author of the review.
        now: date of the review (`api.routes.get_clock`).

    Returns:
        The transaction as the board now shows it.

    Raises:
        TransactionNotFoundError: malformed, unknown or of another client (404).
        ReviewRefusedError: invalid action or account, or nothing to accept (422).
    """
    try:
        await lock_client(db, firm_id, client_id)
        (line,) = await _client_lines(db, firm_id, client_id, [transaction_id])
        chosen_action = _parse_action(action)
        suggestion, effective = await _current_accounts(db, firm_id, client_id, line)
        chart = await list_ledger_accounts(db, firm_id, client_id)
        if chosen_action is ReviewAction.ACCEPT:
            if effective is None:
                raise ReviewRefusedError(NO_ACCOUNT_MESSAGE)
            account_to: str | None = effective
        elif chosen_action is ReviewAction.CHANGE:
            account_to = _analytic_code(chart, account_code)
        else:
            account_to = None
        await _record(
            db,
            firm_id,
            client_id,
            line,
            chosen_action,
            effective,
            account_to,
            member_id,
            now,
        )
        nickname = await _nickname(db, firm_id, client_id, line.bank_account_id)
        item = _item(
            line,
            nickname,
            suggestion,
            account_to if account_to is not None else effective,
            _STATE_OF_ACTION[chosen_action.value],
            {account.classification: account.name for account in chart},
            (await answers_for(db, firm_id, client_id, [line.transaction_id])).get(
                line.transaction_id
            ),
            (await open_questions_for(db, firm_id, client_id, [line.transaction_id])).get(
                line.transaction_id
            ),
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return item


async def accept_many(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transaction_ids: Sequence[str] | None,
    member_id: str,
    now: datetime,
) -> int:
    """Accept several transactions at once: all or nothing (RF-APR-03).

    Order of the checks (plan D4): repeated ids count once → 404 when any id is not of the
    client → 422 naming the first line without an effective account, in the order asked.

    Args:
        db: session of the request, already serving the firm.
        firm_id: firm of the caller, who already authorized the client (P-09).
        client_id: client of the transactions.
        transaction_ids: ids to accept.
        member_id: author of the reviews.
        now: date of the reviews (`api.routes.get_clock`).

    Returns:
        How many transactions were accepted.

    Raises:
        TransactionNotFoundError: any id malformed, unknown or of another client (404).
        ReviewRefusedError: empty batch, or a line without an account (422).
    """
    if not transaction_ids:
        raise ReviewRefusedError(EMPTY_BATCH_MESSAGE)
    try:
        await lock_client(db, firm_id, client_id)
        lines = await _client_lines(db, firm_id, client_id, transaction_ids)
        accounts = []
        for line in lines:
            _suggestion, effective = await _current_accounts(
                db, firm_id, client_id, line
            )
            if effective is None:
                raise ReviewRefusedError(
                    f"A movimentação de {line.posted_on:%d/%m/%Y} "
                    f"({format_brl(line.amount_cents)}) não tem conta sugerida. "
                    "Escolha uma conta ou deixe pendente."
                )
            accounts.append(effective)
        for line, account in zip(lines, accounts, strict=True):
            await _record(
                db,
                firm_id,
                client_id,
                line,
                ReviewAction.ACCEPT,
                account,
                account,
                member_id,
                now,
            )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return len(lines)


def _parse_action(action: str | None) -> ReviewAction:
    try:
        return ReviewAction(action)
    except ValueError:
        raise ReviewRefusedError(INVALID_ACTION_MESSAGE) from None


def _analytic_code(chart: list[LedgerAccountSummary], account_code: str | None) -> str:
    """The code when it is an analytic account of the current chart; otherwise a 422."""
    code = (account_code or "").strip()
    if not code:
        raise ReviewRefusedError(MISSING_ACCOUNT_MESSAGE)
    account = next((item for item in chart if item.classification == code), None)
    if account is None:
        raise ReviewRefusedError(f"A conta {code} não está no plano do cliente.")
    if account.kind != "A":
        raise ReviewRefusedError(
            f"A conta {code} é um grupo. Escolha uma conta analítica do plano do cliente."
        )
    return code


async def _client_lines(
    db: AsyncSession, firm_id: str, client_id: str, transaction_ids: Iterable[str]
) -> list[StoredTransaction]:
    """The client's lines for these ids, without repeats, in the order asked (plan D3)."""
    wanted = []
    for value in transaction_ids:
        parsed = _as_uuid(value)
        if parsed is None:
            raise TransactionNotFoundError
        wanted.append(str(parsed))
    lines = {
        line.transaction_id: line
        for line in await list_transactions(db, firm_id, client_id)
    }
    if any(transaction_id not in lines for transaction_id in wanted):
        raise TransactionNotFoundError
    return [lines[transaction_id] for transaction_id in dict.fromkeys(wanted)]


async def _current_accounts(
    db: AsyncSession, firm_id: str, client_id: str, line: StoredTransaction
) -> tuple[Suggestion | None, str | None]:
    """The current suggestion of the line and its effective account (plan D5)."""
    suggestion = (
        await current_suggestions(db, firm_id, client_id, [line.transaction_id])
    ).get(line.transaction_id)
    key = UUID(line.transaction_id)
    chosen = await repository.latest_reviews(
        db, UUID(firm_id), UUID(client_id), [key], _CHOICES
    )
    return suggestion, _effective_account(chosen.get(key), suggestion)


async def _record(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    line: StoredTransaction,
    action: ReviewAction,
    account_from: str | None,
    account_to: str | None,
    member_id: str,
    now: datetime,
) -> None:
    """Write the review and, for accept and change, teach the history. No commit."""
    await repository.add_review(
        db,
        UUID(firm_id),
        UUID(client_id),
        UUID(line.transaction_id),
        action.value,
        account_from,
        account_to,
        UUID(member_id),
        now,
    )
    origin = _ORIGIN_OF_ACTION.get(action)
    if origin is not None and account_to is not None:
        await learn(
            db, firm_id, client_id, line.description, account_to, member_id, origin, now
        )


async def _nickname(
    db: AsyncSession, firm_id: str, client_id: str, bank_account_id: str
) -> str:
    account = await find_client_bank_account(db, firm_id, client_id, bank_account_id)
    return account.nickname if account is not None else ""


def _effective_account(
    chosen: Review | None, suggestion: Suggestion | None
) -> str | None:
    """The account of the last accept or change; without one, the current suggestion's."""
    if chosen is not None:
        return chosen.conta_para
    return suggestion.account_code if suggestion is not None else None


def _item(
    line: StoredTransaction,
    nickname: str,
    suggestion: Suggestion | None,
    account_code: str | None,
    state: ReviewState,
    names: dict[str, str],
    client_answer: ClientAnswer | None = None,
    open_question_id: str | None = None,
) -> ReviewItem:
    """One line of the board; source and confidence come from the suggestion (plan D6)."""
    return ReviewItem(
        transaction_id=line.transaction_id,
        posted_on=line.posted_on,
        amount_cents=line.amount_cents,
        description=line.description,
        bank_account_nickname=nickname,
        account_code=account_code,
        account_name=names.get(account_code) if account_code is not None else None,
        source=(suggestion.source if suggestion else SuggestionSource.NONE).value,
        confidence=(suggestion.confidence if suggestion else Confidence.LOW).value,
        state=state,
        client_answer=client_answer,
        open_question_id=open_question_id,
    )


def _state(last: Review | None) -> ReviewState:
    """The situation of a line: its last review, or none yet."""
    return ReviewState.TO_REVIEW if last is None else _STATE_OF_ACTION[last.acao]


def _group(item: ReviewItem) -> ReviewGroup:
    """The last review wins; an unreviewed answer with an account is client confirmed."""
    if item.state is ReviewState.PENDING or item.account_code is None:
        return ReviewGroup.PENDING
    if item.state is ReviewState.TO_REVIEW and item.client_answer is not None:
        return ReviewGroup.CLIENT_CONFIRMED
    return ReviewGroup.READY


def _notices(
    statements: Sequence[UploadSummary], suggestions: Iterable[Suggestion]
) -> tuple[str, ...]:
    """Rule accounts missing, AI off, classification running or failed (plan D7)."""
    missing: dict[str, int] = {}
    for suggestion in suggestions:
        if suggestion.missing_rule_kind is not None:
            kind = str(suggestion.missing_rule_kind)
            missing[kind] = missing.get(kind, 0) + 1
    notices = []
    for kind, label in _RULE_LABELS.items():
        count = missing.get(kind.value, 0)
        if count == 1:
            notices.append(
                f"Falta indicar a conta de {label} deste cliente: "
                "1 movimentação seguiu para as outras camadas."
            )
        elif count > 1:
            notices.append(
                f"Falta indicar a conta de {label} deste cliente: "
                f"{count} movimentações seguiram para as outras camadas."
            )
    if any(statement.ai_enabled is False for statement in statements):
        notices.append(AI_OFF_NOTICE)
    if any(statement.classification == "aguardando" for statement in statements):
        notices.append(RUNNING_NOTICE)
    if any(statement.classification == "falhou" for statement in statements):
        notices.append(FAILED_NOTICE)
    return tuple(notices)
