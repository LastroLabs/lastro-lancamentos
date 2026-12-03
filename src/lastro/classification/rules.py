"""Normalize transaction descriptions and recognize keyword rules."""

import unicodedata

from lastro.registry.contracts import RuleKind

_TAX_KEYWORDS = frozenset({"DARF", "GPS", "FGTS"})
_DAS_CONTEXT = frozenset({"PAGTO", "PAGAMENTO", "PGTO", "DEB", "SIMPLES", "MEI"})
_INVESTMENT_KEYWORDS = frozenset({"APLICACAO", "RESGATE"})
_BANK_FEE_KEYWORDS = frozenset({"TARIFA", "TAR"})


def normalize_pattern(description: str) -> str:
    """Return the normalized pattern used by the keyword and history layers."""
    decomposed = unicodedata.normalize("NFKD", description.upper())
    letters = "".join(
        character if character.isalpha() else " "
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return " ".join(letters.split())


def match_rule_kind(description: str) -> RuleKind | None:
    """Return the highest-priority rule kind matching a whole word."""
    words = set(normalize_pattern(description).split())
    if "IOF" in words:
        return RuleKind.IOF
    if words & _TAX_KEYWORDS or ("DAS" in words and words & _DAS_CONTEXT):
        return RuleKind.TAX
    if words & _INVESTMENT_KEYWORDS:
        return RuleKind.INVESTMENT
    if words & _BANK_FEE_KEYWORDS:
        return RuleKind.BANK_FEE
    return None
