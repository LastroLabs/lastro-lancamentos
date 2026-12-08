"""Public contracts for receiving and reading uploaded statements (ENV-01)."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum


class UploadOrigin(StrEnum):
    """Who sent the file."""

    LINK = "link"
    ACCOUNTANT = "contador"


@dataclass(frozen=True, slots=True)
class UploadScope:
    """Authorized firm, client, month and sender, supplied by the API boundary."""

    firm_id: str
    client_id: str
    period_id: str
    month: date
    origin: UploadOrigin
    link_id: str | None
    member_id: str | None


class RefusalKind(StrEnum):
    """Stable reason for a refusal; the API maps it to an HTTP status."""

    UNREADABLE = "unreadable"
    TOO_LARGE = "too_large"
    WRONG_ACCOUNT = "wrong_account"
    WRONG_BANK = "wrong_bank"
    WRONG_PERIOD = "wrong_period"
    DUPLICATE_FILE = "duplicate_file"
    ALREADY_RECEIVED = "already_received"


class StatementRefusedError(Exception):
    """Nothing was stored; ``message`` is safe to show to the client."""

    def __init__(self, kind: RefusalKind, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


@dataclass(frozen=True, slots=True)
class ReceivedStatement:
    """Result after an upload, statement and its transactions are committed."""

    upload_id: str
    statement_id: str
    bank_account_nickname: str
    month: date
    new_count: int
    closing_balance_cents: int | None
    message: str
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class StoredTransaction:
    """One stored bank movement; its description stays out of repr and logs."""

    transaction_id: str
    statement_id: str
    bank_account_id: str
    posted_on: date
    amount_cents: int
    description: str = field(repr=False)
    external_id: str | None


@dataclass(frozen=True, slots=True)
class UploadSummary:
    """One uploaded statement for the accountant's review and integration."""

    upload_id: str
    bank_account_id: str
    nickname: str
    origin: UploadOrigin
    received_at: datetime
    statement_id: str
    closing_balance_cents: int | None
    transaction_count: int
    classification: str
    ai_enabled: bool | None
    start_date: date | None = None
    end_date: date | None = None
