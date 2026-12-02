"""ACE-03: each accountant sees only the clients of their portfolio (RF-AUT-02, RF-SEG-02).

The eight tests are the ones named in `features/ACE-03.json`. Most of the behaviour came with
CAD-03 (list filtered by the P-09 rule, the same 404 for a client of another portfolio or firm,
the 403 for a manager who is not the responsible); ACE-03 proves it and adds the active
responsible (id, name and username, or null) to each item of the list (c6, c8).

The API runs with `create_app()` against the Testcontainers PostgreSQL migrated to `head`
(`head_database` of `test_login.py`). Firms, people and clients are written straight to the
database as superuser; passwords are generated at run time and hashed by
`lastro.access.service.hash_password`. Assignments go through the ACE-02 route
`POST /api/v1/clients/{id}/assignment`, called by the manager (plan ACE-03, D3). Each person
uses its own `TestClient`, so each one keeps its own session cookie. Valid CNPJs are built at
run time from synthetic 12-character bases: no valid CNPJ literal is committed
(`docs/SECURITY.md` §3). No real data.
"""

import secrets
import uuid
from dataclasses import dataclass

import pytest
from test_login import (  # noqa: F401 (head_database is a fixture, resolved by name)
    _client,
    _connect,
    _sign_in,
    head_database,
)

from lastro.access.service import hash_password

CLIENTS_PATH = "/api/v1/clients"
PROBLEM_JSON = "application/problem+json"
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."

ITEM_KEYS = {"id", "name", "cnpj", "responsible"}
RESPONSIBLE_KEYS = {"id", "name", "username"}
# Words that would only show up if the list leaked data of other ACE-0x/CAD-0x features.
FORBIDDEN_ITEM_KEYS = {
    "bank_accounts",
    "accounts",
    "chart_of_accounts",
    "transitory_account",
    "partners",
    "links",
    "statements",
    "transactions",
    "firm_id",
}

# (firm, login, display name, role in the database)
PEOPLE = (
    ("ESC-1", "chefe_1", "Chefe Teste Um", "chefe"),
    ("ESC-1", "contador_a", "Contador Teste A", "contador"),
    ("ESC-1", "contador_b", "Contador Teste B", "contador"),
    ("ESC-1", "contador_c", "Contador Teste C", "contador"),
    ("ESC-2", "chefe_2", "Chefe Teste Dois", "chefe"),
    ("ESC-2", "contador_x", "Contador Teste X", "contador"),
)
# (client, firm, display name, synthetic 12-character CNPJ base, responsible login or None)
CLIENTS = (
    ("EMP-1", "ESC-1", "EMPRESA TESTE 1", "112223330001", "contador_a"),
    ("EMP-2", "ESC-1", "EMPRESA TESTE 2", "112223330002", "contador_b"),
    ("EMP-3", "ESC-1", "EMPRESA TESTE 3", "112223330003", None),
    ("EMP-9", "ESC-2", "EMPRESA TESTE 9", "445556660009", "contador_x"),
)
EMP_4 = ("EMP-4", "ESC-1", "EMPRESA TESTE 4", "112223330004", "chefe_1")
MANAGER_OF = {"ESC-1": "chefe_1", "ESC-2": "chefe_2"}

_WEIGHTS_FIRST = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_WEIGHTS_SECOND = (6, *_WEIGHTS_FIRST)


# ---------------------------------------------------------------------------
# Synthetic CNPJ, independent of the production code
# ---------------------------------------------------------------------------


def _check_digit(chars: str, weights: tuple[int, ...]) -> str:
    total = sum(
        (ord(char) - 48) * weight for char, weight in zip(chars, weights, strict=True)
    )
    remainder = total % 11
    return "0" if remainder < 2 else str(11 - remainder)


def _valid_cnpj(base: str) -> str:
    """14-character valid CNPJ, without mask, built from a 12-character base."""
    first = _check_digit(base, _WEIGHTS_FIRST)
    return f"{base}{first}{_check_digit(base + first, _WEIGHTS_SECOND)}"


# ---------------------------------------------------------------------------
# State of the examples
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Person:
    firm: str
    login: str
    name: str
    member_id: str
    password: str


@dataclass(frozen=True)
class Client:
    key: str
    firm: str
    client_id: str
    name: str
    cnpj: str


