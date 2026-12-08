"""CAD-09 c7 to c9: the client's answer becomes a suggestion once the account is configured.

World: `demo_world` (EMP-1 of ESC-1) with a statement of 12/2026 seeded with invented
descriptions and classified through `POST .../classify`. The AI is a fake that always says "não
sei", so the lines stay `nenhuma`, the debits of the same counterpart become one question and
the client answers it by the public link. The account of the answer is configured only after,
as the accountant does on the screen (here by the same service the route calls).
"""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import psycopg
from nuc06_support import DECEMBER, seed_statement

from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.classification.contracts import Confidence, SuggestionSource
from lastro.classification.service import current_suggestions
from lastro.core.db import Database, use_firm
from lastro.registry.contracts import RuleKind
from lastro.registry.service import set_rule_account

SUPERUSER = "postgres"
NOW = datetime(2026, 12, 7, 10, tzinfo=UTC)
PUBLIC = "/api/v1/publico"
CLIENTS = "/api/v1/clients"
DECEMBER_PERIOD = "12/2026"
DEBITS = [("PIX ENVIADO CONTRAPARTE 31", -5000), ("PIX ENVIADO CONTRAPARTE 32", -7000)]


class FakeAI:
    """Answers "não sei" (None) for every entry; never the network."""

    def __init__(self):
        self.requests = []

    def suggest(self, request):
        self.requests.append(request)
        return [None] * len(request.entries)


def _app(world):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    app.state.llm_client = FakeAI()
    app.state.name_protection_level = None
    return app


def _in_db(world, operation):
    async def run():
        database = Database(world.settings.database_url)
        firm_id, client_id = world.firm_id("ESC-1"), world.client_id("EMP-1")
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, UUID(firm_id))
                return await operation(session, firm_id, client_id)
        finally:
            await database.dispose()

    return asyncio.run(run())


