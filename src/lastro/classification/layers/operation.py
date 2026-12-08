"""Layer 6: rule by type of operation, source `regra`, medium confidence (plan 4.2).

A credit received by Pix or TED from an unknown counterparty gets the account of the rule
`receita` (CLA-04, D5). It runs after the history and the similar layers. A partner's money
or an own transfer never becomes income, even when its own layer had no account to use
(RF-CLA-02c, RF-CLA-02b): the same recognizers of `rules` skip those lines. A card machine
credit marked without its account is skipped too (D8).
"""

from collections.abc import Sequence

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import (
    is_own_transfer_line,
    is_partner_line,
    normalize_pattern,
)
from lastro.registry.contracts import RuleKind

_INCOME_PREFIXES = ("PIX RECEBIDO", "PIX RECEBIDA", "TED RECEBIDA")


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve received Pix and TED when the rule `receita` has an analytic account."""
    code = context.rule_accounts.get(RuleKind.INCOME)
    if code is None or code not in context.candidates:
        return {}
    resolved: dict[int, Suggestion] = {}
    for line in pending:
        if line.amount_cents <= 0 or not _is_received(line.description):
            continue
        if line.missing_rule_kind is RuleKind.CARD_MACHINE:
            continue
        if is_partner_line(line.description, context.partners) or is_own_transfer_line(
            line.description, context.client_name
        ):
            continue
        resolved[line.index] = Suggestion(
            line.transaction_id,
            code,
            SuggestionSource.RULE,
            Confidence.MEDIUM,
            line.missing_rule_kind,
        )
    return resolved


def _is_received(description: str) -> bool:
    pattern = normalize_pattern(description)
    return any(
        pattern == prefix or pattern.startswith(f"{prefix} ") for prefix in _INCOME_PREFIXES
    )
