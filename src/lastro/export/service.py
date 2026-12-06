"""Public interface of the export of a client's month (NUC-06; EXP-01 fills the rest).

`last_export` is real since NUC-06 (R13). `check_readiness`, `generate_export` and
`export_file` come with the EXP-01. The member's name comes from `access.service` (the only
arrow `export -> access`).
"""

from datetime import date
from typing import Literal, cast
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access import service as access
from lastro.export import repository
from lastro.export.contracts import ExportSummary

__all__ = ["last_export"]


async def last_export(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> ExportSummary | None:
    """The most recent export of the client's month (day 1), or None, for an authorized caller.

    A malformed id reads None. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return None
    row = await repository.find_last_export(db, firm, client, month)
    if row is None:
        return None
    names = await access.member_names(db, firm_id, [str(row.gerada_por)])
    return ExportSummary(
        export_id=str(row.id),
        month=row.mes,
        format=cast(Literal["planilha_dominio", "txt_dominio"], row.formato),
        filename=row.nome_arquivo,
        lines=row.linhas,
        transitory_lines=row.linhas_transitoria,
        inflow_cents=row.entradas_centavos,
        outflow_cents=row.saidas_centavos,
        sha256=row.sha256,
        generated_at=row.gerada_em,
        generated_by_name=names.get(str(row.gerada_por), ""),
    )
