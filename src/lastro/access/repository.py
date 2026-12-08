"""Reads and writes of the identity tables used by sign-in and sessions (ACE-01, I-7).

Only this file touches `usuario`, `membro`, `escritorio`, `sessao`, `convite`, `atribuicao`,
`competencia` and `link_cliente` for the access module. Nothing here reads `usuario.credencial_hash`, except the
login lookup of sign-in (ACE-02, c2 and c10). The caller owns the transaction: nothing here commits.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access.models import (
    Assignment,
    ClientLink,
    Firm,
    Invitation,
    Member,
    Period,
    Session,
    User,
)
from lastro.core.db import use_firm


@dataclass(frozen=True, slots=True)
class SignInCandidate:
    """User found by login, with what sign-in needs to check."""

    user_id: UUID
    credential_hash: str | None
    is_active: bool


@dataclass(frozen=True, slots=True)
class MembershipRow:
    """Membership joined with its user and firm."""

    user_id: UUID
    member_id: UUID
    firm_id: UUID
    username: str
    name: str
    role: str
    firm_name: str
    is_active: bool


@dataclass(frozen=True, slots=True)
class SessionRow:
    """Stored session with the membership it is bound to."""

    session_id: UUID
    firm_id: UUID
    created_at: datetime
    expires_at: datetime
    ended_at: datetime | None
    membership: MembershipRow


def _membership_columns():
    return (
        User.id,
        Member.id,
        Firm.id,
        User.identificador_login,
        User.nome,
        Member.papel,
        Firm.nome,
        User.ativo & Member.ativo & Firm.ativo,
    )


def _membership_joins(statement):
    return statement.join(User, User.id == Member.usuario_id).join(
        Firm, Firm.id == Member.escritorio_id
    )


async def find_users_by_login(
    db: AsyncSession, normalized_login: str
) -> list[SignInCandidate]:
    """Users whose login, in lower case, equals `normalized_login` (plan, question 4).

    Goes through a database function: the firm is not known yet (plan NUC-03, D4).
    """
    rows = await db.execute(
        text("SELECT * FROM public.buscar_usuario_por_login(:login)"),
        {"login": normalized_login},
    )
    return [SignInCandidate(*row) for row in rows]


async def find_active_memberships(
    db: AsyncSession, user_id: UUID
) -> list[MembershipRow]:
    """Active memberships of a user in active firms.

    The function finds which firms; each firm is then named in the session to read the
    full row under row level security. With two or more, the session ends up in the last.
    """
    found = await db.execute(
        text("SELECT * FROM public.buscar_vinculos_do_usuario(:user_id)"),
        {"user_id": user_id},
    )
    memberships = []
    for firm_id, member_id, _role in found.all():
        await use_firm(db, firm_id)
        statement = _membership_joins(
            select(*_membership_columns()).select_from(Member)
        ).where(Member.id == member_id, Member.ativo, Firm.ativo, User.ativo)
        memberships.extend(
            MembershipRow(*row) for row in await db.execute(statement)
        )
    return memberships


async def insert_session(
    db: AsyncSession,
    membership: MembershipRow,
    token_hash: str,
    created_at: datetime,
    expires_at: datetime,
) -> None:
    """Store a new session for a membership."""
    db.add(
        Session(
            escritorio_id=membership.firm_id,
            membro_id=membership.member_id,
            hash_token=token_hash,
            criada_em=created_at,
            expira_em=expires_at,
        )
    )
    await db.flush()


async def find_session(db: AsyncSession, token_hash: str) -> SessionRow | None:
    """The session with this token hash, with its membership, or None.

    The function (plan NUC-03, D4) gives firm, member and the two dates; the firm is then
    named in the session and the rest is read under row level security. The row is found
    again by member and dates, never by the hash, which is searched only by the function.

    ACE-06: the dates of the function and of that second read must be the same, but another
    request of the same session may renew `expira_em` in between (READ COMMITTED: each
    statement sees the latest commits), and the session would look ended. A transaction
    lock keyed on the token hash makes the validations of one session take turns until
    their commit; other sessions do not wait.
    """
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:token_hash, 0))"),
        {"token_hash": token_hash},
    )
    found = (
        await db.execute(
            text("SELECT * FROM public.buscar_sessao_por_hash(:token_hash)"),
            {"token_hash": token_hash},
        )
    ).one_or_none()
    if found is None:
        return None
    firm_id, member_id, expires_at, ended_at = found
    await use_firm(db, firm_id)
    statement = (
        _membership_joins(
            select(Session.id, Session.criada_em, *_membership_columns())
            .select_from(Session)
            .join(
                Member,
                (Member.escritorio_id == Session.escritorio_id)
                & (Member.id == Session.membro_id),
            )
        )
        .where(
            Session.membro_id == member_id,
            Session.expira_em == expires_at,
            Session.encerrada_em.is_not_distinct_from(ended_at),
        )
        .limit(2)
    )
    rows = (await db.execute(statement)).all()
    # Two sessions of the member with the same dates cannot be told apart without the hash:
    # refuse both (the user signs in again) instead of guessing and renewing the wrong one.
    if len(rows) != 1:
        return None
    session_id, created_at, *membership = rows[0]
    return SessionRow(
        session_id,
        firm_id,
        created_at,
        expires_at,
        ended_at,
        MembershipRow(*membership),
    )


async def end_session(
    db: AsyncSession, firm_id: UUID, session_id: UUID, ended_at: datetime
) -> None:
    """Mark a session as ended, if it was still open."""
    await db.execute(
        update(Session)
        .where(
            Session.escritorio_id == firm_id,
            Session.id == session_id,
            Session.encerrada_em.is_(None),
        )
        .values(encerrada_em=ended_at)
    )


async def renew_session(
    db: AsyncSession, firm_id: UUID, session_id: UUID, expires_at: datetime
) -> None:
    """Move the expiry of an open session (plan D9)."""
    await db.execute(
        update(Session)
        .where(
            Session.escritorio_id == firm_id,
            Session.id == session_id,
            Session.encerrada_em.is_(None),
        )
        .values(expira_em=expires_at)
    )


async def insert_firm_with_manager(
    db: AsyncSession,
    firm_name: str,
    login: str,
    name: str,
    credential_hash: str,
) -> None:
    """Add a firm, its user and an active `chefe` membership, without committing.

    The session is left in the name of the new firm."""
    # The id is made here so the session can name the firm before the first row, which
    # the policy of `escritorio` needs to accept (plan NUC-03, D5).
    firm = Firm(id=uuid4(), nome=firm_name)
    await use_firm(db, firm.id)
    user = User(identificador_login=login, nome=name, credencial_hash=credential_hash)
    db.add_all([firm, user])
    await db.flush()
    db.add(Member(escritorio_id=firm.id, usuario_id=user.id, papel="chefe"))
    await db.flush()


async def find_open_assignments(
    db: AsyncSession, firm_id: UUID, client_ids: list[UUID]
) -> list[tuple[UUID, UUID]]:
    """(client id, member id) of the open assignment (`fim IS NULL`) of each given client."""
    if not client_ids:
        return []
    rows = await db.execute(
        select(Assignment.cliente_id, Assignment.membro_id).where(
            Assignment.escritorio_id == firm_id,
            Assignment.cliente_id.in_(client_ids),
            Assignment.fim.is_(None),
        )
    )
    return [(client_id, member_id) for client_id, member_id in rows]


async def has_active_responsible(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> bool:
    """Whether the client has an open assignment to a member who is active, with an active user."""
    found = await db.execute(
        select(Assignment.id)
        .join(Member, Member.id == Assignment.membro_id)
        .join(User, User.id == Member.usuario_id)
        .where(
            Assignment.escritorio_id == firm_id,
            Assignment.cliente_id == client_id,
            Assignment.fim.is_(None),
            Member.ativo,
            User.ativo,
        )
        .limit(1)
    )
    return found.first() is not None


@dataclass(frozen=True, slots=True)
class PersonRow:
    """Active member of a firm with its user, columns only (never the credential)."""

    member_id: UUID
    user_id: UUID
    name: str
    username: str
    role: str


@dataclass(frozen=True, slots=True)
class InvitationLookup:
    """What `buscar_convite_por_hash` says about a valid invitation."""

    firm_id: UUID
    invitation_id: UUID
    member_id: UUID


def _person_columns():
    return (Member.id, User.id, User.nome, User.identificador_login, Member.papel)


def _active_people(firm_id: UUID):
    return (
        select(*_person_columns())
        .select_from(Member)
        .join(User, User.id == Member.usuario_id)
        .where(Member.escritorio_id == firm_id, Member.ativo, User.ativo)
    )


async def login_exists(db: AsyncSession, normalized_login: str) -> bool:
    """Whether any user, of any firm, has this login in lower case. Reads the login only."""
    found = await db.execute(
        select(User.id)
        .where(func.lower(User.identificador_login) == normalized_login)
        .limit(1)
    )
    return found.first() is not None


async def insert_accountant(
    db: AsyncSession, firm_id: UUID, login: str, name: str
) -> UUID:
    """Add a user without password and an active `contador` membership; return the member id.

    Raises:
        IntegrityError: the login already exists.
    """
    user_id = (
        await db.execute(
            insert(User)
            .values(identificador_login=login, nome=name)
            .returning(User.id)
        )
    ).scalar_one()
    return (
        await db.execute(
            insert(Member)
            .values(escritorio_id=firm_id, usuario_id=user_id, papel="contador")
            .returning(Member.id)
        )
    ).scalar_one()


async def list_people(db: AsyncSession, firm_id: UUID) -> list[PersonRow]:
    """Active people of the firm, managers first, then by name."""
    rows = await db.execute(
        _active_people(firm_id).order_by(Member.papel, User.nome, Member.id)
    )
    return [PersonRow(*row) for row in rows]


async def find_person(
    db: AsyncSession, firm_id: UUID, member_id: UUID
) -> PersonRow | None:
    """The active member with this id in the firm, or None (also for another firm's)."""
    row = (
        await db.execute(_active_people(firm_id).where(Member.id == member_id))
    ).one_or_none()
    return None if row is None else PersonRow(*row)


async def lock_member(db: AsyncSession, firm_id: UUID, member_id: UUID) -> None:
    """Serialize invitation changes of one member until the transaction ends.

    `FOR NO KEY UPDATE` makes a second request for the same member wait here, so its next
    statement already sees the invitation the first one stored. It does not conflict with the
    `FOR KEY SHARE` that inserts into `convite` and `sessao` take on the member row.
    """
    await db.execute(
        select(Member.id)
        .where(Member.escritorio_id == firm_id, Member.id == member_id)
        .with_for_update(key_share=True)
    )


async def find_who_has_password(
    db: AsyncSession, user_ids: list[UUID]
) -> dict[UUID, bool]:
    """Yes or no per user of the firm of the transaction, by the database function (c10).

    People of other firms and unknown ids are absent from the answer.
    """
    if not user_ids:
        return {}
    rows = await db.execute(
        text(
            "SELECT usuario_id, tem_senha"
            " FROM public.usuarios_com_senha(CAST(:ids AS uuid[]))"
        ),
        {"ids": user_ids},
    )
    return {user_id: has_password for user_id, has_password in rows}


async def find_pending_invitations(
    db: AsyncSession, firm_id: UUID
) -> dict[UUID, bool]:
    """Member id -> whether its pending invitation is expired, by the database clock."""
    rows = await db.execute(
        select(Invitation.membro_id, Invitation.expira_em <= func.now()).where(
            Invitation.escritorio_id == firm_id,
            Invitation.usado_em.is_(None),
            Invitation.revogado_em.is_(None),
        )
    )
    return {member_id: is_expired for member_id, is_expired in rows}


async def revoke_pending_invitation(
    db: AsyncSession, firm_id: UUID, member_id: UUID
) -> None:
    """Revoke the pending invitation of the member, even an expired one."""
    await db.execute(
        update(Invitation)
        .where(
            Invitation.escritorio_id == firm_id,
            Invitation.membro_id == member_id,
            Invitation.usado_em.is_(None),
            Invitation.revogado_em.is_(None),
        )
        .values(revogado_em=func.now())
    )


async def insert_invitation(
    db: AsyncSession,
    firm_id: UUID,
    member_id: UUID,
    created_by: UUID,
    token_hash: str,
    valid_for: timedelta,
) -> datetime:
    """Store a pending invitation expiring `valid_for` from the database `now()`; return it.

    Raises:
        IntegrityError: the member still has a pending invitation.
    """
    return (
        await db.execute(
            insert(Invitation)
            .values(
                escritorio_id=firm_id,
                membro_id=member_id,
                hash_token=token_hash,
                criado_por=created_by,
                expira_em=func.now() + valid_for,
            )
            .returning(Invitation.expira_em)
        )
    ).scalar_one()


async def find_invitation(db: AsyncSession, token_hash: str) -> InvitationLookup | None:
    """The valid invitation with this code hash, found only by the database function."""
    found = (
        await db.execute(
            text("SELECT * FROM public.buscar_convite_por_hash(:token_hash)"),
            {"token_hash": token_hash},
        )
    ).one_or_none()
    return None if found is None else InvitationLookup(*found)


async def mark_invitation_used(
    db: AsyncSession, firm_id: UUID, invitation_id: UUID
) -> bool:
    """Spend the invitation if it is still pending and valid; False if someone beat us.

    Concurrent calls wait on the row lock, then see `usado_em` filled and update nothing.
    """
    spent = await db.execute(
        update(Invitation)
        .where(
            Invitation.escritorio_id == firm_id,
            Invitation.id == invitation_id,
            Invitation.usado_em.is_(None),
            Invitation.revogado_em.is_(None),
            Invitation.expira_em > func.now(),
        )
        .values(usado_em=func.now())
        .returning(Invitation.id)
    )
    return spent.first() is not None


async def set_credential(db: AsyncSession, user_id: UUID, credential_hash: str) -> None:
    """Write the password hash straight to the column, without loading the user."""
    await db.execute(
        update(User)
        .where(User.id == user_id)
        .values(credencial_hash=credential_hash)
        .execution_options(synchronize_session=False)
    )


async def insert_assignment(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    member_id: UUID,
    assigned_by: UUID,
) -> None:
    """Open an assignment starting at the database `now()`.

    Raises:
        IntegrityError: the client already has an open assignment.
    """
    await db.execute(
        insert(Assignment).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            membro_id=member_id,
            atribuido_por=assigned_by,
            inicio=func.now(),
        )
    )


