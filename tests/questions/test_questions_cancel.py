"""REV-02 c11: an authorized accountant cancels an open client question."""

import asyncio
from uuid import uuid4

from nuc06_support import DECEMBER, NOW, client_session, seed_statement, superuser

from lastro.api.app import create_app
from lastro.api.routes import get_clock


def _app(world):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    return app


def _open_question(world, period_id, line_id):
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id("EMP-1")
    question_id = uuid4()
    with superuser(world) as db:
        db.execute(
            "INSERT INTO pergunta (escritorio_id, cliente_id, id, competencia_id, padrao,"
            " sinal, situacao, criada_em)"
            " VALUES (%s, %s, %s, %s, 'FORNECEDOR SINTETICO', 'saida', 'aberta', %s)",
            (firm_id, client_id, question_id, period_id, NOW),
        )
        db.execute(
            "INSERT INTO pergunta_movimentacao (escritorio_id, cliente_id, id,"
            " pergunta_id, movimentacao_id, viva) VALUES (%s, %s, %s, %s, %s, true)",
            (firm_id, client_id, uuid4(), question_id, line_id),
        )
    return str(question_id)


def _board_item(world, line_id):
    with world.client_as("contador_a", _app(world)) as member:
        response = member.get(
            f"/api/v1/clients/{world.client_id('EMP-1')}/review?period=12/2026"
        )
    assert response.status_code == 200, response.text
    return next(
        item
        for group in response.json()["groups"].values()
        for item in group["items"]
        if item["transaction_id"] == line_id
    )


def test_rev02_c11_cancelar_pela_api(demo_world):
    _, period_id, [(line_id, _, _)] = seed_statement(
        demo_world, [("PAGTO FORNECEDOR SINTETICO", -12_000)], month=DECEMBER
    )
    question_id = _open_question(demo_world, period_id, line_id)
    assert _board_item(demo_world, line_id)["open_question_id"] == question_id
    url = (
        f"/api/v1/clients/{demo_world.client_id('EMP-1')}"
        f"/questions/{question_id}/cancel"
    )
    with demo_world.client_as("contador_b", _app(demo_world)) as member:
        denied_other = member.post(url)
    with demo_world.client_as("chefe_1", _app(demo_world)) as member:
        denied_boss = member.post(url)
    assert denied_other.status_code == 404, denied_other.text
    assert denied_boss.status_code == 403, denied_boss.text

    with demo_world.client_as("contador_a", _app(demo_world)) as member:
        cancelled = member.post(url)
        repeated = member.post(url)
    assert cancelled.status_code == 204, cancelled.text
    assert repeated.status_code == 409, repeated.text

    with superuser(demo_world) as db:
        state = db.execute(
            "SELECT situacao, cancelada_por::text, cancelada_em"
            " FROM pergunta WHERE id = %s", (question_id,),
        ).fetchone()
        (alive,) = db.execute(
            "SELECT viva FROM pergunta_movimentacao WHERE pergunta_id = %s", (question_id,)
        ).fetchone()
    assert state == ("cancelada", demo_world.member_id("contador_a"), NOW)
    assert alive is False

    async def read_open():
        from lastro.questions.service import open_questions_for

        async with client_session(demo_world) as (db, firm_id, client_id):
            return await open_questions_for(db, firm_id, client_id, [line_id])

    assert asyncio.run(read_open()) == {}
    assert _board_item(demo_world, line_id)["open_question_id"] is None
