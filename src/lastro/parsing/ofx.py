"""OFX 1.x reader (LEI-01), private to the parsing module; use `parsing.service.read_ofx`.

OFX 1.x is SGML: aggregates (`<STMTTRN>`) have a closing tag, leaves (`<TRNAMT>-10.00`) do
not, and the value runs to the next tag or the end of the line. The reader walks the tags once,
keeps the line of each one for the error messages, and never converts money through `float`
(AGENTS.md, rule 8). Closed leaves (`<MEMO>x</MEMO>`, as in OFX 2.x) are read the same way.

Nothing here logs: the error messages carry a line number, never the content of the file.
"""

import re
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import date

from lastro.parsing.contracts import (
    ParsedStatement,
    ParsedTransaction,
    UnreadableStatementError,
)

MSG_PDF = "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."
MSG_NOT_OFX = (
    "Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato "
    "OFX e envie de novo."
)
MSG_NO_TRANSACTIONS = (
    "O arquivo não tem movimentações. Confira se exportou o período certo."
)
MSG_TWO_ACCOUNTS = (
    "O arquivo tem mais de uma conta. Exporte o extrato de uma conta por vez."
)
MSG_BAD_AMOUNT = (
    "O arquivo tem um valor que não conseguimos ler (linha {line}). "
    "Exporte o extrato de novo."
)
MSG_BAD_DATE = (
    "O arquivo tem uma data que não conseguimos ler (linha {line}). "
    "Exporte o extrato de novo."
)

_UTF8_BOM = b"\xef\xbb\xbf"
_OFX_START = re.compile(rb"<OFX>", re.IGNORECASE)
_OFX_MARK = re.compile(r"OFXHEADER|<OFX>", re.IGNORECASE)
_HEADER_FIELD = re.compile(
    r"^\s*([A-Z]+)\s*:\s*(\S*)\s*$", re.IGNORECASE | re.MULTILINE
)
_TAG = re.compile(r"<(/?)([A-Za-z0-9.]+)>([^<\r\n]*)")
# Sign, integer part, and up to two decimals after a dot or a comma: no thousands separator.
_AMOUNT = re.compile(r"([+-]?)(\d+)(?:[.,](\d{1,2}))?")
_DATE_DIGITS = 8
_BANK_CODE_LENGTH = 3


@dataclass(frozen=True, slots=True)
class _Value:
    """Text of a leaf tag and the 1-based line where the tag is."""

    text: str
    line: int


@dataclass(slots=True)
class _Lines:
    """1-based line of a position of the decoded text."""

    breaks: list[int]

    @classmethod
    def of(cls, text: str) -> _Lines:
        return cls([index for index, char in enumerate(text) if char == "\n"])

    def at(self, position: int) -> int:
        return bisect_right(self.breaks, position - 1) + 1


@dataclass(slots=True)
class _Walk:
    """What the tag walk collects for one statement."""

    statements: int = 0
    card_statement: bool = False
    statement: dict[str, _Value] = field(default_factory=dict)
    transactions: list[tuple[int, dict[str, _Value]]] = field(default_factory=list)


def read(data: bytes) -> ParsedStatement:
    """Read the bytes of an OFX 1.x statement (rules in `docs/modulos/parsing.md`).

    Raises:
        UnreadableStatementError: PDF, not an OFX, no transactions, more than one account,
            or an amount or a date that cannot be read.
    """
    if _is_pdf(data):
        raise UnreadableStatementError(MSG_PDF)
    text = _decode(data)
    if not text.strip() or not _OFX_MARK.search(text):
        raise UnreadableStatementError(MSG_NOT_OFX)

    walk = _walk(text)
    if walk.card_statement or walk.statements == 0:
        raise UnreadableStatementError(MSG_NOT_OFX)
    if walk.statements > 1:
        raise UnreadableStatementError(MSG_TWO_ACCOUNTS)
    if not walk.transactions:
        raise UnreadableStatementError(MSG_NO_TRANSACTIONS)

    head = walk.statement
    return ParsedStatement(
        bank_code=_bank_code(head.get("BANKID")),
        start_date=_optional_date(head.get("DTSTART")),
        end_date=_optional_date(head.get("DTEND")),
        closing_balance_cents=_closing_balance(head.get("BALAMT")),
        transactions=tuple(
            _transaction(line, leaves) for line, leaves in walk.transactions
        ),
    )


# ---------------------------------------------------------------------------
# Format and encoding
# ---------------------------------------------------------------------------


def _is_pdf(data: bytes) -> bool:
    return data.removeprefix(_UTF8_BOM).lstrip().startswith(b"%PDF")


