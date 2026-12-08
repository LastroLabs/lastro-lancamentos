"""Read the Santander monthly PJ statement, checking its current-account totals (LEI-03)."""

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date

from lastro.parsing.contracts import (
    ParsedStatement,
    ParsedTransaction,
    UnreadableStatementError,
)
from lastro.parsing.ofx import MSG_NO_TRANSACTIONS
from lastro.parsing.pdf_text import PDF_INCOMPLETE, PDF_UNKNOWN, extract_lines

BANK_CODE = "033"
_MODEL = "EXTRATO CONSOLIDADO INTELIGENTE"
_PJ = "Extrato_PJ_A4_Inteligente"
_MONTHS = {
    name: number
    for number, name in enumerate(
        (
            "janeiro",
            "fevereiro",
            "março",
            "abril",
            "maio",
            "junho",
            "julho",
            "agosto",
            "setembro",
            "outubro",
            "novembro",
            "dezembro",
        ),
        start=1,
    )
}
_PERIOD = re.compile(r"^([A-Za-zÀ-ÿ]+)/([0-9]{4})$", re.IGNORECASE)
_MONEY_TEXT = r"-?(?:R\$ ?)?(?:[0-9]{1,3}(?:\.[0-9]{3})*|[0-9]+),[0-9]{2}-?"
_MONEY = re.compile(
    r"^(?P<minus>-?)(?:R\$ ?)?(?P<whole>[0-9]{1,3}(?:\.[0-9]{3})*|[0-9]+),(?P<fraction>[0-9]{2})(?P<end>-?)$"
)
_SUMMARY_BALANCE = re.compile(
    rf"^\(=\) Saldo de Conta Corrente em [0-9]{{2}}/[0-9]{{2}} (?P<money>{_MONEY_TEXT})$",
    re.IGNORECASE,
)
_SUMMARY_CREDITS = re.compile(
    rf"^\(\+\) Total de Créditos (?P<money>{_MONEY_TEXT})$", re.IGNORECASE
)
_SUMMARY_DEBITS = re.compile(
    rf"^\(-\) Total de Débitos (?P<money>{_MONEY_TEXT})$", re.IGNORECASE
)
_SALDO = re.compile(
    rf"^SALDO EM [0-9]{{2}}/[0-9]{{2}} (?P<money>{_MONEY_TEXT})$", re.IGNORECASE
)
_ROW = re.compile(
    rf"^(?:(?P<day>[0-9]{{2}}/[0-9]{{2}}) )?(?P<body>.+?) "
    rf"(?P<amount>{_MONEY_TEXT}) (?P<balance>{_MONEY_TEXT})$"
)
_HAS_MONEY = re.compile(r"[0-9][0-9.]*,[0-9]{2}")
_DOCUMENT_LINE = re.compile(r"[0-9/.-]{5,}")


@dataclass(frozen=True, slots=True)
class _Summary:
    month: int
    year: int
    opening: int
    credits: int
    debits: int
    closing: int


