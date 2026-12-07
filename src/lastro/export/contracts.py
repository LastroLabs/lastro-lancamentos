"""Public contracts of the export of a client's month (NUC-06, plan 6; version 0).

Immutable data exchanged between `export.service` and its consumers (`api/`, ENV-06, WEB-08).
Money in cents. The firm id is never part of them.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal


@dataclass(frozen=True, slots=True)
class ExportSummary:
    """One export already generated, without the file (I-10: the file never changes).

    Attributes:
        export_id: id of the export.
        month: month of the export (day 1).
        format: `planilha_dominio` or `txt_dominio`.
        filename: name of the file the accountant downloads.
        lines: number of journal lines in the file.
        transitory_lines: how many of them went to the transitory account.
        inflow_cents: sum of the money in, in cents.
        outflow_cents: sum of the money out, in cents (positive).
        sha256: hash of the file, 64 lowercase hex digits.
        generated_at: when it was generated.
        generated_by_name: name of the member who generated it, or `""` if unknown.
    """

    export_id: str
    month: date
    format: Literal["planilha_dominio", "txt_dominio"]
    filename: str
    lines: int
    transitory_lines: int
    inflow_cents: int
    outflow_cents: int
    sha256: str
    generated_at: datetime
    generated_by_name: str


@dataclass(frozen=True, slots=True)
class BankAccountLedger:
    """A bank account of the client and its ledger account in the current chart (D5)."""

    account_id: str
    nickname: str
    ledger_code: str | None


@dataclass(frozen=True, slots=True)
class ExportReadiness:
    """Whether the month can be exported, and what is missing (EXP-01 fills it).

    Attributes:
        ready: nothing is missing.
        to_review: transactions still waiting for the accountant's review.
        missing: plain-Portuguese descriptions of what is missing.
        bank_accounts: every bank account of the client, with its ledger account or `None`.
    """

    ready: bool
    to_review: int
    missing: tuple[str, ...]
    bank_accounts: tuple[BankAccountLedger, ...]


@dataclass(frozen=True, slots=True)
class ExportFile:
    """Immutable exported file bytes and metadata for download (EXP-01, I-10)."""

    filename: str
    content: bytes
    sha256: str


class ExportNotReadyError(Exception):
    """The month has blocking readiness issues and cannot be exported (409)."""

    def __init__(self, missing: tuple[str, ...]) -> None:
        message = " ".join(missing)
        super().__init__(message)
        self.missing = missing
        self.message = message


class ExportNotFoundError(Exception):
    """Malformed, missing or cross-client export id: same 404 body as missing client (P-01)."""
