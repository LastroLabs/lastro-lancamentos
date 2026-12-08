"""Classify transactions through the layers of plan 4.2 and store the current suggestions.

Order: keyword -> partner -> own transfer -> history -> similar -> operation -> AI; what no
layer resolves is `nenhuma`. The layers live in `classification/layers/` (NUC-06).
"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.ai.contracts import CandidateAccount, LLMClient, NameProtectionLevel
from lastro.classification import repository
from lastro.classification.contracts import (
    ClassificationOutcome,
    Confidence,
    Suggestion,
    SuggestionSource,
    TransactionToClassify,
)
from lastro.classification.layers import (
    ai,
    history,
    keyword,
    operation,
    own_transfer,
    partner,
    similar,
)
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import TRANSFER_PREFIXES, normalize_pattern
from lastro.registry.contracts import LedgerAccountSummary, PartnerAccounts, RuleKind
from lastro.registry.service import lock_client

__all__ = [
    "TRANSFER_PREFIXES",
    "classify_transactions",
    "current_suggestions",
    "learn",
    "normalize_pattern",
    "set_client_suggestion",
]

# Plan 4.2: the keyword layer runs first, apart, because it also marks the rule kinds left
# without an account; these follow in order on the lines still pending.
_LAYERS = (partner, own_transfer, history, similar, operation, ai)


async def classify_transactions(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transactions: Sequence[TransactionToClassify],
    accounts: Sequence[LedgerAccountSummary],
    rule_accounts: Mapping[RuleKind, str],
    partners: Sequence[str],
    llm_client: LLMClient | None,
    now: datetime,
    level: NameProtectionLevel | None = None,
    partner_accounts: PartnerAccounts | None = None,
    transitory_code: str | None = None,
    client_name: str = "",
) -> ClassificationOutcome:
    """Classify the client's stored transactions and commit the current suggestions.

    The last three arguments feed the layers of CLA-03 and CLA-04. At their defaults the
    partner layer and the recognition by the client's name resolve nothing; the own transfer
    by the phrase `TRANSFERENCIA ENTRE CONTAS`, the rule by operation and the keyword rules
    depend only on `rule_accounts` (NUC-06, c2).
    """
    firm, client = UUID(firm_id), UUID(client_id)
    context = LayerContext(
        db=db,
        firm_id=firm_id,
        client_id=client_id,
        candidates={
            account.classification: CandidateAccount(account.classification, account.name)
            for account in accounts
            if account.kind == "A"
        },
        rule_accounts=rule_accounts,
        partners=tuple(partners),
        partner_accounts=partner_accounts,
        transitory_code=transitory_code,
        client_name=client_name,
        llm_client=llm_client,
        level=level,
    )
    pending = [
        PendingLine(
            index,
            transaction.transaction_id,
            transaction.description,
            transaction.amount_cents,
            keyword.missing_rule_kind(context, transaction.description, transaction.amount_cents),
        )
        for index, transaction in enumerate(transactions)
    ]
    try:
        suggestions = await keyword.suggest(context, pending)
        for layer in _LAYERS:
            pending = [line for line in pending if line.index not in suggestions]
            if not pending:
                break
            suggestions.update(await layer.suggest(context, pending))
        for line in pending:
            suggestions.setdefault(
                line.index,
                Suggestion(
                    line.transaction_id,
                    None,
                    SuggestionSource.NONE,
                    Confidence.LOW,
                    line.missing_rule_kind,
                ),
            )

        ordered = tuple(suggestions[index] for index in range(len(transactions)))
        if ordered:
            await lock_client(db, firm_id, client_id)
            await repository.replace_suggestions(db, firm, client, ordered, now)
            await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return ClassificationOutcome(
        ordered, context.sent_to_ai, llm_client is not None, context.ai_failed
    )


async def learn(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    description: str,
    account_code: str,
    member_id: str,
    origin: str,
    now: datetime,
) -> None:
    """Replace the active learned rule within the caller's review transaction."""
    pattern = normalize_pattern(description)
    if not pattern:
        return
    firm, client = UUID(firm_id), UUID(client_id)
    await lock_client(db, firm_id, client_id)
    await repository.replace_history(
        db, firm, client, pattern, account_code, UUID(member_id), origin, now
    )


async def current_suggestions(
    db: AsyncSession, firm_id: str, client_id: str, transaction_ids: Sequence[str]
) -> dict[str, Suggestion]:
    """Return only current suggestions within the client for the given transactions.

    Malformed ids, and a malformed firm or client, are ignored: the answer is empty for them,
    like the reads of `registry` for other modules.
    """
    firm, client = _uuid_or_none(firm_id), _uuid_or_none(client_id)
    if firm is None or client is None:
        return {}
    wanted = {
        parsed
        for tx_id in transaction_ids
        if (parsed := _uuid_or_none(tx_id)) is not None
    }
    return await repository.read_current(db, firm, client, wanted)


def _uuid_or_none(value: str) -> UUID | None:
    try:
        return UUID(value)
    except TypeError, ValueError, AttributeError:
        return None


async def set_client_suggestion(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transaction_ids: Sequence[str],
    account_code: str,
    now: datetime,
) -> None:
    """Make the client's answer the current suggestion of each line (PER-01, RF-PER-05).

    Source `cliente`, medium confidence; the previous suggestion is kept, not current. Runs
    inside the caller's transaction and never commits (PER-01, D4). It does not teach the
    history (D-N). An empty list writes nothing.
    """
    if not transaction_ids:
        return
    await lock_client(db, firm_id, client_id)
    await repository.replace_suggestions(
        db,
        UUID(firm_id),
        UUID(client_id),
        [
            Suggestion(
                transaction_id,
                account_code,
                SuggestionSource.CLIENT,
                Confidence.MEDIUM,
                None,
            )
            for transaction_id in transaction_ids
        ],
        now,
    )
