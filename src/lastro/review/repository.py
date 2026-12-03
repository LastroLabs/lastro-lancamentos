"""Persistence of the review module: the only place that reads and writes `revisao`."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import Uuid, any_, bindparam, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.review.models import Review


async def list_reviewed_transaction_ids(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    transaction_ids: Collection[UUID],
) -> set[UUID]:
    """Which of the transactions have at least one row in `revisao`, whatever the action.

    Args:
        db: session already serving the firm (`core.db.use_firm`); the RLS hides the rest.
        firm_id: firm of the client.
        client_id: client that owns the transactions.
        transaction_ids: ids to look up.

    Returns:
        The subset of `transaction_ids` with a review. Reads only.
    """
    if not transaction_ids:
        return set()
    rows = await db.scalars(
        select(Review.movimentacao_id)
        .where(
            Review.escritorio_id == firm_id,
            Review.cliente_id == client_id,
            # One array parameter, not one per id: PostgreSQL takes at most 65535.
            Review.movimentacao_id
            == any_(bindparam("ids", list(transaction_ids), type_=ARRAY(Uuid))),
        )
        .distinct()
    )
    return set(rows)
