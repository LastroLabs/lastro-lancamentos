"""CAD-05: upload and read a client's chart of accounts from a fixed-width TXT file (RF-CAD-03).

The first seven tests are the exact ones named in `features/CAD-05.json`; the remaining tests
cover the extra checks from `planos/CAD-05/plan.md` (question 3, D2, §6 #5) and
`planos/CAD-05/tasks.md` (T1) and stay outside `verificacao`.

The API runs with `create_app()` against the Testcontainers PostgreSQL migrated to `head`
(`migrated_database` of `tests/registry/conftest.py`). The synthetic pilot chart comes from
`synthetic_fixtures_dir` (`tests/conftest.py`), never from `fixtures/` at the repository root.
Firms, members, clients, assignments and initial charts/configurations (setup states not under
test) are written straight to the database, with passwords generated at run time and hashed by
`lastro.access.service.hash_password`. Valid CNPJs are computed at run time from synthetic
12-character bases: no valid CNPJ literal is committed (`docs/SECURITY.md` §3). No real data.
"""

import io
import json
import secrets
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path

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
MSG_SIGN_IN = "Entre para continuar."
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
MSG_MISSING_FILE = "Envie o plano de contas em arquivo .txt."
MSG_NOT_TEXT = (
    "Este arquivo não é um plano de contas em texto. "
    "Envie o plano de contas em arquivo .txt."
)
MSG_FIX_ONE = "Corrija essa linha e envie o arquivo de novo."

SUMMARY_FIELDS = {"previous_count", "current_count", "errors", "warnings"}
ACCOUNT_FIELDS = {
    "id",
    "reduced_code",
    "classification",
    "name",
    "kind",
    "parent_classification",
}

CLIENT_1_NAME = "EMP-1"
CLIENT_2_NAME = "EMP-2"
CLIENT_4_NAME = "EMP-4"

# Synthetic 12-character bases; check digits are computed at run time.
CNPJ_BASE_1 = "112223330001"
CNPJ_BASE_2 = "223334440001"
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
# Synthetic chart builders and fixture loader
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SyntheticChart:
    accounts: list[dict]
    raw_bytes: bytes


@pytest.fixture
def emp1_chart(synthetic_fixtures_dir: Path) -> SyntheticChart:
    """Synthetic chart of EMP-1 from `cadastro.json` and its `plano_txt` (HAR-05)."""
    cadastro = json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )
    esc_1 = next(firm for firm in cadastro["escritorios"] if firm["id"] == "ESC-1")
    emp_1 = next(client for client in esc_1["clientes"] if client["id"] == "EMP-1")
    raw_bytes = (synthetic_fixtures_dir / emp_1["plano_txt"]).read_bytes()
    return SyntheticChart(accounts=emp_1["plano"], raw_bytes=raw_bytes)


def _chart_line(reduced: str, classification: str, name: str, kind: str) -> str:
    """One 78-character line in the fixed-width TXT format (CAD-02)."""
    text = f"{reduced:<7}{classification:<20}{name:<40}{kind}" + " " * 10
    assert len(text) == 78, repr(text)
    return text


def _chart_bytes(*lines: str, newline: str = "\r\n") -> bytes:
    return (newline.join(lines) + newline).encode("utf-8")


def _minimal_chart_bytes() -> bytes:
    """Three-line chart from c5: 1 ATIVO (S), 11 CIRCULANTE (S) and 1101 CAIXA (A)."""
    return _chart_bytes(
        _chart_line("0000001", "1", "ATIVO", "S"),
        _chart_line("0000002", "11", "CIRCULANTE", "S"),
        _chart_line("0000003", "1101", "CAIXA", "A"),
    )


def _minimal_expected_items() -> list[dict[str, str | None]]:
    return [
        {
            "reduced_code": "0000001",
            "classification": "1",
            "name": "ATIVO",
            "kind": "S",
            "parent_classification": None,
        },
        {
            "reduced_code": "0000002",
            "classification": "11",
            "name": "CIRCULANTE",
            "kind": "S",
            "parent_classification": "1",
        },
        {
            "reduced_code": "0000003",
            "classification": "1101",
            "name": "CAIXA",
            "kind": "A",
            "parent_classification": "11",
        },
    ]