def _decode(data: bytes) -> str:
    """Decode the whole file once, by the encoding the header declares (c4).

    `CHARSET:1252` means cp1252; `ENCODING:UTF-8` means UTF-8; with neither, UTF-8 is tried
    first and cp1252 is the fallback. A byte cp1252 does not define becomes U+FFFD.
    """
    start = _OFX_START.search(data)
    header = data[: start.start() if start else len(data)].decode("latin-1")
    fields = {
        name.upper(): value.upper() for name, value in _HEADER_FIELD.findall(header)
    }
    # CHARSET:1252 wins; ENCODING:UTF-8 or no declaration both start with UTF-8.
    candidates = ("cp1252",) if fields.get("CHARSET") == "1252" else ("utf-8", "cp1252")
    for encoding in candidates:
        try:
            return data.decode(encoding).removeprefix("﻿")
        except UnicodeDecodeError:
            continue
    return data.decode("cp1252", errors="replace").removeprefix("﻿")


# ---------------------------------------------------------------------------
# Tag walk
# ---------------------------------------------------------------------------


def _walk(text: str) -> _Walk:
    """Walk the tags once; aggregates go to a stack, leaves to the open record."""
    lines = _Lines.of(text)
    walk = _Walk()
    stack: list[str] = []
    current: dict[str, _Value] | None = None
    current_line = 0

    for match in _TAG.finditer(text):
        closing, name, raw = (
            match.group(1) == "/",
            match.group(2).upper(),
            match.group(3),
        )
        value = raw.strip()
        line = lines.at(match.start())

        if closing:
            if name == "STMTTRN" and current is not None:
                walk.transactions.append((current_line, current))
                current = None
            if name in stack:
                while stack and stack.pop() != name:
                    pass
            continue

        if name == "STMTRS":
            walk.statements += 1
        elif name == "CCSTMTRS":
            walk.card_statement = True
        elif name == "STMTTRN":
            if current is not None:  # a bank that never closes the record
                walk.transactions.append((current_line, current))
            current, current_line = {}, line

        if not value:
            stack.append(name)
            continue

        leaf = _Value(value, line)
        if current is not None:
            current.setdefault(name, leaf)
        elif _is_statement_leaf(name, stack):
            walk.statement.setdefault(name, leaf)

    if current is not None:
        walk.transactions.append((current_line, current))
    return walk


def _is_statement_leaf(name: str, stack: list[str]) -> bool:
    """Bank, period and the closing balance (`BALAMT` of `LEDGERBAL`, not of `AVAILBAL`)."""
    if name in {"BANKID", "DTSTART", "DTEND"}:
        return True
    return name == "BALAMT" and "LEDGERBAL" in stack


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------


def _transaction(line: int, leaves: dict[str, _Value]) -> ParsedTransaction:
    posted = leaves.get("DTPOSTED")
    amount = leaves.get("TRNAMT")
    fitid = leaves.get("FITID")
    return ParsedTransaction(
        posted_on=_date(posted or _Value("", line)),
        amount_cents=_cents(amount or _Value("", line)),
        description=_description(leaves.get("NAME"), leaves.get("MEMO")),
        external_id=fitid.text if fitid else None,
    )


def _cents(value: _Value) -> int:
    """`-611,63` → -61163 and `0.1` → 10, by text (c2); anything else is refused."""
    match = _AMOUNT.fullmatch(value.text)
    if match is None:
        raise UnreadableStatementError(MSG_BAD_AMOUNT.format(line=value.line))
    sign, units, decimals = match.groups()
    cents = int(units) * 100 + int((decimals or "0").ljust(2, "0"))
    return -cents if sign == "-" else cents


def _closing_balance(value: _Value | None) -> int | None:
    """Informative only (D-G): missing or unreadable becomes None, never a refusal."""
    if value is None:
        return None
    try:
        return _cents(value)
    except UnreadableStatementError:
        return None


def _date(value: _Value) -> date:
    """The first 8 characters as YYYYMMDD, with or without time and zone (c3)."""
    digits = value.text[:_DATE_DIGITS]
    if len(digits) != _DATE_DIGITS or not digits.isascii() or not digits.isdigit():
        raise UnreadableStatementError(MSG_BAD_DATE.format(line=value.line))
    try:
        return date(int(digits[:4]), int(digits[4:6]), int(digits[6:]))
    except ValueError as error:
        raise UnreadableStatementError(MSG_BAD_DATE.format(line=value.line)) from error


def _optional_date(value: _Value | None) -> date | None:
    return None if value is None else _date(value)


def _description(name: _Value | None, memo: _Value | None) -> str:
    """`NAME MEMO`, only one of them when they are equal, spaces collapsed (c6)."""
    parts = [" ".join(part.text.split()) for part in (name, memo) if part is not None]
    if len(parts) == 2 and parts[0] == parts[1]:
        parts = parts[:1]
    return " ".join(part for part in parts if part)


def _bank_code(value: _Value | None) -> str | None:
    """`1` and `0001` → `001`; absent, not numeric or longer than 3 digits → None (c7)."""
    if value is None or not value.text.isascii() or not value.text.isdigit():
        return None
    significant = value.text.lstrip("0")
    if not significant or len(significant) > _BANK_CODE_LENGTH:
        return None
    return significant.zfill(_BANK_CODE_LENGTH)
