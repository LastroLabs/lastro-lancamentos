"""HTTP routes of the API, mounted under /api/v1 by `create_app()` (plan NUC-01, D4).

Session routes (plan ACE-01, D1 and D2): `POST /session` signs in, `GET /session` says who is
signed in and `DELETE /session` signs out. The token travels only in the `lastro_session`
cookie (`HttpOnly`, `Secure`, `SameSite=Lax`), kept by the browser up to the 12-hour cap;
the 2-hour idle expiry is decided on the server (plan D9). Protected routes of later
features depend on `require_signed_in_member`.

Client routes (plan CAD-03, D4 and D5; plan CAD-07): `POST /clients` registers a client
(manager only), `GET /clients` lists the visible ones, `GET /clients/{client_id}` opens the
client sheet with its partners, and `POST/GET /clients/{client_id}/partners` register and
list active partners. A missing client and a client of another firm get the same 404 body
(P-01).

Accountant routes (plan ACE-02): the manager registers accountants (`/accountants`), issues or
cancels an invitation (`/accountants/{id}/invitation`) and assigns a client
(`/clients/{id}/assignment`). `POST /invitations/accept` is the only one without a session.

Client link routes (plan ACE-05, D4): the active responsible creates a link for one period
(`POST /clients/{id}/links`) and invalidates it (`DELETE /clients/{id}/links/{link_id}`). The
client opens it without a session at `GET /publico/{code}` (I-6). Dates come from `get_clock`.
"""

from collections.abc import AsyncGenerator
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from lastro.access import service as access
from lastro.access.contracts import (
    AccountantAlreadyActiveError,
    AccountantNotFoundError,
    ClientAlreadyAssignedError,
    ClientWithoutAssignmentError,
    InvalidAccessDataError,
    InvalidClientLinkError,
    InvalidCredentialsError,
    InvalidInvitationError,
    IssuedClientLink,
    IssuedInvitation,
    MultipleFirmsError,
    OpenedClientLink,
    Responsible,
    ResponsibleNotFoundError,
    SessionEndedError,
    SignedInMember,
    TeamMember,
    UsernameTakenError,
)
from lastro.api.public_limit import PublicLinkLimiter
from lastro.core.contracts import Membership
from lastro.core.db import Database, get_database, get_session, is_database_reachable
from lastro.registry import service as registry
from lastro.registry.contracts import (
    BankAccountSummary,
    ClientDetail,
    ClientNotAssignedError,
    ClientNotFoundError,
    ClientSummary,
    DuplicateCnpjError,
    DuplicateNicknameError,
    InvalidBankAccountDataError,
    InvalidClientDataError,
    InvalidTransitoryAccountError,
    LedgerAccountSummary,
    ManagerOnlyError,
    PartnerSummary,
    TransitoryAccountSummary,
)

PROBLEM_JSON = "application/problem+json"
DATABASE_UNAVAILABLE_TITLE = "Serviço indisponível"
DATABASE_UNAVAILABLE_DETAIL = (
    "O banco de dados não está respondendo. Tente de novo em alguns minutos."
)

SESSION_COOKIE = "lastro_session"
SESSION_COOKIE_PATH = "/api"
UNAUTHORIZED_TITLE = "Sem acesso"
WRONG_CREDENTIALS_DETAIL = "Usuário ou senha incorretos."
SESSION_ENDED_DETAIL = "Sua sessão terminou. Entre de novo."
SIGN_IN_REQUIRED_DETAIL = "Entre para continuar."
MULTIPLE_FIRMS_TITLE = "Mais de um escritório"
MULTIPLE_FIRMS_DETAIL = (
    "Este usuário está em mais de um escritório. "
    "Peça ao chefe um usuário para cada escritório."
)

# Plan CAD-03, questions 1 and 3 to 5 (25/11).
INVALID_DATA_TITLE = "Dados inválidos"
FORBIDDEN_TITLE = "Ação não permitida"
MANAGER_ONLY_DETAIL = "Só o chefe do escritório pode fazer isso."
NOT_ASSIGNED_DETAIL = "Atribua este cliente a você para fazer isso."
NOT_FOUND_TITLE = "Cliente não encontrado"
NO_CLIENT_ACCESS_DETAIL = "Você não tem acesso a este cliente."
DUPLICATE_NICKNAME_TITLE = "Apelido já usado"
DUPLICATE_NICKNAME_DETAIL = (
    "Já existe uma conta com este apelido neste cliente. Use outro apelido."
)
DUPLICATE_CNPJ_TITLE = "CNPJ já cadastrado"
DUPLICATE_CNPJ_DETAIL = "Este CNPJ já está cadastrado no seu escritório."