@dataclass
class World:
    database: object
    firm_ids: dict
    people: dict
    clients: dict


def _insert_firms_and_people(conn) -> tuple[dict, dict]:
    firm_ids, people = {}, {}
    for firm in MANAGER_OF:
        firm_ids[firm] = conn.execute(
            "INSERT INTO escritorio (nome) VALUES (%s) RETURNING id", (firm,)
        ).fetchone()[0]
    for firm, login, name, role in PEOPLE:
        password = secrets.token_urlsafe(12)
        user_id = conn.execute(
            "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
            " VALUES (%s, %s, %s) RETURNING id",
            (login, name, hash_password(password)),
        ).fetchone()[0]
        member_id = conn.execute(
            "INSERT INTO membro (escritorio_id, usuario_id, papel)"
            " VALUES (%s, %s, %s) RETURNING id",
            (firm_ids[firm], user_id, role),
        ).fetchone()[0]
        people[login] = Person(firm, login, name, str(member_id), password)
    return firm_ids, people


def _signed_in(world: World, login: str):
    client = _client(world.database)
    response = _sign_in(client, login, world.people[login].password)
    assert response.status_code == 200, f"sign-in of {login} failed: {response.text}"
    return client


def _add_client(world: World, spec: tuple) -> Client:
    """Write the client to the database and assign it through the ACE-02 route."""
    key, firm, name, base, responsible = spec
    cnpj = _valid_cnpj(base)
    with _connect(world.database) as conn:
        client_id = str(
            conn.execute(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (world.firm_ids[firm], name, cnpj),
            ).fetchone()[0]
        )
    if responsible is not None:
        with _signed_in(world, MANAGER_OF[firm]) as manager:
            assigned = manager.post(
                f"{CLIENTS_PATH}/{client_id}/assignment",
                json={"member_id": world.people[responsible].member_id},
            )
        assert assigned.status_code == 201, assigned.text
    client = Client(key, firm, client_id, name, cnpj)
    world.clients[key] = client
    return client


@pytest.fixture
def world(head_database):  # noqa: F811
    """State of c1, plus contador_c (no clients, used by c5)."""
    with _connect(head_database) as conn:
        firm_ids, people = _insert_firms_and_people(conn)
    state = World(head_database, firm_ids, people, {})
    for spec in CLIENTS:
        _add_client(state, spec)
    return state


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _list(world: World, login: str) -> list[dict]:
    with _signed_in(world, login) as client:
        response = client.get(CLIENTS_PATH)
    assert response.status_code == 200, response.text
    return response.json()


def _open(world: World, login: str, client_id: str):
    with _signed_in(world, login) as client:
        return client.get(f"{CLIENTS_PATH}/{client_id}")


def _assert_problem(response, status: int, detail: str) -> None:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON), response.headers
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail


def _assert_no_client_data(response, *clients: Client) -> None:
    for client in clients:
        assert client.client_id not in response.text
        assert client.name not in response.text
        assert client.cnpj not in response.text


def _ids(items: list[dict]) -> set[str]:
    return {item["id"] for item in items}


# ---------------------------------------------------------------------------
# c1: the accountant's list has only the clients assigned to them
# ---------------------------------------------------------------------------


def test_contador_lista_so_clientes_atribuidos(world):
    items = _list(world, "contador_a")

    assert [item["id"] for item in items] == [world.clients["EMP-1"].client_id]
    assert items[0]["name"] == world.clients["EMP-1"].name
    assert items[0]["cnpj"] == world.clients["EMP-1"].cnpj


# ---------------------------------------------------------------------------
# c2: another portfolio, another firm and a missing client get the same 404
# ---------------------------------------------------------------------------


def test_contador_endereco_direto_negado_igual_inexistente(world):
    other_portfolio = _open(world, "contador_a", world.clients["EMP-2"].client_id)
    other_firm = _open(world, "contador_a", world.clients["EMP-9"].client_id)
    missing = _open(world, "contador_a", str(uuid.uuid4()))

    for response in (other_portfolio, other_firm, missing):
        _assert_problem(response, 404, MSG_NO_ACCESS)
        _assert_no_client_data(response, world.clients["EMP-2"], world.clients["EMP-9"])
    assert other_portfolio.content == other_firm.content == missing.content


