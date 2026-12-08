"""Database operations for current suggestions and learned descriptions."""

from collections.abc import Collection, Iterable
from datetime import datetime
from uuid import UUID

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.classification.contracts import Confidence, Suggestion, SuggestionSource
from lastro.classification.models import HistoryRule, SuggestionRow
from lastro.registry.contracts import RuleKind


async def active_history(
    db: AsyncSession, firm_id: UUID, client_id: UUID, patterns: Collection[str]
) -> dict[str, str]:
    """Read active account codes for normalized patterns within the client."""
    if not patterns:
        return {}
    rows = await db.execute(
        select(HistoryRule.padrao, HistoryRule.conta_codigo).where(
            HistoryRule.escritorio_id == firm_id,
            HistoryRule.cliente_id == client_id,
            HistoryRule.ativa.is_(True),
            HistoryRule.padrao.in_(patterns),
        )
    )
    return {pattern: code for pattern, code in rows}


async def replace_history(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    pattern: str,
    account_code: str,
    member_id: UUID,
    origin: str,
    now: datetime,
) -> None:
    """Mark the previous rule inactive and add its replacement in the same transaction."""
    await db.execute(
        update(HistoryRule)
        .where(
            HistoryRule.escritorio_id == firm_id,
            HistoryRule.cliente_id == client_id,
            HistoryRule.padrao == pattern,
            HistoryRule.ativa.is_(True),
        )
        .values(ativa=False)
    )
    await db.execute(
        insert(HistoryRule).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            padrao=pattern,
            conta_codigo=account_code,
            membro_id=member_id,
            origem=origin,
            ativa=True,
            criada_em=now,
        )
    )


async def replace_suggestions(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    suggestions: Iterable[Suggestion],
    now: datetime,
) -> None:
    """Keep previous suggestions and write a new current row for each transaction."""
    by_id = {UUID(item.transaction_id): item for item in suggestions}
    if not by_id:
        return
    await db.execute(
        update(SuggestionRow)
        .where(
            SuggestionRow.escritorio_id == firm_id,
            SuggestionRow.cliente_id == client_id,
            SuggestionRow.movimentacao_id.in_(by_id),
            SuggestionRow.atual.is_(True),
        )
        .values(atual=False)
    )
    await db.execute(
        insert(SuggestionRow.__table__),
        [
            {
                "escritorio_id": firm_id,
                "cliente_id": client_id,
                "movimentacao_id": transaction_id,
                "conta_codigo": item.account_code,
                "origem": item.source.value,
                "confianca": item.confidence.value,
                "tipo_regra_sem_conta": (
                    item.missing_rule_kind.value if item.missing_rule_kind else None
                ),
                "atual": True,
                "criada_em": now,
            }
            for transaction_id, item in by_id.items()
        ],
    )


async def read_current(
    db: AsyncSession, firm_id: UUID, client_id: UUID, transaction_ids: Collection[UUID]
) -> dict[str, Suggestion]:
    """Read the current suggestion for each requested transaction in the client."""
    if not transaction_ids:
        return {}
    rows = await db.scalars(
        select(SuggestionRow).where(
            SuggestionRow.escritorio_id == firm_id,
            SuggestionRow.cliente_id == client_id,
            SuggestionRow.movimentacao_id.in_(transaction_ids),
            SuggestionRow.atual.is_(True),
        )
    )
    return {
        str(row.movimentacao_id): Suggestion(
            str(row.movimentacao_id),
            row.conta_codigo,
            SuggestionSource(row.origem),
            Confidence(row.confianca),
            RuleKind(row.tipo_regra_sem_conta) if row.tipo_regra_sem_conta else None,
        )
        for row in rows
    }


async def active_history_rules(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[tuple[str, str]]:
    """Read every active learned rule of the client as (pattern, account code) (CLA-02)."""
    rows = await db.execute(
        select(HistoryRule.padrao, HistoryRule.conta_codigo).where(
            HistoryRule.escritorio_id == firm_id,
            HistoryRule.cliente_id == client_id,
            HistoryRule.ativa.is_(True),
        )
    )
    return [(pattern, code) for pattern, code in rows]
