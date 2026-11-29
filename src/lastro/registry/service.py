"""Public interface of the registry module (CAD-01, CAD-02, CAD-03, CAD-07).

CNPJ validation and chart-of-accounts reading are pure functions. Client and partner
operations take the database session and the `Membership` of the session (built by `api/`
from the signed-in member); reads and writes scoped to a client also take a function that
finds the active responsible member of each client. This module never imports `access`
(plan CAD-03, D3; plan CAD-07, D1). Access follows `lastro.core.service` (NUC-02, P-09).
"""

import unicodedata
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.core.contracts import (
    AccessDecision,
    Action,
    ClientScope,
    Membership,
    Role,
)
from lastro.core.service import decide_access, filter_visible_clients
from lastro.registry import repository
from lastro.registry.chart_txt import _read_chart_of_accounts
from lastro.registry.cnpj import _validate_cnpj
from lastro.registry.contracts import (
    ChartOfAccountsResult,
    ClientDetail,
    ClientNotAssignedError,
    ClientNotFoundError,
    ClientSummary,
    CnpjValidationResult,
    DuplicateCnpjError,
    InvalidClientDataError,
    ManagerOnlyError,
    PartnerSummary,
)

NAME_MAX_LENGTH = 255
EMPTY_NAME_MESSAGE = "Informe o nome do cliente."
LONG_NAME_MESSAGE = (
    f"O nome do cliente deve ter no máximo {NAME_MAX_LENGTH} caracteres."
)
EMPTY_PARTNER_NAME_MESSAGE = "Informe o nome do sócio."
LONG_PARTNER_NAME_MESSAGE = (
    f"O nome do sócio deve ter no máximo {NAME_MAX_LENGTH} caracteres."
)

# (db, firm_id, client_ids) -> {client_id: active responsible member_id or None}
FindResponsibles = Callable[
    [AsyncSession, str, Sequence[str]], Awaitable[dict[str, str | None]]
]


def validate_cnpj(cnpj: str) -> CnpjValidationResult:
    """Validate and normalize a client's numeric or alphanumeric CNPJ.

    Args:
        cnpj: Raw CNPJ string, with or without the official mask.

    Returns:
        Validation outcome with the normalized 14-character uppercase CNPJ when
        valid, or a plain-Portuguese refusal message when invalid.
    """
    return _validate_cnpj(cnpj)


def read_chart_of_accounts(source: bytes | Path) -> ChartOfAccountsResult:
    """Read and validate the client's chart of accounts exported as text (CAD-02).

    Bad content never raises: it becomes `refusal`, or a message in `errors` or
    `warnings`. The rule is in docs/modulos/registry.md.

    Args:
        source: raw bytes of the uploaded file, or the path of the file.

    Returns:
        The accepted accounts in file order with tolerated errors and warnings, or
        a single refusal message.

    Raises:
        OSError: `source` is a path that does not exist or cannot be read (plan D2).
    """
    return _read_chart_of_accounts(source)


async def register_client(
    db: AsyncSession, membership: Membership, name: str, cnpj: str
) -> ClientSummary:
    """Register a client with name and CNPJ in the member's firm (CAD-03, c1 and c2).

    Checks run in a fixed order and only the first failure is reported: role, name (empty,
    then length, after `strip()`), CNPJ.

    Args:
        db: database session; committed only when the client is stored.
        membership: membership of the session; the firm comes from here, never from
            the request.
        name: name typed by the manager.
        cnpj: CNPJ typed by the manager, with or without mask.

    Returns:
        The stored client, with the CNPJ without mask.

    Raises:
        ManagerOnlyError: the membership is not an active manager of a firm (P-02).
        InvalidClientDataError: empty or too long name, or invalid CNPJ.
        DuplicateCnpjError: the firm already has a client with this CNPJ.
    """
    firm_id = _firm_id(membership)
    if firm_id is None or membership.role is not Role.MANAGER:
        raise ManagerOnlyError
    clean_name = name.strip()
    if not clean_name:
        raise InvalidClientDataError(EMPTY_NAME_MESSAGE)
    if len(clean_name) > NAME_MAX_LENGTH:
        raise InvalidClientDataError(LONG_NAME_MESSAGE)
    result = validate_cnpj(cnpj)
    if not result.is_valid or result.normalized is None:
        raise InvalidClientDataError(result.error_message or "")

    try:
        row = await repository.insert_client(db, firm_id, clean_name, result.normalized)
        await db.commit()
    except IntegrityError as error:
        # The UNIQUE (escritorio_id, cnpj_normalizado) refused it, even under a race.
        await db.rollback()
        raise DuplicateCnpjError from error
    except BaseException:
        await db.rollback()
        raise
    return _summary(row)


async def list_clients(
    db: AsyncSession, membership: Membership, find_responsibles: FindResponsibles
) -> list[ClientSummary]:
    """Clients of the member's firm that the access rule lets the member see (P-09).

    Args:
        db: database session; nothing is written.
        membership: membership of the session.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        The visible clients, ordered by name.
    """
    firm_id = _firm_id(membership)
    if firm_id is None:
        return []
    rows = await repository.list_clients(db, firm_id)
    by_id = {str(row.client_id): row for row in rows}
    responsibles = await find_responsibles(db, str(firm_id), list(by_id))
    scopes = [
        ClientScope(client_id, str(firm_id), responsibles.get(client_id))
        for client_id in by_id
    ]
    visible = filter_visible_clients(membership, scopes)
    return [_summary(by_id[scope.client_id]) for scope in visible]


