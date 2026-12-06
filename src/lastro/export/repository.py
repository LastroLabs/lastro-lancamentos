"""Reads and writes of `exportacao` (NUC-06, I-7). Nothing here commits."""

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from lastro.export.models import ExportRecord


async def find_last_export(
    db: AsyncSession, firm_id: UUID, client_id: UUID, month: date
) -> ExportRecord | None:
    """The most recent export of the client's month, without loading the file."""
    return (
        await db.scalars(
            select(ExportRecord)
            .options(defer(ExportRecord.conteudo))
            .where(
                ExportRecord.escritorio_id == firm_id,
                ExportRecord.cliente_id == client_id,
                ExportRecord.mes == month,
            )
            .order_by(ExportRecord.gerada_em.desc(), ExportRecord.id.desc())
            .limit(1)
        )
    ).one_or_none()
