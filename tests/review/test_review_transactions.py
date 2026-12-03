"""REV-01: the accountant's review of the month, through the API (criteria c1 to c8).

Starting state from `rev01_support` (plan REV-01, D9): EMP-1 with EMP-1-01 received by the
client link and classified; with tarifa → 4101 and imposto → 2102 that is 13 lines by rule and
17 without a suggestion (fake AI answers "não sei"). Only synthetic data.
"""

import json
from datetime import timedelta

from rev01_support import (
    NO_ACCESS,
    NOT_ASSIGNED,
    NOW,
    accept_url,
    action_url,
    app_at,
    board_url,
    find,
    get_board,
    history,
    history_patterns,
    items,
    link_scope,
    prepare_emp1,
    receive,
    reviews,
)

ITEM_FIELDS = {
    "transaction_id",
    "posted_on",
    "amount_cents",
    "description",
    "bank_account_nickname",
    "account_code",
    "account_name",
    "source",
    "confidence",
    "state",
}
ANALYTIC_ACCOUNTS = {
    ("1101", "Caixa"),
    ("1102", "Bancos conta movimento"),
    ("1103", "Clientes a receber"),
    ("2101", "Fornecedores a pagar"),
    ("2102", "Impostos a recolher"),
    ("2103", "Salários a pagar"),
    ("3101", "Receita de vendas"),
    ("3102", "Receita de serviços"),
    ("4101", "Despesas bancárias"),
    ("4102", "Aluguel"),
    ("4103", "Energia e água"),
    ("4104", "Pró-labore"),
    ("9999", "Transitória"),
}
RULE_LINES = {"PAGTO DARF IMPOSTOS": "2102", "TARIFA PACOTE SERVICOS": "4101"}


def _answer_key(folder):
    return json.loads(
        (folder / "gabaritos" / "EMP-1-01.json").read_text(encoding="utf-8")
    )["movimentacoes"]


def _post(world, url, body, handle="contador_a", now=NOW):
    with world.client_as(handle, app_at(world, now)) as member:
        return member.post(url, json=body)


def _rule_ids(board):
    return [
        item["transaction_id"]
        for group, item in items(board)
        if group == "ready" and item["source"] == "regra"
    ]


def test_rev01_quadro_em_grupos_com_origem_e_extrato(demo_world, synthetic_fixtures_dir):
    statement_id = prepare_emp1(demo_world, synthetic_fixtures_dir)

    board = get_board(demo_world)

    groups = board["groups"]
    assert set(groups) == {"ready", "client_confirmed", "pending"}
    assert groups["ready"]["count"] == 13
    assert groups["client_confirmed"]["count"] == 0
    assert groups["pending"]["count"] == 17
    for content in groups.values():
        assert len(content["items"]) == content["count"]
    assert board["reviewed_count"] == 0
    assert board["total_count"] == 30

    # Each line in exactly one group (RF-REV-01).
    ids = [item["transaction_id"] for _, item in items(board)]
    assert len(ids) == len(set(ids)) == 30

    for group, item in items(board):
        assert ITEM_FIELDS <= set(item), item.keys()
        assert item["state"] == "a_revisar"
        assert item["bank_account_nickname"] == "Conta movimento"
        assert type(item["amount_cents"]) is int
        if group == "ready":
            assert item["source"] == "regra"
            assert item["confidence"] == "alta"
            assert item["account_code"] == RULE_LINES[item["description"]]
            assert (item["account_code"], item["account_name"]) in ANALYTIC_ACCOUNTS
        else:
            assert item["source"] == "nenhuma"
            assert item["confidence"] == "baixa"
            assert item["account_code"] is None
            assert item["account_name"] is None
    assert sum(item["amount_cents"] for _, item in items(board)) == -2021425

    # File order inside the group.
    key = _answer_key(synthetic_fixtures_dir)
    expected_ready = [
        (line["data"], line["valor_centavos"])
        for line in key
        if line["descricao"] in RULE_LINES
    ]
    assert [
        (item["posted_on"], item["amount_cents"]) for item in groups["ready"]["items"]
    ] == expected_ready

    (statement,) = board["statements"]
    assert statement["statement_id"] == statement_id
    assert statement["bank_account_nickname"] == "Conta movimento"
    assert statement["origin"] == "link"
    assert statement["transaction_count"] == 30
    assert statement["closing_balance_cents"] == -1000033
    assert statement["classification"] == "concluida"
    assert statement["ai_enabled"] is True
    assert statement["received_at"]

    assert {(account["code"], account["name"]) for account in board["accounts"]} == (
        ANALYTIC_ACCOUNTS
    )
    assert len(board["accounts"]) == 13
    assert board["notices"] == []

    # Period without the MM/AAAA format (plan D8).
    with demo_world.client_as("contador_a", app_at(demo_world)) as member:
        for period in ("13/2026", "2026-10", ""):
            response = member.get(board_url(demo_world, period=period))
            assert response.status_code == 422, (period, response.text)
            assert response.json()["detail"] == "Informe a competência no formato MM/AAAA."
        response = member.get(f"/api/v1/clients/{demo_world.client_id('EMP-1')}/review")
        assert response.status_code == 422
        assert response.json()["detail"] == "Informe a competência no formato MM/AAAA."