def read_santander_pdf(data: bytes) -> ParsedStatement:
    """Read PJ movements only; refuse any broken balance or missing movement."""
    lines = [
        line.strip() for page in extract_lines(data) for line in page if line.strip()
    ]
    if _MODEL not in lines or not any(_PJ in line for line in lines):
        raise UnreadableStatementError(PDF_UNKNOWN)
    summary = _read_summary(lines)
    in_account = False
    opening: int | None = None
    final_balance: int | None = None
    balance: int | None = None
    day: date | None = None
    transactions: list[ParsedTransaction] = []
    credits = debits = 0

    for line in lines:
        if not in_account:
            if line == "Conta Corrente":
                in_account = True
            continue
        if line == "Conta Corrente" or _is_table_decoration(line):
            continue
        if saldo := _SALDO.fullmatch(line):
            value = _cents(saldo["money"])
            if opening is None:
                opening = balance = value
            else:
                final_balance = value
                break  # Later investment tables do not belong to the current account.
            continue
        if opening is None:
            if _HAS_MONEY.search(line):
                raise UnreadableStatementError(PDF_INCOMPLETE)
            continue

        row = _ROW.fullmatch(" ".join(line.split()))
        if row:
            if row["day"]:
                day = _movement_day(row["day"], summary)
            if day is None:
                raise UnreadableStatementError(PDF_INCOMPLETE)
            amount = _cents(row["amount"])
            printed_balance = _cents(row["balance"])
            description, separate_minus = _description(row["body"])
            if separate_minus:
                amount = -amount
            if not description or balance + amount != printed_balance:
                raise UnreadableStatementError(PDF_INCOMPLETE)
            transactions.append(ParsedTransaction(day, amount, description, None))
            credits += max(amount, 0)
            debits += max(-amount, 0)
            balance = printed_balance
        elif _HAS_MONEY.search(line):
            raise UnreadableStatementError(PDF_INCOMPLETE)
        elif transactions and not _DOCUMENT_LINE.fullmatch(line):
            previous = transactions[-1]
            transactions[-1] = ParsedTransaction(
                previous.posted_on,
                previous.amount_cents,
                f"{previous.description} {' '.join(line.split())}",
                None,
            )

    if opening is None or final_balance is None:
        raise UnreadableStatementError(PDF_INCOMPLETE)
    if not transactions:
        raise UnreadableStatementError(MSG_NO_TRANSACTIONS)
    if (
        opening != summary.opening
        or final_balance != summary.closing
        or balance != final_balance
        or credits != summary.credits
        or debits != summary.debits
    ):
        raise UnreadableStatementError(PDF_INCOMPLETE)

    first = date(summary.year, summary.month, 1)
    last = date(summary.year, summary.month, monthrange(summary.year, summary.month)[1])
    return ParsedStatement(BANK_CODE, first, last, final_balance, tuple(transactions))


def _read_summary(lines: list[str]) -> _Summary:
    """Read the printed month and the account totals in the summary."""
    period = next((match for line in lines if (match := _PERIOD.fullmatch(line))), None)
    if period is None or (month := _MONTHS.get(period[1].lower())) is None:
        raise UnreadableStatementError(PDF_UNKNOWN)
    balances = [match for line in lines if (match := _SUMMARY_BALANCE.fullmatch(line))]
    credits = next(
        (match for line in lines if (match := _SUMMARY_CREDITS.fullmatch(line))), None
    )
    debits = next(
        (match for line in lines if (match := _SUMMARY_DEBITS.fullmatch(line))), None
    )
    if len(balances) < 2 or credits is None or debits is None:
        raise UnreadableStatementError(PDF_UNKNOWN)
    return _Summary(
        month,
        int(period[2]),
        _cents(balances[0]["money"]),
        _cents(credits["money"]),
        _cents(debits["money"]),
        _cents(balances[-1]["money"]),
    )


def _movement_day(text: str, summary: _Summary) -> date:
    """The table prints day/month; only the statement month belongs to this file."""
    day, month = (int(part) for part in text.split("/"))
    if month != summary.month:
        raise UnreadableStatementError(PDF_INCOMPLETE)
    try:
        return date(summary.year, month, day)
    except ValueError:
        raise UnreadableStatementError(PDF_INCOMPLETE) from None


def _cents(text: str) -> int:
    """Convert Brazilian decimal text, including a trailing minus, without float."""
    match = _MONEY.fullmatch(text)
    if match is None or (match["minus"] and match["end"]):
        raise UnreadableStatementError(PDF_INCOMPLETE)
    value = int(match["whole"].replace(".", "")) * 100 + int(match["fraction"])
    return -value if match["minus"] or match["end"] else value


def _description(body: str) -> tuple[str, bool]:
    """Remove the document column; a lone dash means an empty document."""
    parts = body.split()
    if parts[-1] == "-":
        separate_minus = len(parts) > 2 and parts[-2].isdigit()
        parts.pop()
        if separate_minus:
            parts.pop()
        return " ".join(parts), separate_minus
    if len(parts) > 1 and re.fullmatch(r"[0-9]{4,}|[0-9/]+/[0-9/]+", parts[-1]):
        parts.pop()
    return " ".join(parts), False


def _is_table_decoration(line: str) -> bool:
    """Headers and footers can repeat across pages without ending the table."""
    return (
        line == _MODEL
        or line == "Movimentação"
        or line.startswith(("Data Descrição Nº Documento Movimento", "Pagina:"))
        or _PJ in line
        or bool(_PERIOD.fullmatch(line))
    )
