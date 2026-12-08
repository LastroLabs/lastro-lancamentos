"""Normalize transaction descriptions and recognize keyword rules."""

import unicodedata
from collections.abc import Sequence

from lastro.registry.contracts import RuleKind

_TAX_KEYWORDS = frozenset({"DARF", "GPS", "FGTS"})
_DAS_CONTEXT = frozenset({"PAGTO", "PAGAMENTO", "PGTO", "DEB", "SIMPLES", "MEI"})
_INVESTMENT_KEYWORDS = frozenset({"APLICACAO", "RESGATE"})
_BANK_FEE_KEYWORDS = frozenset({"TARIFA", "TAR"})
# Card acquirers (RF-MAQ-01, plan 9.16). `VENDA CARTAO` and `ANTECIPACAO` stay out: they would
# catch the `VENDA CARTAO LOTE nn` of the fixtures (CLA-01, c3).
_CARD_MACHINE_KEYWORDS = frozenset(
    {"CIELO", "STONE", "GETNET", "REDE", "PAGBANK", "PAGSEGURO", "MERCADOPAGO", "SUMUP",
     "SAFRAPAY"}
)

# Transfers to a counterparty: what follows the prefix is the counterparty's name (plan 9.13,
# plus the types of `leitores_pdf.md` §6.3; plan NUC-06, section 5). Already in the form of
# `normalize_pattern`, the longer first, so `PIX ENVIADO DEVOLVIDO` is not read as `PIX ENVIADO`.
TRANSFER_PREFIXES: tuple[str, ...] = tuple(
    sorted(
        (
            "PIX RECEBIDO",
            "PIX RECEBIDA",
            "PIX ENVIADO",
            "PIX ENVIADO DEVOLVIDO",
            "PIX TRANSF",
            "TED RECEBIDA",
            "TED ENVIADA",
            "DOC RECEBIDO",
            "DOC ENVIADO",
            "TRANSFERENCIA RECEBIDA",
            "TRANSFERENCIA ENVIADA",
            "TRANSF RECEBIDA",
            "TRANSF ENVIADA",
            "COMPRA NO DEBITO",
            "PAGAMENTO DE BOLETO OUTROS BANCOS",
            "PAGAMENTO DE BOLETO",
            "TRANSFERENCIA ENTRE CONTAS",
            "TRANSF VALOR P CONTA DIF TITULAR",
        ),
        key=len,
        reverse=True,
    )
)


def normalize_pattern(description: str) -> str:
    """Return the normalized pattern used by the keyword and history layers."""
    decomposed = unicodedata.normalize("NFKD", description.upper())
    letters = "".join(
        character if character.isalpha() else " "
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return " ".join(letters.split())


def match_rule_kind(description: str, amount_cents: int | None = None) -> RuleKind | None:
    """Return the highest-priority rule kind matching a whole word.

    Order: IOF, tax, card machine, investment, bank fee (CLA-04, D2). The card machine needs
    a credit (`amount_cents > 0`); without the amount it never matches (D1).
    """
    pattern = normalize_pattern(description)
    words = set(pattern.split())
    if "IOF" in words:
        return RuleKind.IOF
    if words & _TAX_KEYWORDS or ("DAS" in words and words & _DAS_CONTEXT):
        return RuleKind.TAX
    if amount_cents is not None and amount_cents > 0 and (
        words & _CARD_MACHINE_KEYWORDS or " MERCADO PAGO " in f" {pattern} "
    ):
        return RuleKind.CARD_MACHINE
    if words & _INVESTMENT_KEYWORDS:
        return RuleKind.INVESTMENT
    if words & _BANK_FEE_KEYWORDS:
        return RuleKind.BANK_FEE
    return None


# Own transfer by text (D-R, CLA-04 D4).
_OWN_TRANSFER_PHRASE = "TRANSFERENCIA ENTRE CONTAS"


def name_matches(name: str, description: str) -> bool:
    """Whether a person's or company's name appears in the description (CLA-04, D3).

    Both go through `normalize_pattern` (digits drop out). The name matches when its words
    appear in sequence anywhere, or when the description ends with its first k complete words
    (k >= 2), optionally followed by the beginning of the next word: the bank cut the name.
    """
    name_words = normalize_pattern(name).split()
    words = normalize_pattern(description).split()
    if not name_words or not words:
        return False
    size = len(name_words)
    if any(words[start : start + size] == name_words for start in range(len(words) - size + 1)):
        return True
    for complete in range(2, size):
        tail = words[len(words) - complete :]
        if len(words) >= complete and tail == name_words[:complete]:
            return True
        cut = words[len(words) - complete - 1 :]
        if (
            len(words) > complete
            and cut[:-1] == name_words[:complete]
            and name_words[complete].startswith(cut[-1])
        ):
            return True
    return False


def is_partner_line(description: str, partners: Sequence[str]) -> bool:
    """Whether the counterparty of a transfer is one of the partners (CLA-04, D3 and answer 2).

    Only after a prefix of `TRANSFER_PREFIXES`: a name elsewhere (`PRO LABORE SOCIO …`) is not
    the counterparty.
    """
    rest = _counterparty(normalize_pattern(description))
    return bool(rest) and any(name_matches(partner, rest) for partner in partners)


def is_own_transfer_line(description: str, client_name: str) -> bool:
    """Whether the line moves money between the client's own accounts, by text (D-R, D4)."""
    pattern = normalize_pattern(description)
    if f" {_OWN_TRANSFER_PHRASE} " in f" {pattern} ":
        return True
    return bool(client_name) and name_matches(client_name, pattern)


def _counterparty(pattern: str) -> str | None:
    """What follows the first transfer prefix of a normalized pattern, or `None`."""
    for prefix in TRANSFER_PREFIXES:
        if pattern == prefix or pattern.startswith(f"{prefix} "):
            return pattern[len(prefix) :].strip()
    return None