# ---------------------------------------------------------------------------
# c3: the manager lists every client of their firm and none of another
# ---------------------------------------------------------------------------


def test_chefe_lista_todo_o_escritorio(world):
    items = _list(world, "chefe_1")

    assert _ids(items) == {
        world.clients["EMP-1"].client_id,
        world.clients["EMP-2"].client_id,
        world.clients["EMP-3"].client_id,
    }
    assert len(items) == 3
    assert world.clients["EMP-9"].client_id not in _ids(items)


# ---------------------------------------------------------------------------
# c4: the manager cannot open, by address, a client of another firm
# ---------------------------------------------------------------------------


def test_chefe_nao_abre_cliente_de_outro_escritorio(world):
    chefe_1_other_firm = _open(world, "chefe_1", world.clients["EMP-9"].client_id)
    chefe_2_other_firm = _open(world, "chefe_2", world.clients["EMP-1"].client_id)
    chefe_1_missing = _open(world, "chefe_1", str(uuid.uuid4()))

    for response in (chefe_1_other_firm, chefe_2_other_firm, chefe_1_missing):
        _assert_problem(response, 404, MSG_NO_ACCESS)
        _assert_no_client_data(response, world.clients["EMP-9"], world.clients["EMP-1"])
    assert (
        chefe_1_other_firm.content
        == chefe_2_other_firm.content
        == chefe_1_missing.content
    )


# ---------------------------------------------------------------------------
# c5: an accountant with no client gets an empty list, without error
# ---------------------------------------------------------------------------


def test_contador_sem_clientes_recebe_lista_vazia(world):
    assert _list(world, "contador_c") == []


# ---------------------------------------------------------------------------
# c6: the manager's list has only id, name, CNPJ and active responsible (P-09)
# ---------------------------------------------------------------------------


def test_lista_do_chefe_traz_so_dados_primarios_e_responsavel(world):
    items = _list(world, "chefe_1")
    by_id = {item["id"]: item for item in items}

    for item in items:
        assert set(item) == ITEM_KEYS, item
        assert not FORBIDDEN_ITEM_KEYS & set(item)

    expected = {
        "EMP-1": world.people["contador_a"],
        "EMP-2": world.people["contador_b"],
    }
    for key, person in expected.items():
        client = world.clients[key]
        item = by_id[client.client_id]
        assert item["name"] == client.name
        assert item["cnpj"] == client.cnpj
        assert set(item["responsible"]) == RESPONSIBLE_KEYS
        assert item["responsible"] == {
            "id": person.member_id,
            "name": person.name,
            "username": person.login,
        }
    assert by_id[world.clients["EMP-3"].client_id]["responsible"] is None


# ---------------------------------------------------------------------------
# c7: a manager of the same firm who is not the responsible gets 403 (P-09)
# ---------------------------------------------------------------------------


def test_chefe_nao_atribuido_abre_cliente_recebe_403(world):
    assigned_to_other = _open(world, "chefe_1", world.clients["EMP-1"].client_id)
    without_responsible = _open(world, "chefe_1", world.clients["EMP-3"].client_id)

    for response in (assigned_to_other, without_responsible):
        _assert_problem(response, 403, MSG_NOT_ASSIGNED)
        _assert_no_client_data(response, world.clients["EMP-1"], world.clients["EMP-3"])
    assert assigned_to_other.content == without_responsible.content


# ---------------------------------------------------------------------------
# c8: the manager opens the client assigned to them
# ---------------------------------------------------------------------------


def test_chefe_abre_cliente_atribuido_a_si(world):
    emp_4 = _add_client(world, EMP_4)

    opened = _open(world, "chefe_1", emp_4.client_id)
    items = _list(world, "chefe_1")

    assert opened.status_code == 200, opened.text
    assert opened.json()["name"] == emp_4.name
    assert opened.json()["cnpj"] == emp_4.cnpj

    assert len(items) == 4
    item = {entry["id"]: entry for entry in items}[emp_4.client_id]
    chefe_1 = world.people["chefe_1"]
    assert item["responsible"] == {
        "id": chefe_1.member_id,
        "name": chefe_1.name,
        "username": chefe_1.login,
    }
