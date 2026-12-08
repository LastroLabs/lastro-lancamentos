"""Trigram similarity between normalized patterns (D15, plan CLA-02 D1, D2 and D4).

Pure: no database and no log. Trigrams follow `pg_trgm`, computed here, without the extension:
each word gets two spaces before and one after, the trigrams form a set, and the similarity is
the Jaccard index (common ÷ distinct of both). Exact fractions, never float (D1).
"""

from fractions import Fraction

from lastro.classification.rules import TRANSFER_PREFIXES

THRESHOLD = Fraction(3, 5)


def trigrams(pattern: str) -> frozenset[str]:
    """Return the set of trigrams of a normalized pattern, as `pg_trgm` builds them."""
    found: set[str] = set()
    for word in pattern.split():
        padded = f"  {word} "
        found.update(padded[start : start + 3] for start in range(len(padded) - 2))
    return frozenset(found)


def trigram_similarity(left: frozenset[str], right: frozenset[str]) -> Fraction:
    """Jaccard index of two trigram sets; `0` when both are empty."""
    union = left | right
    if not union:
        return Fraction(0)
    return Fraction(len(left & right), len(union))


def similarity(a: str, b: str) -> Fraction:
    """Similarity of two normalized patterns, from `0` to `1`."""
    return trigram_similarity(trigrams(a), trigrams(b))


def has_transfer_prefix(pattern: str) -> bool:
    """Whether the normalized pattern starts with a transfer prefix (D4, like `questions`)."""
    return pattern.startswith(TRANSFER_PREFIXES)
