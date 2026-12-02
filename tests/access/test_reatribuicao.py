"""ACE-04: a reassignment changes access on the next request in existing sessions."""

import uuid

import pytest
import test_carteira as carteira
from test_login import head_database  # noqa: F401 - imported pytest fixture

CLIENTS_PATH = carteira.CLIENTS_PATH
MSG_NO_ACCESS = carteira.MSG_NO_ACCESS
MSG_NOT_ASSIGNED = carteira.MSG_NOT_ASSIGNED
PROBLEM_JSON = carteira.PROBLEM_JSON
_connect = carteira._connect
_signed_in = carteira._signed_in

REASSIGNMENT_PATH = f"{CLIENTS_PATH}/{{client_id}}/assignment"
MANAGER_ONLY = "Só o chefe do escritório pode fazer isso."
RESPONSIBLE_MISSING = "Responsável não encontrado no seu escritório."


@pytest.fixture
def world(head_database):  # noqa: F811 - pytest fixture imported from test_login
    with _connect(head_database) as conn:
        firm_ids, people = carteira._insert_firms_and_people(conn)
    state = carteira.World(head_database, firm_ids, people, {})
    for spec in carteira.CLIENTS:
        carteira._add_client(state, spec)
    return state


def _put(client, client_id: str, member_id: str):
    return client.put(
        REASSIGNMENT_PATH.format(client_id=client_id),
        json={"member_id": member_id},
    )


def _open(client, client_id: str):
    return client.get(f"{CLIENTS_PATH}/{client_id}")


def _list(client):
    response = client.get(CLIENTS_PATH)
    assert response.status_code == 200, response.text
    return response.json()


def _responsible(client, client_id: str):
    response = client.get(REASSIGNMENT_PATH.format(client_id=client_id))
    assert response.status_code == 200, response.text
    return response.json()["responsible"]


def _problem(response, status: int, detail: str):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    return body


def _assignment_rows(world, client_id: str):
    with _connect(world.database) as conn:
        return conn.execute(
            "SELECT membro_id, inicio, fim FROM atribuicao"
            " WHERE escritorio_id = %s AND cliente_id = %s ORDER BY inicio, id",
            (world.firm_ids["ESC-1"], client_id),
        ).fetchall()


def _active_member_ids(world, client_id: str):
    return [str(row[0]) for row in _assignment_rows(world, client_id) if row[2] is None]


def test_reatribuicao_revoga_sessao_aberta(world):
    client_id = world.clients["EMP-1"].client_id
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_a") as old_accountant,
    ):
        assert _open(old_accountant, client_id).status_code == 200
        changed = _put(manager, client_id, world.people["contador_b"].member_id)
        denied = _open(old_accountant, client_id)
        nonexistent = _open(old_accountant, str(uuid.uuid4()))
        old_list = _list(old_accountant)

    assert changed.status_code == 200, changed.text
    assert _problem(denied, 404, MSG_NO_ACCESS) == _problem(
        nonexistent, 404, MSG_NO_ACCESS
    )
    assert denied.content == nonexistent.content
    assert client_id not in denied.text
    assert world.clients["EMP-1"].name not in denied.text
    assert old_list == []
    rows = _assignment_rows(world, client_id)
    assert len(rows) == 2
    assert rows[0][2] is not None
    assert rows[1][2] is None


def test_reatribuicao_novo_responsavel_sem_login(world):
    client_id = world.clients["EMP-1"].client_id
    new_id = world.people["contador_b"].member_id
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_b") as new_accountant,
    ):
        assert _open(new_accountant, client_id).status_code == 404
        changed = _put(manager, client_id, new_id)
        opened = _open(new_accountant, client_id)
        consulted = _responsible(manager, client_id)

    assert changed.status_code == 200, changed.text
    assert changed.json() == {"responsible": consulted}
    assert consulted == {
        "id": new_id,
        "name": world.people["contador_b"].name,
        "username": "contador_b",
    }
    assert opened.status_code == 200, opened.text
    assert opened.json()["id"] == client_id
    assert _active_member_ids(world, client_id) == [new_id]


def test_troca_cruzada_aplica_aos_dois(world):
    first = world.clients["EMP-1"].client_id
    second = world.clients["EMP-2"].client_id
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_a") as accountant_a,
        _signed_in(world, "contador_b") as accountant_b,
    ):
        first_change = _put(manager, first, world.people["contador_b"].member_id)
        second_change = _put(manager, second, world.people["contador_a"].member_id)
        list_a = _list(accountant_a)
        list_b = _list(accountant_b)
        a_first = _open(accountant_a, first)
        a_second = _open(accountant_a, second)
        b_first = _open(accountant_b, first)
        b_second = _open(accountant_b, second)
        missing_a = _open(accountant_a, str(uuid.uuid4()))
        missing_b = _open(accountant_b, str(uuid.uuid4()))

    assert first_change.status_code == second_change.status_code == 200
    assert [item["id"] for item in list_a] == [second]
    assert [item["id"] for item in list_b] == [first]
    assert a_second.status_code == b_first.status_code == 200
    assert _problem(a_first, 404, MSG_NO_ACCESS) == _problem(
        missing_a, 404, MSG_NO_ACCESS
    )
    assert _problem(b_second, 404, MSG_NO_ACCESS) == _problem(
        missing_b, 404, MSG_NO_ACCESS
    )
    assert a_first.content == missing_a.content
    assert b_second.content == missing_b.content
    assert first not in a_first.text and second not in b_second.text