# Plan ACE-02 (answers of 26/11).
ACCOUNTANT_NOT_FOUND_TITLE = "Contador não encontrado"
ACCOUNTANT_NOT_FOUND_DETAIL = "Contador não encontrado no seu escritório."
RESPONSIBLE_NOT_FOUND_TITLE = "Responsável não encontrado"
RESPONSIBLE_NOT_FOUND_DETAIL = "Responsável não encontrado no seu escritório."
USERNAME_TAKEN_TITLE = "Usuário já existe"
USERNAME_TAKEN_DETAIL = "Este usuário já existe. Escolha outro."
PASSWORD_CREATED_TITLE = "Senha já criada"
PASSWORD_CREATED_DETAIL = "Este contador já criou a senha."
DEAD_INVITATION_TITLE = "Convite inválido"
DEAD_INVITATION_DETAIL = (
    "Este convite não vale mais. Peça um novo ao chefe do escritório."
)
ALREADY_ASSIGNED_TITLE = "Cliente já atribuído"
ALREADY_ASSIGNED_DETAIL = "Este cliente já tem um responsável. Use a reatribuição."
WITHOUT_ASSIGNMENT_TITLE = "Cliente sem responsável"
WITHOUT_ASSIGNMENT_DETAIL = (
    "Este cliente ainda não tem responsável. Faça a primeira atribuição."
)
PASSWORD_CREATED_MESSAGE = "Senha criada. Agora é só entrar."

# Plan ACE-05, D4: one body for an unknown, invalidated or expired client link (c3).
DEAD_LINK_TITLE = "Link inválido"
DEAD_LINK_DETAIL = "Este link não vale mais. Peça um novo ao seu contador."
# Plan ACE-05, D11: the public route pauses an IP after too many refused links (c11).
TOO_MANY_TITLE = "Muitas tentativas"
TOO_MANY_DETAIL = (
    "Acesso pausado por 15 minutos depois de muitas tentativas. "
    "Espere e tente de novo, ou peça um novo link ao seu contador."
)
INVITATION_PATH_PREFIX = "/convite/"

router = APIRouter()


class HealthStatus(BaseModel):
    """Body of a healthy answer: the API is up and the database answered."""

    api: Literal["up"]
    database: Literal["connected"]


class Problem(BaseModel):
    """Error body in RFC 9457 (application/problem+json)."""

    type: str
    title: str
    status: int
    detail: str


class SignInRequest(BaseModel):
    """Credentials typed on the sign-in page. The password may be empty (ACE-01, c6)."""

    username: str
    password: str


class SessionIdentity(BaseModel):
    """Who is signed in. Never carries the password, its hash or the session token."""

    username: str
    name: str
    role: Literal["manager", "accountant"]
    firm_id: str
    firm_name: str


class ClientRequest(BaseModel):
    """Name and CNPJ typed by the manager. Emptiness and format are checked by the registry,
    so the user gets the message of the ficha, not a validation text in English."""

    name: str
    cnpj: str


class ClientResponse(BaseModel):
    """Client as shown to the member: never the firm id (plan CAD-03, D5)."""

    id: str
    name: str
    cnpj: str


class PartnerRequest(BaseModel):
    """Partner name typed by the responsible member. Emptiness and length are checked by
    the registry after access enforcement (plan CAD-07, D2)."""

    name: str


class PartnerResponse(BaseModel):
    """Active partner of a client: never carries the firm id (plan CAD-07, D5)."""

    id: str
    name: str


class ClientDetailResponse(ClientResponse):
    """Client sheet including its active partners (plan CAD-07, D5)."""

    partners: list[PartnerResponse]


class BankAccountRequest(BaseModel):
    """New bank account. Every field is optional here so the registry answers with the
    message of the ficha when one is missing (plan CAD-04, T5)."""

    bank: str | None = None
    nickname: str | None = None
    first_month: str | None = None
    last_month: str | None = None


class BankAccountPatch(BaseModel):
    """Fields to change; the registry looks at which ones were sent (plan answer P4)."""

    bank: str | None = None
    nickname: str | None = None
    first_month: str | None = None
    last_month: str | None = None


class BankAccountResponse(BaseModel):
    """Bank account as shown to the member: never the firm id."""

    id: str
    bank: str
    bank_name: str
    nickname: str
    currency: str
    first_month: str | None
    last_month: str | None


class ChartLoadResponse(BaseModel):
    """Outcome of loading a client's chart of accounts from a TXT file (CAD-05)."""

    previous_count: int
    current_count: int
    errors: list[str]
    warnings: list[str]


class LedgerAccountResponse(BaseModel):
    """Account in the client's current chart: never carries the firm id (CAD-05)."""

    id: str
    reduced_code: str | None
    classification: str
    name: str
    kind: Literal["S", "A"]
    parent_classification: str | None


class TransitoryAccountRequest(BaseModel):
    """Classification chosen from the current chart; the registry validates it."""

    classification: str | None = None


class TransitoryAccountResponse(BaseModel):
    """Configured analytic account, without the firm or client identifiers."""

    id: str
    classification: str
    name: str


class TransitoryAccountReadResponse(BaseModel):
    """Current transitory account, or null when none is configured."""

    account: TransitoryAccountResponse | None


class AccountantRequest(BaseModel):
    """Name and login typed by the manager; emptiness is checked by the access module."""

    name: str
    username: str


