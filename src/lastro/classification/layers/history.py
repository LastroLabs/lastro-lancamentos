"""Layer 4: the account the accountant taught for the same normalized description."""

from collections.abc import Sequence
from uuid import UUID

from lastro.classification import repository
from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import normalize_pattern


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve the lines whose pattern has an active learned rule with a current account."""
    patterns = {line.index: normalize_pattern(line.description) for line in pending}
    history = await repository.active_history(
        context.db,
        UUID(context.firm_id),
        UUID(context.client_id),
        {pattern for pattern in patterns.values() if pattern},
    )
    resolved: dict[int, Suggestion] = {}
    for line in pending:
        code = history.get(patterns[line.index])
        if code is not None and code in context.candidates:
            resolved[line.index] = Suggestion(
                line.transaction_id,
                code,
                SuggestionSource.HISTORY,
                Confidence.HIGH,
                line.missing_rule_kind,
            )
    return resolved
