"""Reads and writes of the registry tables (`cliente`, `socio`, `conta_bancaria`, `plano_contas`, `conta_contabil`) (CAD-03, CAD-04, CAD-05, CAD-07, I-7).

Every query takes the firm id of the session, never one from the request body. The caller
owns the transaction: nothing here commits.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID, uuid7

from sqlalchemy import func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from lastro.registry.contracts import ChartAccountEntry, RuleKind
from lastro.registry.models import (
    BankAccount,
    ChartOfAccounts,
    Client,
    LedgerAccount,
    Partner,
    RuleAccount,
)


@dataclass(frozen=True, slots=True)
class ClientRow:
    """Client stored in one firm."""

    client_id: UUID
    name: str
    cnpj: str


@dataclass(frozen=True, slots=True)
class PartnerRow:
    """Active partner stored for one client of one firm."""

    partner_id: UUID
    name: str


async def insert_client(
    db: AsyncSession, firm_id: UUID, name: str, cnpj: str
) -> ClientRow:
    """Add a client to the firm and return it with the generated id, without committing.

    Raises:
        IntegrityError: the firm already has a client with this CNPJ.
    """
    client_id = (
        await db.execute(
            insert(Client)
            .values(escritorio_id=firm_id, nome=name, cnpj_normalizado=cnpj)
            .returning(Client.id)
        )
    ).scalar_one()
    return ClientRow(client_id=client_id, name=name, cnpj=cnpj)


async def list_clients(db: AsyncSession, firm_id: UUID) -> list[ClientRow]:
    """Clients of the firm, ordered by name and then by id."""
    rows = await db.execute(
        select(Client.id, Client.nome, Client.cnpj_normalizado)
        .where(Client.escritorio_id == firm_id, Client.ativo.is_(True))
        .order_by(Client.nome, Client.id)
    )
    return [ClientRow(*row) for row in rows]


async def find_client(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> ClientRow | None:
    """The client with this id in the firm, or None (also for a client of another firm)."""
    row = (
        await db.execute(
            select(Client.id, Client.nome, Client.cnpj_normalizado).where(
                Client.escritorio_id == firm_id, Client.id == client_id
            )
        )
    ).one_or_none()
    return None if row is None else ClientRow(*row)


async def find_active_client_name(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> str | None:
    """Name of the active client of the firm, or None (missing, other firm or deactivated)."""
    return (
        await db.execute(
            select(Client.nome).where(
                Client.escritorio_id == firm_id,
                Client.id == client_id,
                Client.ativo.is_(True),
            )
        )
    ).scalar_one_or_none()


async def insert_partner(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    name: str,
    normalized_name: str,
) -> PartnerRow:
    """Add a partner to a client of the firm and return it with the generated id, without committing."""
    partner_id = (
        await db.execute(
            insert(Partner)
            .values(
                escritorio_id=firm_id,
                cliente_id=client_id,
                nome=name,
                nome_normalizado=normalized_name,
            )
            .returning(Partner.id)
        )
    ).scalar_one()
    return PartnerRow(partner_id=partner_id, name=name)


async def list_partners(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[PartnerRow]:
    """Active partners of the client in the firm, ordered by name and then by id."""
    rows = await db.execute(
        select(Partner.id, Partner.nome)
        .where(
            Partner.escritorio_id == firm_id,
            Partner.cliente_id == client_id,
            Partner.ativo.is_(True),
        )
        .order_by(Partner.nome, Partner.id)
    )
    return [PartnerRow(*row) for row in rows]


@dataclass(frozen=True, slots=True)
class BankAccountRow:
    """Bank account stored for one client."""

    account_id: UUID
    bank: str
    nickname: str
    currency: str
    first_month: date | None
    last_month: date | None


_ACCOUNT_COLUMNS = (
    BankAccount.id,
    BankAccount.banco,
    BankAccount.apelido,
    BankAccount.moeda,
    BankAccount.cobertura_inicio,
    BankAccount.cobertura_fim,
)


async def lock_client(db: AsyncSession, firm_id: UUID, client_id: UUID) -> None:
    """Lock the client row until the end of the transaction, so two writers of accounts of
    the same client run one after the other (plan CAD-04, answer P2)."""
    await db.execute(
        select(Client.id)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .with_for_update()
    )


async def list_bank_accounts(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[BankAccountRow]:
    """Accounts of the client in the order they were created (ids are time-ordered)."""
    rows = await db.execute(
        select(*_ACCOUNT_COLUMNS)
        .where(
            BankAccount.escritorio_id == firm_id, BankAccount.cliente_id == client_id
        )
        .order_by(BankAccount.id)
    )
    return [BankAccountRow(*row) for row in rows]


async def find_bank_account(
    db: AsyncSession, firm_id: UUID, client_id: UUID, account_id: UUID
) -> BankAccountRow | None:
    """The account of this client with this id, or None."""
    row = (
        await db.execute(
            select(*_ACCOUNT_COLUMNS).where(
                BankAccount.escritorio_id == firm_id,
                BankAccount.cliente_id == client_id,
                BankAccount.id == account_id,
            )
        )
    ).one_or_none()
    return None if row is None else BankAccountRow(*row)


async def insert_bank_account(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    bank: str,
    nickname: str,
    first_month: date | None,
    last_month: date | None,
) -> BankAccountRow:
    """Add an account in BRL, without committing. The id is a UUIDv7, so ids sort by creation."""
    account_id = uuid7()
    await db.execute(
        insert(BankAccount).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            id=account_id,
            banco=bank,
            apelido=nickname,
            cobertura_inicio=first_month,
            cobertura_fim=last_month,
        )
    )
    return BankAccountRow(account_id, bank, nickname, "BRL", first_month, last_month)


async def update_bank_account(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    account_id: UUID,
    nickname: str,
    first_month: date | None,
    last_month: date | None,
) -> None:
    """Set nickname and months of the account, without committing. The bank is never changed."""
    await db.execute(
        update(BankAccount)
        .where(
            BankAccount.escritorio_id == firm_id,
            BankAccount.cliente_id == client_id,
            BankAccount.id == account_id,
        )
        .values(
            apelido=nickname, cobertura_inicio=first_month, cobertura_fim=last_month
        )
    )


@dataclass(frozen=True, slots=True)
class ClientChartConfig:
    """Current chart pointer and configured account ids of one client."""

    current_chart_id: UUID | None
    transitory_id: UUID | None
    partner_in_id: UUID | None
    partner_out_id: UUID | None


@dataclass(frozen=True, slots=True)
class LedgerAccountRow:
    """Ledger account stored in one version of a client's chart."""

    account_id: UUID
    reduced_code: str | None
    classification: str
    name: str
    kind: str
    parent_id: UUID | None


