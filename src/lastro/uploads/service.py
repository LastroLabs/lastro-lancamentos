"""Public interface of uploaded statements (ENV-01)."""

from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.uploads.contracts import (
    ReceivedStatement,
    StoredTransaction,
    UploadScope,
    UploadSummary,
)


async def receive_statement(
    db: AsyncSession,
    scope: UploadScope,
    bank_account_id: str,
    filename: str,
    data: bytes,
    now: datetime,
) -> ReceivedStatement:
    """Validate and receive one file atomically."""
    raise NotImplementedError


async def list_transactions(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    *,
    statement_id: str | None = None,
    month: date | None = None,
) -> list[StoredTransaction]:
    """List bank movements in file order for one statement or month."""
    raise NotImplementedError


async def list_uploads(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> list[UploadSummary]:
    """List uploaded statements for a client and month."""
    raise NotImplementedError


async def set_classification_state(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    state: str,
    ai_enabled: bool | None,
) -> None:
    """Record the classification outcome for an uploaded statement."""
    raise NotImplementedError
