"""Persistence of the review module: the only place that reads and writes `revisao`."""

from collections.abc import Collection
from datetime import datetime
from uuid import UUID

from sqlalchemy import Uuid, any_, bindparam, insert, select
from sqlalchemy.dialects.postgresql import ARRAY, distinct_on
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


async def add_review(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    transaction_id: UUID,
    action: str,
    account_from: str | None,
    account_to: str | None,
    member_id: UUID,
    reviewed_at: datetime,
) -> None:
    """Insert one row in `revisao`; rows are never updated nor deleted. No commit."""
    await db.execute(
        insert(Review).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            movimentacao_id=transaction_id,
            acao=action,
            conta_de=account_from,
            conta_para=account_to,
            membro_id=member_id,
            revisada_em=reviewed_at,
        )
    )


async def latest_reviews(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    transaction_ids: Collection[UUID],
    actions: Collection[str] | None = None,
) -> dict[UUID, Review]:
    """The last review of each transaction, by `(revisada_em DESC, id)` (plan REV-01, D1).

    Args:
        db: session already serving the firm (`core.db.use_firm`).
        firm_id: firm of the client.
        client_id: client that owns the transactions.
        transaction_ids: ids to look up.
        actions: when given, only reviews with one of these actions count (plan D5: the last
            `aceitar` or `trocar` gives the effective account).

    Returns:
        Transaction id → its last review; transactions without one are absent. Reads only.
    """
    if not transaction_ids:
        return {}
    query = select(Review).where(
        Review.escritorio_id == firm_id,
        Review.cliente_id == client_id,
        Review.movimentacao_id
        == any_(bindparam("ids", list(transaction_ids), type_=ARRAY(Uuid))),
    )
    if actions is not None:
        query = query.where(Review.acao.in_(list(actions)))
    rows = await db.scalars(
        query.order_by(
            Review.movimentacao_id, Review.revisada_em.desc(), Review.id
        ).ext(distinct_on(Review.movimentacao_id))
    )
    return {row.movimentacao_id: row for row in rows}
