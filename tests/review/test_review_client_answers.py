"""REV-02 c1-c5: client answers on the accountant's board (synthetic data only)."""

from uuid import uuid4

from nuc06_support import NOW, seed_statement, superuser
from rev01_support import app_at, prepare_emp1

PERIOD = "12/2026"
LABEL_INCOME = "Venda ou recebimento de cliente"
LABEL_EXPENSE = "Pagamento de fornecedor ou despesa da empresa"


def _seed_answer(world, period_id, transaction_id, kind, sign, account=None):
    """Seed the published question/suggestion tables without requiring PER-01's API."""
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id("EMP-1")
    question_id = uuid4()
    with superuser(world) as db:
        db.execute(
            "INSERT INTO pergunta (escritorio_id, cliente_id, id, competencia_id, padrao,"
            " sinal, situacao, resposta, criada_em, respondida_em)"
            " VALUES (%s, %s, %s, %s, 'PADRAO SINTETICO', %s, 'respondida', %s, %s, %s)",
            (firm_id, client_id, question_id, period_id, sign, kind, NOW, NOW),
        )
        db.execute(
            "INSERT INTO pergunta_movimentacao (escritorio_id, cliente_id, id, pergunta_id,"
            " movimentacao_id, viva) VALUES (%s, %s, %s, %s, %s, true)",
            (firm_id, client_id, uuid4(), question_id, transaction_id),
        )
        db.execute(
            "INSERT INTO sugestao (escritorio_id, cliente_id, id, movimentacao_id,"
            " conta_codigo, origem, confianca, atual, criada_em)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, true, %s)",
            (
                firm_id, client_id, uuid4(), transaction_id, account,
                "cliente" if account else "nenhuma", "media" if account else "baixa", NOW,
            ),
        )
    return str(question_id)


def _board(world):
    with world.client_as("contador_a", app_at(world)) as member:
        response = member.get(
            f"/api/v1/clients/{world.client_id('EMP-1')}/review?period={PERIOD}"
        )
    assert response.status_code == 200, response.text
    return response.json()


def _single(board, group):
    assert board["groups"][group]["count"] == 1
    return board["groups"][group]["items"][0]


def test_rev02_c1_resposta_conta(demo_world):
    _, period_id, [(line_id, _, _)] = seed_statement(
        demo_world, [("PIX RECEBIDO EMPRESA SINTETICA", 150_000)]
    )
    _seed_answer(demo_world, period_id, line_id, "receita", "entrada", "3101")

    board = _board(demo_world)
    item = _single(board, "client_confirmed")
    assert item["transaction_id"] == line_id
    assert item["account_code"] == "3101"
    assert item["source"] == "cliente"
    assert item["client_answer"]["kind"] == "receita"
    assert item["client_answer"]["label"] == LABEL_INCOME
    assert item["client_answer"]["answered_at"].startswith("2026-12-06T10:00:00")
    assert item["open_question_id"] is None
    assert board["groups"]["ready"]["count"] == 0
    assert board["groups"]["pending"]["count"] == 0


def test_rev02_c2_resposta_sem_conta_fica_pendente(demo_world):
    _, period_id, lines = seed_statement(
        demo_world,
        [("PAGTO FORNECEDOR SINTETICO", -30_000), ("PAGTO DESCONHECIDO", -15_000)],
    )
    _seed_answer(demo_world, period_id, lines[0][0], "despesa", "saida")
    _seed_answer(demo_world, period_id, lines[1][0], "nao_sei", "saida")

    board = _board(demo_world)
    assert board["groups"]["pending"]["count"] == 2
    by_id = {item["transaction_id"]: item for item in board["groups"]["pending"]["items"]}
    expense, unknown = by_id[lines[0][0]], by_id[lines[1][0]]
    assert expense["account_code"] is None
    assert expense["client_answer"]["kind"] == "despesa"
    assert expense["client_answer"]["label"] == LABEL_EXPENSE
    assert unknown["account_code"] is None
    assert unknown["client_answer"]["kind"] == "nao_sei"
    assert unknown["client_answer"]["label"] == "Não sei"
    assert board["groups"]["client_confirmed"]["count"] == 0


def test_rev02_c3_sai_grupo_depois_revisao(demo_world):
    _, period_id, [(line_id, _, _)] = seed_statement(
        demo_world, [("PAGTO FORNECEDOR SINTETICO", -30_000)]
    )
    _seed_answer(demo_world, period_id, line_id, "despesa", "saida")
    assert _board(demo_world)["groups"]["pending"]["count"] == 1

    url = f"/api/v1/clients/{demo_world.client_id('EMP-1')}/transactions/{line_id}/review"
    with demo_world.client_as("contador_a", app_at(demo_world)) as member:
        response = member.post(url, json={"action": "trocar", "account_code": "4102"})
    assert response.status_code == 200, response.text

    board = _board(demo_world)
    item = _single(board, "ready")
    assert item["state"] == "trocada"
    assert item["account_code"] == "4102"
    assert item["client_answer"]["kind"] == "despesa"
    assert board["groups"]["pending"]["count"] == 0


def test_rev02_c4_aceitar_lote(demo_world):
    _, period_id, lines = seed_statement(
        demo_world,
        [("PIX RECEBIDO EMPRESA SINTETICA", 150_000), ("PAGTO DESCONHECIDO", -15_000)],
    )
    _seed_answer(demo_world, period_id, lines[0][0], "receita", "entrada", "3101")
    _seed_answer(demo_world, period_id, lines[1][0], "nao_sei", "saida")
    url = f"/api/v1/clients/{demo_world.client_id('EMP-1')}/review/accept"
    with demo_world.client_as("contador_a", app_at(demo_world)) as member:
        refused = member.post(url, json={"transaction_ids": [lines[0][0], lines[1][0]]})
        accepted = member.post(url, json={"transaction_ids": [lines[0][0]]})
    assert refused.status_code == 422, refused.text
    assert accepted.status_code == 200, accepted.text
    assert accepted.json() == {"accepted": 1}
    board = _board(demo_world)
    assert board["reviewed_count"] == 1
    assert board["groups"]["pending"]["count"] == 1
    assert board["groups"]["ready"]["count"] == 1


def test_rev02_c5_testes_rev_01(demo_world, synthetic_fixtures_dir):
    """No client answers leaves the original REV-01 grouping unchanged."""
    prepare_emp1(demo_world, synthetic_fixtures_dir)
    with demo_world.client_as("contador_a", app_at(demo_world)) as member:
        response = member.get(
            f"/api/v1/clients/{demo_world.client_id('EMP-1')}/review?period=10/2026"
        )
    assert response.status_code == 200, response.text
    board = response.json()
    assert [board["groups"][group]["count"] for group in ("ready", "client_confirmed", "pending")] == [13, 0, 17]
    assert board["total_count"] == 30
