"""CAD-06: choose an analytic account of the current chart as transitory.

All firms, people and accounts here are synthetic. Each test gets a disposable PostgreSQL
database migrated to head and exercises the HTTP API with an authenticated session.
"""

import uuid

import pytest
from test_plano_de_contas import (
    CNPJ_BASE_1,
    CNPJ_BASE_2,
    CNPJ_BASE_4,
    World,
    _account_by_id,
    _add_firm,
    _assert_problem,
    _chart_bytes,
    _chart_line,
    _client_chart_config,
    _connect,
    _insert_chart,
    _insert_client,
    _signed_in,
    _upload_chart,
    _valid_cnpj,
)

CLIENTS_PATH = "/api/v1/clients"
NO_ACCESS = "Você não tem acesso a este cliente."
NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."


@pytest.fixture
def world(migrated_database):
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


def _entry(classification: str, name: str, kind: str) -> dict:
    return {
        "classificacao": classification,
        "reduzido": classification.zfill(7),
        "nome": name,
        "tipo": kind,
    }


CHART = [
    _entry("1", "ATIVO", "S"),
    _entry("11", "CIRCULANTE", "S"),
    _entry("1101", "CAIXA", "A"),
    _entry("2", "PASSIVO", "S"),
    _entry("21", "OBRIGACOES", "S"),
    _entry("2105", "FORNECEDORES", "A"),
    _entry("9", "TRANSITORIAS", "S"),
    _entry("99", "GRUPO TRANSITORIO", "S"),
    _entry("9999", "TRANSITORIA", "A"),
]


def _setup_emp1(world):
    client_id = _insert_client(
        world, "ESC-1", "EMP-1", _valid_cnpj(CNPJ_BASE_1), assigned_to="contador_a"
    )
    _, ids = _insert_chart(world, "ESC-1", client_id, "contador_a", CHART)
    return client_id, ids


def _path(client_id):
    return f"{CLIENTS_PATH}/{client_id}"


def _choose(client, client_id, classification):
    return client.put(
        f"{_path(client_id)}/transitory-account",
        json={"classification": classification},
    )


def _read(client, client_id):
    return client.get(f"{_path(client_id)}/transitory-account")


def _configured(world, client_id, firm="ESC-1"):
    return _client_chart_config(world, firm, client_id)["conta_transitoria_id"]


def _chart_file(accounts):
    return _chart_bytes(
        *(
            _chart_line(
                item["reduzido"], item["classificacao"], item["nome"], item["tipo"]
            )
            for item in accounts
        )
    )


def test_contador_indica_transitoria_do_plano(world):
    emp1, ids = _setup_emp1(world)
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        before = _read(contador, emp1)
        chosen = _choose(contador, emp1, "9999")
        after = _read(contador, emp1)

    assert before.status_code == 200, before.text
    assert before.json() == {"account": None}
    expected = {"id": ids["9999"], "classification": "9999", "name": "TRANSITORIA"}
    assert chosen.status_code == 200, chosen.text
    assert chosen.json() == expected
    assert after.status_code == 200, after.text
    assert after.json() == {"account": expected}
    assert _configured(world, emp1) == ids["9999"]


def test_conta_fora_do_plano_recusada(world):
    emp1, ids = _setup_emp1(world)
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
        refused = _choose(contador, emp1, "8888")
        after = _read(contador, emp1)

    _assert_problem(
        refused, 422, "A conta 8888 não existe no plano de contas deste cliente."
    )
    assert _configured(world, emp1) == ids["9999"]
    assert after.json()["account"]["classification"] == "9999"


def test_cliente_sem_plano_recusa_transitoria(world):
    emp3 = _insert_client(
        world, "ESC-1", "EMP-3", _valid_cnpj("334445550001"), assigned_to="contador_a"
    )
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        refused = _choose(contador, emp3, "9999")
        after = _read(contador, emp3)

    _assert_problem(
        refused, 422, "A conta 9999 não existe no plano de contas deste cliente."
    )
    assert _configured(world, emp3) is None
    assert after.json() == {"account": None}


