"""Normalize transaction descriptions and recognize keyword rules."""

import unicodedata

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
