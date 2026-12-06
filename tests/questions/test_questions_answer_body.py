"""PER-01, rubric review: the link is checked before the body, and a bad body is RFC 9457.

Added after the review of the PR (the original c8 only covers a valid body). The AI is
`FakeAI` and the data are invented, like `test_questions_flow.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

from nuc06_support import DECEMBER, seed_statement

from lastro.api.app import create_app
from lastro.api.routes import get_clock

NOW = datetime(2026, 12, 6, 10, tzinfo=UTC)
PUBLIC = "/api/v1/publico"
CLIENTS = "/api/v1/clients"
MSG_OPTION = "Escolha uma das opções da lista."


class FakeAI:
    def suggest(self, request):
        return [None for _ in request.entries]


def _app(world):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    app.state.llm_client = FakeAI()
    app.state.name_protection_level = None
    return app


def _answer(world, app, code, question_id, **request):
    with world.app_client(app) as client:
        return client.post(f"{PUBLIC}/{code}/questions/{question_id}/answer", **request)


def test_per01_rubrica_link_vem_antes_do_corpo(demo_world):
    world = demo_world
    app = _app(world)

    unknown = _answer(world, app, "codigo-inexistente", uuid4(), json={"kind": "receita"})
    bad_body = _answer(world, app, "codigo-inexistente", uuid4(), json={"kind": "invalida"})
    no_body = _answer(world, app, "codigo-inexistente", uuid4(), content=b"nao e json")

    assert unknown.status_code == 404, unknown.text
    for response in (bad_body, no_body):
        assert response.status_code == 404, response.text
        assert response.json() == unknown.json()


def test_per01_rubrica_corpo_invalido_e_rfc_9457(demo_world):
    world = demo_world
    app = _app(world)
    statement_id, _, _ = seed_statement(
        world, [("PIX RECEBIDO CONTRAPARTE 11", 10000)], month=DECEMBER
    )
    with world.client_as("contador_a", app) as member:
        link = member.post(
            f"{CLIENTS}/{world.client_id('EMP-1')}/links", json={"period": "12/2026"}
        )
        code = link.json()["code"]
        member.post(f"{CLIENTS}/{world.client_id('EMP-1')}/statements/{statement_id}/classify")
    with world.app_client(app) as client:
        question_id = client.get(f"{PUBLIC}/{code}/questions").json()["questions"][0][
            "question_id"
        ]

    bodies = [
        {"json": {"kind": "invalida"}},
        {"json": {"kind": 3}},
        {"json": {}},
        {"json": ["receita"]},
        {"content": b"nao e json"},
    ]
    for body in bodies:
        response = _answer(world, app, code, question_id, **body)
        assert response.status_code == 422, (body, response.text)
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.json()["type"] == "about:blank"
        assert response.json()["status"] == 422
        assert response.json()["detail"] == MSG_OPTION
