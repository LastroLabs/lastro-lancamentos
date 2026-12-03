"""Contracts of the parsing module (LEI-01, version 0).

`read_ofx` turns the bytes of a bank statement into a `ParsedStatement`, or raises
`UnreadableStatementError` with a sentence the client understands. Money is an `int` in cents
(AGENTS.md, rule 8). The description never goes to a log (plan LEI-01, D2), so it stays out of
the `repr`.

Consumers: `uploads` (ENV-01) and `classification` (CLA-01). Changing a field needs an issue
`contrato:` (rule 11).
"""

from dataclasses import dataclass, field
from datetime import date


def _require_cents(value: object, name: str) -> None:
    """Money is an int in cents; float and bool are refused (same rule as IA-02)."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an int in cents, not {type(value).__name__}")


@dataclass(frozen=True, slots=True)
class ParsedTransaction:
    """One statement line, in the order of the file.

    Attributes:
        posted_on: day of the transaction (`DTPOSTED`).
        amount_cents: signed value in cents: credit positive, debit negative.
        description: `NAME` and `MEMO` joined, internal spaces collapsed; may be empty.
        external_id: bank identifier of the line (`FITID`), or None when absent.
    """

    posted_on: date
    amount_cents: int
    description: str = field(repr=False)
    external_id: str | None

    def __post_init__(self) -> None:
        """Refuse money that is not an int in cents."""
        _require_cents(self.amount_cents, "amount_cents")


@dataclass(frozen=True, slots=True)
class ParsedStatement:
    """One bank account statement read from a file.

    Attributes:
        bank_code: bank number in 3 digits (`BANKID`), or None when absent or not numeric.
        start_date: first day the file says it covers (`DTSTART`), or None.
        end_date: last day the file says it covers (`DTEND`), or None.
        closing_balance_cents: final balance (`LEDGERBAL/BALAMT`), informative only, or None.
        transactions: the lines, in the order of the file; never empty.
    """

    bank_code: str | None
    start_date: date | None
    end_date: date | None
    closing_balance_cents: int | None
    transactions: tuple[ParsedTransaction, ...]

    def __post_init__(self) -> None:
        """Refuse a closing balance that is not an int in cents."""
        if self.closing_balance_cents is not None:
            _require_cents(self.closing_balance_cents, "closing_balance_cents")


class UnreadableStatementError(Exception):
    """The file is not a statement we can read; `message` is the sentence for the user."""

    def __init__(self, message: str) -> None:
        """Keep the message to show the user (RF-AVI-02)."""
        super().__init__(message)
        self.message = message