def test_conta_de_outro_cliente_recusada(world):
    emp1, ids = _setup_emp1(world)
    emp2 = _insert_client(
        world, "ESC-1", "EMP-2", _valid_cnpj(CNPJ_BASE_2), assigned_to="contador_b"
    )
    _insert_chart(
        world,
        "ESC-1",
        emp2,
        "contador_b",
        [
            _entry("7", "OUTRAS", "S"),
            _entry("77", "GRUPO B", "S"),
            _entry("7777", "TRANSITORIA B", "A"),
        ],
    )
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
        refused = _choose(contador, emp1, "7777")

    _assert_problem(
        refused, 422, "A conta 7777 não existe no plano de contas deste cliente."
    )
    assert _configured(world, emp1) == ids["9999"]


def test_transitoria_negada_a_outra_carteira_e_escritorio(world):
    emp1, ids = _setup_emp1(world)
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
    with _signed_in(world, "ESC-1", "contador_b") as outro_contador:
        other_portfolio = _choose(outro_contador, emp1, "1101")
        nonexistent = _choose(outro_contador, str(uuid.uuid4()), "1101")
    with _signed_in(world, "ESC-2", "chefe_2") as outro_escritorio:
        other_firm = _choose(outro_escritorio, emp1, "1101")

    for response in (other_portfolio, nonexistent, other_firm):
        _assert_problem(response, 404, NO_ACCESS)
    assert other_portfolio.content == nonexistent.content == other_firm.content
    assert _configured(world, emp1) == ids["9999"]


def test_nova_carga_mantem_ou_limpa_transitoria(world):
    emp1, original_ids = _setup_emp1(world)
    smaller = CHART[:6]
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
        same = _upload_chart(contador, emp1, _chart_file(CHART))
        after_same = _read(contador, emp1)
        same_id = _configured(world, emp1)
        smaller_upload = _upload_chart(contador, emp1, _chart_file(smaller))
        after_smaller = _read(contador, emp1)

    assert same.status_code == 201, same.text
    assert after_same.status_code == 200, after_same.text
    assert after_same.json()["account"]["classification"] == "9999"
    assert same_id is not None and same_id != original_ids["9999"]
    assert smaller_upload.status_code == 201, smaller_upload.text
    assert after_smaller.status_code == 200, after_smaller.text
    assert after_smaller.json() == {"account": None}
    assert _configured(world, emp1) is None


def test_transitoria_chefe_nao_atribuido_403_e_atribuido_indica(world):
    emp1, ids = _setup_emp1(world)
    emp4 = _insert_client(
        world, "ESC-1", "EMP-4", _valid_cnpj(CNPJ_BASE_4), assigned_to="chefe_1"
    )
    _, emp4_ids = _insert_chart(world, "ESC-1", emp4, "chefe_1", CHART)
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
    with _signed_in(world, "ESC-1", "chefe_1") as chefe:
        denied_read = _read(chefe, emp1)
        denied_valid = _choose(chefe, emp1, "1101")
        denied_invalid = _choose(chefe, emp1, "8888")
        chosen = _choose(chefe, emp4, "9999")
        after = _read(chefe, emp4)

    for response in (denied_read, denied_valid, denied_invalid):
        _assert_problem(response, 403, NOT_ASSIGNED)
    assert denied_read.content == denied_valid.content == denied_invalid.content
    assert _configured(world, emp1) == ids["9999"]
    assert chosen.status_code == 200, chosen.text
    assert chosen.json()["id"] == emp4_ids["9999"]
    assert after.json()["account"]["classification"] == "9999"
    assert _configured(world, emp4) == emp4_ids["9999"]


def test_grupo_nao_pode_ser_transitoria(world):
    emp1, ids = _setup_emp1(world)
    with _signed_in(world, "ESC-1", "contador_a") as contador:
        assert _choose(contador, emp1, "9999").status_code == 200
        refused = _choose(contador, emp1, "99")

    _assert_problem(refused, 422, "A conta 99 é um grupo. Escolha uma conta analítica.")
    assert _configured(world, emp1) == ids["9999"]
    assert _account_by_id(world, "ESC-1", emp1, ids["9999"]) is not None
