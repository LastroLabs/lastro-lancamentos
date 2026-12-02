# Own database at `head` (fixture `head_database` below, the same pattern as test_login.py), not
# `migrated_database` of tests/access/conftest.py: that one is pinned to revision 0002 on purpose
# ("Keep DB-01 checks pinned to revision 0002", added in ad75c6f, kept as a template copy in
# 424bb38) and 0002 has no `competencia`, `link_cliente` or `buscar_link_por_hash`. Moving it to
# `head` was tried on 01/12/2026: 68 DB-01 schema tests of test_identity_schema.py fail (catalog
# vs. models, required columns, checks, hash uniqueness, foreign keys of another firm, ...); no
# ACE-02 test depends on it.
"""ACE-05: client link with a validity, that the responsible can invalidate (c1 to c11).

The thirteen names of `features/ACE-05.json`: c1 to c8 (T1) and c9 to c11 (T8, T10, T11, written
after the criteria were approved in PR #101). The extra tests at the end (T12) cover the review
of PR #104 (comments 1 and 3: the cap and the sweep of the limiter, plan D12, and the error paths
of generating and invalidating) and stay outside `verificacao`.

Routes and fields follow `planos/ACE-05/plan.md` (D4 and answers 3 to 6):

    POST   /api/v1/clients/{client_id}/links            {period: "MM/AAAA"} -> 201 {id, code, period, expires_at}
    DELETE /api/v1/clients/{client_id}/links/{link_id}  -> 204
    GET    /api/v1/publico/{code}   (no sign-in)        -> 200 {client_name, period, expires_at} | 404

The app clock is the FastAPI dependency `lastro.api.routes.get_clock` (D2), overridden here with
a fixed instant; the database clock is never touched. The validity comes from `LASTRO_LINK_DIAS`
(`DECISIONS.md`, ACE-05/Q2).

The API runs with `create_app()` against the Testcontainers PostgreSQL migrated to `head`. One app
per test; each person uses its own `TestClient` on it (its own session cookie), and the client
opens the link with a `TestClient` without a cookie. Firms, people, clients and assignments are
written straight to the database as the superuser, so a missing route fails only the step under
test. Passwords are generated at run time. No real data: ESC-1, ESC-2, EMP-n, chefe_1,
contador_a... and random 14-digit CNPJs that are never committed.
"""

import hashlib
import logging
import secrets
import socket
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie

import httpx
import psycopg
import pytest
import uvicorn
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from lastro.access.service import hash_password
from lastro.api import routes
from lastro.api.app import create_app
from lastro.core.config import Settings

BASE_URL = "https://testserver"
SUPERUSER = "postgres"
SESSION_PATH = "/api/v1/session"
PUBLIC_PATH = "/api/v1/publico"
PROBLEM_JSON = "application/problem+json"

MSG_DEAD_LINK = "Este link não vale mais. Peça um novo ao seu contador."
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."

FIRM_1, FIRM_2 = "ESC-1", "ESC-2"
PERIOD = "10/2026"
NEXT_PERIOD = "11/2026"
# Generation instant of every link, by the app clock (D2, D3).
T0 = datetime(2026, 10, 1, 12, 0, 0, tzinfo=UTC)
DEFAULT_VALIDITY = timedelta(days=7)
ONE_SECOND = timedelta(seconds=1)
MIN_CODE_LENGTH = 43
GENERATIONS = 1000


# ---------------------------------------------------------------------------
# State of the examples
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Person:
    login: str
    password: str
    member_id: str


@dataclass(frozen=True)
class World:
    database: object
    firm_ids: dict  # firm -> id
    people: dict  # login -> Person
    clients: dict  # EMP-n -> id


def _connect(database):
    return psycopg.connect(**database.conninfo(SUPERUSER), autocommit=True)


@pytest.fixture
def head_database(database_templates):
    """Fresh database with every migration applied (copy of the `head` template)."""
    with database_templates.cloned("head") as database:
        yield database


