"""Classify transactions using keyword rules, client history, then the AI gateway."""

import logging
from collections.abc import Mapping, Sequence
from datetime import datetime
from functools import partial
from uuid import UUID

from anyio import to_thread
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.ai.contracts import (
    CandidateAccount,
    ClientDescription,
    LLMClient,
    NameProtectionLevel,
)
from lastro.ai.service import suggest_accounts
from lastro.classification import repository
from lastro.classification.contracts import (
    ClassificationOutcome,
    Confidence,
    Suggestion,
    SuggestionSource,
    TransactionToClassify,
)
from lastro.classification.rules import match_rule_kind, normalize_pattern
from lastro.registry.contracts import LedgerAccountSummary, RuleKind
from lastro.registry.service import lock_client

logger = logging.getLogger(__name__)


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
) -> ClassificationOutcome:
    """Classify the client's stored transactions and commit the current suggestions."""
    firm, client = UUID(firm_id), UUID(client_id)
    candidates = {
        account.classification: CandidateAccount(account.classification, account.name)
        for account in accounts
        if account.kind == "A"
    }
    suggestions: dict[int, Suggestion] = {}
    missing_rules: dict[int, RuleKind] = {}
    patterns: dict[int, str] = {}
    for index, transaction in enumerate(transactions):
        kind = match_rule_kind(transaction.description)
        if kind is not None:
            code = rule_accounts.get(kind)
            if code is not None and code in candidates:
                suggestions[index] = Suggestion(
                    transaction.transaction_id,
                    code,
                    SuggestionSource.RULE,
                    Confidence.HIGH,
                    None,
                )
                continue
            missing_rules[index] = kind
        patterns[index] = normalize_pattern(transaction.description)

    try:
        history = await repository.active_history(
            db, firm, client, {pattern for pattern in patterns.values() if pattern}
        )
        for index, pattern in patterns.items():
            code = history.get(pattern)
            if code is not None and code in candidates:
                suggestions[index] = Suggestion(
                    transactions[index].transaction_id,
                    code,
                    SuggestionSource.HISTORY,
                    Confidence.HIGH,
                    missing_rules.get(index),
                )

        # Similar-description matching belongs to CLA-02.
        pending = [index for index in patterns if index not in suggestions]
        sent_to_ai = 0
        ai_failed = False
        answers: list[str | None] = [None] * len(pending)
        if llm_client is not None and candidates and pending:
            sent_to_ai = len(pending)
            try:
                answers = await to_thread.run_sync(
                    partial(
                        suggest_accounts,
                        [
                            ClientDescription(
                                firm_id,
                                client_id,
                                transactions[index].description,
                                transactions[index].amount_cents,
                            )
                            for index in pending
                        ],
                        llm_client=llm_client,
                        accounts_by_client={
                            (firm_id, client_id): tuple(candidates.values())
                        },
                        partners_by_client={(firm_id, client_id): partners},
                        level=level,
                    )
                )
            except Exception as error:  # noqa: BLE001 - an AI failure must not lose the other layers
                ai_failed = True
                logger.warning("AI classification failed (%s)", type(error).__name__)

        for index, code in zip(pending, answers, strict=True):
            if code not in candidates:
                code = None
            suggestions[index] = Suggestion(
                transactions[index].transaction_id,
                code,
                SuggestionSource.AI if code is not None else SuggestionSource.NONE,
                Confidence.MEDIUM if code is not None else Confidence.LOW,
                missing_rules.get(index),
            )

        ordered = tuple(suggestions[index] for index in range(len(transactions)))
        if ordered:
            await lock_client(db, firm_id, client_id)
            await repository.replace_suggestions(db, firm, client, ordered, now)
            await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return ClassificationOutcome(ordered, sent_to_ai, llm_client is not None, ai_failed)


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
