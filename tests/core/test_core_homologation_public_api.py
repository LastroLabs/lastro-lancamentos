"""Regression checks for the homologation public link limiter and upload boundary."""

import asyncio
import secrets
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from starlette.requests import Request

from lastro.access import service as access
from lastro.access.contracts import InvalidClientLinkError, OpenedClientLink
from lastro.api.app import create_app
from lastro.api.public_limit import PostgresPublicLinkLimiter, client_ip
from lastro.api.public_routes import _read_upload
from lastro.core.config import Settings
from lastro.core.db import Database, get_session
from lastro.uploads.contracts import RefusalKind, StatementRefusedError

PROXY = "192.0.2.8"
CLIENT_A = "198.51.100.10"
CLIENT_B = "203.0.113.11"
NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)
WINDOW = timedelta(minutes=15)
MAX_BYTES = 20 * 1024 * 1024


@pytest.mark.parametrize(
    ("peer", "forwarded", "expected"),
    [
        (PROXY, [CLIENT_A], CLIENT_A),
        (PROXY, ["2001:0db8:0:0::1"], "2001:db8::1"),
        (PROXY, [CLIENT_A, CLIENT_B], PROXY),
        (PROXY, ["not-an-address"], PROXY),
        (CLIENT_B, [CLIENT_A], CLIENT_B),
    ],
)
def test_homologation_client_ip_requires_trusted_peer(peer, forwarded, expected):
    settings = Settings(database_url="postgresql+psycopg://", trusted_link_proxies=[f"{PROXY}/32"])
    request = Request({
        "type": "http",
        "client": (peer, 1234),
        "headers": [(b"fly-client-ip", value.encode()) for value in forwarded],
    })
    assert client_ip(request, settings.trusted_link_proxies) == expected


def test_homologation_counter_unavailable_returns_problem_before_lookup(monkeypatch):
    def unavailable(_database):
        raise OperationalError(None, None, OSError("synthetic database failure"))

    async def unused_session():
        yield None

    monkeypatch.setattr(Database, "engine", property(unavailable))
    app = create_app(Settings(
        database_url="postgresql+psycopg://", link_counter_key=secrets.token_urlsafe(32),
    ))
    app.dependency_overrides[get_session] = unused_session
    with TestClient(app, client=(CLIENT_A, 1234)) as client:
        response = client.get(f"/api/v1/publico/{secrets.token_urlsafe(32)}")
    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Não foi possível abrir o link",
        "status": 503,
        "detail": (
            "A verificação das tentativas está temporariamente indisponível. "
            "Tente abrir o link de novo em alguns minutos."
        ),
    }


@pytest.mark.parametrize(
    ("has_key", "trusted_proxies"),
    [(False, [f"{PROXY}/32"]), (True, []), (True, ["0.0.0.0/0"])],
)
def test_homologation_startup_rejects_incomplete_ingress_settings(has_key, trusted_proxies):
    settings = Settings(
        database_url="postgresql+psycopg://",
        hosted_api=True,
        link_counter_key=secrets.token_urlsafe(32) if has_key else None,
        trusted_link_proxies=trusted_proxies,
    )
    with pytest.raises(ValueError) as error:
        create_app(settings)
    message = str(error.value)
    assert all(label in message for label in ("ERRO", "MOTIVO", "CORREÇÃO"))
    assert "LASTRO_LINK_COUNTER_KEY" in message
    assert "LASTRO_TRUSTED_LINK_PROXIES" in message


def test_homologation_opening_valid_link_does_not_count_refusal(migrated_database, monkeypatch):
    valid_code = secrets.token_urlsafe(32)
    invalid_code = secrets.token_urlsafe(32)

    async def open_link(_db, code, now, _load_name):
        if code != valid_code:
            raise InvalidClientLinkError
        return OpenedClientLink("Cliente Sintético", date(2026, 12, 1), now + WINDOW)

    monkeypatch.setattr(access, "open_client_link", open_link)
    settings = Settings(
        database_url=migrated_database.database_url,
        hosted_api=True,
        link_counter_key=secrets.token_urlsafe(32),
        link_attempts=1,
        trusted_link_proxies=[f"{PROXY}/32"],
    )
    with TestClient(create_app(settings), client=(PROXY, 1234)) as client:
        headers = {"Fly-Client-IP": CLIENT_A}
        valid_path = f"/api/v1/publico/{valid_code}"
        invalid_path = f"/api/v1/publico/{invalid_code}"
        assert client.get(valid_path, headers=headers).status_code == 200
        assert client.get(valid_path, headers=headers).status_code == 200
        assert client.get(invalid_path, headers=headers).status_code == 404
        assert client.get(valid_path, headers=headers).status_code == 429


