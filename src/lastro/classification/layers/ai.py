"""Layer 7: the AI gateway, last resort, answering only with an account of the client's list."""

import logging
from collections.abc import Sequence
from functools import partial

from anyio import to_thread

from lastro.ai.contracts import CandidateAccount, ClientDescription
from lastro.ai.service import suggest_accounts
from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import normalize_pattern

# The logger keeps the name it had before the layers existed (plan 4.2).
logger = logging.getLogger("lastro.classification.service")

# Same mark the AI provider uses to drop transitory accounts by name (ai/provider.py).
_TRANSITORY_MARK = "TRANSITORI"


def _allowed_accounts(context: LayerContext) -> dict[str, CandidateAccount]:
    """Return a copy of the candidates without the client's transitory account.

    With `transitory_code` configured, only that code is removed. Without it, accounts
    whose normalized name holds the transitory mark are removed as a safety net.
    """
    if context.transitory_code is not None:
        return {
            code: account
            for code, account in context.candidates.items()
            if code != context.transitory_code
        }
    return {
        code: account
        for code, account in context.candidates.items()
        if _TRANSITORY_MARK not in normalize_pattern(account.name)
    }


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Send the pending lines to the AI and keep only answers among the candidates.

    Records `sent_to_ai` and `ai_failed` in the context. An AI failure resolves nothing and
    never reaches the caller: the other layers' suggestions must not be lost.
    """
    allowed = _allowed_accounts(context)
    if context.llm_client is None or not allowed or not pending:
        return {}
    context.sent_to_ai = len(pending)
    key = (context.firm_id, context.client_id)
    try:
        answers = await to_thread.run_sync(
            partial(
                suggest_accounts,
                [
                    ClientDescription(
                        context.firm_id,
                        context.client_id,
                        line.description,
                        line.amount_cents,
                    )
                    for line in pending
                ],
                llm_client=context.llm_client,
                accounts_by_client={key: tuple(allowed.values())},
                partners_by_client={key: context.partners},
                level=context.level,
            )
        )
    except Exception as error:  # noqa: BLE001 - an AI failure must not lose the other layers
        context.ai_failed = True
        logger.warning("AI classification failed (%s)", type(error).__name__)
        return {}

    resolved: dict[int, Suggestion] = {}
    for line, code in zip(pending, answers, strict=True):
        if code in allowed:
            resolved[line.index] = Suggestion(
                line.transaction_id,
                code,
                SuggestionSource.AI,
                Confidence.MEDIUM,
                line.missing_rule_kind,
            )
    return resolved