def _fake_xlsx_bytes() -> bytes:
    """Minimal ZIP archive shaped like an .xlsx file (rejected as non-text)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", "<workbook/>")
    return buffer.getvalue()


def _expected_parents(classifications: list[str]) -> dict[str, str | None]:
    present = set(classifications)
    parents: dict[str, str | None] = {}
    for code in classifications:
        parents[code] = next(
            (
                code[:length]
                for length in range(len(code) - 1, 0, -1)
                if code[:length] in present
            ),
            None,
        )
    return parents


def _expected_items(accounts: list[dict]) -> list[dict[str, str | None]]:
    parents = _expected_parents([item["classificacao"] for item in accounts])
    return [
        {
            "reduced_code": item["reduzido"],
            "classification": item["classificacao"],
            "name": item["nome"],
            "kind": item["tipo"],
            "parent_classification": parents[item["classificacao"]],
        }
        for item in accounts
    ]


def _strip_ids(items: list[dict]) -> list[dict[str, str | None]]:
    """Validate every account shape and UUID, then return items without `id`."""
    seen_ids: set[str] = set()
    stripped: list[dict[str, str | None]] = []
    for item in items:
        assert set(item) == ACCOUNT_FIELDS, item
        uuid.UUID(item["id"])
        assert item["id"] not in seen_ids, f"duplicate account id: {item['id']}"
        seen_ids.add(item["id"])
        stripped.append({key: value for key, value in item.items() if key != "id"})
    return stripped


# ---------------------------------------------------------------------------
# Firms, members, clients, charts, bank accounts and HTTP helpers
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


def _chart_path(client_id: str) -> str:
    return f"{CLIENTS_PATH}/{client_id}/chart-of-accounts"


def _upload_chart(
    client: TestClient,
    client_id: str,
    data: bytes,
    *,
    filename: str = "plano.txt",
    content_type: str = "text/plain",
):
    return client.post(
        _chart_path(client_id),
        files={"file": (filename, data, content_type)},
    )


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


def _insert_chart(
    world: World,
    firm: str,
    client_id: str,
    imported_by: str,
    accounts: list[dict],
) -> tuple[str, dict[str, str]]:
    """Write a published chart (v1) straight to the database (setup state, not under test)."""
    firm_record = world.firms[firm]
    parents = _expected_parents([item["classificacao"] for item in accounts])
    ordered = sorted(accounts, key=lambda item: len(item["classificacao"]))
    account_ids: dict[str, str] = {}
    with _connect(world.database) as conn:
        chart_id = str(
            conn.execute(
                "INSERT INTO plano_contas"
                " (escritorio_id, cliente_id, versao, importado_por,"
                "  importado_em, publicado_em, situacao)"
                " VALUES (%s, %s, 1, %s, now(), now(), 'publicado')"
                " RETURNING id",
                (firm_record.firm_id, client_id, firm_record.member_ids[imported_by]),
            ).fetchone()[0]
        )
        for item in ordered:
            parent_code = parents[item["classificacao"]]
            parent_id = account_ids[parent_code] if parent_code is not None else None
            account_id = str(
                conn.execute(
                    "INSERT INTO conta_contabil"
                    " (escritorio_id, cliente_id, plano_id, codigo, codigo_reduzido,"
                    "  nome, tipo, pai_id)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
                    " RETURNING id",
                    (
                        firm_record.firm_id,
                        client_id,
                        chart_id,
                        item["classificacao"],
                        item["reduzido"],
                        item["nome"],
                        item["tipo"],
                        parent_id,
                    ),
                ).fetchone()[0]
            )
            account_ids[item["classificacao"]] = account_id
        conn.execute(
            "UPDATE cliente SET plano_atual_id = %s"
            " WHERE escritorio_id = %s AND id = %s",
            (chart_id, firm_record.firm_id, client_id),
        )
    return chart_id, account_ids


def _setup_emp1_with_chart(
    world: World, emp1_chart: SyntheticChart
) -> tuple[str, str, dict[str, str]]:
    """Final state of c1: EMP-1 assigned to contador_a with the synthetic pilot chart."""
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )
    chart_id, account_ids = _insert_chart(
        world, "ESC-1", emp_1, "contador_a", emp1_chart.accounts
    )
    return emp_1, chart_id, account_ids


def _set_client_config_accounts(
    world: World,
    firm: str,
    client_id: str,
    *,
    transitory_id: str | None = None,
    partner_in_id: str | None = None,
    partner_out_id: str | None = None,
) -> None:
    with _connect(world.database) as conn:
        conn.execute(
            "UPDATE cliente"
            " SET conta_transitoria_id = %s,"
            "     conta_entrada_socio_id = %s,"
            "     conta_saida_socio_id = %s"
            " WHERE escritorio_id = %s AND id = %s",
            (
                transitory_id,
                partner_in_id,
                partner_out_id,
                world.firms[firm].firm_id,
                client_id,
            ),
        )


def _insert_bank_account(
    world: World,
    firm: str,
    client_id: str,
    bank: str,
    nickname: str,
    ledger_account_id: str | None = None,
) -> str:
    with _connect(world.database) as conn:
        return str(
            conn.execute(
                "INSERT INTO conta_bancaria"
                " (escritorio_id, cliente_id, banco, apelido, conta_contabil_id)"
                " VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (
                    world.firms[firm].firm_id,
                    client_id,
                    bank,
                    nickname,
                    ledger_account_id,
                ),
            ).fetchone()[0]
        )


def _bank_account_ledger_id(
    world: World, firm: str, client_id: str, bank_account_id: str
) -> str | None:
    with _connect(world.database) as conn:
        row = conn.execute(
            "SELECT conta_contabil_id FROM conta_bancaria"
            " WHERE escritorio_id = %s AND cliente_id = %s AND id = %s",
            (world.firms[firm].firm_id, client_id, bank_account_id),
        ).fetchone()
    assert row is not None
    return str(row[0]) if row[0] is not None else None


def _chart_versions(
    world: World, firm: str, client_id: str
) -> list[tuple[int, str, str]]:
    with _connect(world.database) as conn:
        rows = conn.execute(
            "SELECT versao, situacao, id FROM plano_contas"
            " WHERE escritorio_id = %s AND cliente_id = %s"
            " ORDER BY versao",
            (world.firms[firm].firm_id, client_id),
        ).fetchall()
    return [(version, status, str(chart_id)) for version, status, chart_id in rows]


def _client_chart_config(
    world: World, firm: str, client_id: str
) -> dict[str, str | None]:
    with _connect(world.database) as conn:
        row = conn.execute(
            "SELECT plano_atual_id, conta_transitoria_id,"
            "       conta_entrada_socio_id, conta_saida_socio_id"
            " FROM cliente"
            " WHERE escritorio_id = %s AND id = %s",
            (world.firms[firm].firm_id, client_id),
        ).fetchone()
    assert row is not None
    keys = (
        "plano_atual_id",
        "conta_transitoria_id",
        "conta_entrada_socio_id",
        "conta_saida_socio_id",
    )
    return {
        key: str(value) if value is not None else None
        for key, value in zip(keys, row, strict=True)
    }


def _account_by_id(
    world: World, firm: str, client_id: str, account_id: str
) -> tuple[str, str, str] | None:
    """Return `(plano_id, codigo, tipo)` for one account row, or `None`."""
    with _connect(world.database) as conn:
        row = conn.execute(
            "SELECT plano_id, codigo, tipo FROM conta_contabil"
            " WHERE escritorio_id = %s AND cliente_id = %s AND id = %s",
            (world.firms[firm].firm_id, client_id, account_id),
        ).fetchone()
    if row is None:
        return None
    return str(row[0]), row[1], row[2]


def _assert_problem(response, status: int, detail: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON), response.headers
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    return body


# ---------------------------------------------------------------------------
# c1: synthetic pilot chart loaded with reduced code, classification, name,
#     kind and parent classification
# ---------------------------------------------------------------------------


def test_plano_do_gabarito_carregado_com_reduzido_tipo_e_hierarquia(world, emp1_chart):
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        uploaded = _upload_chart(contador_a, emp_1, emp1_chart.raw_bytes)
        listed = contador_a.get(_chart_path(emp_1))

    assert uploaded.status_code == 201, uploaded.text
    summary = uploaded.json()
    assert set(summary) == SUMMARY_FIELDS
    assert summary == {
        "previous_count": 0,
        "current_count": len(emp1_chart.accounts),
        "errors": [],
        "warnings": [],
    }

    assert listed.status_code == 200, listed.text
    items = listed.json()
    expected = _expected_items(emp1_chart.accounts)
    assert _strip_ids(items) == expected
    assert any(item["parent_classification"] is None for item in items)
    assert any(item["parent_classification"] is not None for item in items)

    versions = _chart_versions(world, "ESC-1", emp_1)
    assert len(versions) == 1
    assert versions[0][:2] == (1, "publicado")
    assert (
        _client_chart_config(world, "ESC-1", emp_1)["plano_atual_id"] == versions[0][2]
    )


# ---------------------------------------------------------------------------
# c2: line with tolerable error is skipped with its line number; others load
# ---------------------------------------------------------------------------


def test_carga_informa_linha_tolerada_e_aceita_demais(world, emp1_chart):
    emp_1 = _insert_client(
        world,
        "ESC-1",
        CLIENT_1_NAME,
        _valid_cnpj(CNPJ_BASE_1),
        assigned_to="contador_a",
    )
    used_reduced = {item["reduzido"] for item in emp1_chart.accounts}
    extra_reduced = next(
        f"{number:07d}"
        for number in range(1, 10_000)
        if f"{number:07d}" not in used_reduced
    )
    base_text = emp1_chart.raw_bytes.decode("utf-8")
    assert base_text.endswith("\r\n")
    extra_line = _chart_line(extra_reduced, "1104", "", "A")
    payload = (base_text + extra_line + "\r\n").encode("utf-8")
    last_line_number = len(emp1_chart.accounts) + 1

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        uploaded = _upload_chart(contador_a, emp_1, payload)
        listed = contador_a.get(_chart_path(emp_1))

    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json() == {
        "previous_count": 0,
        "current_count": len(emp1_chart.accounts),
        "errors": [f"Linha {last_line_number}: falta o nome da conta."],
        "warnings": [],
    }

    assert listed.status_code == 200, listed.text
    items = listed.json()
    assert _strip_ids(items) == _expected_items(emp1_chart.accounts)
    assert "1104" not in {item["classification"] for item in items}


# ---------------------------------------------------------------------------
# c3: refused file leaves the current chart untouched and returns 422
# ---------------------------------------------------------------------------


def test_arquivo_recusado_nao_muda_plano_atual(world, emp1_chart):
    emp_1, chart_v1_id, _ = _setup_emp1_with_chart(world, emp1_chart)

    raw_lines = emp1_chart.raw_bytes.decode("utf-8").split("\r\n")
    if raw_lines and raw_lines[-1] == "":
        raw_lines.pop()
    group_11_line: int | None = None
    broken_lines: list[str] = []
    for number, line in enumerate(raw_lines, start=1):
        if line[7:27].strip() == "11":
            group_11_line = number
            broken_lines.append(_chart_line(line[0:7], "11", "", "S"))
        else:
            broken_lines.append(line)
    assert group_11_line is not None
    broken_group_bytes = _chart_bytes(*broken_lines)
    xlsx_bytes = _fake_xlsx_bytes()

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        before = contador_a.get(_chart_path(emp_1))
        unnamed_group = _upload_chart(contador_a, emp_1, broken_group_bytes)
        after_group = contador_a.get(_chart_path(emp_1))
        xlsx_upload = _upload_chart(
            contador_a,
            emp_1,
            xlsx_bytes,
            filename="plano.xlsx",
            content_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ),
        )
        after_xlsx = contador_a.get(_chart_path(emp_1))

    _assert_problem(
        unnamed_group,
        INVALID_DATA_STATUS,
        f"Linha {group_11_line}: falta o nome da conta. {MSG_FIX_ONE}",
    )
    _assert_problem(xlsx_upload, INVALID_DATA_STATUS, MSG_NOT_TEXT)

    assert before.status_code == 200, before.text
    assert after_group.status_code == 200, after_group.text
    assert after_xlsx.status_code == 200, after_xlsx.text
    assert after_group.json() == before.json()
    assert after_xlsx.json() == before.json()
    assert _strip_ids(after_xlsx.json()) == _expected_items(emp1_chart.accounts)
    assert _chart_versions(world, "ESC-1", emp_1) == [(1, "publicado", chart_v1_id)]
    assert _client_chart_config(world, "ESC-1", emp_1)["plano_atual_id"] == chart_v1_id


# ---------------------------------------------------------------------------
# c4: isolated per client, portfolio and firm (identical 404 body)
# ---------------------------------------------------------------------------


def test_plano_isolado_por_cliente_carteira_e_escritorio(world, emp1_chart):
    emp_1, chart_v1_id, v1_ids = _setup_emp1_with_chart(world, emp1_chart)
    emp_2 = _insert_client(
        world,
        "ESC-1",
        CLIENT_2_NAME,
        _valid_cnpj(CNPJ_BASE_2),
        assigned_to="contador_b",
    )
    missing_id = str(uuid.uuid4())
    minimal = _minimal_chart_bytes()

    with _signed_in(world, "ESC-1", "contador_b") as contador_b:
        emp_2_read = contador_b.get(_chart_path(emp_2))
        other_portfolio_read = contador_b.get(_chart_path(emp_1))
        other_portfolio_write = _upload_chart(contador_b, emp_1, minimal)
        nonexistent_read = contador_b.get(_chart_path(missing_id))
    with _signed_in(world, "ESC-2", "chefe_2") as chefe_2:
        other_firm_read = chefe_2.get(_chart_path(emp_1))
        other_firm_write = _upload_chart(chefe_2, emp_1, minimal)

    assert emp_2_read.status_code == 200, emp_2_read.text
    assert emp_2_read.json() == []

    refusals = (
        other_portfolio_read,
        other_portfolio_write,
        other_firm_read,
        other_firm_write,
        nonexistent_read,
    )
    baseline_body = _assert_problem(nonexistent_read, 404, MSG_NO_ACCESS)
    sample_reduced = emp1_chart.accounts[0]["reduzido"]
    for response in refusals:
        body = _assert_problem(response, 404, MSG_NO_ACCESS)
        assert body == baseline_body
        assert response.content == nonexistent_read.content
        for leaked in (
            emp_1,
            CLIENT_1_NAME,
            "Bancos conta movimento",
            "Transitória",
            "9999",
            sample_reduced,
        ):
            assert leaked not in response.text, f"the refusal leaks '{leaked}'"

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        emp_1_after = contador_a.get(_chart_path(emp_1))
    assert emp_1_after.status_code == 200, emp_1_after.text
    items_after = emp_1_after.json()
    assert _strip_ids(items_after) == _expected_items(emp1_chart.accounts)
    assert {item["id"] for item in items_after} == set(v1_ids.values())
    assert _chart_versions(world, "ESC-1", emp_1) == [(1, "publicado", chart_v1_id)]


# ---------------------------------------------------------------------------
# c5: a new upload replaces the client's current chart (P-11)
# ---------------------------------------------------------------------------


def test_nova_carga_substitui_plano_anterior(world, emp1_chart):
    emp_1, chart_v1_id, v1_ids = _setup_emp1_with_chart(world, emp1_chart)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        uploaded = _upload_chart(contador_a, emp_1, _minimal_chart_bytes())
        listed = contador_a.get(_chart_path(emp_1))

    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json() == {
        "previous_count": len(emp1_chart.accounts),
        "current_count": 3,
        "errors": [],
        "warnings": [],
    }

    assert listed.status_code == 200, listed.text
    items = listed.json()
    assert _strip_ids(items) == _minimal_expected_items()
    assert set(v1_ids.values()).isdisjoint({item["id"] for item in items})

    versions = _chart_versions(world, "ESC-1", emp_1)
    assert len(versions) == 2
    assert versions[0] == (1, "substituido", chart_v1_id)
    assert versions[1][:2] == (2, "publicado")
    assert (
        _client_chart_config(world, "ESC-1", emp_1)["plano_atual_id"] == versions[1][2]
    )


# ---------------------------------------------------------------------------
# c6: a new upload keeps configured accounts by classification or clears them
# ---------------------------------------------------------------------------


def test_nova_carga_mantem_ou_limpa_contas_de_configuracao(world, emp1_chart):
    emp_1, chart_v1_id, v1_ids = _setup_emp1_with_chart(world, emp1_chart)
    _set_client_config_accounts(
        world,
        "ESC-1",
        emp_1,
        transitory_id=v1_ids["9999"],
        partner_in_id=v1_ids["1101"],
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        same_upload = _upload_chart(contador_a, emp_1, emp1_chart.raw_bytes)
        config_after_same = _client_chart_config(world, "ESC-1", emp_1)
        small_upload = _upload_chart(contador_a, emp_1, _minimal_chart_bytes())
        config_after_small = _client_chart_config(world, "ESC-1", emp_1)

    # (a) Same chart: both 9999 and 1101 remain configured, pointing to the new version.
    assert same_upload.status_code == 201, same_upload.text
    assert same_upload.json() == {
        "previous_count": len(emp1_chart.accounts),
        "current_count": len(emp1_chart.accounts),
        "errors": [],
        "warnings": [],
    }
    chart_v2_id = config_after_same["plano_atual_id"]
    assert chart_v2_id is not None and chart_v2_id != chart_v1_id
    transitory_v2 = config_after_same["conta_transitoria_id"]
    partner_in_v2 = config_after_same["conta_entrada_socio_id"]
    assert transitory_v2 is not None and transitory_v2 != v1_ids["9999"]
    assert partner_in_v2 is not None and partner_in_v2 != v1_ids["1101"]
    assert _account_by_id(world, "ESC-1", emp_1, transitory_v2) == (
        chart_v2_id,
        "9999",
        "A",
    )
    assert _account_by_id(world, "ESC-1", emp_1, partner_in_v2) == (
        chart_v2_id,
        "1101",
        "A",
    )

    # (b) Minimal chart (1, 11, 1101): 9999 is cleared; 1101 moves to v3.
    assert small_upload.status_code == 201, small_upload.text
    assert small_upload.json() == {
        "previous_count": len(emp1_chart.accounts),
        "current_count": 3,
        "errors": [],
        "warnings": [],
    }
    chart_v3_id = config_after_small["plano_atual_id"]
    assert chart_v3_id is not None and chart_v3_id != chart_v2_id
    assert config_after_small["conta_transitoria_id"] is None
    partner_in_v3 = config_after_small["conta_entrada_socio_id"]
    assert partner_in_v3 is not None and partner_in_v3 != partner_in_v2
    assert _account_by_id(world, "ESC-1", emp_1, partner_in_v3) == (
        chart_v3_id,
        "1101",
        "A",
    )


# ---------------------------------------------------------------------------
# c7: unassigned manager gets 403 before validation; assigned manager uploads
# ---------------------------------------------------------------------------


def test_plano_chefe_nao_atribuido_403_e_atribuido_carrega(world, emp1_chart):
    emp_1, chart_v1_id, v1_ids = _setup_emp1_with_chart(world, emp1_chart)
    emp_4 = _insert_client(
        world,
        "ESC-1",
        CLIENT_4_NAME,
        _valid_cnpj(CNPJ_BASE_4),
        assigned_to="chefe_1",
    )
    minimal = _minimal_chart_bytes()

    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        unassigned_read = chefe_1.get(_chart_path(emp_1))
        unassigned_write = _upload_chart(chefe_1, emp_1, minimal)
        unassigned_invalid = _upload_chart(
            chefe_1, emp_1, _fake_xlsx_bytes(), filename="plano.xlsx"
        )
        own_upload = _upload_chart(chefe_1, emp_4, minimal)
        own_list = chefe_1.get(_chart_path(emp_4))

    refusals = (unassigned_read, unassigned_write, unassigned_invalid)
    baseline_body = _assert_problem(unassigned_read, 403, MSG_NOT_ASSIGNED)
    for response in refusals:
        body = _assert_problem(response, 403, MSG_NOT_ASSIGNED)
        assert body == baseline_body
        assert response.content == unassigned_read.content
        for leaked in (
            emp_1,
            CLIENT_1_NAME,
            "Bancos conta movimento",
            "Transitória",
            "9999",
        ):
            assert leaked not in response.text, f"the refusal leaks '{leaked}'"

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        emp_1_after = contador_a.get(_chart_path(emp_1))
    assert emp_1_after.status_code == 200, emp_1_after.text
    assert _strip_ids(emp_1_after.json()) == _expected_items(emp1_chart.accounts)
    assert {item["id"] for item in emp_1_after.json()} == set(v1_ids.values())
    assert _chart_versions(world, "ESC-1", emp_1) == [(1, "publicado", chart_v1_id)]

    assert own_upload.status_code == 201, own_upload.text
    assert own_upload.json() == {
        "previous_count": 0,
        "current_count": 3,
        "errors": [],
        "warnings": [],
    }
    assert own_list.status_code == 200, own_list.text
    assert _strip_ids(own_list.json()) == _minimal_expected_items()


# ---------------------------------------------------------------------------
# Additional tests (plan CAD-05, question 3, D2, §6 #5 and tasks T1),
# outside `verificacao`
# ---------------------------------------------------------------------------


def test_plano_sem_sessao_recusado(world, emp1_chart):
    """Requests without a session cookie get 401 and leave the chart unchanged."""
    emp_1, chart_v1_id, _ = _setup_emp1_with_chart(world, emp1_chart)

    with _client(world.database) as anonymous:
        read_refused = anonymous.get(_chart_path(emp_1))
        write_refused = _upload_chart(anonymous, emp_1, _minimal_chart_bytes())

    for response in (read_refused, write_refused):
        _assert_problem(response, 401, MSG_SIGN_IN)
        for leaked in ("Bancos conta movimento", "Transitória", "9999"):
            assert leaked not in response.text

    assert _chart_versions(world, "ESC-1", emp_1) == [(1, "publicado", chart_v1_id)]


def test_plano_com_client_id_malformado_404_identico(world):
    """Malformed client_id returns the exact same 404 Problem body as a missing UUID."""
    missing_id = str(uuid.uuid4())

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        missing = contador_a.get(_chart_path(missing_id))
        malformed_read = contador_a.get(_chart_path("nao-e-um-uuid"))
        malformed_write = _upload_chart(
            contador_a, "nao-e-um-uuid", _minimal_chart_bytes()
        )

    baseline_body = _assert_problem(missing, 404, MSG_NO_ACCESS)
    for response in (malformed_read, malformed_write):
        assert _assert_problem(response, 404, MSG_NO_ACCESS) == baseline_body
        assert response.content == missing.content


def test_carga_sem_arquivo_recusada_422_e_chefe_nao_atribuido_recebe_403(
    world, emp1_chart
):
    """D2: missing file returns 422 in Portuguese; unassigned manager gets 403 first."""
    emp_1, chart_v1_id, _ = _setup_emp1_with_chart(world, emp1_chart)

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        missing_file = contador_a.post(_chart_path(emp_1))
    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        unassigned_missing_file = chefe_1.post(_chart_path(emp_1))

    _assert_problem(missing_file, INVALID_DATA_STATUS, MSG_MISSING_FILE)
    _assert_problem(unassigned_missing_file, 403, MSG_NOT_ASSIGNED)
    assert _chart_versions(world, "ESC-1", emp_1) == [(1, "publicado", chart_v1_id)]
    assert _client_chart_config(world, "ESC-1", emp_1)["plano_atual_id"] == chart_v1_id


def test_nova_carga_remapeia_ou_limpa_conta_bancaria_saida_socio_e_grupo(
    world, emp1_chart
):
    """Question 3 & T1: remap bank accounts and partner-out only to analytic accounts.

    If a previously analytic classification disappears or turns into a synthetic group
    (`S`), both `cliente` configuration pointers and `conta_bancaria.conta_contabil_id`
    are cleared to NULL.
    """
    emp_1, _, v1_ids = _setup_emp1_with_chart(world, emp1_chart)
    _set_client_config_accounts(
        world,
        "ESC-1",
        emp_1,
        transitory_id=v1_ids["9999"],
        partner_in_id=v1_ids["1101"],
        partner_out_id=v1_ids["1102"],
    )
    bank_kept = _insert_bank_account(
        world, "ESC-1", emp_1, "001", "Conta movimento", v1_ids["1101"]
    )
    bank_cleared = _insert_bank_account(
        world, "ESC-1", emp_1, "077", "Conta reserva", v1_ids["1102"]
    )

    synthetic_1101_chart = _chart_bytes(
        _chart_line("0000001", "1", "ATIVO", "S"),
        _chart_line("0000002", "11", "CIRCULANTE", "S"),
        _chart_line("0000003", "1101", "CAIXA GRUPO", "S"),
        _chart_line("0000004", "110101", "CAIXA GERAL", "A"),
    )

    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        first_reload = _upload_chart(contador_a, emp_1, _minimal_chart_bytes())
        config_v2 = _client_chart_config(world, "ESC-1", emp_1)
        bank_kept_v2 = _bank_account_ledger_id(world, "ESC-1", emp_1, bank_kept)
        bank_cleared_v2 = _bank_account_ledger_id(world, "ESC-1", emp_1, bank_cleared)

        second_reload = _upload_chart(contador_a, emp_1, synthetic_1101_chart)
        config_v3 = _client_chart_config(world, "ESC-1", emp_1)
        bank_kept_v3 = _bank_account_ledger_id(world, "ESC-1", emp_1, bank_kept)

    # First reload: 1101 remains analytic (remapped to v2); 9999 and 1102 disappear (NULL).
    assert first_reload.status_code == 201, first_reload.text
    chart_v2_id = config_v2["plano_atual_id"]
    assert chart_v2_id is not None
    assert config_v2["conta_transitoria_id"] is None
    assert config_v2["conta_saida_socio_id"] is None
    assert config_v2["conta_entrada_socio_id"] is not None
    assert config_v2["conta_entrada_socio_id"] != v1_ids["1101"]
    assert _account_by_id(
        world, "ESC-1", emp_1, config_v2["conta_entrada_socio_id"]
    ) == (
        chart_v2_id,
        "1101",
        "A",
    )
    assert bank_kept_v2 == config_v2["conta_entrada_socio_id"]
    assert bank_cleared_v2 is None

    # Second reload: 1101 becomes synthetic (`S`), so both client config and bank link clear.
    assert second_reload.status_code == 201, second_reload.text
    chart_v3_id = config_v3["plano_atual_id"]
    assert chart_v3_id is not None and chart_v3_id != chart_v2_id
    assert config_v3["conta_entrada_socio_id"] is None
    assert bank_kept_v3 is None
