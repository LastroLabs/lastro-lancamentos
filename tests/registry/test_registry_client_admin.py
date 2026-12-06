"""CAD-10: rename and deactivate a client through the API (RF-CLA-02c).

`test_cad10_c4_editar_nome` and `test_cad10_c5_inativar` are the names of
`features/CAD-10.json`; the others are extras from `planos/CAD-10/tasks.md` (T1, D7) and stay
out of `verificacao`.

The API runs with `create_app()` against the Testcontainers PostgreSQL migrated to `head`.
Firms, members, clients and assignments are written straight to the database (setup, not
under test); passwords are generated at run time. Each person has its own `TestClient`. Valid
CNPJs are computed at run time from synthetic bases (`docs/SECURITY.md` §3). No real data.
"""

import secrets
import uuid
from dataclasses import dataclass

import psycopg
import pytest
from fastapi.testclient import TestClient

from lastro.access.service import hash_password
from lastro.api.app import create_app
from lastro.core.config import Settings

BASE_URL = "https://testserver"
SUPERUSER = "postgres"
SESSION_PATH = "/api/v1/session"
CLIENTS_PATH = "/api/v1/clients"
PROBLEM_JSON = "application/problem+json"

MSG_EMPTY_NAME = "Informe o nome do cliente."
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
MSG_MANAGER_ONLY = "Só o chefe do escritório pode fazer isso."
MSG_SIGN_IN = "Entre para continuar."
NAME_MAX_LENGTH = 255

OLD_NAME = "NOME ANTIGO"
NEW_NAME = "NOVO NOME"
OTHER_NAME = "OUTRO CLIENTE"
PARTNER = "SOCIO TESTE A"

CNPJ_BASE_1 = "112223330001"
CNPJ_BASE_2 = "445556660001"

_WEIGHTS_FIRST = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_WEIGHTS_SECOND = (6, *_WEIGHTS_FIRST)


def _check_digit(chars: str, weights: tuple[int, ...]) -> str:
    total = sum((ord(c) - 48) * w for c, w in zip(chars, weights, strict=True))
    remainder = total % 11
    return "0" if remainder < 2 else str(11 - remainder)


def _valid_cnpj(base: str) -> str:
    first = _check_digit(base, _WEIGHTS_FIRST)
    return f"{base}{first}{_check_digit(base + first, _WEIGHTS_SECOND)}"


@dataclass(frozen=True)
class Firm:
    firm_id: str
    member_ids: dict[str, str]
    passwords: dict[str, str]


@dataclass(frozen=True)
class World:
    database: object
    firms: dict[str, Firm]


def _connect(database):
    return psycopg.connect(**database.conninfo(SUPERUSER), autocommit=True)


def _add_firm(conn, firm_name: str, people: tuple[tuple[str, str, str], ...]) -> Firm:
    firm_id = conn.execute(
        "INSERT INTO escritorio (nome) VALUES (%s) RETURNING id", (firm_name,)
    ).fetchone()[0]
    member_ids: dict[str, str] = {}
    passwords: dict[str, str] = {}
    for login, name, role in people:
        password = secrets.token_urlsafe(12)
        user_id = conn.execute(
            "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
            " VALUES (%s, %s, %s) RETURNING id",
            (login, name, hash_password(password)),
        ).fetchone()[0]
        member_id = conn.execute(
            "INSERT INTO membro (escritorio_id, usuario_id, papel)"
            " VALUES (%s, %s, %s) RETURNING id",
            (firm_id, user_id, role),
        ).fetchone()[0]
        member_ids[login] = str(member_id)
        passwords[login] = password
    return Firm(firm_id=str(firm_id), member_ids=member_ids, passwords=passwords)


@pytest.fixture
def world(migrated_database):
    """ESC-1 (chefe_1, contador_a, contador_b) and ESC-2 (chefe_2), with no client."""
    with _connect(migrated_database) as conn:
        firms = {
            "ESC-1": _add_firm(
                conn,
                "ESC-1",
                (
                    ("chefe_1", "Chefe Teste Um", "chefe"),
                    ("contador_a", "Contador Teste A", "contador"),
                    ("contador_b", "Contador Teste B", "contador"),
                ),
            ),
            "ESC-2": _add_firm(
                conn, "ESC-2", (("chefe_2", "Chefe Teste Dois", "chefe"),)
            ),
        }
    return World(database=migrated_database, firms=firms)


def _client(database) -> TestClient:
    settings = Settings(
        database_url=database.database_url,
        migrations_database_url=database.migrations_database_url,
    )
    return TestClient(create_app(settings=settings), base_url=BASE_URL)


