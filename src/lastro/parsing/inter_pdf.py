"""Reader of the monthly PDF statement of Banco Inter (bank code "077"), LEI-02.

Private to the parsing module; use `parsing.service.read_statement`. Rules in
`docs/modulos/parsing.md` ("PDF do Inter").

The statement prints the date once per day (`5 de Outubro de 2026  Saldo do dia: R$ ...`); the
movement lines below it belong to that day, also after a page break. Each movement line has the
type and the text, the value (`-R$` for an outflow) and the balance after it. The reader proves
it read every line before it accepts the file (plan LEI-02, D3): the balance before + the value
= the printed balance, line by line in the order of the file, and the last balance = "Saldo
total". A line with `R$` that it does not understand is a refusal too, never skipped.

Money is read by text, never through `float` (AGENTS.md, rule 8). On a refusal the log carries
only the reason and how many movements were read (D6): nothing of the content.
"""

import logging
import re
from dataclasses import dataclass
from datetime import date

from lastro.parsing.contracts import (
    ParsedStatement,
    ParsedTransaction,
    UnreadableStatementError,
)
from lastro.parsing.ofx import MSG_NO_TRANSACTIONS
from lastro.parsing.pdf_text import PDF_INCOMPLETE, PDF_UNKNOWN, extract_lines

BANK_CODE = "077"

logger = logging.getLogger(__name__)

# `R$ 1.234,56`, `-R$ 15,00` (measured in a real statement) and `R$ -15,00`.
_MONEY_TEXT = r"-?R\$ ?-?[\d.]+,\d{2}"
_MONEY = re.compile(r"(-?)R\$ ?(-?)(\d{1,3}(?:\.\d{3})*|\d+),(\d{2})")
_MOVEMENT = re.compile(
    rf"^(?P<description>.*?\S)\s+(?P<amount>{_MONEY_TEXT})\s+(?P<balance>{_MONEY_TEXT})$"
)
_DAY = re.compile(r"^(\d{1,2}) de ([^\W\d_]+) de (\d{4})(?!\S)")
_PERIOD = re.compile(r"Período:\s*(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})")
_TOTAL_LABEL = "Saldo total"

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

# Reasons of a refusal, the only thing the log says besides the count (D6).
_CHAIN = "cadeia"
_TOTAL = "saldo_total"
_UNKNOWN_LINE = "linha_desconhecida"
_NO_DAY = "sem_dia"
_NO_PERIOD = "sem_periodo"
_NO_TOTAL = "sem_saldo_total"
_NO_MOVEMENTS = "sem_movimentacoes"


@dataclass(frozen=True, slots=True)
class _Header:
    """Period and "Saldo total" of the statement, and the line that carries the total."""

    start_date: date
    end_date: date
    closing_balance_cents: int
    total_line: int


def read_inter_pdf(data: bytes) -> ParsedStatement:
    """Read an Inter statement in PDF; the text comes from `pdf_text.extract_lines(data)`.

    Args:
        data: bytes of the PDF, as received (BOM and leading spaces allowed).

    Returns:
        The statement: bank "077", the period, "Saldo total" as the closing balance and the
        movements in the order of the file, without `external_id`.

    Raises:
        UnreadableStatementError: `PDF_UNKNOWN` without "Período" or "Saldo total";
            `MSG_NO_TRANSACTIONS` without movements; `PDF_INCOMPLETE` when the balance chain
            or "Saldo total" does not close, or a line with `R$` is not understood.
    """
    lines = [line.strip() for page in extract_lines(data) for line in page]
    header = _header(lines)

    transactions: list[ParsedTransaction] = []
    balance: int | None = None
    day: date | None = None
    for index, line in enumerate(lines):
        if index == header.total_line:
            continue
        if day_match := _DAY.match(line):
            day = _day(day_match)
            if day is None:
                raise _refusal(PDF_INCOMPLETE, _UNKNOWN_LINE, len(transactions))
            continue
        if "R$" not in line:
            continue  # titles, header of the page, footer
        movement = _MOVEMENT.match(line)
        if movement is None or "R$" in movement["description"]:
            raise _refusal(PDF_INCOMPLETE, _UNKNOWN_LINE, len(transactions))
        if day is None:
            raise _refusal(PDF_INCOMPLETE, _NO_DAY, len(transactions))
        amount = _cents(movement["amount"])
        line_balance = _cents(movement["balance"])
        if amount is None or line_balance is None:
            raise _refusal(PDF_INCOMPLETE, _UNKNOWN_LINE, len(transactions))
        # The first line has no balance before it: it is derived, so it cannot be checked.
        if balance is None:
            balance = line_balance - amount
        if balance + amount != line_balance:
            raise _refusal(PDF_INCOMPLETE, _CHAIN, len(transactions))
        balance = line_balance
        transactions.append(
            ParsedTransaction(
                posted_on=day,
                amount_cents=amount,
                description=" ".join(movement["description"].split()),
                external_id=None,
            )
        )

    if not transactions:
        raise _refusal(MSG_NO_TRANSACTIONS, _NO_MOVEMENTS, 0)
    if balance != header.closing_balance_cents:
        raise _refusal(PDF_INCOMPLETE, _TOTAL, len(transactions))

    return ParsedStatement(
        bank_code=BANK_CODE,
        start_date=header.start_date,
        end_date=header.end_date,
        closing_balance_cents=header.closing_balance_cents,
        transactions=tuple(transactions),
    )


def _header(lines: list[str]) -> _Header:
    """Period and "Saldo total": without them it is not the layout this reader knows.

    "Saldo total" is the first of the three values on the line below the labels (total,
    available, blocked), as in the real statement (plan LEI-02, §4).
    """
    period = next((found for line in lines if (found := _PERIOD.search(line))), None)
    start_date = _date(period[1]) if period else None
    end_date = _date(period[2]) if period else None
    if start_date is None or end_date is None:
        raise _refusal(PDF_UNKNOWN, _NO_PERIOD, 0)

    label = next(
        (
            index
            for index, line in enumerate(lines)
            if _TOTAL_LABEL in line and "R$" not in line
        ),
        len(lines),
    )
    values_line = label + 1
    values = (
        re.findall(_MONEY_TEXT, lines[values_line]) if values_line < len(lines) else []
    )
    total = _cents(values[0]) if values else None
    if total is None:
        raise _refusal(PDF_UNKNOWN, _NO_TOTAL, 0)
    return _Header(start_date, end_date, total, values_line)


def _day(match: re.Match[str]) -> date | None:
    """`5 de Outubro de 2026` → 2026-10-05; month in Portuguese, any case; None if impossible."""
    month = _MONTHS.get(match[2].lower())
    if month is None:
        return None
    try:
        return date(int(match[3]), month, int(match[1]))
    except ValueError:
        return None


def _date(text: str) -> date | None:
    """`31/10/2026` → 2026-10-31; None if impossible."""
    day, month, year = (int(part) for part in text.split("/"))
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _cents(text: str) -> int | None:
    """`R$ 1.234,56` → 123456 and `-R$ 15,00` → -1500, by text; None if not money."""
    match = _MONEY.fullmatch(text)
    if match is None or (match[1] and match[2]):
        return None
    cents = int(match[3].replace(".", "")) * 100 + int(match[4])
    return -cents if match[1] or match[2] else cents


def _refusal(message: str, reason: str, read: int) -> UnreadableStatementError:
    """Log the reason and the count only (D6), and build the refusal for the user."""
    logger.info("PDF do Inter recusado: motivo %s; linhas lidas: %d", reason, read)
    return UnreadableStatementError(message)