async def get_client(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> ClientDetail:
    """Open one client sheet with its active partners, if access allows (P-01, P-09, CAD-07).

    A malformed id, a missing client and a client of another firm all raise the same
    `ClientNotFoundError`, so nobody learns that a client of another firm exists.

    Args:
        db: database session; nothing is written.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        The client sheet including its active partners.

    Raises:
        ClientNotFoundError: missing, malformed or of another firm, or not visible.
        ClientNotAssignedError: manager of the same firm who is not the responsible.
    """
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    partners = await repository.list_partners(db, firm_id, row.client_id)
    return ClientDetail(
        client_id=str(row.client_id),
        name=row.name,
        cnpj=row.cnpj,
        partners=tuple(_partner_summary(partner) for partner in partners),
    )


async def list_partners(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> list[PartnerSummary]:
    """Active partners of one client, if the access rule allows it (CAD-07, P-01, P-09).

    Args:
        db: database session; nothing is written.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        The active partners of the client, ordered by name and then by id.

    Raises:
        ClientNotFoundError: missing, malformed or of another firm, or not visible.
        ClientNotAssignedError: manager of the same firm who is not the responsible.
    """
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    partners = await repository.list_partners(db, firm_id, row.client_id)
    return [_partner_summary(partner) for partner in partners]


async def register_partner(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    name: str,
    find_responsibles: FindResponsibles,
) -> PartnerSummary:
    """Register a partner for one client (CAD-07, P-09).

    Access is checked before validating `name`, so an unassigned manager receives
    `ClientNotAssignedError` even when sending an empty name.

    Args:
        db: database session; committed only when the partner is stored.
        membership: membership of the session.
        client_id: id from the address.
        name: partner name typed by the responsible member.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        The stored partner.

    Raises:
        ClientNotFoundError: missing, malformed or of another firm, or not visible.
        ClientNotAssignedError: manager of the same firm who is not the responsible.
        InvalidClientDataError: empty or too long partner name.
    """
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    clean_name = name.strip()
    if not clean_name:
        raise InvalidClientDataError(EMPTY_PARTNER_NAME_MESSAGE)
    if len(clean_name) > NAME_MAX_LENGTH:
        raise InvalidClientDataError(LONG_PARTNER_NAME_MESSAGE)
    normalized_name = _normalize_partner_name(clean_name)

    try:
        partner = await repository.insert_partner(
            db, firm_id, row.client_id, clean_name, normalized_name
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return _partner_summary(partner)


async def client_exists(db: AsyncSession, firm_id: str, client_id: str) -> bool:
    """Whether the firm has a client with this id; false for a malformed id or another firm's.

    Passed by `api/` to `lastro.access.service`, which does not read `cliente` (ACE-02, plan
    question 3). Nothing is written.

    Args:
        db: database session, in the name of the firm.
        firm_id: firm of the session.
        client_id: id from the address.
    """
    try:
        parsed_id = UUID(client_id)
    except ValueError:
        return False
    return await repository.find_client(db, UUID(firm_id), parsed_id) is not None


async def _require_client_access(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> tuple[UUID, repository.ClientRow]:
    """Validate client id, load client in the member's firm and enforce `Action.ACCESS`."""
    try:
        parsed_id = UUID(client_id)
    except ValueError as error:
        raise ClientNotFoundError from error
    firm_id = _firm_id(membership)
    row = None
    if firm_id is not None:
        row = await repository.find_client(db, firm_id, parsed_id)
    scope = None
    if row is not None:
        key = str(row.client_id)
        responsibles = await find_responsibles(db, str(firm_id), [key])
        scope = ClientScope(key, str(firm_id), responsibles.get(key))

    decision = decide_access(membership, Action.ACCESS, scope)
    if decision is AccessDecision.NOT_ASSIGNED:
        raise ClientNotAssignedError
    if decision is not AccessDecision.ALLOWED or row is None or firm_id is None:
        raise ClientNotFoundError
    return firm_id, row


def _firm_id(membership: Membership) -> UUID | None:
    """Firm of an active membership, or None (inactive or without a firm sees nothing)."""
    if not membership.is_active or membership.firm_id is None:
        return None
    return UUID(membership.firm_id)


def _normalize_partner_name(name: str) -> str:
    """Uppercase without diacritics and collapsed internal whitespace (plan CAD-07, D3)."""
    decomposed = unicodedata.normalize("NFKD", name.upper())
    without_marks = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return " ".join(without_marks.split())


def _summary(row: repository.ClientRow) -> ClientSummary:
    return ClientSummary(client_id=str(row.client_id), name=row.name, cnpj=row.cnpj)


def _partner_summary(row: repository.PartnerRow) -> PartnerSummary:
    return PartnerSummary(partner_id=str(row.partner_id), name=row.name)
