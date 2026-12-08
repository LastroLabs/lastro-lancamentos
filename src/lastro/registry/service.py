"""Public interface of the registry module (CAD-01, CAD-02, CAD-03, CAD-04, CAD-05, CAD-07).

CNPJ validation and chart-of-accounts reading are pure functions. Client, partner, bank
account and chart-of-accounts operations take the database session and the `Membership` of
the session (built by `api/` from the signed-in member); reads and writes scoped to a client
also take a function that finds the active responsible member of each client. This module
never imports `access` (plan CAD-03, D3; plan CAD-07, D1; plan CAD-05, D5). Access follows
`lastro.core.service` (NUC-02, P-09).
"""

import unicodedata
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal, cast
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
from lastro.registry import bank_accounts, repository
from lastro.registry.banks import bank_name
from lastro.registry.chart_txt import (
    MAX_CHART_BYTES,
    NOT_TEXT_MESSAGE,
    _read_chart_of_accounts,
)
from lastro.registry.cnpj import _validate_cnpj
from lastro.registry.contracts import (
    BankAccountSummary,
    ChartAccountEntry,
    ChartLoadSummary,
    ChartOfAccountsResult,
    ClassificationContext,
    ClientDetail,
    ClientNotAssignedError,
    ClientNotFoundError,
    ClientSummary,
    CnpjValidationResult,
    DuplicateCnpjError,
    DuplicateNicknameError,
    InvalidBankAccountDataError,
    InvalidClientDataError,
    InvalidRuleAccountError,
    InvalidTransitoryAccountError,
    LedgerAccountSummary,
    ManagerOnlyError,
    PartnerAccounts,
    PartnerSummary,
    RuleKind,
    TransitoryAccountSummary,
)

__all__ = [
    "CHART_TOO_LARGE_MESSAGE",
    "MAX_CHART_BYTES",
    "add_bank_account",
    "classification_context",
    "client_exists",
    "deactivate_client",
    "find_client_bank_account",
    "get_client",
    "get_configured_rule_codes",
    "get_partner_accounts",
    "get_rule_accounts",
    "get_transitory_account",
    "list_bank_accounts",
    "list_chart_of_accounts",
    "list_client_bank_accounts",
    "list_clients",
    "list_ledger_accounts",
    "list_partners",
    "load_chart_of_accounts",
    "lock_client",
    "partner_names",
    "read_chart_of_accounts",
    "register_client",
    "register_partner",
    "rename_client",
    "set_partner_account",
    "set_rule_account",
    "set_transitory_account",
    "update_bank_account",
    "validate_cnpj",
]

NAME_MAX_LENGTH = 255
EMPTY_NAME_MESSAGE = "Informe o nome do cliente."
LONG_NAME_MESSAGE = (
    f"O nome do cliente deve ter no máximo {NAME_MAX_LENGTH} caracteres."
)
EMPTY_PARTNER_NAME_MESSAGE = "Informe o nome do sócio."
LONG_PARTNER_NAME_MESSAGE = (
    f"O nome do sócio deve ter no máximo {NAME_MAX_LENGTH} caracteres."
)
MISSING_CHART_FILE_MESSAGE = "Envie o plano de contas em arquivo .txt."
# Upload over the limit: the same refusal the reader gives to a file over MAX_CHART_BYTES,
# used by the `api/` when the body is refused before it is parsed (plan CAD-05, D7).
CHART_TOO_LARGE_MESSAGE = NOT_TEXT_MESSAGE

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
    clean_name = _clean_client_name(name)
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


async def client_name(db: AsyncSession, firm_id: str, client_id: str) -> str | None:
    """Name of the active client of the firm, or None for a malformed id, a missing client or a
    deactivated one (ACE-05, c10).

    Passed by `api/` to `lastro.access.service.open_client_link`, which does not read
    `cliente` (ACE-05, answer 3). Never the CNPJ. Nothing is written.

    Args:
        db: database session, in the name of the firm.
        firm_id: firm of the link.
        client_id: client of the link.
    """
    try:
        parsed_id = UUID(client_id)
    except ValueError:
        return None
    return await repository.find_active_client_name(db, UUID(firm_id), parsed_id)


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