class AcceptInvitationRequest(BaseModel):
    """What the accountant sends from the invitation link."""

    invitation_code: str
    username: str
    password: str


class AssignmentRequest(BaseModel):
    """Member who becomes the responsible; the id is checked against the firm of the session."""

    member_id: str


class ClientLinkRequest(BaseModel):
    """Period of the link, as "MM/AAAA"; the format is checked by the access module after
    the access rule (P-09 (5)), so the user gets the message of the plan."""

    period: str


class ClientLinkResponse(BaseModel):
    """Link just created: the only time its code is shown (plan ACE-05, answer 6)."""

    id: str
    code: str
    period: str
    expires_at: datetime


class OpenedLinkResponse(BaseModel):
    """What the client sees from a valid link: never the CNPJ or any id (ACE-05, c8)."""

    client_name: str
    period: str
    expires_at: datetime


class PersonResponse(BaseModel):
    """Person of the firm in the manager's list. Never carries a code, hash or password."""

    id: str
    name: str
    username: str
    role: Literal["manager", "accountant"]
    status: Literal["ativo", "convite_pendente", "convite_vencido", "sem_convite"]


class InvitationResponse(PersonResponse):
    """Person with the invitation just issued: the only time the code is shown."""

    invitation_code: str
    invitation_path: str
    expires_at: datetime


class MessageResponse(BaseModel):
    """A short confirmation in plain Portuguese."""

    message: str


class ResponsibleResponse(BaseModel):
    """Active responsible of a client: id of the member, name and login."""

    id: str
    name: str
    username: str


class ClientListItem(BaseModel):
    """Client in the list: primary data and active responsible, nothing else (ACE-03, c6).

    Never the firm id, accounts, chart, transitory account, partners, links or statements
    (P-09). The detail and the registration keep `ClientResponse` (plan ACE-03, D1).
    """

    id: str
    name: str
    cnpj: str
    responsible: ResponsibleResponse | None


class AssignmentResponse(BaseModel):
    """Who is responsible for a client; `responsible` is null when no one is."""

    responsible: ResponsibleResponse | None


class SignInRequiredError(Exception):
    """A protected route was called without a session cookie."""


def get_clock() -> datetime:
    """FastAPI dependency: the app clock, now in UTC (ACE-05, plan D2).

    The client link is created, expires and is invalidated by this clock (plan D3); tests
    replace it with `app.dependency_overrides[get_clock]`. The database clock is not used.
    """
    return datetime.now(UTC)


def _problem(status_code: int, title: str, detail: str) -> JSONResponse:
    problem = Problem(
        type="about:blank", title=title, status=status_code, detail=detail
    )
    return JSONResponse(
        status_code=status_code, content=problem.model_dump(), media_type=PROBLEM_JSON
    )


def _unauthorized(detail: str) -> JSONResponse:
    return _problem(status.HTTP_401_UNAUTHORIZED, UNAUTHORIZED_TITLE, detail)


async def _invalid_credentials(_request: Request, _error: Exception) -> JSONResponse:
    return _unauthorized(WRONG_CREDENTIALS_DETAIL)


async def _session_ended(_request: Request, _error: Exception) -> JSONResponse:
    response = _unauthorized(SESSION_ENDED_DETAIL)
    response.delete_cookie(
        SESSION_COOKIE, path=SESSION_COOKIE_PATH, secure=True, httponly=True
    )
    return response


async def _sign_in_required(_request: Request, _error: Exception) -> JSONResponse:
    return _unauthorized(SIGN_IN_REQUIRED_DETAIL)


async def _multiple_firms(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, MULTIPLE_FIRMS_TITLE, MULTIPLE_FIRMS_DETAIL
    )


async def _invalid_client_data(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, InvalidClientDataError)
    return _problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