@pytest.fixture
def world(head_database):
    """ESC-1 (chefe_1, contador_a, contador_b) and ESC-2 (chefe_2).

    EMP-1 and EMP-2 are assigned to contador_a, EMP-4 to chefe_1; all in ESC-1.
    """
    seed = {
        FIRM_1: (
            ("chefe_1", "chefe"),
            ("contador_a", "contador"),
            ("contador_b", "contador"),
        ),
        FIRM_2: (("chefe_2", "chefe"),),
    }
    firm_ids, people, clients = {}, {}, {}
    with _connect(head_database) as conn:
        for firm, members in seed.items():
            firm_ids[firm] = str(
                conn.execute(
                    "INSERT INTO escritorio (nome) VALUES (%s) RETURNING id", (firm,)
                ).fetchone()[0]
            )
            for login, role in members:
                password = secrets.token_urlsafe(12)
                user_id = conn.execute(
                    "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
                    " VALUES (%s, %s, %s) RETURNING id",
                    (login, f"Pessoa Teste {login}", hash_password(password)),
                ).fetchone()[0]
                member_id = conn.execute(
                    "INSERT INTO membro (escritorio_id, usuario_id, papel)"
                    " VALUES (%s, %s, %s) RETURNING id",
                    (firm_ids[firm], user_id, role),
                ).fetchone()[0]
                people[login] = Person(login, password, str(member_id))
        for name, responsible in (
            ("EMP-1", "contador_a"),
            ("EMP-2", "contador_a"),
            ("EMP-4", "chefe_1"),
        ):
            client_id = conn.execute(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (
                    firm_ids[FIRM_1],
                    f"{name} TESTE ACE05",
                    f"{secrets.randbelow(10**14):014d}",
                ),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO atribuicao (escritorio_id, cliente_id, membro_id, atribuido_por,"
                " inicio) VALUES (%s, %s, %s, %s, now())",
                (
                    firm_ids[FIRM_1],
                    client_id,
                    people[responsible].member_id,
                    people["chefe_1"].member_id,
                ),
            )
            clients[name] = str(client_id)
    return World(head_database, firm_ids, people, clients)


def _client_name(name: str) -> str:
    return f"{name} TESTE ACE05"


def _count_links(world: World, client: str) -> int:
    with _connect(world.database) as conn:
        return conn.execute(
            "SELECT count(*) FROM link_cliente WHERE cliente_id = %s",
            (world.clients[client],),
        ).fetchone()[0]


def _period_id(world: World, client: str, first_day: str) -> str:
    with _connect(world.database) as conn:
        return str(
            conn.execute(
                "SELECT id FROM competencia WHERE cliente_id = %s AND mes = %s",
                (world.clients[client], first_day),
            ).fetchone()[0]
        )


# ---------------------------------------------------------------------------
# App, clock and HTTP clients
# ---------------------------------------------------------------------------


class Clock:
    """App clock of the test; the database clock is never changed."""

    def __init__(self, now: datetime) -> None:
        self.now = now


def _app(world: World, clock: Clock, **settings):
    """One app per test, with the app clock replaced by `clock` (D2)."""
    app = create_app(
        settings=Settings(
            database_url=world.database.database_url,
            migrations_database_url=world.database.migrations_database_url,
            **settings,
        )
    )
    # Looked up at run time, so a missing dependency fails the step under test (the route),
    # not the import. Without it the app runs on the real clock, and c2 and c7 fail on the
    # exact `expires_at` and on the exact instants they compare.
    get_clock = getattr(routes, "get_clock", None)
    if get_clock is not None:
        app.dependency_overrides[get_clock] = lambda: clock.now
    return app


def _signed_in(app, world: World, login: str) -> TestClient:
    client = TestClient(app, base_url=BASE_URL)
    response = client.post(
        SESSION_PATH, json={"username": login, "password": world.people[login].password}
    )
    assert response.status_code == 200, f"sign-in of {login} failed: {response.text}"
    return client


def _anonymous(app) -> TestClient:
    return TestClient(app, base_url=BASE_URL)


def _links_path(client_id: str) -> str:
    return f"/api/v1/clients/{client_id}/links"


def _generate(client: TestClient, client_id: str, period: str = PERIOD):
    return client.post(_links_path(client_id), json={"period": period})


def _generated(client: TestClient, client_id: str, period: str = PERIOD) -> dict:
    response = _generate(client, client_id, period)
    assert response.status_code == 201, response.text
    return response.json()


def _invalidate(client: TestClient, client_id: str, link_id: str):
    return client.delete(f"{_links_path(client_id)}/{link_id}")


def _open(client: TestClient, code: str, **kwargs):
    return client.request("GET", f"{PUBLIC_PATH}/{code}", **kwargs)


def _expires_at(body: dict) -> datetime:
    return datetime.fromisoformat(body["expires_at"])


def _assert_problem(response, status: int, detail: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON), response.headers
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    return body


def _assert_no_leak(response, *values: str) -> None:
    for value in values:
        assert value not in response.text, (
            f"a resposta vazou {value!r}: {response.text}"
        )


def _assert_opens(response, client: str = "EMP-1", period: str = PERIOD) -> dict:
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"client_name", "period", "expires_at"}, body
    assert body["client_name"] == _client_name(client)
    assert body["period"] == period
    return body