def test_rev01_aceitar_registra_e_ensina(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    _, darf = find(get_board(demo_world), "PAGTO DARF IMPOSTOS", "2026-10-01")

    response = _post(
        demo_world, action_url(demo_world, darf["transaction_id"]), {"action": "aceitar"}
    )

    assert response.status_code == 200, response.text
    item = response.json()
    assert item["transaction_id"] == darf["transaction_id"]
    assert item["state"] == "aceita"
    assert item["account_code"] == "2102"

    (row,) = reviews(demo_world)
    transaction_id, action, account_from, account_to, member_id, reviewed_at = row
    assert transaction_id == darf["transaction_id"]
    assert action == "aceitar"
    assert account_from == "2102"
    assert account_to == "2102"
    assert member_id == demo_world.member_id("contador_a")
    assert reviewed_at == NOW

    assert history(demo_world) == {"PAGTO DARF IMPOSTOS": ("2102", "aceite")}

    board = get_board(demo_world)
    assert board["reviewed_count"] == 1
    group, after = find(board, "PAGTO DARF IMPOSTOS", "2026-10-01")
    assert group == "ready"
    assert after["state"] == "aceita"


def test_rev01_trocar_registra_de_para_e_ensina(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    group, rent = find(get_board(demo_world), "PAGTO ALUGUEL")
    assert group == "pending" and rent["account_code"] is None

    response = _post(
        demo_world,
        action_url(demo_world, rent["transaction_id"]),
        {"action": "trocar", "account_code": "4102"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["state"] == "trocada"
    (row,) = reviews(demo_world)
    assert row[1:4] == ("trocar", None, "4102")
    assert row[4] == demo_world.member_id("contador_a")
    assert history(demo_world) == {"PAGTO ALUGUEL": ("4102", "correcao")}

    group, after = find(get_board(demo_world), "PAGTO ALUGUEL")
    assert group == "ready"
    assert after["state"] == "trocada"
    assert after["account_code"] == "4102"
    assert after["account_name"] == "Aluguel"

    # Accepting after changing accepts the chosen account (plan D5); clock moves on (D1).
    later = NOW + timedelta(minutes=1)
    response = _post(
        demo_world,
        action_url(demo_world, rent["transaction_id"]),
        {"action": "aceitar"},
        now=later,
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "aceita"
    assert response.json()["account_code"] == "4102"
    assert reviews(demo_world)[-1][1:4] == ("aceitar", "4102", "4102")
    assert history(demo_world) == {"PAGTO ALUGUEL": ("4102", "aceite")}


def test_rev01_pendente_nao_ensina(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    _, pix = find(get_board(demo_world), "PIX RECEBIDO CONTRAPARTE 90")

    response = _post(
        demo_world, action_url(demo_world, pix["transaction_id"]), {"action": "pendente"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["state"] == "pendente"
    (row,) = reviews(demo_world)
    assert row[0] == pix["transaction_id"]
    assert row[1] == "pendente"
    assert row[3] is None
    assert row[4] == demo_world.member_id("contador_a")

    group, after = find(get_board(demo_world), "PIX RECEBIDO CONTRAPARTE 90")
    assert group == "pending"
    assert after["state"] == "pendente"
    assert not [
        pattern
        for pattern in history_patterns(demo_world)
        if pattern.startswith("PIX RECEBIDO CONTRAPARTE")
    ]


def test_rev01_aceitar_varias_tudo_ou_nada(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    board = get_board(demo_world)
    rule_ids = _rule_ids(board)
    assert len(rule_ids) == 13

    response = _post(demo_world, accept_url(demo_world), {"transaction_ids": rule_ids})

    assert response.status_code == 200, response.text
    assert response.json() == {"accepted": 13}
    assert len(reviews(demo_world)) == 13
    # Two new active rules (plan §5): the repeated patterns only replace the same rule.
    assert history(demo_world) == {
        "PAGTO DARF IMPOSTOS": ("2102", "aceite"),
        "TARIFA PACOTE SERVICOS": ("4101", "aceite"),
    }
    after = get_board(demo_world)
    assert after["reviewed_count"] == 13
    assert {
        item["state"] for group, item in items(after) if group == "ready"
    } == {"aceita"}

    # One line without a suggestion in the batch: nothing is written.
    _, energy = find(board, "CONTA ENERGIA", "2026-10-01")
    before = reviews(demo_world)
    rules_before = history(demo_world, active_only=False)
    response = _post(
        demo_world,
        accept_url(demo_world),
        {"transaction_ids": [*rule_ids[:12], energy["transaction_id"]]},
        now=NOW + timedelta(minutes=1),
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"] == (
        "A movimentação de 01/10/2026 (R$ -486,26) não tem conta sugerida. "
        "Escolha uma conta ou deixe pendente."
    )
    assert reviews(demo_world) == before
    assert history(demo_world, active_only=False) == rules_before

    # Empty batch (plan §5).
    for body in ({"transaction_ids": []}, {}):
        response = _post(demo_world, accept_url(demo_world), body)
        assert response.status_code == 422, response.text
        assert response.json()["detail"] == (
            "Escolha ao menos uma movimentação para aceitar."
        )
    assert reviews(demo_world) == before


def test_rev01_so_conta_analitica_do_plano(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    board = get_board(demo_world)
    _, rent = find(board, "PAGTO ALUGUEL")
    _, energy = find(board, "CONTA ENERGIA", "2026-10-01")

    cases = (
        (
            rent,
            {"action": "trocar", "account_code": "41"},
            "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente.",
        ),
        (
            rent,
            {"action": "trocar", "account_code": "7777"},
            "A conta 7777 não está no plano do cliente.",
        ),
        (
            energy,
            {"action": "aceitar"},
            "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente.",
        ),
        (rent, {"action": "trocar"}, "Escolha a conta para a troca."),
        (rent, {"action": "excluir"}, "Escolha aceitar, trocar ou pendente."),
        (rent, {}, "Escolha aceitar, trocar ou pendente."),
    )
    for line, body, detail in cases:
        response = _post(demo_world, action_url(demo_world, line["transaction_id"]), body)
        assert response.status_code == 422, (body, response.text)
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.json()["detail"] == detail, body

    assert reviews(demo_world) == []
    assert history_patterns(demo_world) == []
    assert get_board(demo_world)["reviewed_count"] == 0


def test_rev01_acesso_p09_inclusive_no_lote(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    receive(
        demo_world,
        synthetic_fixtures_dir,
        link_scope(demo_world, "EMP-2"),
        "EMP-2-01",
        "Conta movimento",
        client="EMP-2",
    )
    board = get_board(demo_world)
    rule_ids = _rule_ids(board)
    with demo_world.client_as("contador_b", app_at(demo_world)) as member:
        response = member.get(
            f"/api/v1/clients/{demo_world.client_id('EMP-2')}/review?period=10/2026"
        )
    assert response.status_code == 200, response.text
    foreign_id = items(response.json())[0][1]["transaction_id"]

    one = action_url(demo_world, rule_ids[0])
    calls = (
        ("GET", board_url(demo_world), None),
        ("POST", one, {"action": "aceitar"}),
        ("POST", one, {"action": "nada"}),  # access answers before the body (P-09, 5)
        ("POST", accept_url(demo_world), {"transaction_ids": rule_ids}),
        ("POST", accept_url(demo_world), {}),
    )

    not_found_body = None
    for method, url, body in calls:
        with demo_world.client_as("contador_b", app_at(demo_world)) as member:
            response = member.request(method, url, json=body)
        assert response.status_code == 404, (url, response.text)
        assert response.json()["detail"] == NO_ACCESS
        not_found_body = response.json()

        with demo_world.client_as("chefe_1", app_at(demo_world)) as member:
            response = member.request(method, url, json=body)
        assert response.status_code == 403, (url, response.text)
        assert response.json()["detail"] == NOT_ASSIGNED

        with demo_world.app_client(app_at(demo_world)) as anonymous:
            response = anonymous.request(method, url, json=body)
        assert response.status_code == 401, (url, response.text)

    # A line of another client, malformed or unknown: 404 with the client's body (P-01).
    for transaction_id in (foreign_id, "abc", "00000000-0000-4000-8000-000000000000"):
        response = _post(
            demo_world, action_url(demo_world, transaction_id), {"action": "pendente"}
        )
        assert response.status_code == 404, (transaction_id, response.text)
        assert response.json() == not_found_body

    response = _post(
        demo_world, accept_url(demo_world), {"transaction_ids": [*rule_ids, foreign_id]}
    )
    assert response.status_code == 404, response.text
    assert response.json() == not_found_body

    assert reviews(demo_world) == []
    assert reviews(demo_world, client="EMP-2") == []
    assert history_patterns(demo_world) == []


def test_rev01_avisos_de_configuracao_e_ia(demo_world, synthetic_fixtures_dir):
    prepare_emp1(demo_world, synthetic_fixtures_dir, rules=False, ai_on=False)
    # Second statement of the month, received but not classified yet (plan D7).
    receive(
        demo_world,
        synthetic_fixtures_dir,
        link_scope(demo_world),
        "EMP-1-02",
        "Conta reserva",
    )

    board = get_board(demo_world)

    assert board["notices"] == [
        (
            "Falta indicar a conta de imposto deste cliente: "
            "7 movimentações seguiram para as outras camadas."
        ),
        (
            "Falta indicar a conta de tarifa bancária deste cliente: "
            "6 movimentações seguiram para as outras camadas."
        ),
        "A classificação automática da IA estava desligada neste extrato.",
        (
            "A classificação deste extrato ainda está em andamento. "
            "Atualize em alguns segundos."
        ),
    ]
    by_nickname = {s["bank_account_nickname"]: s for s in board["statements"]}
    assert by_nickname["Conta movimento"]["ai_enabled"] is False
    assert by_nickname["Conta reserva"]["classification"] == "aguardando"