async def _manager_only(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(status.HTTP_403_FORBIDDEN, FORBIDDEN_TITLE, MANAGER_ONLY_DETAIL)


async def _client_not_assigned(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(status.HTTP_403_FORBIDDEN, FORBIDDEN_TITLE, NOT_ASSIGNED_DETAIL)


async def _client_not_found(_request: Request, _error: Exception) -> JSONResponse:
    # One body for a missing client and a client of another firm (P-01, c3).
    return _problem(status.HTTP_404_NOT_FOUND, NOT_FOUND_TITLE, NO_CLIENT_ACCESS_DETAIL)


async def _invalid_bank_account_data(
    _request: Request, error: Exception
) -> JSONResponse:
    assert isinstance(error, InvalidBankAccountDataError)
    return _problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


async def _invalid_transitory_account(
    _request: Request, error: Exception
) -> JSONResponse:
    assert isinstance(error, InvalidTransitoryAccountError)
    return _problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


async def _duplicate_nickname(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, DUPLICATE_NICKNAME_TITLE, DUPLICATE_NICKNAME_DETAIL
    )


async def _duplicate_cnpj(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, DUPLICATE_CNPJ_TITLE, DUPLICATE_CNPJ_DETAIL
    )


async def _accountant_not_found(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(
        status.HTTP_404_NOT_FOUND,
        ACCOUNTANT_NOT_FOUND_TITLE,
        ACCOUNTANT_NOT_FOUND_DETAIL,
    )


async def _responsible_not_found(_request: Request, _error: Exception) -> JSONResponse:
    return _problem(
        status.HTTP_404_NOT_FOUND,
        RESPONSIBLE_NOT_FOUND_TITLE,
        RESPONSIBLE_NOT_FOUND_DETAIL,
    )


async def _dead_invitation(_request: Request, _error: Exception) -> JSONResponse:
    # One body for the five ways an invitation can fail (c3).
    return _problem(
        status.HTTP_404_NOT_FOUND, DEAD_INVITATION_TITLE, DEAD_INVITATION_DETAIL
    )


async def _invalid_access_data(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, InvalidAccessDataError)
    return _problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT, INVALID_DATA_TITLE, error.message
    )


async def _username_taken(_request: Request, _error: Exception) -> JSONResponse:
    # Same body whichever firm owns the login (c4).
    return _problem(
        status.HTTP_409_CONFLICT, USERNAME_TAKEN_TITLE, USERNAME_TAKEN_DETAIL
    )


async def _accountant_already_active(
    _request: Request, _error: Exception
) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, PASSWORD_CREATED_TITLE, PASSWORD_CREATED_DETAIL
    )


async def _client_already_assigned(
    _request: Request, _error: Exception
) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, ALREADY_ASSIGNED_TITLE, ALREADY_ASSIGNED_DETAIL
    )


async def _client_without_assignment(
    _request: Request, _error: Exception
) -> JSONResponse:
    return _problem(
        status.HTTP_409_CONFLICT, WITHOUT_ASSIGNMENT_TITLE, WITHOUT_ASSIGNMENT_DETAIL
    )


async def _dead_link(_request: Request, _error: Exception) -> JSONResponse:
    # One body for unknown, invalidated and expired links (ACE-05, c3).
    return _problem(status.HTTP_404_NOT_FOUND, DEAD_LINK_TITLE, DEAD_LINK_DETAIL)


# Registered by `create_app()`: error answers in RFC 9457 (plans ACE-01 D6, D10 and
# CAD-03 D4; I-14).
EXCEPTION_HANDLERS = {
    InvalidCredentialsError: _invalid_credentials,
    MultipleFirmsError: _multiple_firms,
    SessionEndedError: _session_ended,
    SignInRequiredError: _sign_in_required,
    InvalidClientDataError: _invalid_client_data,
    ManagerOnlyError: _manager_only,
    ClientNotAssignedError: _client_not_assigned,
    ClientNotFoundError: _client_not_found,
    DuplicateCnpjError: _duplicate_cnpj,
    InvalidBankAccountDataError: _invalid_bank_account_data,
    InvalidTransitoryAccountError: _invalid_transitory_account,
    DuplicateNicknameError: _duplicate_nickname,
    AccountantNotFoundError: _accountant_not_found,
    ResponsibleNotFoundError: _responsible_not_found,
    InvalidInvitationError: _dead_invitation,
    InvalidAccessDataError: _invalid_access_data,
    UsernameTakenError: _username_taken,
    AccountantAlreadyActiveError: _accountant_already_active,
    ClientAlreadyAssignedError: _client_already_assigned,
    ClientWithoutAssignmentError: _client_without_assignment,
    InvalidClientLinkError: _dead_link,
}

UNAUTHORIZED_RESPONSES = {status.HTTP_401_UNAUTHORIZED: {"model": Problem}}


def _session_token(request: Request) -> str:
    cookie = request.cookies.get(SESSION_COOKIE)
    if not cookie:
        raise SignInRequiredError
    return cookie


async def require_signed_in_member(
    request: Request, db: Annotated[AsyncSession, Depends(get_session)]
) -> SignedInMember:
    """FastAPI dependency for protected routes: the member of the session cookie.

    Raises:
        SignInRequiredError: without the cookie (401 "Entre para continuar.").
        SessionEndedError: with a cookie that no longer opens a session (401 "Sua sessão
            terminou. Entre de novo.").
    """
    return await access.identify(db, _session_token(request))


def _identity(member: SignedInMember) -> SessionIdentity:
    return SessionIdentity(
        username=member.username,
        name=member.name,
        role=member.role.value,
        firm_id=member.firm_id,
        firm_name=member.firm_name,
    )


@router.get(
    "/health",
    response_model=HealthStatus,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Problem}},
)
async def health(
    database: Annotated[Database, Depends(get_database)],
) -> HealthStatus | JSONResponse:
    """Say whether the API and the database are up. No login; no internal detail."""
    if await is_database_reachable(database):
        return HealthStatus(api="up", database="connected")
    return _problem(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        DATABASE_UNAVAILABLE_TITLE,
        DATABASE_UNAVAILABLE_DETAIL,
    )