def _leaks_of(world: World, client: str) -> tuple[str, str]:
    return _client_name(client), world.clients[client]


# ---------------------------------------------------------------------------
# c1: unpredictable code
# ---------------------------------------------------------------------------


def test_link_gerado_tem_codigo_imprevisivel(world):
    clock = Clock(T0)
    contador_a = _signed_in(_app(world, clock), world, "contador_a")
    emp1, esc1 = world.clients["EMP-1"], world.firm_ids[FIRM_1]

    codes = [_generated(contador_a, emp1)["code"] for _ in range(GENERATIONS)]

    assert len(set(codes)) == GENERATIONS
    assert all(len(code) >= MIN_CODE_LENGTH for code in codes)
    assert len({code[:8] for code in codes}) == GENERATIONS
    forbidden = (
        emp1,
        uuid.UUID(emp1).hex,
        esc1,
        uuid.UUID(esc1).hex,
        PERIOD,
        "2026-10",
        "102026",
        "202610",
    )
    for code in codes:
        assert not any(part in code for part in forbidden), code
    assert _count_links(world, "EMP-1") == GENERATIONS


# ---------------------------------------------------------------------------
# c2: valid until the end of the validity, expired one second later
# ---------------------------------------------------------------------------


def _link_opened_at(world: World, after: timedelta, **settings):
    clock = Clock(T0)
    app = _app(world, clock, **settings)
    body = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    clock.now = T0 + after
    return body, _open(_anonymous(app), body["code"])


def test_link_vale_ate_sete_dias_exatos(world):
    body, response = _link_opened_at(world, DEFAULT_VALIDITY)

    assert _expires_at(body) == T0 + DEFAULT_VALIDITY
    _assert_opens(response)


def test_link_expira_um_segundo_depois(world):
    _, response = _link_opened_at(world, DEFAULT_VALIDITY + ONE_SECOND)

    _assert_problem(response, 404, MSG_DEAD_LINK)
    _assert_no_leak(response, *_leaks_of(world, "EMP-1"))


def test_link_respeita_validade_configurada(world):
    one_day = timedelta(days=1)
    body, inside = _link_opened_at(world, one_day, LASTRO_LINK_DIAS=1)
    assert _expires_at(body) == T0 + one_day
    _assert_opens(inside)

    _, outside = _link_opened_at(world, one_day + ONE_SECOND, LASTRO_LINK_DIAS=1)
    _assert_problem(outside, 404, MSG_DEAD_LINK)
    _assert_no_leak(outside, *_leaks_of(world, "EMP-1"))


# ---------------------------------------------------------------------------
# c3: invalidated, expired and unknown get the same refusal
# ---------------------------------------------------------------------------


def test_link_invalidado_e_inexistente_mesma_recusa(world):
    clock = Clock(T0)
    app = _app(world, clock)
    contador_a, anonymous = _signed_in(app, world, "contador_a"), _anonymous(app)
    emp1 = world.clients["EMP-1"]
    l1 = _generated(contador_a, emp1)
    l2 = _generated(contador_a, emp1)

    clock.now = T0 + timedelta(hours=1)
    assert _invalidate(contador_a, emp1, l1["id"]).status_code == 204
    invalidated = _open(anonymous, l1["code"])
    clock.now = T0 + DEFAULT_VALIDITY + ONE_SECOND
    expired = _open(anonymous, l2["code"])
    unknown = _open(anonymous, secrets.token_urlsafe(32))

    bodies = [
        _assert_problem(r, 404, MSG_DEAD_LINK) for r in (invalidated, expired, unknown)
    ]
    assert bodies[0] == bodies[1] == bodies[2]
    for response in (invalidated, expired, unknown):
        _assert_no_leak(response, *_leaks_of(world, "EMP-1"))


