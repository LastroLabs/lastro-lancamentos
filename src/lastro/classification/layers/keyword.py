"""Layer 1: keyword rules (tariff, tax, IOF, investment) with the client's configured account."""

from collections.abc import Sequence

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import match_rule_kind
from lastro.registry.contracts import RuleKind


def missing_rule_kind(context: LayerContext, description: str) -> RuleKind | None:
    """Keyword rule the description matches but whose account the client cannot use.

    The line then passes to the next layers marked with the kind (CLA-01, c3).
    """
    kind = match_rule_kind(description)
    if kind is None or _rule_code(context, kind) is not None:
        return None
    return kind


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve the lines whose keyword rule has an analytic account of the current chart."""
    resolved: dict[int, Suggestion] = {}
    for line in pending:
        kind = match_rule_kind(line.description)
        code = None if kind is None else _rule_code(context, kind)
        if code is not None:
            resolved[line.index] = Suggestion(
                line.transaction_id, code, SuggestionSource.RULE, Confidence.HIGH, None
            )
    return resolved


def _rule_code(context: LayerContext, kind: RuleKind) -> str | None:
    code = context.rule_accounts.get(kind)
    return code if code is not None and code in context.candidates else None