@router.post(
    "/session",
    response_model=SessionIdentity,
    responses={**UNAUTHORIZED_RESPONSES, status.HTTP_409_CONFLICT: {"model": Problem}},
)
async def sign_in(
    credentials: SignInRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> SessionIdentity:
    """Sign in with an individual login and open a session (ACE-01, c1, c2, c6; D10)."""
    opened = await access.sign_in(db, credentials.username, credentials.password)
    response.set_cookie(
        SESSION_COOKIE,
        opened.token,
        max_age=int(access.SESSION_MAX_DURATION.total_seconds()),
        path=SESSION_COOKIE_PATH,
        secure=True,
        httponly=True,
        samesite="lax",
    )
    return _identity(opened.member)


@router.get(
    "/session", response_model=SessionIdentity, responses=UNAUTHORIZED_RESPONSES
)
async def current_session(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
) -> SessionIdentity:
    """Say who is signed in: login, name, role and firm (ACE-01, c1, c3, c4 and c5)."""
    return _identity(member)


@router.delete(
    "/session",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=UNAUTHORIZED_RESPONSES,
)
async def sign_out(
    request: Request, db: Annotated[AsyncSession, Depends(get_session)]
) -> Response:
    """End the session now; the same cookie no longer gives access (ACE-01, c4)."""
    await access.sign_out(db, _session_token(request))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        SESSION_COOKIE, path=SESSION_COOKIE_PATH, secure=True, httponly=True
    )
    return response


def _membership(member: SignedInMember) -> Membership:
    """Membership for the access rule (plan CAD-03, D3).

    Active by construction: `identify` already refused an inactive user, membership or firm.
    """
    return Membership(
        member_id=member.member_id,
        firm_id=member.firm_id,
        role=member.role,
        is_active=True,
    )


def _client_response(client: ClientSummary) -> ClientResponse:
    return ClientResponse(id=client.client_id, name=client.name, cnpj=client.cnpj)


def _partner_response(partner: PartnerSummary) -> PartnerResponse:
    return PartnerResponse(id=partner.partner_id, name=partner.name)


def _client_detail_response(client: ClientDetail) -> ClientDetailResponse:
    return ClientDetailResponse(
        id=client.client_id,
        name=client.name,
        cnpj=client.cnpj,
        partners=[_partner_response(partner) for partner in client.partners],
    )


