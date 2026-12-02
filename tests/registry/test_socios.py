"""CAD-07: register client partners and show them on the client sheet (RF-CAD-06).

The first five tests are the exact ones named in `features/CAD-07.json`; the others cover
the additional rules from `planos/CAD-07/plan.md` and `planos/CAD-07/tasks.md` (T1) and stay
out of `verificacao`.

The API runs with `create_app()` against the Testcontainers PostgreSQL migrated to `head`
(`migrated_database` of `tests/registry/conftest.py`). Firms, members, clients, assignments
and initial partners (setup states not under test) are written straight to the database, with
passwords generated at run time and hashed by `lastro.access.service.hash_password`. Each
person uses its own `TestClient` so session cookies stay isolated. Valid CNPJs are computed at
run time from synthetic 12-character bases: no valid CNPJ literal is committed
(`docs/SECURITY.md` §3). No real data.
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

INVALID_DATA_STATUS = 422
MSG_EMPTY_PARTNER_NAME = "Informe o nome do sócio."
MSG_LONG_PARTNER_NAME = "O nome do sócio deve ter no máximo 255 caracteres."
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
MSG_SIGN_IN = "Entre para continuar."
NAME_MAX_LENGTH = 255

CLIENT_1_NAME = "EMP-1"
CLIENT_3_NAME = "EMP-3"
CLIENT_4_NAME = "EMP-4"
PARTNER_A = "SOCIO TESTE A"
PARTNER_B = "SOCIO TESTE B"
PARTNER_C = "SOCIO TESTE C"
PARTNER_D = "SOCIO TESTE D"

# Synthetic 12-character bases; check digits are computed at run time.
CNPJ_BASE_1 = "112223330001"
CNPJ_BASE_3 = "445556660001"
CNPJ_BASE_4 = "778889990001"

_WEIGHTS_FIRST = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_WEIGHTS_SECOND = (6, *_WEIGHTS_FIRST)


# ---------------------------------------------------------------------------
# Synthetic CNPJ, independent of production code
# ---------------------------------------------------------------------------


def _check_digit(chars: str, weights: tuple[int, ...]) -> str:
    total = sum(
        (ord(char) - 48) * weight for char, weight in zip(chars, weights, strict=True)
    )
    remainder = total % 11
    return "0" if remainder < 2 else str(11 - remainder)


def _valid_cnpj(base: str) -> str:
    """14-character valid CNPJ without mask, built from a synthetic 12-character base."""
    first = _check_digit(base, _WEIGHTS_FIRST)
    return f"{base}{first}{_check_digit(base + first, _WEIGHTS_SECOND)}"


# ---------------------------------------------------------------------------
# Firms, members, clients, assignments and HTTP clients
# ---------------------------------------------------------------------------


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
    """Insert a firm and its members; `people` holds (login, display name, role)."""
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


def _partners_path(client_id: str) -> str:
    return f"{CLIENTS_PATH}/{client_id}/partners"


def _client_path(client_id: str) -> str:
    return f"{CLIENTS_PATH}/{client_id}"


def _register_partner(client: TestClient, client_id: str, name: str):
    return client.post(_partners_path(client_id), json={"name": name})


def _insert_client(
    world: World,
    firm: str,
    name: str,
    cnpj: str,
    *,
    assigned_to: str | None = None,
    assigned_by: str = "chefe_1",
) -> str:
    """Write a client and optional active assignment straight to the database."""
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
                    firm_record.member_ids[assigned_by],
                ),
            )
    return client_id


def _insert_partner(
    world: World,
    firm: str,
    client_id: str,
    name: str,
    normalized_name: str | None = None,
) -> str:
    """Write a partner straight to `socio` (setup state of examples, not under test)."""
    with _connect(world.database) as conn:
        return str(
            conn.execute(
                "INSERT INTO socio (escritorio_id, cliente_id, nome, nome_normalizado)"
                " VALUES (%s, %s, %s, %s) RETURNING id",
                (world.firms[firm].firm_id, client_id, name, normalized_name or name),
            ).fetchone()[0]
        )


def _setup_emp1_with_two_partners(world: World) -> tuple[str, list[dict[str, str]]]:
    """Final state of c1: EMP-1 assigned to contador_a with SOCIO TESTE A and B."""
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )
    partner_a_id = _insert_partner(world, "ESC-1", emp_1, PARTNER_A)
    partner_b_id = _insert_partner(world, "ESC-1", emp_1, PARTNER_B)
    expected = [
        {"id": partner_a_id, "name": PARTNER_A},
        {"id": partner_b_id, "name": PARTNER_B},
    ]
    return emp_1, expected


def _stored_partners(world: World, firm: str, client_id: str) -> list[tuple]:
    with _connect(world.database) as conn:
        return conn.execute(
            "SELECT nome, nome_normalizado, ativo FROM socio"
            " WHERE escritorio_id = %s AND cliente_id = %s"
            " ORDER BY nome, id",
            (world.firms[firm].firm_id, client_id),
        ).fetchall()


def _assert_problem(response, status: int, detail: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON), response.headers
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    return body


# ---------------------------------------------------------------------------
# c1: the accountant registers partners by name and they appear on the sheet
# ---------------------------------------------------------------------------


def test_contador_cadastra_socios_que_aparecem_na_ficha(world):
    cnpj = _valid_cnpj(CNPJ_BASE_1)
    emp_1 = _insert_client(
        world, "ESC-1", CLIENT_1_NAME, cnpj, assigned_to="contador_a"
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        created_a = _register_partner(contador_a, emp_1, PARTNER_A)
        created_b = _register_partner(contador_a, emp_1, PARTNER_B)
        partners_list = contador_a.get(_partners_path(emp_1))
        sheet = contador_a.get(_client_path(emp_1))

    assert created_a.status_code == 201, created_a.text
    body_a = created_a.json()
    assert set(body_a) == {"id", "name"}
    uuid.UUID(body_a["id"])
    assert body_a["name"] == PARTNER_A

    assert created_b.status_code == 201, created_b.text
    body_b = created_b.json()
    assert set(body_b) == {"id", "name"}
    uuid.UUID(body_b["id"])
    assert body_b["name"] == PARTNER_B
    assert body_a["id"] != body_b["id"]

    expected_partners = [body_a, body_b]
    assert partners_list.status_code == 200, partners_list.text
    assert partners_list.json() == expected_partners

    assert sheet.status_code == 200, sheet.text
    sheet_body = sheet.json()
    assert set(sheet_body) == {"id", "name", "cnpj", "partners"}
    assert sheet_body["id"] == emp_1
    assert sheet_body["name"] == CLIENT_1_NAME
    assert sheet_body["cnpj"] == cnpj
    assert sheet_body["partners"] == expected_partners

    assert _stored_partners(world, "ESC-1", emp_1) == [
        (PARTNER_A, PARTNER_A, True),
        (PARTNER_B, PARTNER_B, True),
    ]


# ---------------------------------------------------------------------------
# c2: partner without a name is refused and the list does not change
# ---------------------------------------------------------------------------


def test_socio_sem_nome_recusado(world):
    emp_1, expected_partners = _setup_emp1_with_two_partners(world)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        empty = _register_partner(contador_a, emp_1, "")
        spaces = _register_partner(contador_a, emp_1, "   ")
        sheet = contador_a.get(_client_path(emp_1))
        partners_list = contador_a.get(_partners_path(emp_1))

    _assert_problem(empty, INVALID_DATA_STATUS, MSG_EMPTY_PARTNER_NAME)
    _assert_problem(spaces, INVALID_DATA_STATUS, MSG_EMPTY_PARTNER_NAME)

    assert sheet.status_code == 200, sheet.text
    assert sheet.json()["partners"] == expected_partners
    assert partners_list.status_code == 200, partners_list.text
    assert partners_list.json() == expected_partners
    assert _stored_partners(world, "ESC-1", emp_1) == [
        (PARTNER_A, PARTNER_A, True),
        (PARTNER_B, PARTNER_B, True),
    ]


# ---------------------------------------------------------------------------
# c3: client without partners shows an empty list, with no error
# ---------------------------------------------------------------------------


def test_cliente_sem_socios_lista_vazia(world):
    cnpj = _valid_cnpj(CNPJ_BASE_3)
    emp_3 = _insert_client(
        world, "ESC-1", CLIENT_3_NAME, cnpj, assigned_to="contador_a"
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        sheet = contador_a.get(_client_path(emp_3))
        partners_list = contador_a.get(_partners_path(emp_3))

    assert sheet.status_code == 200, sheet.text
    sheet_body = sheet.json()
    assert set(sheet_body) == {"id", "name", "cnpj", "partners"}
    assert sheet_body["id"] == emp_3
    assert sheet_body["name"] == CLIENT_3_NAME
    assert sheet_body["cnpj"] == cnpj
    assert sheet_body["partners"] == []

    assert partners_list.status_code == 200, partners_list.text
    assert partners_list.json() == []


# ---------------------------------------------------------------------------
# c4: accountant of another portfolio or user of another firm gets 404
# ---------------------------------------------------------------------------


def test_socios_negados_a_outra_carteira_e_escritorio(world):
    emp_1, expected_partners = _setup_emp1_with_two_partners(world)
    missing_id = str(uuid.uuid4())

    with _signed_in(world, "ESC-1", "contador_b") as contador_b:
        other_portfolio_read = contador_b.get(_partners_path(emp_1))
        other_portfolio_write = _register_partner(contador_b, emp_1, PARTNER_C)
        nonexistent_read = contador_b.get(_partners_path(missing_id))
    with _signed_in(world, "ESC-2", "chefe_2") as chefe_2:
        other_firm_read = chefe_2.get(_partners_path(emp_1))
        other_firm_write = _register_partner(chefe_2, emp_1, PARTNER_C)

    refusals = (
        other_portfolio_read,
        other_portfolio_write,
        other_firm_read,
        other_firm_write,
        nonexistent_read,
    )
    baseline_body = _assert_problem(nonexistent_read, 404, MSG_NO_ACCESS)
    for response in refusals:
        body = _assert_problem(response, 404, MSG_NO_ACCESS)
        assert body == baseline_body
        assert response.content == nonexistent_read.content
        for leaked in (PARTNER_A, PARTNER_B, emp_1, CLIENT_1_NAME):
            assert leaked not in response.text, f"the refusal leaks '{leaked}'"

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        sheet = contador_a.get(_client_path(emp_1))
    assert sheet.status_code == 200, sheet.text
    assert sheet.json()["partners"] == expected_partners
    assert _stored_partners(world, "ESC-1", emp_1) == [
        (PARTNER_A, PARTNER_A, True),
        (PARTNER_B, PARTNER_B, True),
    ]


# ---------------------------------------------------------------------------
# c5: unassigned manager gets 403 before validation; assigned manager registers
# ---------------------------------------------------------------------------


def test_socios_chefe_nao_atribuido_403_e_atribuido_cadastra(world):
    emp_1, expected_emp1_partners = _setup_emp1_with_two_partners(world)
    cnpj_4 = _valid_cnpj(CNPJ_BASE_4)
    emp_4 = _insert_client(world, "ESC-1", CLIENT_4_NAME, cnpj_4, assigned_to="chefe_1")

    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        unassigned_read = chefe_1.get(_partners_path(emp_1))
        unassigned_write = _register_partner(chefe_1, emp_1, PARTNER_C)
        unassigned_empty = _register_partner(chefe_1, emp_1, "")
        created_d = _register_partner(chefe_1, emp_4, PARTNER_D)
        sheet_4 = chefe_1.get(_client_path(emp_4))
        partners_4 = chefe_1.get(_partners_path(emp_4))

    refusals = (unassigned_read, unassigned_write, unassigned_empty)
    baseline_body = _assert_problem(unassigned_read, 403, MSG_NOT_ASSIGNED)
    for response in refusals:
        body = _assert_problem(response, 403, MSG_NOT_ASSIGNED)
        assert body == baseline_body
        assert response.content == unassigned_read.content
        for leaked in (PARTNER_A, PARTNER_B, emp_1, CLIENT_1_NAME):
            assert leaked not in response.text, f"the refusal leaks '{leaked}'"

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        sheet_1 = contador_a.get(_client_path(emp_1))
    assert sheet_1.status_code == 200, sheet_1.text
    assert sheet_1.json()["partners"] == expected_emp1_partners
    assert _stored_partners(world, "ESC-1", emp_1) == [
        (PARTNER_A, PARTNER_A, True),
        (PARTNER_B, PARTNER_B, True),
    ]

    assert created_d.status_code == 201, created_d.text
    body_d = created_d.json()
    assert set(body_d) == {"id", "name"}
    uuid.UUID(body_d["id"])
    assert body_d["name"] == PARTNER_D

    assert sheet_4.status_code == 200, sheet_4.text
    sheet_4_body = sheet_4.json()
    assert set(sheet_4_body) == {"id", "name", "cnpj", "partners"}
    assert sheet_4_body["partners"] == [body_d]

    assert partners_4.status_code == 200, partners_4.text
    assert partners_4.json() == [body_d]
    assert _stored_partners(world, "ESC-1", emp_4) == [(PARTNER_D, PARTNER_D, True)]


# ---------------------------------------------------------------------------
# Additional tests (plan CAD-07, questions 1 to 3 and tasks T1), outside `verificacao`
# ---------------------------------------------------------------------------


def test_socios_sem_sessao_recusado(world):
    """Requests without a session cookie get 401 and leave `socio` unchanged."""
    emp_1, _ = _setup_emp1_with_two_partners(world)

    with _client(world.database) as anonymous:
        read_refused = anonymous.get(_partners_path(emp_1))
        write_refused = _register_partner(anonymous, emp_1, PARTNER_C)

    for response in (read_refused, write_refused):
        _assert_problem(response, 401, MSG_SIGN_IN)
        for leaked in (PARTNER_A, PARTNER_B):
            assert leaked not in response.text

    assert _stored_partners(world, "ESC-1", emp_1) == [
        (PARTNER_A, PARTNER_A, True),
        (PARTNER_B, PARTNER_B, True),
    ]


def test_nome_socio_aparado_normalizado_e_limitado_a_255_caracteres(world):
    """Question 3: strip outer spaces, max 255 chars, normalized uppercase without accents."""
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )
    longest = "S" * NAME_MAX_LENGTH

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        too_long = _register_partner(contador_a, emp_1, longest + "S")
        trimmed = _register_partner(contador_a, emp_1, "  Sócio  Teste A  ")
        at_limit = _register_partner(contador_a, emp_1, longest)

    _assert_problem(too_long, INVALID_DATA_STATUS, MSG_LONG_PARTNER_NAME)

    assert trimmed.status_code == 201, trimmed.text
    assert trimmed.json()["name"] == "Sócio  Teste A"

    assert at_limit.status_code == 201, at_limit.text
    assert at_limit.json()["name"] == longest

    stored = _stored_partners(world, "ESC-1", emp_1)
    assert len(stored) == 2
    assert set(stored) == {
        (longest, longest, True),
        ("Sócio  Teste A", "SOCIO TESTE A", True),
    }


def test_socios_com_client_id_malformado_404_identico(world):
    """Malformed client_id returns the exact same 404 Problem body as a missing UUID."""
    missing_id = str(uuid.uuid4())

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        missing = contador_a.get(_partners_path(missing_id))
        malformed_read = contador_a.get(_partners_path("nao-e-um-uuid"))
        malformed_write = _register_partner(contador_a, "nao-e-um-uuid", PARTNER_A)

    baseline_body = _assert_problem(missing, 404, MSG_NO_ACCESS)
    for response in (malformed_read, malformed_write):
        assert _assert_problem(response, 404, MSG_NO_ACCESS) == baseline_body
        assert response.content == missing.content


def test_lista_de_clientes_nao_expoe_socios(world):
    """Question 1 / D5: `GET /clients/{id}` includes partners, `GET /clients` does not."""
    emp_1, expected_partners = _setup_emp1_with_two_partners(world)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        sheet = contador_a.get(_client_path(emp_1))
        accountant_list = contador_a.get(CLIENTS_PATH)
    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        manager_list = chefe_1.get(CLIENTS_PATH)

    assert sheet.status_code == 200, sheet.text
    assert sheet.json()["partners"] == expected_partners

    for listed in (accountant_list, manager_list):
        assert listed.status_code == 200, listed.text
        items = listed.json()
        assert len(items) == 1
        # `responsible` comes from ACE-03 (c6); partners must never be listed.
        assert set(items[0]) == {"id", "name", "cnpj", "responsible"}
        assert "partners" not in items[0]
        for leaked in (PARTNER_A, PARTNER_B):
            assert leaked not in listed.text


def test_socios_com_nome_repetido_no_mesmo_cliente_aceitos(world):
    """Question 2: homonym partners on the same client are accepted with distinct ids."""
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        first = _register_partner(contador_a, emp_1, PARTNER_A)
        second = _register_partner(contador_a, emp_1, PARTNER_A)
        partners_list = contador_a.get(_partners_path(emp_1))
        sheet = contador_a.get(_client_path(emp_1))

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    first_body = first.json()
    second_body = second.json()
    assert first_body["id"] != second_body["id"]
    assert first_body["name"] == PARTNER_A
    assert second_body["name"] == PARTNER_A

    assert partners_list.status_code == 200, partners_list.text
    listed_ids = {item["id"] for item in partners_list.json()}
    assert listed_ids == {first_body["id"], second_body["id"]}
    assert sheet.status_code == 200, sheet.text
    assert {item["id"] for item in sheet.json()["partners"]} == listed_ids
