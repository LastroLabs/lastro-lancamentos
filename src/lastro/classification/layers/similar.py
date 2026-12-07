"""Layer 5: descriptions similar to a learned one, source `parecidas`, medium confidence.

Plan 4.2 and 9.13, D15 and plan CLA-02 (D3, D5): compares each pending line with the client's
active learned rules by trigrams. Suggests the account of the single best rule when the
similarity reaches `THRESHOLD`. Patterns that start with a transfer prefix are left out on both
sides, because what follows the prefix is a counterparty's name. Only reads; logs nothing.
"""

from collections.abc import Sequence
from uuid import UUID

from lastro.classification import repository
from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.layers.base import LayerContext, PendingLine
from lastro.classification.rules import normalize_pattern
from lastro.classification.similarity import (
    THRESHOLD,
    has_transfer_prefix,
    trigram_similarity,
    trigrams,
)


def _comparable(pattern: str) -> bool:
    return bool(pattern) and not has_transfer_prefix(pattern)


async def suggest(
    context: LayerContext, pending: Sequence[PendingLine]
) -> dict[int, Suggestion]:
    """Resolve the lines whose most similar learned rule is unique in its account."""
    lines = [
        (line, pattern)
        for line in pending
        if _comparable(pattern := normalize_pattern(line.description))
    ]
    if not lines:
        return {}

    rules = [
        (trigrams(pattern), code)
        for pattern, code in await repository.active_history_rules(
            context.db, UUID(context.firm_id), UUID(context.client_id)
        )
        if _comparable(pattern) and code in context.candidates
    ]
    if not rules:
        return {}

    resolved: dict[int, Suggestion] = {}
    for line, pattern in lines:
        line_trigrams = trigrams(pattern)
        best = None
        best_codes: set[str] = set()
        for rule_trigrams, code in rules:
            score = trigram_similarity(line_trigrams, rule_trigrams)
            if best is None or score > best:
                best, best_codes = score, {code}
            elif score == best:
                best_codes.add(code)
        if best is not None and best >= THRESHOLD and len(best_codes) == 1:
            resolved[line.index] = Suggestion(
                line.transaction_id,
                best_codes.pop(),
                SuggestionSource.SIMILAR,
                Confidence.MEDIUM,
                line.missing_rule_kind,
            )
    return resolved