# ---------------------------------------------------------------------------
# c4 and c5: other portfolio, other firm
# ---------------------------------------------------------------------------


def _existing_link(world: World):
    clock = Clock(T0)
    app = _app(world, clock)
    link = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    clock.now = T0 + timedelta(hours=1)
    return app, link


def _assert_link_untouched(world: World, app, link: dict) -> None:
    assert _count_links(world, "EMP-1") == 1
    _assert_opens(_open(_anonymous(app), link["code"]))


def test_contador_de_outra_carteira_nao_gera_nem_invalida(world):
    app, link = _existing_link(world)
    contador_b = _signed_in(app, world, "contador_b")
    emp1 = world.clients["EMP-1"]

    responses = [
        _generate(contador_b, emp1),
        _invalidate(contador_b, emp1, link["id"]),
        _generate(contador_b, str(uuid.uuid4())),
    ]

    bodies = [_assert_problem(r, 404, MSG_NO_ACCESS) for r in responses]
    assert bodies[0] == bodies[1] == bodies[2]
    for response in responses:
        _assert_no_leak(response, *_leaks_of(world, "EMP-1"))
    _assert_link_untouched(world, app, link)


def test_outro_escritorio_nao_gera_nem_invalida(world):
    app, link = _existing_link(world)
    chefe_2 = _signed_in(app, world, "chefe_2")
    emp1 = world.clients["EMP-1"]

    responses = [_generate(chefe_2, emp1), _invalidate(chefe_2, emp1, link["id"])]
    missing = _generate(chefe_2, str(uuid.uuid4()))

    expected = _assert_problem(missing, 404, MSG_NO_ACCESS)
    for response in responses:
        assert _assert_problem(response, 404, MSG_NO_ACCESS) == expected
        _assert_no_leak(response, *_leaks_of(world, "EMP-1"))
    _assert_link_untouched(world, app, link)


# ---------------------------------------------------------------------------
# c6: manager not assigned (403); assigned to herself, generates and invalidates
# ---------------------------------------------------------------------------


def test_link_chefe_nao_atribuido_403_e_atribuido_gera_e_invalida(world):
    app, l1 = _existing_link(world)
    chefe_1, anonymous = _signed_in(app, world, "chefe_1"), _anonymous(app)
    emp1, emp4 = world.clients["EMP-1"], world.clients["EMP-4"]

    refused = [_generate(chefe_1, emp1), _invalidate(chefe_1, emp1, l1["id"])]
    bodies = [_assert_problem(r, 403, MSG_NOT_ASSIGNED) for r in refused]
    assert bodies[0] == bodies[1]
    for response in refused:
        _assert_no_leak(response, *_leaks_of(world, "EMP-1"))
    _assert_link_untouched(world, app, l1)

    l4 = _generated(chefe_1, emp4)
    assert len(l4["code"]) >= MIN_CODE_LENGTH
    _assert_opens(_open(anonymous, l4["code"]), client="EMP-4")
    assert _invalidate(chefe_1, emp4, l4["id"]).status_code == 204
    _assert_problem(_open(anonymous, l4["code"]), 404, MSG_DEAD_LINK)


# ---------------------------------------------------------------------------
# c7: the link is found by the database function; the app clock refuses the expired one
# ---------------------------------------------------------------------------


class _SqlLog:
    """Every statement the app sends to the database while the block runs."""

    def __init__(self) -> None:
        self.statements: list[tuple[str, str]] = []

    def _capture(self, _conn, _cursor, statement, parameters, _context, _executemany):
        self.statements.append((statement, repr(parameters)))

    def __enter__(self):
        event.listen(Engine, "before_cursor_execute", self._capture)
        return self

    def __exit__(self, *_exc):
        event.remove(Engine, "before_cursor_execute", self._capture)

    def calls_lookup_with(self, code_hash: str) -> bool:
        return any(
            "buscar_link_por_hash" in sql and code_hash in params
            for sql, params in self.statements
        )

    def queries_link_by_hash(self) -> bool:
        return any(
            "link_cliente" in sql.lower() and "hash_token" in sql.lower()
            for sql, _ in self.statements
        )

    def sets_firm(self, firm_id: str) -> bool:
        return any(
            "set_config" in sql and firm_id in params for sql, params in self.statements
        )


