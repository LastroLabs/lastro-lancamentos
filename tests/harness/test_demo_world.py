"""HAR-06 c1 and c2: the shared test world (`demo_world` of tests/conftest.py).

The fixture writes the synthetic registry of `cadastro.json` (seed 1) into a database cloned
from the `head` template and hands out one signed-in `TestClient` per person. ENV-01, CLA-01,
INT-01 and REV-01 build their tests on it, so these two tests pin what it promises: the people,
clients, assignments, bank accounts and partners seen through the API (c1), and the current
chart of accounts stored the way the CAD-05 load stores it (c2).

Every value comes from the synthetic generator (HAR-03); no real data (docs/SECURITY.md).
"""

import json

import psycopg

SUPERUSER = "postgres"
CLIENTS_PATH = "/api/v1/clients"
PEOPLE_PATH = "/api/v1/accountants"
SESSION_PATH = "/api/v1/session"
MSG_NO_ACCESS = "Você não tem acesso a este cliente."


def _registry(synthetic_fixtures_dir) -> dict:
    return json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )


def _client_entry(registry: dict, client_key: str) -> dict:
    for firm in registry["escritorios"]:
        for client in firm["clientes"]:
            if client["id"] == client_key:
                return client
    raise AssertionError(f"{client_key} is not in cadastro.json")


def _people_of(world, manager: str) -> set[tuple[str, str]]:
    with world.client_as(manager) as manager_client:
        response = manager_client.get(PEOPLE_PATH)
    assert response.status_code == 200, response.text
    return {(person["username"], person["role"]) for person in response.json()}


# ---------------------------------------------------------------------------
# c1: the shared world writes the synthetic registry and hands out one session per person
# ---------------------------------------------------------------------------


def test_har06_mundo_comum_monta_cadastro_e_sessoes(demo_world, synthetic_fixtures_dir):
    world = demo_world
    emp_1 = world.client_id("EMP-1")

    assert _people_of(world, "chefe_1") == {
        ("chefe_1", "manager"),
        ("contador_a", "accountant"),
        ("contador_b", "accountant"),
    }
    assert _people_of(world, "chefe_2") == {
        ("chefe_2", "manager"),
        ("contador_x", "accountant"),
    }

    with world.client_as("contador_a") as contador_a:
        listed = contador_a.get(CLIENTS_PATH)
        accounts = contador_a.get(f"{CLIENTS_PATH}/{emp_1}/bank-accounts")
        opened = contador_a.get(f"{CLIENTS_PATH}/{emp_1}")
    with world.client_as("contador_b") as contador_b:
        refused = contador_b.get(f"{CLIENTS_PATH}/{emp_1}")

    assert listed.status_code == 200, listed.text
    assert [item["name"] for item in listed.json()] == ["CLIENTE SINTETICO 1"]
    assert [item["id"] for item in listed.json()] == [emp_1]

    assert accounts.status_code == 200, accounts.text
    by_nickname = {account["nickname"]: account for account in accounts.json()}
    assert {(a["bank"], a["nickname"]) for a in accounts.json()} == {
        ("001", "Conta movimento"),
        ("077", "Conta reserva"),
    }
    assert by_nickname["Conta movimento"]["id"] == world.bank_account_id(
        "EMP-1", "Conta movimento"
    )

    assert opened.status_code == 200, opened.text
    expected_partners = sorted(
        partner["nome"]
        for partner in _client_entry(_registry(synthetic_fixtures_dir), "EMP-1")[
            "socios"
        ]
    )
    assert sorted(p["name"] for p in opened.json()["partners"]) == expected_partners
    assert expected_partners == ["SOCIO TESTE 01", "SOCIO TESTE 02"]

    assert refused.status_code == 404, refused.text
    assert refused.json()["detail"] == MSG_NO_ACCESS

    # Each call opens a new session; the client without a session reaches only public routes.
    with (
        world.client_as("contador_a") as first,
        world.client_as("contador_a") as second,
    ):
        assert first.cookies.get("lastro_session") != second.cookies.get(
            "lastro_session"
        )
    with world.app_client() as anonymous:
        assert anonymous.get(SESSION_PATH).status_code == 401


# ---------------------------------------------------------------------------
# c2: the chart of accounts of the world is stored as the CAD-05 load would store it
# ---------------------------------------------------------------------------


def _chart(conn, client_id: str) -> tuple[tuple, list[tuple]]:
    current = conn.execute(
        "SELECT plano_atual_id FROM cliente WHERE id = %s", (client_id,)
    ).fetchone()[0]
    charts = conn.execute(
        "SELECT id, versao, situacao, importado_em, publicado_em FROM plano_contas"
        " WHERE cliente_id = %s",
        (client_id,),
    ).fetchall()
    assert len(charts) == 1, charts
    assert charts[0][0] == current
    accounts = conn.execute(
        "SELECT id, codigo, nome, codigo_reduzido, tipo, pai_id FROM conta_contabil"
        " WHERE plano_id = %s",
        (current,),
    ).fetchall()
    return charts[0], accounts


def test_har06_plano_do_mundo_igual_a_carga(demo_world, synthetic_fixtures_dir):
    world = demo_world
    registry = _registry(synthetic_fixtures_dir)

    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        charts = {
            key: _chart(conn, world.client_id(key))
            for key in ("EMP-1", "EMP-2", "EMP-9")
        }

    (chart_id, version, status, imported_at, published_at), accounts = charts["EMP-1"]
    assert version == 1
    assert status == "publicado"
    assert published_at == imported_at

    expected = {
        entry["classificacao"]: entry
        for entry in _client_entry(registry, "EMP-1")["plano"]
    }
    by_code = {
        code: (account_id, name, short, kind, parent)
        for account_id, code, name, short, kind, parent in accounts
    }
    ids = {code: row[0] for code, row in by_code.items()}

    assert len(accounts) == 23
    assert sum(1 for *_, kind, _parent in accounts if kind == "A") == 13
    assert set(by_code) == set(expected)
    assert all("." not in code for code in by_code)
    for code, (_, name, short, kind, _parent) in by_code.items():
        assert (name, short, kind) == (
            expected[code]["nome"],
            expected[code]["reduzido"],
            expected[code]["tipo"],
        ), code

    assert by_code["2102"][4] == ids["21"]
    assert by_code["21"][4] == ids["2"]
    assert by_code["2"][4] is None
    assert world.ledger_account_id("EMP-1", "2102") == str(ids["2102"])

    other_charts = {charts[key][0][0] for key in ("EMP-2", "EMP-9")}
    assert chart_id not in other_charts
    assert len(other_charts) == 2
    for key in ("EMP-2", "EMP-9"):
        assert len(charts[key][1]) == 23, key