def test_homologation_refusals_are_shared_atomically_between_instances(migrated_database):
    async def exercise():
        first, second = (Database(migrated_database.database_url) for _ in range(2))
        key = secrets.token_urlsafe(32).encode()
        one = PostgresPublicLinkLimiter(first, 20, key)
        two = PostgresPublicLinkLimiter(second, 20, key)
        try:
            await asyncio.gather(*(
                limiter.register_refusal(CLIENT_A, NOW)
                for limiter in (one, two)
                for _ in range(10)
            ))
            assert await one.seconds_paused(CLIENT_A, NOW) == 900
            assert await two.seconds_paused(CLIENT_A, NOW) == 900
            assert await two.seconds_paused(CLIENT_B, NOW) is None
            assert await two.seconds_paused(CLIENT_A, NOW + WINDOW) is None
            await two.register_refusal(CLIENT_A, NOW + WINDOW)
            assert await one.seconds_paused(CLIENT_A, NOW + WINDOW) is None
        finally:
            await first.dispose()
            await second.dispose()

    asyncio.run(exercise())


@pytest.mark.parametrize("extra_bytes", [0, 1])
def test_homologation_upload_enforces_file_size_separately_from_envelope(extra_bytes):
    account_id = str(UUID(int=1))
    multipart = httpx.Request(
        "POST", "https://example.test/",
        data={"bank_account_id": account_id},
        files={"file": ("synthetic.ofx", b"0" * (MAX_BYTES + extra_bytes))},
    )
    body = multipart.read()
    assert MAX_BYTES < len(body) < MAX_BYTES + 64 * 1024

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    headers = [(name.lower(), value) for name, value in multipart.headers.raw]
    request = Request({"type": "http", "headers": headers}, receive)
    if extra_bytes:
        with pytest.raises(StatementRefusedError) as error:
            asyncio.run(_read_upload(request, 20))
        assert error.value.kind is RefusalKind.TOO_LARGE
    else:
        returned_id, _, contents = asyncio.run(_read_upload(request, 20))
        assert (returned_id, len(contents)) == (account_id, MAX_BYTES)



def test_homologation_routes_share_refusals_after_request_teardown(migrated_database):
    settings = Settings(
        database_url=migrated_database.database_url,
        link_counter_key=secrets.token_urlsafe(32),
        link_attempts=2,
    )
    code = secrets.token_urlsafe(32)
    path = f"/api/v1/publico/{code}"
    with (
        TestClient(create_app(settings), client=(CLIENT_A, 1234)) as first,
        TestClient(create_app(settings), client=(CLIENT_A, 4321)) as second,
    ):
        assert first.get(path).status_code == 404
        assert second.get(f"{path}/bank-accounts").status_code == 404
        paused = first.post(f"{path}/statements")
        assert paused.status_code == 429
        assert 0 < int(paused.headers["retry-after"]) <= 900



def test_homologation_runtime_can_update_counters_without_ddl(migrated_database):
    from sqlalchemy import create_engine

    engine = create_engine(migrated_database.database_url)
    try:
        with engine.connect() as connection:
            privileges = connection.exec_driver_sql(
                "SELECT has_table_privilege(current_user, 'public.public_link_refusals', "
                "'SELECT,INSERT,UPDATE,DELETE'), "
                "has_table_privilege(current_user, 'public.public_link_refusals', 'TRUNCATE'), "
                "has_schema_privilege(current_user, 'public', 'CREATE')"
            ).one()
        assert tuple(privileges) == (True, False, False)
    finally:
        engine.dispose()