@router.post(
    "/clients",
    status_code=status.HTTP_201_CREATED,
    response_model=ClientResponse,
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_409_CONFLICT: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def register_client(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    body: ClientRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ClientResponse:
    """Register a client with name and CNPJ in the manager's firm (CAD-03, c1, c2, c4)."""
    client = await registry.register_client(
        db, _membership(member), body.name, body.cnpj
    )
    return _client_response(client)


@router.get(
    "/clients", response_model=list[ClientListItem], responses=UNAUTHORIZED_RESPONSES
)
async def list_clients(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[ClientListItem]:
    """Clients the member may see, each with its active responsible (CAD-03; ACE-03; P-09).

    The manager gets the whole firm; an accountant, only their portfolio (D-07).
    """
    clients = await registry.list_clients(
        db, _membership(member), access.responsible_member_ids
    )
    responsibles = await access.responsibles_of(
        db, member.firm_id, [client.client_id for client in clients]
    )
    return [
        ClientListItem(
            id=client.client_id,
            name=client.name,
            cnpj=client.cnpj,
            responsible=_responsible_response(responsibles.get(client.client_id)),
        )
        for client in clients
    ]


@router.get(
    "/clients/{client_id}",
    response_model=ClientDetailResponse,
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_404_NOT_FOUND: {"model": Problem},
    },
)
async def get_client(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ClientDetailResponse:
    """Open one client sheet with its partners; missing or of another firm: the same 404
    (CAD-03, c3; CAD-07, c1, c3; P-01)."""
    client = await registry.get_client(
        db, _membership(member), client_id, access.responsible_member_ids
    )
    return _client_detail_response(client)


@router.post(
    "/clients/{client_id}/partners",
    status_code=status.HTTP_201_CREATED,
    response_model=PartnerResponse,
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def register_partner(
    client_id: str,
    body: PartnerRequest,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> PartnerResponse:
    """Register a partner for one client; access is checked before validating the name
    (CAD-07, c1, c2, c4, c5; P-01, P-09)."""
    partner = await registry.register_partner(
        db, _membership(member), client_id, body.name, access.responsible_member_ids
    )
    return _partner_response(partner)


@router.get(
    "/clients/{client_id}/partners",
    response_model=list[PartnerResponse],
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_404_NOT_FOUND: {"model": Problem},
    },
)
async def list_partners(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[PartnerResponse]:
    """List active partners of one client (CAD-07, c1, c3, c4, c5; P-01, P-09)."""
    partners = await registry.list_partners(
        db, _membership(member), client_id, access.responsible_member_ids
    )
    return [_partner_response(partner) for partner in partners]


def _account_response(account: BankAccountSummary) -> BankAccountResponse:
    return BankAccountResponse(
        id=account.account_id,
        bank=account.bank,
        bank_name=account.bank_name,
        nickname=account.nickname,
        currency=account.currency,
        first_month=account.first_month,
        last_month=account.last_month,
    )


ACCOUNT_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
}


@router.post(
    "/clients/{client_id}/bank-accounts",
    status_code=status.HTTP_201_CREATED,
    response_model=BankAccountResponse,
    responses={
        **ACCOUNT_RESPONSES,
        status.HTTP_409_CONFLICT: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def add_bank_account(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    body: BankAccountRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> BankAccountResponse:
    """Give a bank account to the client (CAD-04, c1, c2, c4, c5, c6, c8)."""
    account = await registry.add_bank_account(
        db,
        _membership(member),
        client_id,
        access.responsible_member_ids,
        body.bank,
        body.nickname,
        body.first_month,
        body.last_month,
    )
    return _account_response(account)


@router.get(
    "/clients/{client_id}/bank-accounts",
    response_model=list[BankAccountResponse],
    responses=ACCOUNT_RESPONSES,
)
async def list_bank_accounts(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[BankAccountResponse]:
    """List the bank accounts of the client (CAD-04, c1, c3, c8)."""
    accounts = await registry.list_bank_accounts(
        db, _membership(member), client_id, access.responsible_member_ids
    )
    return [_account_response(account) for account in accounts]


@router.patch(
    "/clients/{client_id}/bank-accounts/{account_id}",
    response_model=BankAccountResponse,
    responses={
        **ACCOUNT_RESPONSES,
        status.HTTP_409_CONFLICT: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def update_bank_account(
    client_id: str,
    account_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    body: BankAccountPatch,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> BankAccountResponse:
    """Change nickname and months of use of an account; there is no delete (CAD-04, c7)."""
    changes = {name: getattr(body, name) for name in body.model_fields_set}
    account = await registry.update_bank_account(
        db,
        _membership(member),
        client_id,
        account_id,
        access.responsible_member_ids,
        changes,
    )
    return _account_response(account)


def _ledger_account_response(account: LedgerAccountSummary) -> LedgerAccountResponse:
    return LedgerAccountResponse(
        id=account.account_id,
        reduced_code=account.reduced_code,
        classification=account.classification,
        name=account.name,
        kind=account.kind,
        parent_classification=account.parent_classification,
    )


# Room for the multipart framing of one file part (boundary and part headers) above the TXT
# limit. A larger body is refused while it is received, before it is parsed (plan CAD-05, D7).
CHART_MULTIPART_MARGIN_BYTES = 64 * 1024
CHART_BODY_LIMIT_BYTES = registry.MAX_CHART_BYTES + CHART_MULTIPART_MARGIN_BYTES

# The route reads the body itself (no `File()` parameter), so FastAPI does not parse the
# multipart before the session and the access are checked; the body is declared here.
_CHART_UPLOAD_OPENAPI = {
    "requestBody": {
        "content": {
            "multipart/form-data": {
                "schema": {
                    "title": "ChartUpload",
                    "type": "object",
                    "properties": {
                        "file": {
                            "title": "File",
                            "type": "string",
                            "contentMediaType": "application/octet-stream",
                        }
                    },
                }
            }
        }
    }
}


class _ChartBodyTooLargeError(Exception):
    """The request body went over `CHART_BODY_LIMIT_BYTES` while it was received."""


async def _limited_body(request: Request) -> AsyncGenerator[bytes]:
    """Chunks of the request body, stopping as soon as they go over the limit."""
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > CHART_BODY_LIMIT_BYTES:
            raise _ChartBodyTooLargeError
        yield chunk


async def _read_chart_upload(request: Request) -> bytes | None:
    """TXT bytes of the `file` part, or `None` when missing or the multipart is malformed.

    Called by the service only after the access check (plan CAD-05, D2 and D7).

    Raises:
        InvalidClientDataError: body over `CHART_BODY_LIMIT_BYTES` (declared or received).
    """
    content_type = request.headers.get("content-type", "").lower()
    if not content_type.startswith("multipart/form-data"):
        return None
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > CHART_BODY_LIMIT_BYTES:
        raise InvalidClientDataError(registry.CHART_TOO_LARGE_MESSAGE)
    parser = MultiPartParser(request.headers, _limited_body(request))
    try:
        form = await parser.parse()
    except _ChartBodyTooLargeError:
        raise InvalidClientDataError(registry.CHART_TOO_LARGE_MESSAGE) from None
    except MultiPartException:
        return None
    try:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            return None
        return await upload.read(registry.MAX_CHART_BYTES + 1)
    finally:
        await form.close()


@router.post(
    "/clients/{client_id}/chart-of-accounts",
    status_code=status.HTTP_201_CREATED,
    response_model=ChartLoadResponse,
    responses={
        **ACCOUNT_RESPONSES,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
    openapi_extra=_CHART_UPLOAD_OPENAPI,
)
async def load_chart_of_accounts(
    client_id: str,
    request: Request,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ChartLoadResponse:
    """Load a new published chart of accounts from a fixed-width TXT file (CAD-05)."""

    async def read_data() -> bytes | None:
        return await _read_chart_upload(request)

    summary = await registry.load_chart_of_accounts(
        db, _membership(member), client_id, access.responsible_member_ids, read_data
    )
    return ChartLoadResponse(
        previous_count=summary.previous_count,
        current_count=summary.current_count,
        errors=list(summary.errors),
        warnings=list(summary.warnings),
    )


@router.get(
    "/clients/{client_id}/chart-of-accounts",
    response_model=list[LedgerAccountResponse],
    responses=ACCOUNT_RESPONSES,
)
async def list_chart_of_accounts(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[LedgerAccountResponse]:
    """List the accounts of the client's current chart of accounts (CAD-05)."""
    accounts = await registry.list_chart_of_accounts(
        db, _membership(member), client_id, access.responsible_member_ids
    )
    return [_ledger_account_response(account) for account in accounts]


def _transitory_account_response(
    account: TransitoryAccountSummary,
) -> TransitoryAccountResponse:
    return TransitoryAccountResponse(
        id=account.account_id,
        classification=account.classification,
        name=account.name,
    )


TRANSITORY_ACCOUNT_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
}


@router.get(
    "/clients/{client_id}/transitory-account",
    response_model=TransitoryAccountReadResponse,
    responses=TRANSITORY_ACCOUNT_RESPONSES,
)
async def get_transitory_account(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> TransitoryAccountReadResponse:
    """Show the client's configured transitory account (CAD-06)."""
    account = await registry.get_transitory_account(
        db, _membership(member), client_id, access.responsible_member_ids
    )
    return TransitoryAccountReadResponse(
        account=None if account is None else _transitory_account_response(account)
    )


@router.put(
    "/clients/{client_id}/transitory-account",
    response_model=TransitoryAccountResponse,
    responses={
        **TRANSITORY_ACCOUNT_RESPONSES,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def set_transitory_account(
    client_id: str,
    body: TransitoryAccountRequest,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> TransitoryAccountResponse:
    """Choose an analytic account of the current chart as transitory (CAD-06)."""
    account = await registry.set_transitory_account(
        db,
        _membership(member),
        client_id,
        access.responsible_member_ids,
        body.classification,
    )
    return _transitory_account_response(account)


def _invitation_validity(request: Request) -> timedelta:
    return timedelta(hours=request.app.state.settings.invitation_hours)


def _person_response(person: TeamMember) -> PersonResponse:
    return PersonResponse(
        id=person.member_id,
        name=person.name,
        username=person.username,
        role=person.role.value,
        status=person.status.value,
    )


def _invitation_response(issued: IssuedInvitation) -> InvitationResponse:
    return InvitationResponse(
        **_person_response(issued.member).model_dump(),
        invitation_code=issued.code,
        invitation_path=f"{INVITATION_PATH_PREFIX}{issued.code}",
        expires_at=issued.expires_at,
    )


MANAGER_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
}


@router.post(
    "/accountants",
    status_code=status.HTTP_201_CREATED,
    response_model=InvitationResponse,
    responses={
        **MANAGER_RESPONSES,
        status.HTTP_409_CONFLICT: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def register_accountant(
    request: Request,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    body: AccountantRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> InvitationResponse:
    """Register an accountant without a password; the invitation code comes back once
    (ACE-02, c1, c4, c8)."""
    issued = await access.register_accountant(
        db, _membership(member), body.name, body.username, _invitation_validity(request)
    )
    return _invitation_response(issued)


@router.get(
    "/accountants", response_model=list[PersonResponse], responses=MANAGER_RESPONSES
)
async def list_accountants(
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> list[PersonResponse]:
    """People of the firm, the manager included, with their password situation (ACE-02, c1)."""
    people = await access.list_team(db, _membership(member))
    return [_person_response(person) for person in people]


@router.post(
    "/accountants/{member_id}/invitation",
    status_code=status.HTTP_201_CREATED,
    response_model=InvitationResponse,
    responses={
        **MANAGER_RESPONSES,
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_409_CONFLICT: {"model": Problem},
    },
)
async def issue_invitation(
    request: Request,
    member_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> InvitationResponse:
    """Issue a new invitation; the previous code stops working (ACE-02, c5, c8, c9)."""
    issued = await access.issue_invitation(
        db, _membership(member), member_id, _invitation_validity(request)
    )
    return _invitation_response(issued)


@router.delete(
    "/accountants/{member_id}/invitation",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**MANAGER_RESPONSES, status.HTTP_404_NOT_FOUND: {"model": Problem}},
)
async def cancel_invitation(
    member_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    """Cancel the pending invitation; 204 even when there is none (ACE-02, c5, c8)."""
    await access.cancel_invitation(db, _membership(member), member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/invitations/accept",
    response_model=MessageResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def accept_invitation(
    body: AcceptInvitationRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
) -> MessageResponse:
    """Create the accountant's password from the invitation, without a session (ACE-02, c2, c3, c11)."""
    await access.accept_invitation(
        db, body.invitation_code, body.username, body.password
    )
    return MessageResponse(message=PASSWORD_CREATED_MESSAGE)


@router.post(
    "/clients/{client_id}/assignment",
    status_code=status.HTTP_201_CREATED,
    response_model=AssignmentResponse,
    responses={
        **MANAGER_RESPONSES,
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_409_CONFLICT: {"model": Problem},
    },
)
async def assign_client(
    client_id: str,
    body: AssignmentRequest,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse:
    """Assign a client without a responsible to an active member (ACE-02, c6, c7, c8, c9)."""
    membership = _membership(member)
    await access.assign_client(
        db, membership, client_id, body.member_id, registry.client_exists
    )
    responsible = await access.get_responsible(
        db, membership, client_id, registry.client_exists
    )
    return AssignmentResponse(responsible=_responsible_response(responsible))


@router.put(
    "/clients/{client_id}/assignment",
    response_model=AssignmentResponse,
    responses={
        **MANAGER_RESPONSES,
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_409_CONFLICT: {"model": Problem},
    },
)
async def reassign_client(
    client_id: str,
    body: AssignmentRequest,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse:
    """Replace a client's active responsible and revoke the old portfolio access (ACE-04)."""
    membership = _membership(member)
    await access.reassign_client(
        db, membership, client_id, body.member_id, registry.client_exists
    )
    responsible = await access.get_responsible(
        db, membership, client_id, registry.client_exists
    )
    return AssignmentResponse(responsible=_responsible_response(responsible))


@router.get(
    "/clients/{client_id}/assignment",
    response_model=AssignmentResponse,
    responses={**UNAUTHORIZED_RESPONSES, status.HTTP_404_NOT_FOUND: {"model": Problem}},
)
async def get_assignment(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse:
    """Say who is responsible for a client, or null (ACE-02, c6, c7)."""
    responsible = await access.get_responsible(
        db, _membership(member), client_id, registry.client_exists
    )
    return AssignmentResponse(responsible=_responsible_response(responsible))


def _responsible_response(
    responsible: Responsible | None,
) -> ResponsibleResponse | None:
    if responsible is None:
        return None
    return ResponsibleResponse(
        id=responsible.member_id, name=responsible.name, username=responsible.username
    )


def _link_validity(request: Request) -> timedelta:
    return timedelta(days=request.app.state.settings.link_days)


def _period_text(month: date) -> str:
    return f"{month.month:02d}/{month.year:04d}"


def _client_link_response(issued: IssuedClientLink) -> ClientLinkResponse:
    return ClientLinkResponse(
        id=issued.link_id,
        code=issued.code,
        period=_period_text(issued.period),
        expires_at=issued.expires_at,
    )


def _opened_link_response(opened: OpenedClientLink) -> OpenedLinkResponse:
    return OpenedLinkResponse(
        client_name=opened.client_name,
        period=_period_text(opened.period),
        expires_at=opened.expires_at,
    )


@router.post(
    "/clients/{client_id}/links",
    status_code=status.HTTP_201_CREATED,
    response_model=ClientLinkResponse,
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def issue_client_link(
    request: Request,
    client_id: str,
    body: ClientLinkRequest,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> ClientLinkResponse:
    """Create a link for the client to send one period; the code comes back once
    (ACE-05, c1, c2, c4, c5, c6)."""
    issued = await access.issue_client_link(
        db,
        _membership(member),
        client_id,
        body.period,
        now,
        _link_validity(request),
        registry.client_exists,
    )
    return _client_link_response(issued)


@router.delete(
    "/clients/{client_id}/links/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED_RESPONSES,
        status.HTTP_403_FORBIDDEN: {"model": Problem},
        status.HTTP_404_NOT_FOUND: {"model": Problem},
    },
)
async def revoke_client_link(
    client_id: str,
    link_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> Response:
    """Invalidate a link of the client; 204 also when it was already invalidated or expired
    (ACE-05, c3 to c6)."""
    await access.revoke_client_link(
        db, _membership(member), client_id, link_id, now, registry.client_exists
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/publico/{code}",
    response_model=OpenedLinkResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": Problem},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": Problem},
    },
)
async def open_client_link(
    request: Request,
    code: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> OpenedLinkResponse | JSONResponse:
    """Open a client link without a session: only its client and period (ACE-05, c2, c3,
    c7, c8). Query string and body are ignored.

    An IP with too many refused links is paused with 429 before the database is read (c11);
    a valid link never counts as a refusal.
    """
    limiter: PublicLinkLimiter = request.app.state.link_limiter
    caller = request.client.host if request.client else ""
    wait = limiter.seconds_paused(caller, now)
    if wait is not None:
        paused = _problem(
            status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_TITLE, TOO_MANY_DETAIL
        )
        paused.headers["Retry-After"] = str(wait)
        return paused
    try:
        opened = await access.open_client_link(db, code, now, registry.client_name)
    except InvalidClientLinkError:
        limiter.register_refusal(caller, now)
        raise
    return _opened_link_response(opened)
