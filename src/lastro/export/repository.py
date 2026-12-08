"""Reads and writes of `exportacao` (NUC-06, EXP-01, I-7). Nothing here commits."""

from datetime import date, datetime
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


async def list_exports(
    db: AsyncSession, firm_id: UUID, client_id: UUID, month: date
) -> list[ExportRecord]:
    """Every export of the client's month, newest first, without loading the file."""
    return list(
        (
            await db.scalars(
                select(ExportRecord)
                .options(defer(ExportRecord.conteudo))
                .where(
                    ExportRecord.escritorio_id == firm_id,
                    ExportRecord.cliente_id == client_id,
                    ExportRecord.mes == month,
                )
                .order_by(ExportRecord.gerada_em.desc(), ExportRecord.id.desc())
            )
        ).all()
    )


async def insert_export(
    db: AsyncSession,
    *,
    firm_id: UUID,
    client_id: UUID,
    period_id: UUID,
    month: date,
    fmt: str,
    filename: str,
    content: bytes,
    sha256: str,
    lines: int,
    transitory_lines: int,
    inflow_cents: int,
    outflow_cents: int,
    generated_by: UUID,
    generated_at: datetime,
) -> ExportRecord:
    """Persist one immutable export record and flush to obtain its generated id."""
    record = ExportRecord(
        escritorio_id=firm_id,
        cliente_id=client_id,
        competencia_id=period_id,
        mes=month,
        formato=fmt,
        nome_arquivo=filename,
        conteudo=content,
        sha256=sha256,
        linhas=lines,
        linhas_transitoria=transitory_lines,
        entradas_centavos=inflow_cents,
        saidas_centavos=outflow_cents,
        gerada_por=generated_by,
        gerada_em=generated_at,
    )
    db.add(record)
    await db.flush()
    return record


async def find_export_file(
    db: AsyncSession, firm_id: UUID, client_id: UUID, export_id: UUID
) -> tuple[str, bytes, str] | None:
    """Read `(filename, content, sha256)` of one export scoped to firm and client."""
    row = (
        await db.execute(
            select(
                ExportRecord.nome_arquivo,
                ExportRecord.conteudo,
                ExportRecord.sha256,
            ).where(
                ExportRecord.escritorio_id == firm_id,
                ExportRecord.cliente_id == client_id,
                ExportRecord.id == export_id,
            )
        )
    ).one_or_none()
    if row is None:
        return None
    return (row[0], bytes(row[1]), row[2])