def _signed_in(world: World, firm: str, login: str) -> TestClient:
    client = _client(world.database)
    response = client.post(
        SESSION_PATH,
        json={"username": login, "password": world.firms[firm].passwords[login]},
    )
    assert response.status_code == 200, f"sign-in of {login} failed: {response.text}"
    return client


def _insert_client(
    world: World, firm: str, name: str, cnpj: str, *, assigned_to: str | None = None
) -> str:
    firm_record = world.firms[firm]
    with _connect(world.database) as conn:
        client_id = str(
            conn.execute(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (firm_record.firm_id, name, cnpj),
            ).fetchone()[0]
        )
        if assigned_to is not None:
            conn.execute(
                "INSERT INTO atribuicao"
                " (escritorio_id, cliente_id, membro_id, atribuido_por, inicio)"
                " VALUES (%s, %s, %s, %s, now())",
                (
                    firm_record.firm_id,
                    client_id,
                    firm_record.member_ids[assigned_to],
                    firm_record.member_ids["chefe_1"],
                ),
            )
        if firm == "ESC-1" and assigned_to is not None:
            conn.execute(
                "INSERT INTO socio (escritorio_id, cliente_id, nome, nome_normalizado)"
                " VALUES (%s, %s, %s, %s)",
                (firm_record.firm_id, client_id, PARTNER, PARTNER),
            )
    return client_id


def _stored(world: World, client_id: str) -> tuple:
    with _connect(world.database) as conn:
        return conn.execute(
            "SELECT nome, ativo FROM cliente WHERE id = %s", (client_id,)
        ).fetchone()


def _path(client_id: str) -> str:
    return f"{CLIENTS_PATH}/{client_id}"


def _rename(client: TestClient, client_id: str, name: str):
    return client.patch(_path(client_id), json={"name": name})


def _deactivate(client: TestClient, client_id: str):
    return client.post(f"{_path(client_id)}/deactivate")


def _assert_problem(response, status: int, detail: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON), response.headers
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    return body


def _listed_ids(client: TestClient) -> list[str]:
    response = client.get(CLIENTS_PATH)
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()]


def _setup(world: World) -> tuple[str, str]:
    """EMP-1 under contador_a and EMP-2 under chefe_1, in ESC-1."""
    emp_1 = _insert_client(
        world, "ESC-1", OLD_NAME, _valid_cnpj(CNPJ_BASE_1), assigned_to="contador_a"
    )
    emp_2 = _insert_client(
        world, "ESC-1", OTHER_NAME, _valid_cnpj(CNPJ_BASE_2), assigned_to="chefe_1"
    )
    return emp_1, emp_2


# ---------------------------------------------------------------------------
# c4: edit the name
# ---------------------------------------------------------------------------


def test_cad10_c4_editar_nome(world):
    emp_1, _ = _setup(world)
    cnpj = _valid_cnpj(CNPJ_BASE_1)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        renamed = _rename(contador_a, emp_1, NEW_NAME)
        blank = _rename(contador_a, emp_1, "")
        spaces = _rename(contador_a, emp_1, "   ")
        sheet = contador_a.get(_path(emp_1))

    assert renamed.status_code == 200, renamed.text
    body = renamed.json()
    assert set(body) == {"id", "name", "cnpj", "partners"}
    assert body["id"] == emp_1
    assert body["name"] == NEW_NAME
    assert body["cnpj"] == cnpj
    assert [p["name"] for p in body["partners"]] == [PARTNER]

    _assert_problem(blank, 422, MSG_EMPTY_NAME)
    _assert_problem(spaces, 422, MSG_EMPTY_NAME)
    assert sheet.json()["name"] == NEW_NAME
    assert _stored(world, emp_1) == (NEW_NAME, True)


# ---------------------------------------------------------------------------
# c5: deactivate
# ---------------------------------------------------------------------------