def test_abrir_link_usa_funcao_do_banco_e_relogio_do_app(world):
    clock = Clock(T0)
    app = _app(world, clock)
    link = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    code_hash = hashlib.sha256(link["code"].encode()).hexdigest()
    anonymous = _anonymous(app)

    clock.now = T0 + timedelta(days=1)
    with _SqlLog() as inside_log:
        inside = _open(anonymous, link["code"])
    clock.now = T0 + DEFAULT_VALIDITY + ONE_SECOND
    with _SqlLog() as outside_log:
        outside = _open(anonymous, link["code"])

    _assert_opens(inside)
    _assert_problem(outside, 404, MSG_DEAD_LINK)
    for log in (inside_log, outside_log):
        assert log.calls_lookup_with(code_hash), log.statements
        assert not log.queries_link_by_hash(), log.statements
    assert inside_log.sets_firm(world.firm_ids[FIRM_1]), inside_log.statements


# ---------------------------------------------------------------------------
# c8: only the client and the period of the link
# ---------------------------------------------------------------------------


def test_link_mostra_so_o_proprio_cliente_e_competencia(world):
    app, l1 = _existing_link(world)
    contador_a = _signed_in(app, world, "contador_a")
    _generated(contador_a, world.clients["EMP-1"], NEXT_PERIOD)
    _generated(contador_a, world.clients["EMP-2"])
    other_period = _period_id(world, "EMP-1", "2026-11-01")
    foreign = {
        "client_id": world.clients["EMP-2"],
        "cliente_id": world.clients["EMP-2"],
        "firm_id": world.firm_ids[FIRM_2],
        "escritorio_id": world.firm_ids[FIRM_2],
        "period_id": other_period,
        "competencia_id": other_period,
        "period": NEXT_PERIOD,
    }
    anonymous = _anonymous(app)

    plain = _open(anonymous, l1["code"])
    tampered = _open(anonymous, l1["code"], params=foreign, json=foreign)

    body = _assert_opens(plain)
    _assert_no_leak(plain, *_leaks_of(world, "EMP-2"), NEXT_PERIOD, other_period)
    assert tampered.status_code == 200, tampered.text
    assert tampered.json() == body


# ---------------------------------------------------------------------------
# c9: the code of the link never reaches the access log of the server (T8)
# ---------------------------------------------------------------------------


class _AccessLog(logging.Handler):
    """Every line the real uvicorn writes to its access log while the handler is attached."""

    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


@contextmanager
def _real_server(app):
    """The app served by a real uvicorn in a thread, on a free local port; yields the port.

    `log_config=None` keeps the handler of the test (uvicorn would reconfigure the loggers);
    the access log stays on, as in production.
    """
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(
        uvicorn.Config(app, log_config=None, log_level="info", access_log=True)
    )
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 15
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    assert server.started, "uvicorn did not start"
    try:
        yield sock.getsockname()[1]
    finally:
        server.should_exit = True
        thread.join(timeout=15)
        sock.close()


def test_log_de_acesso_nao_mostra_codigo_do_link(world):
    app = create_app(
        settings=Settings(
            database_url=world.database.database_url,
            migrations_database_url=world.database.migrations_database_url,
        )
    )
    handler = _AccessLog()
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.addHandler(handler)
    unknown = secrets.token_urlsafe(32)
    try:
        with (
            _real_server(app) as port,
            httpx.Client(base_url=f"http://127.0.0.1:{port}") as http,
        ):
            signed_in = http.post(
                SESSION_PATH,
                json={
                    "username": "contador_a",
                    "password": world.people["contador_a"].password,
                },
            )
            assert signed_in.status_code == 200, signed_in.text
            cookie = SimpleCookie(signed_in.headers["set-cookie"])
            session = {"Cookie": f"lastro_session={cookie['lastro_session'].value}"}
            created = http.post(
                _links_path(world.clients["EMP-1"]),
                json={"period": PERIOD},
                headers=session,
            )
            assert created.status_code == 201, created.text
            code = created.json()["code"]

            opened = http.get(f"{PUBLIC_PATH}/{code}")  # (a)
            refused = http.get(f"{PUBLIC_PATH}/{unknown}")  # (b)
            listed = http.get("/api/v1/clients", headers=session)  # (c)
    finally:
        access_logger.removeHandler(handler)

    assert opened.status_code == 200, opened.text
    assert refused.status_code == 404, refused.text
    assert listed.status_code == 200, listed.text
    log = "\n".join(handler.lines)
    assert f'"GET {PUBLIC_PATH}/*** HTTP/1.1" 200' in log, log
    assert f'"GET {PUBLIC_PATH}/*** HTTP/1.1" 404' in log, log
    assert code not in log, log
    assert unknown not in log, log
    assert '"GET /api/v1/clients HTTP/1.1" 200' in log, log


