"""Layer 3: transfer between the client's own accounts, source `regra`, high confidence (plan 4.2).

Recognized by text (D-R, CLA-04 D4): `TRANSFERENCIA ENTRE CONTAS`, or the client's own name
as the counterparty (`rules.is_own_transfer_line`). Account of the rule `transferencia`;
without it the line goes on.
"""

from collections.abc import Sequence

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import is_own_transfer_line
from lastro.registry.contracts import RuleKind


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve own transfers when the rule `transferencia` has an analytic account."""
    code = context.rule_accounts.get(RuleKind.OWN_TRANSFER)
    if code is None or code not in context.candidates:
        return {}
    return {
        line.index: Suggestion(
            line.transaction_id,
            code,
            SuggestionSource.RULE,
            Confidence.HIGH,
            line.missing_rule_kind,
        )
        for line in pending
        if is_own_transfer_line(line.description, context.client_name)
    }
