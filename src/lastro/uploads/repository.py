"""Only persistence boundary for uploaded files, statements and bank movements (ENV-01)."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.parsing.contracts import ParsedTransaction
from lastro.uploads.models import BankTransaction, Statement, Upload


async def find_duplicate_upload(
    db: AsyncSession, firm_id: UUID, account_id: UUID, digest: str
) -> datetime | None:
    """When this exact file was first received for this bank account."""
    return await db.scalar(
        select(Upload.recebido_em)
        .where(
            Upload.escritorio_id == firm_id,
            Upload.conta_bancaria_id == account_id,
            Upload.sha256 == digest,
        )
        .order_by(Upload.recebido_em)
        .limit(1)
    )


async def has_statement_for_month(
    db: AsyncSession, firm_id: UUID, account_id: UUID, month: date
) -> bool:
    """Whether this account already has its single statement for the month."""
    found = await db.scalar(
        select(Statement.id)
        .where(
            Statement.escritorio_id == firm_id,
            Statement.conta_bancaria_id == account_id,
            Statement.mes == month,
        )
        .limit(1)
    )
    return found is not None


async def existing_external_ids(
    db: AsyncSession, firm_id: UUID, account_id: UUID, ids: set[str]
) -> set[str]:
    """FITIDs already received for this account, across every month."""
    if not ids:
        return set()
    rows = await db.scalars(
        select(BankTransaction.id_externo).where(
            BankTransaction.escritorio_id == firm_id,
            BankTransaction.conta_bancaria_id == account_id,
            BankTransaction.id_externo.in_(ids),
        )
    )
    return set(rows)


async def insert_received(
    db: AsyncSession,
    *,
    firm_id: UUID,
    client_id: UUID,
    period_id: UUID,
    account_id: UUID,
    origin: str,
    link_id: UUID | None,
    member_id: UUID | None,
    filename: str,
    data: bytes,
    digest: str,
    now: datetime,
    month: date,
    bank: str | None,
    start: date | None,
    end: date | None,
    closing_balance_cents: int | None,
    transactions: tuple[ParsedTransaction, ...],
) -> tuple[UUID, UUID]:
    """Stage all three tables in the caller's single transaction."""
    upload_id, statement_id = uuid4(), uuid4()
    db.add(
        Upload(
            escritorio_id=firm_id,
            cliente_id=client_id,
            id=upload_id,
            competencia_id=period_id,
            conta_bancaria_id=account_id,
            origem=origin,
            link_id=link_id,
            enviado_por=member_id,
            nome_arquivo=filename[:255],
            tamanho_bytes=len(data),
            sha256=digest,
            conteudo=data,
            recebido_em=now,
        )
    )
    await db.flush()
    db.add(
        Statement(
            escritorio_id=firm_id,
            cliente_id=client_id,
            id=statement_id,
            envio_id=upload_id,
            conta_bancaria_id=account_id,
            competencia_id=period_id,
            mes=month,
            banco=bank,
            inicio=start,
            fim=end,
            saldo_final_centavos=closing_balance_cents,
            soma_centavos=sum(item.amount_cents for item in transactions),
            classificacao="aguardando",
            ia_ligada=None,
            criado_em=now,
        )
    )
    await db.flush()
    db.add_all(
        BankTransaction(
            escritorio_id=firm_id,
            cliente_id=client_id,
            id=uuid4(),
            extrato_id=statement_id,
            conta_bancaria_id=account_id,
            ordem=order,
            data=item.posted_on,
            valor_centavos=item.amount_cents,
            descricao=item.description,
            id_externo=item.external_id,
        )
        for order, item in enumerate(transactions, start=1)
    )
    await db.flush()
    return upload_id, statement_id


async def list_transactions(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    statement_id: UUID | None,
    month: date | None,
) -> list[BankTransaction]:
    """Rows of one statement or all statements in a month, in file order."""
    query = (
        select(BankTransaction)
        .join(
            Statement,
            (Statement.escritorio_id == BankTransaction.escritorio_id)
            & (Statement.cliente_id == BankTransaction.cliente_id)
            & (Statement.id == BankTransaction.extrato_id),
        )
        .where(
            BankTransaction.escritorio_id == firm_id,
            BankTransaction.cliente_id == client_id,
        )
        .order_by(Statement.criado_em, Statement.id, BankTransaction.ordem)
    )
    if statement_id is not None:
        query = query.where(Statement.id == statement_id)
    if month is not None:
        query = query.where(Statement.mes == month)
    return list((await db.scalars(query)).all())


async def list_uploads(
    db: AsyncSession, firm_id: UUID, client_id: UUID, month: date
) -> list[tuple[Upload, Statement, int]]:
    """Statement summaries with a movement count; nickname comes from registry.service."""
    count = (
        select(func.count(BankTransaction.id))
        .where(
            BankTransaction.escritorio_id == Statement.escritorio_id,
            BankTransaction.cliente_id == Statement.cliente_id,
            BankTransaction.extrato_id == Statement.id,
        )
        .correlate(Statement)
        .scalar_subquery()
    )
    result = await db.execute(
        select(Upload, Statement, count)
        .join(
            Statement,
            (Statement.escritorio_id == Upload.escritorio_id)
            & (Statement.cliente_id == Upload.cliente_id)
            & (Statement.envio_id == Upload.id),
        )
        .where(
            Upload.escritorio_id == firm_id,
            Upload.cliente_id == client_id,
            Statement.mes == month,
        )
        .order_by(Upload.recebido_em, Upload.id)
    )
    return list(result.all())


async def set_classification_state(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    statement_id: UUID,
    state: str,
    ai_enabled: bool | None,
) -> None:
    """Update only a statement visible to this firm and client."""
    await db.execute(
        update(Statement)
        .where(
            Statement.escritorio_id == firm_id,
            Statement.cliente_id == client_id,
            Statement.id == statement_id,
        )
        .values(classificacao=state, ia_ligada=ai_enabled)
    )


async def find_statement_period(
    db: AsyncSession, firm_id: UUID, client_id: UUID, statement_id: UUID
) -> tuple[UUID, date] | None:
    """`(competencia_id, mes)` of one statement of the client, or None (NUC-06)."""
    row = (
        await db.execute(
            select(Statement.competencia_id, Statement.mes).where(
                Statement.escritorio_id == firm_id,
                Statement.cliente_id == client_id,
                Statement.id == statement_id,
            )
        )
    ).one_or_none()
    return None if row is None else (row[0], row[1])


async def find_month_period(
    db: AsyncSession, firm_id: UUID, client_id: UUID, month: date
) -> UUID | None:
    """`competencia_id` of the client's statements of `month`, or None when none was received.

    Read from `extrato`, the table of this module: a month only has statements of one period
    (`competencia` is unique per client and month).
    """
    return (
        await db.execute(
            select(Statement.competencia_id)
            .where(
                Statement.escritorio_id == firm_id,
                Statement.cliente_id == client_id,
                Statement.mes == month,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