# ---------------------------------------------------------------------------
# c10: inactive client, no responsible or inactive responsible: same refusal (T10)
# ---------------------------------------------------------------------------


def _add_member(world: World, login: str, role: str = "contador") -> None:
    password = secrets.token_urlsafe(12)
    with _connect(world.database) as conn:
        user_id = conn.execute(
            "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
            " VALUES (%s, %s, %s) RETURNING id",
            (login, f"Pessoa Teste {login}", hash_password(password)),
        ).fetchone()[0]
        member_id = conn.execute(
            "INSERT INTO membro (escritorio_id, usuario_id, papel) VALUES (%s, %s, %s)"
            " RETURNING id",
            (world.firm_ids[FIRM_1], user_id, role),
        ).fetchone()[0]
    world.people[login] = Person(login, password, str(member_id))


def _add_client(world: World, name: str, responsible: str) -> None:
    with _connect(world.database) as conn:
        client_id = conn.execute(
            "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
            " VALUES (%s, %s, %s) RETURNING id",
            (world.firm_ids[FIRM_1], _client_name(name), f"{secrets.randbelow(10**14):014d}"),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO atribuicao (escritorio_id, cliente_id, membro_id, atribuido_por,"
            " inicio) VALUES (%s, %s, %s, %s, now())",
            (
                world.firm_ids[FIRM_1],
                client_id,
                world.people[responsible].member_id,
                world.people["chefe_1"].member_id,
            ),
        )
    world.clients[name] = str(client_id)


def test_abrir_link_de_cliente_inativo_ou_sem_responsavel_recusa(world):
    _add_member(world, "contador_c")
    _add_client(world, "EMP-3", "contador_c")
    clock = Clock(T0)
    app = _app(world, clock)
    contador_a = _signed_in(app, world, "contador_a")
    contador_c = _signed_in(app, world, "contador_c")
    anonymous = _anonymous(app)
    l1 = _generated(contador_a, world.clients["EMP-1"])
    l2 = _generated(contador_a, world.clients["EMP-2"])
    l3 = _generated(contador_c, world.clients["EMP-3"])
    for link, name in ((l1, "EMP-1"), (l2, "EMP-2"), (l3, "EMP-3")):
        _assert_opens(_open(anonymous, link["code"]), client=name)

    with _connect(world.database) as conn:
        conn.execute(
            "UPDATE cliente SET ativo = false WHERE id = %s", (world.clients["EMP-1"],)
        )
        conn.execute(
            "UPDATE atribuicao SET fim = clock_timestamp() WHERE cliente_id = %s",
            (world.clients["EMP-2"],),
        )
        conn.execute(
            "UPDATE membro SET ativo = false WHERE id = %s",
            (world.people["contador_c"].member_id,),
        )
    clock.now = T0 + timedelta(hours=1)

    refused = [_open(anonymous, link["code"]) for link in (l1, l2, l3)]
    unknown = _open(anonymous, secrets.token_urlsafe(32))

    expected = _assert_problem(unknown, 404, MSG_DEAD_LINK)
    for response in refused:
        assert _assert_problem(response, 404, MSG_DEAD_LINK) == expected
        for name in ("EMP-1", "EMP-2", "EMP-3"):
            _assert_no_leak(response, *_leaks_of(world, name))


# ---------------------------------------------------------------------------
# c11: after 20 refusals in 15 minutes the same IP is paused (T11)
# ---------------------------------------------------------------------------

TITLE_TOO_MANY = "Muitas tentativas"
MSG_TOO_MANY = (
    "Acesso pausado por 15 minutos depois de muitas tentativas. "
    "Espere e tente de novo, ou peça um novo link ao seu contador."
)
REFUSALS_PER_WINDOW = 20
WINDOW = timedelta(minutes=15)
IP_1, IP_2, IP_3 = "203.0.113.1", "203.0.113.2", "203.0.113.3"  # documentation range


def _from_ip(app, ip: str) -> TestClient:
    return TestClient(app, base_url=BASE_URL, client=(ip, 50000))


def test_abrir_link_bloqueia_ip_apos_muitas_tentativas(world):
    clock = Clock(T0)
    app = _app(world, clock)
    l1 = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    code_hash = hashlib.sha256(l1["code"].encode()).hexdigest()
    ip_1, ip_2, ip_3 = _from_ip(app, IP_1), _from_ip(app, IP_2), _from_ip(app, IP_3)

    refusals = [_open(ip_1, secrets.token_urlsafe(32)) for _ in range(REFUSALS_PER_WINDOW)]  # (a)
    with _SqlLog() as paused_log:
        paused = _open(ip_1, l1["code"])  # (b)
    other_ip = _open(ip_2, l1["code"])  # (c)
    clock.now = T0 + WINDOW + ONE_SECOND
    after_window = _open(ip_1, l1["code"])  # (d)
    valid = [_open(ip_3, l1["code"]) for _ in range(30)]  # (e)

    for response in refusals:
        _assert_problem(response, 404, MSG_DEAD_LINK)
    body = _assert_problem(paused, 429, MSG_TOO_MANY)
    assert body["title"] == TITLE_TOO_MANY
    assert 0 < int(paused.headers["retry-after"]) <= int(WINDOW.total_seconds())
    _assert_no_leak(paused, *_leaks_of(world, "EMP-1"))
    assert not paused_log.calls_lookup_with(code_hash), paused_log.statements
    _assert_opens(other_ip)
    _assert_opens(after_window)
    for response in valid:
        _assert_opens(response)


# ---------------------------------------------------------------------------
# Extra tests (T12; PR #104, comments 1 and 3; plan D12), outside `verificacao`
# ---------------------------------------------------------------------------

MAX_TRACKED_IPS = 10_000
SWEEP_EVERY = timedelta(minutes=1)
MSG_INVALID_PERIOD = "Informe a competência no formato MM/AAAA."


def _tracked_ips(app) -> int:
    """IPs the limiter of the app holds; read from its dict, the only way to see the sweep."""
    return len(app.state.link_limiter._refusals)


def _refuse_from(app, ip: str):
    response = _open(_from_ip(app, ip), secrets.token_urlsafe(32))
    _assert_problem(response, 404, MSG_DEAD_LINK)
    return response


def test_limitador_varre_no_maximo_uma_vez_por_minuto(world):
    """Comment 1: the expired IPs are dropped by a sweep that runs at most once a minute.

    Between two sweeps an IP whose window is over may still be held, but it is not paused.
    """
    clock = Clock(T0)
    app = _app(world, clock)
    l1 = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    for _ in range(REFUSALS_PER_WINDOW):
        _refuse_from(app, IP_1)  # first sweep at T0; IP_1 paused until T0 + 15 min
    _assert_problem(_open(_from_ip(app, IP_1), l1["code"]), 429, MSG_TOO_MANY)

    last_sweep = T0 + WINDOW - timedelta(seconds=30)
    clock.now = last_sweep
    _refuse_from(app, IP_2)  # sweeps; IP_1 is still inside its window
    assert _tracked_ips(app) == 2

    clock.now = T0 + WINDOW + ONE_SECOND  # IP_1 expired, 31 s after the last sweep
    _assert_opens(_open(_from_ip(app, IP_1), l1["code"]))
    _refuse_from(app, IP_3)
    assert _tracked_ips(app) == 3  # no sweep yet: IP_1 is still held

    clock.now = last_sweep + SWEEP_EVERY
    _refuse_from(app, IP_3)
    assert _tracked_ips(app) == 2  # swept: IP_1 dropped, IP_2 and IP_3 kept


def test_limitador_nao_passa_do_teto_e_nao_libera_ip_pausado(world):
    """Comment 1 and plan D12: at most 10,000 IPs; a paused IP is never pushed out by new ones."""
    clock = Clock(T0)
    app = _app(world, clock)
    l1 = _generated(_signed_in(app, world, "contador_a"), world.clients["EMP-1"])
    for _ in range(REFUSALS_PER_WINDOW):
        _refuse_from(app, IP_1)
    limiter = app.state.link_limiter

    clock.now = T0 + timedelta(minutes=5)
    for n in range(MAX_TRACKED_IPS + 50):
        limiter.register_refusal(f"ip-{n}", clock.now)
    _refuse_from(app, IP_2)

    assert _tracked_ips(app) == MAX_TRACKED_IPS
    paused = _open(_from_ip(app, IP_1), l1["code"])
    _assert_problem(paused, 429, MSG_TOO_MANY)

    clock.now = T0 + timedelta(minutes=5) + WINDOW + SWEEP_EVERY
    _refuse_from(app, IP_2)
    assert _tracked_ips(app) == 1  # every window is over: only the new refusal of IP_2


@pytest.mark.parametrize("period", ["13/2026", "00/2026", "2026-10", "1/2026", ""])
def test_gerar_link_com_competencia_invalida_recusa_422(world, period):
    """Comment 3: a period outside MM/AAAA is 422 with the format message; nothing is written."""
    contador_a = _signed_in(_app(world, Clock(T0)), world, "contador_a")

    response = _generate(contador_a, world.clients["EMP-1"], period)

    _assert_problem(response, 422, MSG_INVALID_PERIOD)
    assert _count_links(world, "EMP-1") == 0


def test_sem_acesso_e_competencia_invalida_continua_404(world):
    """Comment 3, P-09 (5): access is checked before the period, so no access wins over 422."""
    app = _app(world, Clock(T0))
    contador_b = _signed_in(app, world, "contador_b")

    invalid = _generate(contador_b, world.clients["EMP-1"], "13/2026")
    valid = _generate(contador_b, world.clients["EMP-1"])

    assert _assert_problem(invalid, 404, MSG_NO_ACCESS) == valid.json()


def test_invalidar_link_malformado_inexistente_ou_de_outro_cliente_404(world):
    """Comment 3: the same 404 body as a client without access, whole JSON compared."""
    app, l1 = _existing_link(world)
    contador_a = _signed_in(app, world, "contador_a")
    emp1, emp2 = world.clients["EMP-1"], world.clients["EMP-2"]
    expected = _assert_problem(
        _generate(contador_a, str(uuid.uuid4())), 404, MSG_NO_ACCESS
    )

    responses = [
        _invalidate(contador_a, emp1, "nao-e-uuid"),
        _invalidate(contador_a, emp1, str(uuid.uuid4())),
        _invalidate(contador_a, emp2, l1["id"]),  # link of EMP-1 by the address of EMP-2
    ]

    for response in responses:
        assert _assert_problem(response, 404, MSG_NO_ACCESS) == expected
        _assert_no_leak(response, *_leaks_of(world, "EMP-1"))
    _assert_link_untouched(world, app, l1)


def _revoked_at(world: World, link_id: str):
    with _connect(world.database) as conn:
        return conn.execute(
            "SELECT revogado_em FROM link_cliente WHERE id = %s", (link_id,)
        ).fetchone()[0]


def test_invalidar_de_novo_ou_vencido_responde_204_sem_mudar(world):
    """Comment 3, answer 5: invalidating twice, or an expired link, is 204 and changes nothing."""
    clock = Clock(T0)
    app = _app(world, clock)
    contador_a = _signed_in(app, world, "contador_a")
    emp1 = world.clients["EMP-1"]
    l1, l2 = _generated(contador_a, emp1), _generated(contador_a, emp1)

    clock.now = T0 + timedelta(hours=1)
    first = _invalidate(contador_a, emp1, l1["id"])
    revoked = _revoked_at(world, l1["id"])
    clock.now = T0 + timedelta(hours=2)
    second = _invalidate(contador_a, emp1, l1["id"])
    clock.now = T0 + DEFAULT_VALIDITY + ONE_SECOND
    expired = _invalidate(contador_a, emp1, l2["id"])

    assert first.status_code == second.status_code == expired.status_code == 204
    assert revoked is not None
    assert _revoked_at(world, l1["id"]) == revoked
    assert _revoked_at(world, l2["id"]) is None