def test_dados_cadastrais_permanecem_com_cliente(world):
    original = world.clients["EMP-1"]
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_a") as old_accountant,
        _signed_in(world, "contador_b") as new_accountant,
    ):
        before = _open(old_accountant, original.client_id)
        changed = _put(
            manager, original.client_id, world.people["contador_b"].member_id
        )
        after = _open(new_accountant, original.client_id)

    assert before.status_code == changed.status_code == after.status_code == 200
    assert before.json() == after.json()
    assert after.json()["name"] == original.name
    assert after.json()["cnpj"] == original.cnpj


def test_chefe_de_outro_escritorio_nao_reatribui(world):
    first = world.clients["EMP-1"].client_id
    before = _assignment_rows(world, first)
    with _signed_in(world, "chefe_2") as other_manager:
        foreign = _put(other_manager, first, world.people["contador_x"].member_id)
        missing = _put(
            other_manager, str(uuid.uuid4()), world.people["contador_x"].member_id
        )

    assert _problem(foreign, 404, MSG_NO_ACCESS) == _problem(
        missing, 404, MSG_NO_ACCESS
    )
    assert foreign.content == missing.content
    assert first not in foreign.text
    assert world.clients["EMP-1"].name not in foreign.text
    assert _assignment_rows(world, first) == before


def test_chefe_assume_cliente_e_contador_anterior_perde_acesso(world):
    first = world.clients["EMP-1"].client_id
    manager_id = world.people["chefe_1"].member_id
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_a") as old_accountant,
    ):
        before = _open(manager, first)
        changed = _put(manager, first, manager_id)
        old_after = _open(old_accountant, first)
        old_missing = _open(old_accountant, str(uuid.uuid4()))
        manager_after = _open(manager, first)
        responsible = _responsible(manager, first)

    _problem(before, 403, MSG_NOT_ASSIGNED)
    assert first not in before.text
    assert changed.status_code == 200, changed.text
    assert _problem(old_after, 404, MSG_NO_ACCESS) == _problem(
        old_missing, 404, MSG_NO_ACCESS
    )
    assert old_after.content == old_missing.content
    assert manager_after.status_code == 200, manager_after.text
    assert manager_after.json()["id"] == first
    assert responsible["id"] == manager_id
    assert _active_member_ids(world, first) == [manager_id]


def test_chefe_devolve_cliente_e_perde_acesso_ao_detalhe(world):
    first = world.clients["EMP-1"].client_id
    manager_id = world.people["chefe_1"].member_id
    next_id = world.people["contador_b"].member_id
    with (
        _signed_in(world, "chefe_1") as manager,
        _signed_in(world, "contador_b") as next_accountant,
    ):
        first_change = _put(manager, first, manager_id)
        assert first_change.status_code == 200, first_change.text
        second_change = _put(manager, first, next_id)
        manager_open = _open(manager, first)
        manager_list = _list(manager)
        new_open = _open(next_accountant, first)

    assert second_change.status_code == 200, second_change.text
    _problem(manager_open, 403, MSG_NOT_ASSIGNED)
    assert first not in manager_open.text
    entry = next(item for item in manager_list if item["id"] == first)
    assert entry["responsible"]["id"] == next_id
    assert new_open.status_code == 200, new_open.text
    assert _active_member_ids(world, first) == [next_id]
    rows = _assignment_rows(world, first)
    assert len(rows) == 3
    assert rows[0][2] is not None and rows[1][2] is not None


def test_contador_sem_papel_de_chefe_nao_reatribui(world):
    first = world.clients["EMP-1"].client_id
    before = _assignment_rows(world, first)
    with _signed_in(world, "contador_a") as accountant:
        to_accountant = _put(accountant, first, world.people["contador_b"].member_id)
        to_manager = _put(accountant, first, world.people["chefe_1"].member_id)

    _problem(to_accountant, 403, MANAGER_ONLY)
    _problem(to_manager, 403, MANAGER_ONLY)
    assert to_accountant.content == to_manager.content
    assert _assignment_rows(world, first) == before


def test_reatribuir_para_responsavel_inexistente_ou_de_outro_escritorio(world):
    first = world.clients["EMP-1"].client_id
    before = _assignment_rows(world, first)
    with _signed_in(world, "chefe_1") as manager:
        nonexistent = _put(manager, first, str(uuid.uuid4()))
        other_firm = _put(manager, first, world.people["contador_x"].member_id)

    assert _problem(nonexistent, 404, RESPONSIBLE_MISSING) == _problem(
        other_firm, 404, RESPONSIBLE_MISSING
    )
    assert nonexistent.content == other_firm.content
    assert "ESC-2" not in other_firm.text
    assert _assignment_rows(world, first) == before


def test_repetir_para_o_mesmo_responsavel_nao_cria_historico(world):
    """The approved PUT contract is safe to repeat with the current responsible."""
    first = world.clients["EMP-1"].client_id
    current_id = world.people["contador_a"].member_id
    before = _assignment_rows(world, first)
    with _signed_in(world, "chefe_1") as manager:
        response = _put(manager, first, current_id)
        responsible = _responsible(manager, first)

    assert response.status_code == 200, response.text
    assert response.json()["responsible"] == responsible
    assert responsible["id"] == current_id
    assert _assignment_rows(world, first) == before
