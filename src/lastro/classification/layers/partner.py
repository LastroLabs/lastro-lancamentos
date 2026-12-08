"""Layer 2: money the partners put in or took out, source `regra`, high confidence (plan 4.2).

The counterparty of a transfer is an active partner (`rules.is_partner_line`, CLA-04 D3):
a credit gets the partners' inflow account, a debit the outflow account. Without the account
of the direction the line goes on (RF-CLA-02c).
"""

from collections.abc import Sequence

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import is_partner_line


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve the partners' lines whose direction has an analytic account of the current chart."""
    accounts = context.partner_accounts
    if accounts is None or not context.partners:
        return {}
    resolved: dict[int, Suggestion] = {}
    for line in pending:
        if line.amount_cents == 0:
            continue
        code = accounts.inflow_code if line.amount_cents > 0 else accounts.outflow_code
        if code is None or code not in context.candidates:
            continue
        if is_partner_line(line.description, context.partners):
            resolved[line.index] = Suggestion(
                line.transaction_id,
                code,
                SuggestionSource.RULE,
                Confidence.HIGH,
                line.missing_rule_kind,
            )
    return resolved