def test_cad10_c5_inativar(world):
    # EMP-2 is the manager's own client (decision 1); EMP-1 and EMP-3 belong to the accountant.
    emp_1, emp_2 = _setup(world)
    emp_3 = _insert_client(
        world,
        "ESC-1",
        "TERCEIRO CLIENTE",
        _valid_cnpj("778889990001"),
        assigned_to="contador_a",
    )

    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        link = chefe_1.post(f"{_path(emp_2)}/links", json={"period": "11/2026"})
        assert link.status_code == 201, link.text
        code = link.json()["code"]
        assert _client(world.database).get(f"/api/v1/publico/{code}").status_code == 200
        before = _listed_ids(chefe_1)
        done = _deactivate(chefe_1, emp_2)
        after = _listed_ids(chefe_1)
    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        refused = _deactivate(contador_a, emp_3)
        portfolio = _listed_ids(contador_a)

    assert done.status_code == 204, done.text
    assert done.content == b""
    assert emp_2 in before
    assert emp_2 not in after
    assert (emp_1 in before) == (emp_1 in after)  # other clients are untouched
    assert _stored(world, emp_2)[1] is False
    assert _stored(world, emp_2)[0] == OTHER_NAME  # nothing is erased

    gone = _client(world.database).get(f"/api/v1/publico/{code}")
    assert gone.status_code == 404, gone.text

    _assert_problem(refused, 403, MSG_MANAGER_ONLY)
    assert emp_3 in portfolio
    assert _stored(world, emp_3)[1] is True


# ---------------------------------------------------------------------------
# Extras (D7), outside `verificacao`
# ---------------------------------------------------------------------------


def test_cad10_extra_chefe_nao_responsavel_403(world):
    emp_1, emp_2 = _setup(world)

    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        renamed = _rename(chefe_1, emp_1, NEW_NAME)
        deactivated = _deactivate(chefe_1, emp_1)
        invalid = _rename(chefe_1, emp_1, "")
        own = _rename(chefe_1, emp_2, NEW_NAME)

    for response in (renamed, deactivated, invalid):
        _assert_problem(response, 403, MSG_NOT_ASSIGNED)
    assert _stored(world, emp_1) == (OLD_NAME, True)
    # The same manager works on the client assigned to them: the refusal is not a stub.
    assert own.status_code == 200, own.text
    assert _stored(world, emp_2) == (NEW_NAME, True)


def test_cad10_extra_nome_vazio_ou_longo_422(world):
    emp_1, _ = _setup(world)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        too_long = _rename(contador_a, emp_1, "N" * (NAME_MAX_LENGTH + 1))
        at_limit = _rename(contador_a, emp_1, "N" * NAME_MAX_LENGTH)
        trimmed = _rename(contador_a, emp_1, "  Nome  Teste  ")

    assert too_long.status_code == 422, too_long.text
    assert too_long.headers["content-type"].startswith(PROBLEM_JSON)
    assert at_limit.status_code == 200, at_limit.text
    assert trimmed.status_code == 200, trimmed.text
    assert trimmed.json()["name"] == "Nome  Teste"


def test_cad10_extra_inativar_duas_vezes_204(world):
    _, emp_2 = _setup(world)

    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        first = _deactivate(chefe_1, emp_2)
        second = _deactivate(chefe_1, emp_2)

    assert first.status_code == 204, first.text
    assert second.status_code == 204, second.text
    assert _stored(world, emp_2)[1] is False


def test_cad10_extra_outra_carteira_ou_escritorio_404_antes_do_corpo(world):
    emp_1, _ = _setup(world)
    missing = str(uuid.uuid4())

    with _signed_in(world, "ESC-1", "contador_b") as contador_b:
        other_portfolio = [
            _rename(contador_b, emp_1, ""),
            _rename(contador_b, emp_1, NEW_NAME),
            _deactivate(contador_b, emp_1),
        ]
        absent = _rename(contador_b, missing, "")
    with _signed_in(world, "ESC-2", "chefe_2") as chefe_2:
        other_firm = [_rename(chefe_2, emp_1, NEW_NAME), _deactivate(chefe_2, emp_1)]
    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        responsible = _rename(contador_a, emp_1, NEW_NAME)

    baseline = _assert_problem(absent, 404, MSG_NO_ACCESS)
    for response in [*other_portfolio, *other_firm]:
        assert _assert_problem(response, 404, MSG_NO_ACCESS) == baseline
        assert OLD_NAME not in response.text
    # Only the responsible one changes it, so the refusals above left the name untouched.
    assert responsible.status_code == 200, responsible.text
    assert _stored(world, emp_1) == (NEW_NAME, True)


def test_cad10_extra_sem_sessao_401(world):
    emp_1, _ = _setup(world)

    with _client(world.database) as anonymous:
        responses = [_rename(anonymous, emp_1, NEW_NAME), _deactivate(anonymous, emp_1)]

    for response in responses:
        _assert_problem(response, 401, MSG_SIGN_IN)
    assert _stored(world, emp_1) == (OLD_NAME, True)
    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        signed = _rename(contador_a, emp_1, NEW_NAME)
    assert signed.status_code == 200, signed.text