async def get_client_chart_config(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> ClientChartConfig:
    """Read the current chart and configured account ids of the client."""
    row = (
        await db.execute(
            select(
                Client.plano_atual_id,
                Client.conta_transitoria_id,
                Client.conta_entrada_socio_id,
                Client.conta_saida_socio_id,
            ).where(Client.escritorio_id == firm_id, Client.id == client_id)
        )
    ).one()
    return ClientChartConfig(*row)


async def find_chart_account_by_classification(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    chart_id: UUID | None,
    classification: str,
) -> LedgerAccountRow | None:
    """Find one account by classification in this client's current chart."""
    if chart_id is None:
        return None
    row = (
        await db.execute(
            select(
                LedgerAccount.id,
                LedgerAccount.codigo_reduzido,
                LedgerAccount.codigo,
                LedgerAccount.nome,
                LedgerAccount.tipo,
                LedgerAccount.pai_id,
            ).where(
                LedgerAccount.escritorio_id == firm_id,
                LedgerAccount.cliente_id == client_id,
                LedgerAccount.plano_id == chart_id,
                LedgerAccount.codigo == classification,
            )
        )
    ).one_or_none()
    return None if row is None else LedgerAccountRow(*row)


async def find_transitory_account(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> LedgerAccountRow | None:
    """Read the configured account only when it belongs to the client's current chart."""
    row = (
        await db.execute(
            select(
                LedgerAccount.id,
                LedgerAccount.codigo_reduzido,
                LedgerAccount.codigo,
                LedgerAccount.nome,
                LedgerAccount.tipo,
                LedgerAccount.pai_id,
            )
            .join(
                Client,
                (Client.escritorio_id == LedgerAccount.escritorio_id)
                & (Client.id == LedgerAccount.cliente_id)
                & (Client.plano_atual_id == LedgerAccount.plano_id)
                & (Client.conta_transitoria_id == LedgerAccount.id),
            )
            .where(Client.escritorio_id == firm_id, Client.id == client_id)
        )
    ).one_or_none()
    return None if row is None else LedgerAccountRow(*row)


async def set_transitory_account_id(
    db: AsyncSession, firm_id: UUID, client_id: UUID, account_id: UUID
) -> None:
    """Change only the transitory pointer of a locked client, without committing."""
    await db.execute(
        update(Client)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .values(conta_transitoria_id=account_id)
    )


async def list_current_chart_accounts(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[LedgerAccountRow]:
    """Accounts of the client's current chart ordered by classification, or `[]` if none."""
    current_chart_id = (
        await db.execute(
            select(Client.plano_atual_id).where(
                Client.escritorio_id == firm_id, Client.id == client_id
            )
        )
    ).scalar_one_or_none()
    if current_chart_id is None:
        return []
    rows = await db.execute(
        select(
            LedgerAccount.id,
            LedgerAccount.codigo_reduzido,
            LedgerAccount.codigo,
            LedgerAccount.nome,
            LedgerAccount.tipo,
            LedgerAccount.pai_id,
        )
        .where(
            LedgerAccount.escritorio_id == firm_id,
            LedgerAccount.cliente_id == client_id,
            LedgerAccount.plano_id == current_chart_id,
        )
        .order_by(LedgerAccount.codigo)
    )
    return [LedgerAccountRow(*row) for row in rows]


async def count_chart_accounts(
    db: AsyncSession, firm_id: UUID, client_id: UUID, chart_id: UUID
) -> int:
    """Number of ledger accounts belonging to one chart version of the client."""
    total = (
        await db.execute(
            select(func.count())
            .select_from(LedgerAccount)
            .where(
                LedgerAccount.escritorio_id == firm_id,
                LedgerAccount.cliente_id == client_id,
                LedgerAccount.plano_id == chart_id,
            )
        )
    ).scalar_one()
    return int(total)


async def next_chart_version(db: AsyncSession, firm_id: UUID, client_id: UUID) -> int:
    """Next positive version number for a client's chart (`max + 1`, starting at 1)."""
    latest = (
        await db.execute(
            select(func.coalesce(func.max(ChartOfAccounts.versao), 0)).where(
                ChartOfAccounts.escritorio_id == firm_id,
                ChartOfAccounts.cliente_id == client_id,
            )
        )
    ).scalar_one()
    return int(latest) + 1


async def mark_chart_replaced(
    db: AsyncSession, firm_id: UUID, client_id: UUID, chart_id: UUID
) -> None:
    """Mark an existing chart version as `substituido` without deleting it (P-11)."""
    await db.execute(
        update(ChartOfAccounts)
        .where(
            ChartOfAccounts.escritorio_id == firm_id,
            ChartOfAccounts.cliente_id == client_id,
            ChartOfAccounts.id == chart_id,
        )
        .values(situacao="substituido")
    )


async def insert_published_chart(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    version: int,
    imported_by: UUID,
    published_at: datetime,
) -> UUID:
    """Insert a new published chart version and return its generated id, without committing."""
    chart_id = uuid7()
    await db.execute(
        insert(ChartOfAccounts).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            id=chart_id,
            versao=version,
            importado_por=imported_by,
            importado_em=published_at,
            publicado_em=published_at,
            situacao="publicado",
        )
    )
    return chart_id


async def insert_ledger_accounts(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    chart_id: UUID,
    accounts: Sequence[ChartAccountEntry],
) -> dict[str, UUID]:
    """Insert accounts ordered by classification length so parents precede children (D3).

    Returns:
        Mapping `{classification: account_id}` for analytic (`kind == "A"`) accounts only,
        used to remap client configuration pointers and bank accounts (plan CAD-05, Q3).
    """
    ordered = sorted(accounts, key=lambda entry: len(entry.classification))
    id_by_classification: dict[str, UUID] = {}
    analytic_ids: dict[str, UUID] = {}
    rows: list[dict[str, object]] = []
    for entry in ordered:
        account_id = uuid7()
        id_by_classification[entry.classification] = account_id
        if entry.kind == "A":
            analytic_ids[entry.classification] = account_id
        parent_id = (
            None
            if entry.parent_classification is None
            else id_by_classification[entry.parent_classification]
        )
        rows.append(
            {
                "escritorio_id": firm_id,
                "cliente_id": client_id,
                "id": account_id,
                "plano_id": chart_id,
                "codigo": entry.classification,
                "codigo_reduzido": entry.reduced_code,
                "nome": entry.name,
                "tipo": entry.kind,
                "pai_id": parent_id,
            }
        )
    if rows:
        await db.execute(insert(LedgerAccount), rows)
    return analytic_ids


async def find_account_classifications(
    db: AsyncSession, firm_id: UUID, client_id: UUID, account_ids: Sequence[UUID]
) -> dict[UUID, str]:
    """Return `{account_id: classification}` for the given account ids of the client."""
    if not account_ids:
        return {}
    rows = await db.execute(
        select(LedgerAccount.id, LedgerAccount.codigo).where(
            LedgerAccount.escritorio_id == firm_id,
            LedgerAccount.cliente_id == client_id,
            LedgerAccount.id.in_(account_ids),
        )
    )
    return {account_id: code for account_id, code in rows}


async def list_bank_account_classifications(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[tuple[UUID, str]]:
    """Return `(bank_account_id, classification)` for every bank account linked to a ledger account."""
    rows = await db.execute(
        select(BankAccount.id, LedgerAccount.codigo)
        .join(
            LedgerAccount,
            (LedgerAccount.escritorio_id == BankAccount.escritorio_id)
            & (LedgerAccount.cliente_id == BankAccount.cliente_id)
            & (LedgerAccount.id == BankAccount.conta_contabil_id),
        )
        .where(
            BankAccount.escritorio_id == firm_id,
            BankAccount.cliente_id == client_id,
            BankAccount.conta_contabil_id.is_not(None),
        )
    )
    return [(bank_account_id, code) for bank_account_id, code in rows]


async def update_client_chart_config(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    chart_id: UUID,
    transitory_id: UUID | None,
    partner_in_id: UUID | None,
    partner_out_id: UUID | None,
) -> None:
    """Switch `plano_atual_id` and remap all configured account pointers in a single UPDATE (D3)."""
    await db.execute(
        update(Client)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .values(
            plano_atual_id=chart_id,
            conta_transitoria_id=transitory_id,
            conta_entrada_socio_id=partner_in_id,
            conta_saida_socio_id=partner_out_id,
        )
    )


async def update_bank_account_ledger(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    bank_account_id: UUID,
    ledger_account_id: UUID | None,
) -> None:
    """Set or clear `conta_contabil_id` of one bank account without committing."""
    await db.execute(
        update(BankAccount)
        .where(
            BankAccount.escritorio_id == firm_id,
            BankAccount.cliente_id == client_id,
            BankAccount.id == bank_account_id,
        )
        .values(conta_contabil_id=ledger_account_id)
    )


async def list_rule_accounts(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> dict[RuleKind, str]:
    """Read saved codes that are still analytic accounts in the current chart."""
    rows = await db.execute(
        select(RuleAccount.tipo, RuleAccount.conta_codigo)
        .join(
            Client,
            (Client.escritorio_id == RuleAccount.escritorio_id)
            & (Client.id == RuleAccount.cliente_id),
        )
        .join(
            LedgerAccount,
            (LedgerAccount.escritorio_id == RuleAccount.escritorio_id)
            & (LedgerAccount.cliente_id == RuleAccount.cliente_id)
            & (LedgerAccount.plano_id == Client.plano_atual_id)
            & (LedgerAccount.codigo == RuleAccount.conta_codigo),
        )
        .where(
            RuleAccount.escritorio_id == firm_id,
            RuleAccount.cliente_id == client_id,
            LedgerAccount.tipo == "A",
        )
    )
    return {RuleKind(kind): code for kind, code in rows}


async def upsert_rule_account(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    kind: RuleKind,
    account_code: str,
    member_id: UUID | None,
    now: datetime,
) -> None:
    """Insert or replace the client's code for one rule kind without committing."""
    statement = pg_insert(RuleAccount).values(
        escritorio_id=firm_id,
        cliente_id=client_id,
        tipo=kind.value,
        conta_codigo=account_code,
        atualizada_por=member_id,
        atualizada_em=now,
    )
    await db.execute(
        statement.on_conflict_do_update(
            constraint="uq_conta_regra_cliente_tipo",
            set_={
                "conta_codigo": statement.excluded.conta_codigo,
                "atualizada_por": statement.excluded.atualizada_por,
                "atualizada_em": statement.excluded.atualizada_em,
            },
        )
    )


async def find_partner_account_codes(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> tuple[str | None, str | None]:
    """Read `(inflow, outflow)` partner account codes that belong to the current chart (NUC-06).

    Same rule as `find_transitory_account`: an id that is not in the current chart reads as
    `None`. A missing client reads `(None, None)`.
    """
    inflow, outflow = aliased(LedgerAccount), aliased(LedgerAccount)

    def _configured(account, column):
        return (
            (account.escritorio_id == Client.escritorio_id)
            & (account.cliente_id == Client.id)
            & (account.plano_id == Client.plano_atual_id)
            & (account.id == column)
            & (account.tipo == "A")
        )

    row = (
        await db.execute(
            select(inflow.codigo, outflow.codigo)
            .select_from(Client)
            .outerjoin(inflow, _configured(inflow, Client.conta_entrada_socio_id))
            .outerjoin(outflow, _configured(outflow, Client.conta_saida_socio_id))
            .where(Client.escritorio_id == firm_id, Client.id == client_id)
        )
    ).one_or_none()
    return (None, None) if row is None else (row[0], row[1])


async def set_partner_account_id(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    direction: str,
    account_id: UUID,
) -> None:
    """Change one partner account pointer (`entrada` or `saida`) of a locked client."""
    column = "conta_entrada_socio_id" if direction == "entrada" else "conta_saida_socio_id"
    await db.execute(
        update(Client)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .values({column: account_id})
    )


async def list_configured_rule_codes(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> dict[RuleKind, str]:
    """Read every saved rule-account code, even one that left the current chart (NUC-06)."""
    rows = await db.execute(
        select(RuleAccount.tipo, RuleAccount.conta_codigo).where(
            RuleAccount.escritorio_id == firm_id,
            RuleAccount.cliente_id == client_id,
        )
    )
    return {RuleKind(kind): code for kind, code in rows}


async def update_client_name(
    db: AsyncSession, firm_id: UUID, client_id: UUID, name: str
) -> None:
    """Change the name of one client of the firm, without committing."""
    await db.execute(
        update(Client)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .values(nome=name)
    )


async def set_client_inactive(db: AsyncSession, firm_id: UUID, client_id: UUID) -> None:
    """Mark one client of the firm as inactive, without committing."""
    await db.execute(
        update(Client)
        .where(Client.escritorio_id == firm_id, Client.id == client_id)
        .values(ativo=False)
    )


async def list_current_bank_account_ledger_codes(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> dict[UUID, str]:
    """Read `{bank_account_id: classification}` for links to analytic accounts of the current chart."""
    rows = await db.execute(
        select(BankAccount.id, LedgerAccount.codigo)
        .join(
            Client,
            (Client.escritorio_id == BankAccount.escritorio_id)
            & (Client.id == BankAccount.cliente_id),
        )
        .join(
            LedgerAccount,
            (LedgerAccount.escritorio_id == BankAccount.escritorio_id)
            & (LedgerAccount.cliente_id == BankAccount.cliente_id)
            & (LedgerAccount.plano_id == Client.plano_atual_id)
            & (LedgerAccount.id == BankAccount.conta_contabil_id)
            & (LedgerAccount.tipo == "A"),
        )
        .where(
            BankAccount.escritorio_id == firm_id,
            BankAccount.cliente_id == client_id,
            BankAccount.conta_contabil_id.is_not(None),
        )
    )
    return {bank_account_id: code for bank_account_id, code in rows}