async def _own_client(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> tuple[UUID, UUID]:
    """Firm and client ids after the access rule allowed it (plan CAD-04, D1)."""
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    return firm_id, row.client_id


async def add_bank_account(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
    bank: str | None,
    nickname: str | None,
    first_month: str | None = None,
    last_month: str | None = None,
) -> BankAccountSummary:
    """Give a bank account to the member's client (CAD-04, c1, c2, c4, c5, c6, c8).

    Order: access (404, 403) -> data (422, order of plan answer P5) -> repeated nickname (409).

    Args:
        db: database session; committed only when the account is stored.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.
        bank: 3-digit bank code, spaces at the ends are ignored.
        nickname: nickname typed by the accountant.
        first_month: first month of use, `AAAA-MM`, optional.
        last_month: last month of use, `AAAA-MM`, optional.

    Raises:
        ClientNotFoundError: no access to the client (P-01).
        ClientNotAssignedError: manager who is not the responsible (P-09).
        InvalidBankAccountDataError: bank, nickname or months refused.
        DuplicateNicknameError: the client already has this nickname.
    """
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    valid = bank_accounts.validate_new_account(bank, nickname, first_month, last_month)
    try:
        await repository.lock_client(db, firm_id, parsed_client)
        existing = await repository.list_bank_accounts(db, firm_id, parsed_client)
        _check_nickname_free(existing, valid.nickname, None)
        row = await repository.insert_bank_account(
            db,
            firm_id,
            parsed_client,
            valid.bank,
            valid.nickname,
            valid.first_month,
            valid.last_month,
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return _account_summary(row)


async def list_bank_accounts(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> list[BankAccountSummary]:
    """Bank accounts of a client the member may open, in the order they were created (CAD-04).

    Raises:
        ClientNotFoundError: no access to the client (P-01).
        ClientNotAssignedError: manager who is not the responsible (P-09).
    """
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    rows = await repository.list_bank_accounts(db, firm_id, parsed_client)
    return [_account_summary(row) for row in rows]


async def find_client_bank_account(
    db: AsyncSession, firm_id: str, client_id: str, account_id: str
) -> BankAccountSummary | None:
    """Find one bank account of the client in the authorized link scope."""
    try:
        firm, client, account = UUID(firm_id), UUID(client_id), UUID(account_id)
    except ValueError:
        return None
    row = await repository.find_bank_account(db, firm, client, account)
    return None if row is None else _account_summary(row)


async def list_client_bank_accounts(
    db: AsyncSession, firm_id: str, client_id: str, month: date
) -> list[BankAccountSummary]:
    """List client accounts in use in the link's month, in creation order."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except ValueError:
        return []
    rows = await repository.list_bank_accounts(db, firm, client)
    return [
        _account_summary(row)
        for row in rows
        if (row.first_month is None or row.first_month <= month)
        and (row.last_month is None or month <= row.last_month)
    ]


async def update_bank_account(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    account_id: str,
    find_responsibles: FindResponsibles,
    changes: dict[str, str | None],
) -> BankAccountSummary:
    """Change nickname and months of use of an account; the bank never changes (CAD-04, c7).

    `changes` holds only the fields the request sent (plan answer P4): a missing field stays;
    `first_month` or `last_month` as None clears it; `nickname` None or empty is refused;
    `bank` equal to the stored one is accepted, any other is refused.

    Raises:
        ClientNotFoundError: no access to the client, or the account is not of this client.
        ClientNotAssignedError: manager who is not the responsible (P-09).
        InvalidBankAccountDataError: nickname, bank or months refused.
        DuplicateNicknameError: another account of the client has this nickname.
    """
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    try:
        parsed_account = UUID(account_id)
    except ValueError as error:
        raise ClientNotFoundError from error
    try:
        # Lock first, read after: a PATCH that waited here must see what the one before it
        # committed, or it would write back the old nickname or month (rubric CAD-04).
        await repository.lock_client(db, firm_id, parsed_client)
        current = await repository.find_bank_account(
            db, firm_id, parsed_client, parsed_account
        )
        if current is None:
            raise ClientNotFoundError

        nickname = current.nickname
        if "nickname" in changes:
            nickname = bank_accounts.clean_nickname(changes["nickname"])
        if "bank" in changes and (changes["bank"] or "").strip() != current.bank:
            raise InvalidBankAccountDataError(bank_accounts.BANK_CHANGE_MESSAGE)
        bank_accounts.check_nickname_length(nickname)
        first = current.first_month
        last = current.last_month
        if "first_month" in changes:
            first = bank_accounts.parse_month(changes["first_month"])
        if "last_month" in changes:
            last = bank_accounts.parse_month(changes["last_month"])
        bank_accounts.check_month_order(first, last)

        existing = await repository.list_bank_accounts(db, firm_id, parsed_client)
        _check_nickname_free(existing, nickname, parsed_account)
        await repository.update_bank_account(
            db, firm_id, parsed_client, parsed_account, nickname, first, last
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return _account_summary(
        repository.BankAccountRow(
            parsed_account, current.bank, nickname, current.currency, first, last
        )
    )


async def load_chart_of_accounts(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
    read_data: Callable[[], Awaitable[bytes | None]],
) -> ChartLoadSummary:
    """Validate and publish a new chart of accounts for the member's client (CAD-05).

    Order: access (404, 403) -> file presence and TXT validation (422, without writing) ->
    atomic replacement keeping version history and remapping configured analytic accounts.

    Args:
        db: database session; committed only when the new chart is stored.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.
        read_data: receives and parses the request body and returns the TXT bytes, or `None`
            when the file is missing or the multipart is malformed; it may raise
            `InvalidClientDataError(CHART_TOO_LARGE_MESSAGE)`. Only called after the access
            check, so the body of a member without access is never received nor parsed.

    Returns:
        Summary with counts before and after the load, tolerated errors and warnings.

    Raises:
        ClientNotFoundError: missing, malformed, other portfolio or other firm (P-01).
        ClientNotAssignedError: manager of the same firm who is not the responsible (P-09).
        InvalidClientDataError: missing file or TXT refused by `read_chart_of_accounts`.
    """
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    data = await read_data()
    if data is None:
        raise InvalidClientDataError(MISSING_CHART_FILE_MESSAGE)
    result = read_chart_of_accounts(data)
    if result.refusal is not None:
        raise InvalidClientDataError(result.refusal)

    try:
        previous_count = await _persist_chart(
            db,
            firm_id,
            parsed_client,
            UUID(membership.member_id),
            result.accounts,
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return ChartLoadSummary(
        previous_count=previous_count,
        current_count=len(result.accounts),
        errors=result.errors,
        warnings=result.warnings,
    )


async def list_chart_of_accounts(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> list[LedgerAccountSummary]:
    """Accounts of the client's current chart ordered by classification (CAD-05).

    Args:
        db: database session; nothing is written.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        Current chart accounts ordered by `codigo`, or `[]` when the client has no chart.

    Raises:
        ClientNotFoundError: missing, malformed, other portfolio or other firm (P-01).
        ClientNotAssignedError: manager of the same firm who is not the responsible (P-09).
    """
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    return await _current_ledger_summaries(db, firm_id, parsed_client)


async def list_ledger_accounts(
    db: AsyncSession, firm_id: str, client_id: str
) -> list[LedgerAccountSummary]:
    """Read the current chart for a caller that already authorized the client."""
    try:
        parsed_firm, parsed_client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return []
    return await _current_ledger_summaries(db, parsed_firm, parsed_client)


async def partner_names(db: AsyncSession, firm_id: str, client_id: str) -> list[str]:
    """Read active partner names for a caller that already authorized the client."""
    try:
        parsed_firm, parsed_client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return []
    partners = await repository.list_partners(db, parsed_firm, parsed_client)
    return [partner.name for partner in partners]


async def _current_ledger_summaries(
    db: AsyncSession, firm_id: UUID, client_id: UUID
) -> list[LedgerAccountSummary]:
    rows = await repository.list_current_chart_accounts(db, firm_id, client_id)
    code_by_id = {row.account_id: row.classification for row in rows}
    return [
        LedgerAccountSummary(
            account_id=str(row.account_id),
            reduced_code=row.reduced_code,
            classification=row.classification,
            name=row.name,
            kind=cast(Literal["S", "A"], row.kind),
            parent_classification=(
                code_by_id.get(row.parent_id) if row.parent_id is not None else None
            ),
        )
        for row in rows
    ]


def _transitory_summary(row: repository.LedgerAccountRow) -> TransitoryAccountSummary:
    return TransitoryAccountSummary(
        account_id=str(row.account_id), classification=row.classification, name=row.name
    )


async def get_transitory_account(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> TransitoryAccountSummary | None:
    """Show the client's configured transitory account after checking portfolio access."""
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    row = await repository.find_transitory_account(db, firm_id, parsed_client)
    return None if row is None else _transitory_summary(row)


async def set_transitory_account(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
    classification: str | None,
) -> TransitoryAccountSummary:
    """Choose an analytic account of the current chart; leave the previous one on refusal."""
    firm_id, parsed_client = await _own_client(
        db, membership, client_id, find_responsibles
    )
    if not classification:
        raise InvalidTransitoryAccountError(
            "Informe a classificação da conta transitória."
        )
    try:
        await repository.lock_client(db, firm_id, parsed_client)
        config = await repository.get_client_chart_config(db, firm_id, parsed_client)
        row = await repository.find_chart_account_by_classification(
            db, firm_id, parsed_client, config.current_chart_id, classification
        )
        if row is None:
            raise InvalidTransitoryAccountError(
                f"A conta {classification} não existe no plano de contas deste cliente."
            )
        if row.kind != "A":
            raise InvalidTransitoryAccountError(
                f"A conta {classification} é um grupo. Escolha uma conta analítica."
            )
        await repository.set_transitory_account_id(
            db, firm_id, parsed_client, row.account_id
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return _transitory_summary(row)


async def lock_client(db: AsyncSession, firm_id: str, client_id: str) -> None:
    """Lock the client row until the end of the caller's transaction.

    For modules that write per client and must not race another writer of the same client
    (CLA-01: suggestions and learned rules). Malformed ids lock nothing.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return
    await repository.lock_client(db, firm, client)


async def get_rule_accounts(
    db: AsyncSession, firm_id: str, client_id: str
) -> dict[RuleKind, str]:
    """Return rule-account codes still available to an authorized caller."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return {}
    return await repository.list_rule_accounts(db, firm, client)


async def set_rule_account(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    kind: RuleKind,
    account_code: str,
    member_id: str | None,
    now: datetime,
) -> LedgerAccountSummary:
    """Choose an analytic account of the current chart for an authorized client."""
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except ValueError as error:
        raise ClientNotFoundError from error
    try:
        await repository.lock_client(db, firm, client)
        if not await client_exists(db, firm_id, client_id):
            raise ClientNotFoundError
        selected = await _current_analytic_account(
            db,
            firm,
            client,
            account_code,
            "Carregue o plano de contas do cliente antes de indicar as contas das regras.",
        )
        updated_by = UUID(member_id) if member_id is not None else None
        await repository.upsert_rule_account(
            db, firm, client, kind, account_code, updated_by, now
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return selected


async def _current_analytic_account(
    db: AsyncSession,
    firm: UUID,
    client: UUID,
    account_code: str,
    no_chart_message: str,
) -> LedgerAccountSummary:
    """The analytic account `account_code` of the current chart, or the refusal to show.

    Shared by `set_rule_account` and `set_partner_account`; the client must be locked.

    Raises:
        InvalidRuleAccountError: no current chart (`no_chart_message`), code absent from the
            chart, or a group account.
    """
    config = await repository.get_client_chart_config(db, firm, client)
    if config.current_chart_id is None:
        raise InvalidRuleAccountError(no_chart_message)
    accounts = await _current_ledger_summaries(db, firm, client)
    selected = next(
        (account for account in accounts if account.classification == account_code),
        None,
    )
    if selected is None:
        raise InvalidRuleAccountError(f"A conta {account_code} não está no plano do cliente.")
    if selected.kind != "A":
        raise InvalidRuleAccountError(
            f"A conta {account_code} é um grupo. Escolha uma conta analítica do plano do cliente."
        )
    return selected


async def _persist_chart(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    imported_by: UUID,
    accounts: tuple[ChartAccountEntry, ...],
) -> int:
    """Lock the client, publish the new chart version and remap configured accounts (D3)."""
    await repository.lock_client(db, firm_id, client_id)
    config = await repository.get_client_chart_config(db, firm_id, client_id)
    previous_count = (
        0
        if config.current_chart_id is None
        else await repository.count_chart_accounts(
            db, firm_id, client_id, config.current_chart_id
        )
    )
    version = await repository.next_chart_version(db, firm_id, client_id)
    config_ids = [
        account_id
        for account_id in (
            config.transitory_id,
            config.partner_in_id,
            config.partner_out_id,
        )
        if account_id is not None
    ]
    old_config_codes = await repository.find_account_classifications(
        db, firm_id, client_id, config_ids
    )
    bank_links = await repository.list_bank_account_classifications(
        db, firm_id, client_id
    )

    if config.current_chart_id is not None:
        await repository.mark_chart_replaced(
            db, firm_id, client_id, config.current_chart_id
        )
    new_chart_id = await repository.insert_published_chart(
        db, firm_id, client_id, version, imported_by, datetime.now(UTC)
    )
    analytic_ids = await repository.insert_ledger_accounts(
        db, firm_id, client_id, new_chart_id, accounts
    )
    await repository.update_client_chart_config(
        db,
        firm_id,
        client_id,
        new_chart_id,
        _remap_account(config.transitory_id, old_config_codes, analytic_ids),
        _remap_account(config.partner_in_id, old_config_codes, analytic_ids),
        _remap_account(config.partner_out_id, old_config_codes, analytic_ids),
    )
    for bank_account_id, old_code in bank_links:
        await repository.update_bank_account_ledger(
            db, firm_id, client_id, bank_account_id, analytic_ids.get(old_code)
        )
    return previous_count


def _remap_account(
    old_id: UUID | None,
    old_codes: dict[UUID, str],
    analytic_ids: dict[str, UUID],
) -> UUID | None:
    """Resolve an old configured account id to the new chart's analytic account, or `None`."""
    if old_id is None:
        return None
    old_code = old_codes.get(old_id)
    return None if old_code is None else analytic_ids.get(old_code)


def _check_nickname_free(
    existing: list[repository.BankAccountRow], nickname: str, own_id: UUID | None
) -> None:
    wanted = bank_accounts.normalize_nickname(nickname)
    for row in existing:
        if row.account_id != own_id and (
            bank_accounts.normalize_nickname(row.nickname) == wanted
        ):
            raise DuplicateNicknameError


def _account_summary(row: repository.BankAccountRow) -> BankAccountSummary:
    return BankAccountSummary(
        account_id=str(row.account_id),
        bank=row.bank,
        bank_name=bank_name(row.bank) or "",
        nickname=row.nickname,
        currency=row.currency,
        first_month=bank_accounts.format_month(row.first_month),
        last_month=bank_accounts.format_month(row.last_month),
    )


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


# ---------------------------------------------------------------------------
# Final wave (NUC-06): one read for the classification and the partners' accounts.

NO_CHART_FOR_PARTNERS_MESSAGE = (
    "Carregue o plano de contas do cliente antes de indicar as contas dos sócios."
)
_PARTNER_DIRECTIONS = ("entrada", "saida")


async def classification_context(
    db: AsyncSession, firm_id: str, client_id: str
) -> ClassificationContext:
    """Everything the classification knows about a client, for a caller that authorized it.

    `rule_accounts` keeps only codes that are analytic accounts of the current chart (a code
    that left the chart becomes "without account"). A malformed id, or a client of another
    firm, reads an empty context. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return ClassificationContext((), {}, (), PartnerAccounts(None, None), None, "", ())
    transitory = await repository.find_transitory_account(db, firm, client)
    return ClassificationContext(
        accounts=tuple(await _current_ledger_summaries(db, firm, client)),
        rule_accounts=await repository.list_rule_accounts(db, firm, client),
        partners=tuple(await partner_names(db, firm_id, client_id)),
        partner_accounts=PartnerAccounts(
            *await repository.find_partner_account_codes(db, firm, client)
        ),
        transitory_code=None if transitory is None else transitory.classification,
        client_name=await client_name(db, firm_id, client_id) or "",
        bank_accounts=tuple(
            _account_summary(row)
            for row in await repository.list_bank_accounts(db, firm, client)
        ),
    )


async def get_partner_accounts(
    db: AsyncSession, firm_id: str, client_id: str
) -> PartnerAccounts:
    """The partners' inflow and outflow accounts in the current chart, for an authorized caller.

    A malformed id, or an account that is not in the current chart, reads `None`.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return PartnerAccounts(None, None)
    return PartnerAccounts(*await repository.find_partner_account_codes(db, firm, client))


async def set_partner_account(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    direction: str,
    account_code: str,
    member_id: str | None,
    now: datetime,
) -> LedgerAccountSummary:
    """Choose the analytic account of the current chart for money a partner put in or took out.

    Commits on success and rolls back on refusal, like `set_rule_account`. `member_id` and
    `now` keep the signature of `set_rule_account`; the client row has no author column and
    no migration is created for it (D-O).

    Args:
        db: session of the firm.
        firm_id: firm of the session.
        client_id: client already authorized by the caller.
        direction: `"entrada"` (money put in) or `"saida"` (money taken out).
        account_code: classification of the chosen account.
        member_id: member who chose it, or `None` (command line).
        now: time of the change.

    Raises:
        ValueError: `direction` is neither `"entrada"` nor `"saida"` (programming error).
        ClientNotFoundError: malformed id, or no such client in the firm.
        InvalidRuleAccountError: no current chart, code absent from it, or a group account.
    """
    if direction not in _PARTNER_DIRECTIONS:
        raise ValueError("direction must be 'entrada' or 'saida'")
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except ValueError as error:
        raise ClientNotFoundError from error
    try:
        await repository.lock_client(db, firm, client)
        if not await client_exists(db, firm_id, client_id):
            raise ClientNotFoundError
        selected = await _current_analytic_account(
            db, firm, client, account_code, NO_CHART_FOR_PARTNERS_MESSAGE
        )
        await repository.set_partner_account_id(
            db, firm, client, direction, UUID(selected.account_id)
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return selected


async def get_configured_rule_codes(
    db: AsyncSession, firm_id: str, client_id: str
) -> dict[RuleKind, str]:
    """Every saved rule-account code, even one that left the current chart (for CAD-09).

    Unlike `get_rule_accounts`, nothing is filtered, so the screen can say which code left
    the chart. A malformed id reads `{}`. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return {}
    return await repository.list_configured_rule_codes(db, firm, client)


def _clean_client_name(name: str) -> str:
    """Trimmed client name, or `InvalidClientDataError` when empty or too long."""
    clean_name = name.strip()
    if not clean_name:
        raise InvalidClientDataError(EMPTY_NAME_MESSAGE)
    if len(clean_name) > NAME_MAX_LENGTH:
        raise InvalidClientDataError(LONG_NAME_MESSAGE)
    return clean_name


async def rename_client(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    name: str,
    find_responsibles: FindResponsibles,
) -> ClientDetail:
    """Change the name of one client, if the access rule allows it (CAD-10, P-09).

    Access is checked before validating `name`.

    Args:
        db: database session; committed only when the name is stored.
        membership: membership of the session.
        client_id: id from the address.
        name: new name typed by the responsible member.
        find_responsibles: finds the active responsible member of each client.

    Returns:
        The client sheet with the new name and its active partners.

    Raises:
        ClientNotFoundError: missing, malformed or of another firm, or not visible.
        ClientNotAssignedError: manager of the same firm who is not the responsible.
        InvalidClientDataError: empty or too long name.
    """
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    clean_name = _clean_client_name(name)
    try:
        await repository.update_client_name(db, firm_id, row.client_id, clean_name)
        partners = await repository.list_partners(db, firm_id, row.client_id)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return ClientDetail(
        client_id=str(row.client_id),
        name=clean_name,
        cnpj=row.cnpj,
        partners=tuple(_partner_summary(partner) for partner in partners),
    )


async def deactivate_client(
    db: AsyncSession,
    membership: Membership,
    client_id: str,
    find_responsibles: FindResponsibles,
) -> None:
    """Deactivate a client: it leaves the portfolio and keeps its data (CAD-10, P-09).

    Doing it twice is not an error.

    Args:
        db: database session; committed only when the client is deactivated.
        membership: membership of the session.
        client_id: id from the address.
        find_responsibles: finds the active responsible member of each client.

    Raises:
        ClientNotFoundError: missing, malformed or of another firm, or not visible.
        ClientNotAssignedError: manager of the same firm who is not the responsible.
        ManagerOnlyError: the member is not the manager.
    """
    firm_id, row = await _require_client_access(
        db, membership, client_id, find_responsibles
    )
    if membership.role is not Role.MANAGER:
        raise ManagerOnlyError
    try:
        await repository.set_client_inactive(db, firm_id, row.client_id)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise


NO_CHART_FOR_BANK_LEDGER_MESSAGE = (
    "Carregue o plano de contas do cliente antes de indicar a conta contábil do banco."
)


async def set_bank_ledger_account(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    bank_account_id: str,
    account_code: str,
    member_id: str | None = None,
) -> LedgerAccountSummary:
    """Link one bank account to an analytic ledger account of the current chart (EXP-01).

    Caller already authorized the client (P-09). Commits on success, rolls back on error.

    Args:
        db: database session already serving the firm.
        firm_id: firm of the session.
        client_id: client owning the bank account.
        bank_account_id: bank account id to configure.
        account_code: classification code of an analytic account in the current chart.
        member_id: member who made the choice, or `None` (kept in signature per plan §6).

    Returns:
        The selected analytic ledger account.

    Raises:
        ClientNotFoundError: malformed id, client missing, or bank account not of this client.
        InvalidRuleAccountError: no current chart, code absent from chart, or group account.
    """
    _ = member_id
    try:
        firm, client, bank_account = (
            UUID(firm_id),
            UUID(client_id),
            UUID(bank_account_id),
        )
    except ValueError as error:
        raise ClientNotFoundError from error
    try:
        await repository.lock_client(db, firm, client)
        if not await client_exists(db, firm_id, client_id):
            raise ClientNotFoundError
        if await repository.find_bank_account(db, firm, client, bank_account) is None:
            raise ClientNotFoundError
        selected = await _current_analytic_account(
            db, firm, client, account_code, NO_CHART_FOR_BANK_LEDGER_MESSAGE
        )
        await repository.update_bank_account_ledger(
            db, firm, client, bank_account, UUID(selected.account_id)
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return selected


async def bank_account_ledger_codes(
    db: AsyncSession, firm_id: str, client_id: str
) -> dict[str, str]:
    """Current ledger-account classification of each configured bank account (EXP-01).

    Reads only accounts linked to an analytic account of the current chart. Malformed ids
    return `{}`. Nothing is written.
    """
    try:
        firm, client = UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return {}
    rows = await repository.list_current_bank_account_ledger_codes(db, firm, client)
    return {str(account_id): code for account_id, code in rows.items()}
