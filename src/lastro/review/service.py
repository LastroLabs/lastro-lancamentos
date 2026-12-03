"""Public interface of the review module.

The seam of INT-01 and REV-01 lives here: `reviewed_transaction_ids` is the single answer to
"did the accountant already decide about this line?". REV-01 adds the board and the actions
next to it.
"""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.review import repository


def _as_uuid(value: object) -> UUID | None:
    """The id as a UUID, or None when it is not one (never raises)."""
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str):
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


async def reviewed_transaction_ids(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    transaction_ids: Iterable[str | UUID],
) -> set[str]:
    """Transactions of the client that the accountant already reviewed.

    "Reviewed" means at least one row in `revisao`, whatever the action, **including
    `pendente`**. INT-01 does not classify those lines again (c5); REV-01 counts them in
    `reviewed_count` (c1). Changing this meaning changes both features: open a `contrato:`
    issue first.

    Args:
        db: session already serving the firm (`core.db.use_firm`). Without it the RLS hides
            every row and the answer is an empty set.
        firm_id: firm of the caller, who already authorized the access to the client (R1).
        client_id: client that owns the transactions.
        transaction_ids: ids to look up, as text or UUID, in any spelling `uuid.UUID` reads;
            repeated, malformed and unknown ids, and ids of another client or firm, are
            ignored without error.

    Returns:
        The reviewed ids, as canonical lower-case text. Reads only: it never commits, so it
        also sees a review that the caller wrote and has not committed yet.
    """
    firm, client = _as_uuid(firm_id), _as_uuid(client_id)
    if firm is None or client is None:
        return set()
    wanted = {
        parsed for value in transaction_ids if (parsed := _as_uuid(value)) is not None
    }
    found = await repository.list_reviewed_transaction_ids(db, firm, client, wanted)
    return {str(transaction_id) for transaction_id in found}