@dataclass(frozen=True, slots=True)
class OpenAssignmentRow:
    """The locked active assignment of one client."""

    assignment_id: UUID
    member_id: UUID


async def lock_open_assignment(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> OpenAssignmentRow | None:
    """Lock the active assignment so a replacement cannot race another replacement."""
    row = (
        await db.execute(
            select(Assignment.id, Assignment.membro_id)
            .where(
                Assignment.escritorio_id == firm_id,
                Assignment.cliente_id == client_id,
                Assignment.fim.is_(None),
            )
            .with_for_update()
        )
    ).one_or_none()
    return None if row is None else OpenAssignmentRow(*row)


async def replace_open_assignment(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    current: OpenAssignmentRow,
    new_member_id: UUID,
    assigned_by: UUID,
) -> None:
    """End the locked assignment and start its successor at one database instant.

    The caller commits both statements together. Previous rows remain as history.
    """
    changed_at = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    await db.execute(
        update(Assignment)
        .where(
            Assignment.escritorio_id == firm_id,
            Assignment.cliente_id == client_id,
            Assignment.id == current.assignment_id,
            Assignment.fim.is_(None),
        )
        .values(fim=changed_at)
    )
    await db.execute(
        insert(Assignment).values(
            escritorio_id=firm_id,
            cliente_id=client_id,
            membro_id=new_member_id,
            atribuido_por=assigned_by,
            inicio=changed_at,
        )
    )


@dataclass(frozen=True, slots=True)
class ClientLinkLookup:
    """What `buscar_link_por_hash` says about a link that was not invalidated (ACE-05, D6).

    An expired link is returned too: the caller compares `expires_at` with the app clock.
    """

    firm_id: UUID
    link_id: UUID
    client_id: UUID
    period_id: UUID
    expires_at: datetime


async def get_or_create_period(
    db: AsyncSession, firm_id: UUID, client_id: UUID, month: date
) -> UUID:
    """Id of the period of the client for `month` (day 1), created if missing (ACE-05/Q1).

    If the unique index of client and month already has the row, even one another request
    wrote meanwhile, the existing id is returned, without error.
    """
    created = (
        await db.execute(
            pg_insert(Period)
            .values(escritorio_id=firm_id, cliente_id=client_id, mes=month)
            .on_conflict_do_nothing(index_elements=["escritorio_id", "cliente_id", "mes"])
            .returning(Period.id)
        )
    ).scalar_one_or_none()
    if created is not None:
        return created
    return (
        await db.execute(
            select(Period.id).where(
                Period.escritorio_id == firm_id,
                Period.cliente_id == client_id,
                Period.mes == month,
            )
        )
    ).scalar_one()


async def insert_client_link(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    period_id: UUID,
    token_hash: str,
    created_by: UUID,
    created_at: datetime,
    expires_at: datetime,
) -> UUID:
    """Store a client link with both dates from the app clock (plan D3); return its id."""
    return (
        await db.execute(
            insert(ClientLink)
            .values(
                escritorio_id=firm_id,
                cliente_id=client_id,
                competencia_id=period_id,
                hash_token=token_hash,
                criado_por=created_by,
                criado_em=created_at,
                expira_em=expires_at,
            )
            .returning(ClientLink.id)
        )
    ).scalar_one()


async def client_link_exists(
    db: AsyncSession, firm_id: UUID, client_id: UUID, link_id: UUID
) -> bool:
    """Whether the client of the firm has a link with this id, in any state. Reads the id."""
    found = await db.execute(
        select(ClientLink.id).where(
            ClientLink.escritorio_id == firm_id,
            ClientLink.cliente_id == client_id,
            ClientLink.id == link_id,
        )
    )
    return found.first() is not None


async def revoke_client_link(
    db: AsyncSession, firm_id: UUID, client_id: UUID, link_id: UUID, now: datetime
) -> None:
    """Invalidate the link at `now` if it is still valid; invalidated or expired: no change."""
    await db.execute(
        update(ClientLink)
        .where(
            ClientLink.escritorio_id == firm_id,
            ClientLink.cliente_id == client_id,
            ClientLink.id == link_id,
            ClientLink.revogado_em.is_(None),
            ClientLink.expira_em >= now,
        )
        .values(revogado_em=now)
    )


async def find_client_link(db: AsyncSession, token_hash: str) -> ClientLinkLookup | None:
    """The link with this code hash, found only by the database function (NUC-03/R3)."""
    found = (
        await db.execute(
            text("SELECT * FROM public.buscar_link_por_hash(:token_hash)"),
            {"token_hash": token_hash},
        )
    ).one_or_none()
    return None if found is None else ClientLinkLookup(*found)


async def find_period_month(
    db: AsyncSession, firm_id: UUID, client_id: UUID, period_id: UUID
) -> date | None:
    """Month (day 1) of the period with these ids, or None."""
    return (
        await db.execute(
            select(Period.mes).where(
                Period.escritorio_id == firm_id,
                Period.cliente_id == client_id,
                Period.id == period_id,
            )
        )
    ).scalar_one_or_none()


async def find_member_names(
    db: AsyncSession, firm_id: UUID, member_ids: set[UUID]
) -> dict[UUID, str]:
    """Names of the firm's members with these ids, active or not (NUC-06). Reads the name only."""
    if not member_ids:
        return {}
    rows = await db.execute(
        select(Member.id, User.nome)
        .join(User, User.id == Member.usuario_id)
        .where(Member.escritorio_id == firm_id, Member.id.in_(member_ids))
    )
    return {member_id: name for member_id, name in rows}


async def find_clients_with_link(
    db: AsyncSession, firm_id: UUID, client_ids: set[UUID], month: date
) -> set[UUID]:
    """Client ids in `firm_id` with at least one unrevoked link for `month` (ENV-06)."""
    if not client_ids:
        return set()
    rows = await db.scalars(
        select(ClientLink.cliente_id)
        .distinct()
        .join(
            Period,
            (Period.escritorio_id == ClientLink.escritorio_id)
            & (Period.cliente_id == ClientLink.cliente_id)
            & (Period.id == ClientLink.competencia_id),
        )
        .where(
            ClientLink.escritorio_id == firm_id,
            ClientLink.cliente_id.in_(client_ids),
            Period.mes == month,
            ClientLink.revogado_em.is_(None),
        )
    )
    return set(rows)
