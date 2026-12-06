"""Public account list and statement reception through a live client link (ENV-01)."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from lastro.access import service as access
from lastro.access.contracts import ClientLinkScope, InvalidClientLinkError
from lastro.api import statement_flow
from lastro.api.problems import Problem, problem
from lastro.api.public_limit import PublicLinkLimiter
from lastro.api.routes import TOO_MANY_DETAIL, TOO_MANY_TITLE, get_clock
from lastro.core.db import get_session
from lastro.registry import service as registry
from lastro.uploads import service as uploads
from lastro.uploads.contracts import (
    RefusalKind,
    StatementRefusedError,
    UploadOrigin,
    UploadScope,
)

router = APIRouter()
MULTIPART_MARGIN_BYTES = 64 * 1024
MISSING_FILE = "Escolha o arquivo do extrato e envie de novo."
WRONG_ACCOUNT = "Escolha uma das contas bancárias da lista."
TITLE = "Arquivo não aceito"

_STATEMENT_OPENAPI = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "title": "StatementUpload",
                    "type": "object",
                    "required": ["bank_account_id", "file"],
                    "properties": {
                        "bank_account_id": {"type": "string"},
                        "file": {"type": "string", "format": "binary"},
                    },
                }
            }
        },
    }
}


class PublicBankAccountResponse(BaseModel):
    bank_account_id: str
    nickname: str
    bank_code: str
    bank_name: str


class StatementResponse(BaseModel):
    result: str
    message: str
    transaction_count: int
    warnings: list[str]


async def _statement_refused(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, StatementRefusedError)
    if error.kind is RefusalKind.TOO_LARGE:
        status_code = status.HTTP_413_CONTENT_TOO_LARGE
    elif error.kind in (RefusalKind.DUPLICATE_FILE, RefusalKind.ALREADY_RECEIVED):
        status_code = status.HTTP_409_CONFLICT
    else:
        status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    return problem(status_code, TITLE, error.message)


ERROR_HANDLERS: dict[
    type[Exception], Callable[[Request, Exception], Awaitable[JSONResponse]]
] = {StatementRefusedError: _statement_refused}


async def _live_scope(
    request: Request, code: str, db: AsyncSession, now: datetime
) -> ClientLinkScope | JSONResponse:
    """Check the limiter before database work, counting only refused links."""
    limiter: PublicLinkLimiter = request.app.state.link_limiter
    caller = request.client.host if request.client else ""
    wait = limiter.seconds_paused(caller, now)
    if wait is not None:
        paused = problem(
            status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_TITLE, TOO_MANY_DETAIL
        )
        paused.headers["Retry-After"] = str(wait)
        return paused
    try:
        return await access.resolve_client_link(db, code, now, registry.client_name)
    except InvalidClientLinkError:
        limiter.register_refusal(caller, now)
        raise


# Shared by the new public question router. Keep existing callers on the same implementation.
live_scope = _live_scope


class _BodyTooLarge(Exception):
    pass


async def _limited_body(request: Request, cap: int) -> AsyncGenerator[bytes]:
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > cap:
            raise _BodyTooLarge
        yield chunk


async def _read_upload(request: Request, limit_mb: int) -> tuple[str, str, bytes]:
    """Read only a capped multipart body after the link has been checked."""
    limit = limit_mb * 1024 * 1024
    cap = limit + MULTIPART_MARGIN_BYTES
    too_large = StatementRefusedError(
        RefusalKind.TOO_LARGE,
        f"O arquivo passa de {limit_mb} MB. Exporte um período menor.",
    )
    if (
        request.headers.get("content-length", "").isdigit()
        and int(request.headers["content-length"]) > cap
    ):
        raise too_large
    if (
        not request.headers.get("content-type", "")
        .lower()
        .startswith("multipart/form-data")
    ):
        raise StatementRefusedError(RefusalKind.UNREADABLE, MISSING_FILE)
    try:
        form = await MultiPartParser(
            request.headers, _limited_body(request, cap)
        ).parse()
    except _BodyTooLarge:
        raise too_large from None
    except MultiPartException:
        raise StatementRefusedError(RefusalKind.UNREADABLE, MISSING_FILE) from None
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise StatementRefusedError(RefusalKind.UNREADABLE, MISSING_FILE)
        account_id = form.get("bank_account_id")
        if not isinstance(account_id, str):
            raise StatementRefusedError(RefusalKind.WRONG_ACCOUNT, WRONG_ACCOUNT)
        try:
            UUID(account_id)
        except ValueError:
            raise StatementRefusedError(
                RefusalKind.WRONG_ACCOUNT, WRONG_ACCOUNT
            ) from None
        data = await file.read(limit + 1)
        if len(data) > limit:
            raise too_large
        return account_id, file.filename or "", data
    finally:
        await form.close()


@router.get(
    "/publico/{code}/bank-accounts",
    response_model=list[PublicBankAccountResponse],
    responses={404: {"model": Problem}, 429: {"model": Problem}},
)
async def list_bank_accounts(
    request: Request,
    code: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> list[PublicBankAccountResponse] | JSONResponse:
    scope = await _live_scope(request, code, db, now)
    if isinstance(scope, JSONResponse):
        return scope
    accounts = await registry.list_client_bank_accounts(
        db, scope.firm_id, scope.client_id, scope.month
    )
    return [
        PublicBankAccountResponse(
            bank_account_id=account.account_id,
            nickname=account.nickname,
            bank_code=account.bank,
            bank_name=account.bank_name,
        )
        for account in sorted(accounts, key=lambda account: account.nickname.casefold())
    ]


@router.post(
    "/publico/{code}/statements",
    status_code=status.HTTP_201_CREATED,
    response_model=StatementResponse,
    responses={
        404: {"model": Problem},
        409: {"model": Problem},
        413: {"model": Problem},
        422: {"model": Problem},
        429: {"model": Problem},
    },
    openapi_extra=_STATEMENT_OPENAPI,
)
async def receive_statement(
    request: Request,
    code: str,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> StatementResponse | JSONResponse:
    scope = await _live_scope(request, code, db, now)
    if isinstance(scope, JSONResponse):
        return scope
    account_id, filename, data = await _read_upload(
        request, request.app.state.settings.upload_max_mb
    )
    received = await uploads.receive_statement(
        db,
        UploadScope(
            firm_id=scope.firm_id,
            client_id=scope.client_id,
            period_id=scope.period_id,
            month=scope.month,
            origin=UploadOrigin.LINK,
            link_id=scope.link_id,
            member_id=None,
        ),
        account_id,
        filename,
        data,
        now,
    )
    statement_flow.schedule_classification(
        request, background_tasks, scope.firm_id, scope.client_id, received.statement_id
    )
    return StatementResponse(
        result="recebido",
        message=received.message,
        transaction_count=received.new_count,
        warnings=list(received.warnings),
    )