def _sql(world, sql, *params):
    with psycopg.connect(**world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        cursor = conn.execute(sql, params)
        return cursor.fetchall() if cursor.description else []


def _issue_link(world, app):
    with world.client_as("contador_a", app) as member:
        response = member.post(
            f"{CLIENTS}/{world.client_id('EMP-1')}/links", json={"period": DECEMBER_PERIOD}
        )
    assert response.status_code == 201, response.text
    return response.json()["code"]


def _classify(world, app, statement_id):
    with world.client_as("contador_a", app) as member:
        response = member.post(
            f"{CLIENTS}/{world.client_id('EMP-1')}/statements/{statement_id}/classify"
        )
    assert response.status_code == 200, response.text
    return response.json()


def _answer(world, app, code, question_id, kind):
    with world.app_client(app) as client:
        return client.post(
            f"{PUBLIC}/{code}/questions/{question_id}/answer", json={"kind": kind}
        )


def _configure(world, kind, account_code):
    async def operation(session, firm_id, client_id):
        await set_rule_account(session, firm_id, client_id, kind, account_code, None, NOW)

    _in_db(world, operation)


def _suggestions(world, transaction_ids):
    async def operation(session, firm_id, client_id):
        return await current_suggestions(session, firm_id, client_id, list(transaction_ids))

    return _in_db(world, operation)


def _open_question(world, sign=None):
    """The only open question (of the given sign, when there is more than one)."""
    rows = _sql(
        world,
        "SELECT id FROM pergunta WHERE escritorio_id = %s AND cliente_id = %s"
        " AND situacao = 'aberta' AND (%s::text IS NULL OR sinal = %s)",
        world.firm_id("ESC-1"),
        world.client_id("EMP-1"),
        sign,
        sign,
    )
    assert len(rows) == 1, f"expected one open question, found {len(rows)}"
    return str(rows[0][0])


def _review(world, transaction_id, action="trocar"):
    """The accountant decided on the line: it is reviewed (row in `revisao`).

    "trocar" gives the line an account; "pendente" leaves it without one (`conta_para` null).
    """
    _sql(
        world,
        "INSERT INTO revisao (escritorio_id, cliente_id, movimentacao_id, acao,"
        " conta_de, conta_para, membro_id, revisada_em)"
        " VALUES (%s, %s, %s, %s, NULL, %s, %s, %s)",
        world.firm_id("ESC-1"),
        world.client_id("EMP-1"),
        transaction_id,
        action,
        "4103" if action == "trocar" else None,
        world.member_id("contador_a"),
        NOW,
    )


def _board(world, app):
    with world.client_as("contador_a", app) as member:
        response = member.get(f"{CLIENTS}/{world.client_id('EMP-1')}/review?period={DECEMBER_PERIOD}")
    assert response.status_code == 200, response.text
    return response.json()["groups"]


def _answered_without_account(world, answer="despesa"):
    """Statement classified, the client answered `answer` and no account existed yet."""
    app = _app(world)
    statement_id, _, transactions = seed_statement(world, DEBITS, month=DECEMBER)
    code = _issue_link(world, app)
    _classify(world, app, statement_id)
    response = _answer(world, app, code, _open_question(world), answer)
    assert response.status_code == 200, response.text
    assert response.json() == {"updated": 0}
    ids = [transaction_id for transaction_id, _, _ in transactions]
    for suggestion in _suggestions(world, ids).values():
        assert suggestion.source == SuggestionSource.NONE
    return app, statement_id, ids


def test_cad09_c7_reaplicar(demo_world):
    world = demo_world
    app, statement_id, ids = _answered_without_account(world)

    _configure(world, RuleKind.EXPENSE, "4102")
    counts = _classify(world, app, statement_id)

    assert counts["cliente"] == 2
    suggestions = _suggestions(world, ids)
    for transaction_id in ids:
        assert suggestions[transaction_id].account_code == "4102"
        assert suggestions[transaction_id].source == SuggestionSource.CLIENT
        assert suggestions[transaction_id].confidence == Confidence.MEDIUM
    groups = _board(world, app)
    confirmed = {item["transaction_id"] for item in groups["client_confirmed"]["items"]}
    assert confirmed == set(ids)
    assert groups["pending"]["items"] == []

    # Classifying again changes nothing more: the lines are already the client's.
    assert _classify(world, app, statement_id)["cliente"] == 0
    assert {t: s.account_code for t, s in _suggestions(world, ids).items()} == dict.fromkeys(
        ids, "4102"
    )


def test_cad09_c8_nao_sei_nao_reaplica(demo_world):
    world = demo_world
    app = _app(world)
    # One debit answered "despesa" and one credit answered "não sei", both without an account.
    entries = [DEBITS[0], ("PIX RECEBIDO CONTRAPARTE 41", 8000)]
    statement_id, _, transactions = seed_statement(world, entries, month=DECEMBER)
    debit, credit = (transaction_id for transaction_id, _, _ in transactions)
    code = _issue_link(world, app)
    _classify(world, app, statement_id)
    for sign, kind in (("saida", "despesa"), ("entrada", "nao_sei")):
        response = _answer(world, app, code, _open_question(world, sign), kind)
        assert response.status_code == 200, response.text
        assert response.json() == {"updated": 0}

    _configure(world, RuleKind.EXPENSE, "4102")
    _configure(world, RuleKind.INCOME, "3101")
    counts = _classify(world, app, statement_id)

    # The reapply runs (the "despesa" line turns into the client's) and skips "não sei".
    assert counts["cliente"] == 1
    suggestions = _suggestions(world, [debit, credit])
    assert suggestions[debit].account_code == "4102"
    assert suggestions[debit].source == SuggestionSource.CLIENT
    assert suggestions[credit].source == SuggestionSource.NONE
    assert suggestions[credit].account_code is None
    groups = _board(world, app)
    assert {item["transaction_id"] for item in groups["client_confirmed"]["items"]} == {debit}
    assert {item["transaction_id"] for item in groups["pending"]["items"]} == {credit}
    # The answer is kept for the accountant to see.
    assert _sql(
        world,
        "SELECT resposta FROM pergunta WHERE escritorio_id = %s AND cliente_id = %s"
        " AND sinal = 'entrada'",
        world.firm_id("ESC-1"),
        world.client_id("EMP-1"),
    ) == [("nao_sei",)]


def test_cad09_c9_revisada_fica_fora(demo_world):
    world = demo_world
    app, statement_id, ids = _answered_without_account(world)
    reviewed, other = ids
    _review(world, reviewed)
    before = _suggestions(world, [reviewed])[reviewed]

    _configure(world, RuleKind.EXPENSE, "4102")
    counts = _classify(world, app, statement_id)

    assert counts["cliente"] == 1
    after = _suggestions(world, [reviewed, other])
    assert after[reviewed] == before
    assert after[reviewed].source != SuggestionSource.CLIENT
    assert after[other].account_code == "4102"
    assert after[other].source == SuggestionSource.CLIENT
    assert _sql(
        world,
        "SELECT count(*), min(conta_para) FROM revisao WHERE movimentacao_id = %s",
        reviewed,
    ) == [(1, "4103")]


def test_cad09_c9_revisada_pendente_fica_fora(demo_world):
    """A line the accountant left pending is reviewed too: the reapply does not touch it."""
    world = demo_world
    app, statement_id, ids = _answered_without_account(world)
    reviewed, other = ids
    _review(world, reviewed, action="pendente")
    before = _suggestions(world, [reviewed])[reviewed]

    _configure(world, RuleKind.EXPENSE, "4102")
    counts = _classify(world, app, statement_id)

    assert counts["cliente"] == 1
    after = _suggestions(world, [reviewed, other])
    assert after[reviewed] == before
    assert after[reviewed].source != SuggestionSource.CLIENT
    assert after[other].account_code == "4102"
    assert after[other].source == SuggestionSource.CLIENT
    assert _sql(
        world,
        "SELECT count(*), min(acao), min(conta_para) FROM revisao WHERE movimentacao_id = %s",
        reviewed,
    ) == [(1, "pendente", None)]
