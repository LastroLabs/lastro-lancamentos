"""Creation of the FastAPI app (plan NUC-01, c2).

Other features register their routers under `API_V1_PREFIX`:

    app.include_router(router, prefix=API_V1_PREFIX)

Creating the app does not connect to the database; the first request that needs it does.
Uvicorn builds it with `uvicorn lastro.api.app:create_app --factory`.
"""

import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from lastro.ai.service import build_llm_client, load_name_protection_level
from lastro.api import (
    client_admin_routes,
    export_routes,
    public_question_routes,
    public_routes,
    question_routes,
    review_routes,
    routes,
    rule_account_routes,
    situation_routes,
    statement_routes,
)
from lastro.api.public_limit import PostgresPublicLinkLimiter, PublicLinkLimiter
from lastro.core.config import Settings, get_settings
from lastro.core.db import Database

API_V1_PREFIX = "/api/v1"

_PUBLIC_CODE = re.compile(rf"({re.escape(API_V1_PREFIX)}/publico/)[^/?#\s]+")
_ACCESS_LOGGER = "uvicorn.access"
_HTTP_CLIENT_LOGGER = "httpx"


class _MaskLinkCode(logging.Filter):
    """Hides the code of a client link in the access log of uvicorn (plan ACE-05, D8, c9).

    Uvicorn logs `'%s - "%s %s HTTP/%s" %d'` with the path and query in `record.args[2]`.
    Only the segment after `/api/v1/publico/` is replaced by `***`; the rest of the path, the
    query and every other path stay as they are.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str):
            record.args = (*args[:2], _PUBLIC_CODE.sub(r"\1***", args[2]), *args[3:])
        return True


class _MaskLinkCodeInMessage(logging.Filter):
    """Same masking for loggers that put the URL in the message, like the `httpx` client log."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if _PUBLIC_CODE.search(message):
            record.msg, record.args = _PUBLIC_CODE.sub(r"\1***", message), None
        return True


def _mask_link_code_in_access_log() -> None:
    """Install the filters once, however many apps are created in the process."""
    for name, filter_type in (
        (_ACCESS_LOGGER, _MaskLinkCode),
        (_HTTP_CLIENT_LOGGER, _MaskLinkCodeInMessage),
    ):
        target = logging.getLogger(name)
        if not any(isinstance(item, filter_type) for item in target.filters):
            target.addFilter(filter_type())


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app with its database holder and the /api/v1 routes.

    Args:
        settings: settings to use; when None, they are read from the environment.

    Returns:
        The FastAPI app. `app.state.settings` and `app.state.database` hold the settings and
        the lazy `Database` used by the routes; `app.state.llm_client` holds the AI adapter, or
        None when the AI is off (IA-05, `ai.service.build_llm_client`).

    Raises:
        ValueError: if the hosted configuration lacks an explicit proxy or shared key.
        InvalidNameProtectionLevelError: if `NAME_PROTECTION_LEVEL` is not a known level; the
            app does not start without name protection (IA-01, c4).
    """
    settings = settings or get_settings()
    if settings.hosted_api and (
        settings.link_counter_key is None
        or not settings.trusted_link_proxies
        or any(network.prefixlen == 0 for network in settings.trusted_link_proxies)
    ):
        raise ValueError(
            "ERRO: a API hospedada não pode iniciar. "
            "MOTIVO: falta a chave compartilhada, uma rede de proxy confiável, "
            "ou foi configurada uma rede que aceita qualquer endereço. "
            "CORREÇÃO: configure LASTRO_LINK_COUNTER_KEY e informe em "
            "LASTRO_TRUSTED_LINK_PROXIES apenas as redes dos proxies autorizados."
        )
    name_protection_level = load_name_protection_level()
    database = Database(settings.database_url)
    _mask_link_code_in_access_log()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await database.dispose()

    app = FastAPI(title="Lastro", lifespan=lifespan)
    app.state.settings = settings
    app.state.database = database
    app.state.name_protection_level = name_protection_level
    counter_key = settings.link_counter_key
    app.state.link_limiter = (
        PostgresPublicLinkLimiter(
            database, settings.link_attempts, counter_key.get_secret_value().encode()
        )
        if counter_key is not None
        else PublicLinkLimiter(settings.link_attempts)
    )
    app.state.llm_client = build_llm_client(settings)
    for error, handler in routes.EXCEPTION_HANDLERS.items():
        app.add_exception_handler(error, handler)
    app.include_router(routes.router, prefix=API_V1_PREFIX)
    # Read as module attributes when the app is built, so a test can swap them (DB-05, D4).
    for module in (
        statement_routes,
        review_routes,
        public_routes,
        public_question_routes,
        question_routes,
        rule_account_routes,
        export_routes,
        situation_routes,
        client_admin_routes,
    ):
        for error, handler in getattr(module, "ERROR_HANDLERS", {}).items():
            app.add_exception_handler(error, handler)
        app.include_router(module.router, prefix=API_V1_PREFIX)
    return app
