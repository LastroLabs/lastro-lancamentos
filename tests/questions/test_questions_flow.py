"""PER-01 c1 to c14: the questions to the client, from the classification to the answer.

Two worlds are used, both from `demo_world` (synthetic registry of seed 1, EMP-1 of ESC-1):
- c1 to c3 send `EMP-1-01.ofx` through the public link, as the INT-01 tests do;
- the others seed a statement of 12/2026 with invented descriptions (`nuc06_support`) and
  classify it through `POST .../classify`.

The AI is always `FakeAI` (never the network). Questions of the other tests (cancelled, of
another client or period) are seeded straight into the database. Only invented names and
CPF/CNPJ with an invalid check digit (docs/SECURITY.md).
"""

import asyncio
import string
from datetime import UTC, date, datetime, timedelta
from itertools import product
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
from nuc06_support import (
    DECEMBER,
    NOVEMBER,
    seed_statement,
)

from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.classification.contracts import Confidence, SuggestionSource
from lastro.classification.service import (
    TRANSFER_PREFIXES,
    current_suggestions,
    normalize_pattern,
)
from lastro.core.db import Database, use_firm
from lastro.questions.contracts import ANSWER_OPTIONS
from lastro.questions.service import answers_for
from lastro.registry.contracts import RuleKind
from lastro.registry.service import set_partner_account, set_rule_account
from lastro.uploads.service import list_transactions, list_uploads

SUPERUSER = "postgres"
NOW = datetime(2026, 12, 6, 10, tzinfo=UTC)
OCTOBER = date(2026, 10, 1)
PUBLIC = "/api/v1/publico"
CLIENTS = "/api/v1/clients"
OCTOBER_PERIOD = "10/2026"
DECEMBER_PERIOD = "12/2026"
CREDIT_LABEL = "Venda ou recebimento de cliente"
DEBIT_LABEL = "Pagamento de fornecedor ou despesa da empresa"
UNKNOWN_LABEL = "Não sei"
MSG_CLOSED = "Esta pergunta já foi respondida. Obrigado!"
MSG_OPTION = "Escolha uma das opções da lista."
# Rules the accountant fixes by configuring an account: a line without it is not a question.
RULES_WITHOUT_QUESTION = (
    RuleKind.BANK_FEE,
    RuleKind.TAX,
    RuleKind.IOF,
    RuleKind.INVESTMENT,
)
NAME_STOP_WORDS = {"CPF", "CNPJ", "AG", "CC"}

CREDITS = [
    ("PIX RECEBIDO CONTRAPARTE 11", 10000),
    ("PIX RECEBIDO CONTRAPARTE 12", 20000),
    ("PIX RECEBIDO CONTRAPARTE 13", 30000),
]
DEBITS = [("PIX ENVIADO CONTRAPARTE 21", -5000)]


class FakeAI:
    """Records every request; answers by amount (the amounts of each test are unique)."""

    def __init__(self, answers=None):
        self.requests = []
        self.answers = answers or {}

    def suggest(self, request):
        self.requests.append(request)
        return [self.answers.get(entry.amount_cents) for entry in request.entries]


# ---------------------------------------------------------------------------
# Helpers (copied from tests/api/test_api_demo_flow.py: tests do not import each other)
# ---------------------------------------------------------------------------


def _app(world, ai, clock=NOW):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: clock
    app.state.llm_client = ai
    app.state.name_protection_level = None
    return app


def _in_db(world, operation, firm="ESC-1", client="EMP-1"):
    """Run `operation(session, firm_id, client_id)` in a session of the app role, with RLS."""

    async def run():
        database = Database(world.settings.database_url)
        firm_id, client_id = world.firm_id(firm), world.client_id(client)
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


def _issue_link(world, app, period, client="EMP-1"):
    with world.client_as("contador_a", app) as member:
        response = member.post(
            f"{CLIENTS}/{world.client_id(client)}/links", json={"period": period}
        )
    assert response.status_code == 201, response.text
    return response.json()["code"]


def _send_ofx(world, app, code, folder):
    data = (folder / "ofx" / "EMP-1-01.ofx").read_bytes()
    account = world.bank_account_id("EMP-1", "Conta movimento")
    with world.app_client(app) as client:
        return client.post(
            f"{PUBLIC}/{code}/statements",
            data={"bank_account_id": account},
            files={"file": ("EMP-1-01.ofx", data, "application/octet-stream")},
        )


def _classify(world, app, statement_id):
    with world.client_as("contador_a", app) as member:
        response = member.post(
            f"{CLIENTS}/{world.client_id('EMP-1')}/statements/{statement_id}/classify"
        )
    assert response.status_code == 200, response.text
    return response


def _get_questions(world, app, code):
    with world.app_client(app) as client:
        return client.get(f"{PUBLIC}/{code}/questions")


def _post_answer(world, app, code, question_id, kind):
    with world.app_client(app) as client:
        return client.post(
            f"{PUBLIC}/{code}/questions/{question_id}/answer", json={"kind": kind}
        )


def _set_rule(world, kind, account_code):
    async def operation(session, firm_id, client_id):
        await set_rule_account(session, firm_id, client_id, kind, account_code, None, NOW)

    _in_db(world, operation)


def _set_partner_outflow(world, account_code):
    async def operation(session, firm_id, client_id):
        await set_partner_account(
            session, firm_id, client_id, "saida", account_code,
            world.member_id("contador_a"), NOW,
        )

    _in_db(world, operation)


def _suggestions(world, transaction_ids):
    async def operation(session, firm_id, client_id):
        return await current_suggestions(session, firm_id, client_id, list(transaction_ids))

    return _in_db(world, operation)


def _read_statement(world, month):
    """The statement of the month, its movements and their current suggestions."""

    async def operation(session, firm_id, client_id):
        uploads = await list_uploads(session, firm_id, client_id, month)
        assert len(uploads) == 1, uploads
        lines = await list_transactions(
            session, firm_id, client_id, statement_id=uploads[0].statement_id
        )
        suggestions = await current_suggestions(
            session, firm_id, client_id, [line.transaction_id for line in lines]
        )
        return uploads[0], lines, suggestions

    return _in_db(world, operation)


def _questions(world, client="EMP-1"):
    """Every question of the client in the database, with its lines (alive or not)."""
    scope = (world.firm_id("ESC-1"), world.client_id(client))
    questions = {}
    for row in _sql(
        world,
        "SELECT id, padrao, sinal, situacao, resposta FROM pergunta"
        " WHERE escritorio_id = %s AND cliente_id = %s ORDER BY criada_em, id",
        *scope,
    ):
        questions[str(row[0])] = {
            "id": str(row[0]), "pattern": row[1], "sign": row[2], "state": row[3],
            "answer": row[4], "lines": {},
        }
    for question_id, transaction_id, alive in _sql(
        world,
        "SELECT pergunta_id, movimentacao_id, viva FROM pergunta_movimentacao"
        " WHERE escritorio_id = %s AND cliente_id = %s",
        *scope,
    ):
        questions[str(question_id)]["lines"][str(transaction_id)] = alive
    return list(questions.values())


def _open(world):
    return [question for question in _questions(world) if question["state"] == "aberta"]


def _question_of(world, transaction_id):
    """The question where the line is alive."""
    found = [
        question
        for question in _questions(world)
        if question["lines"].get(transaction_id) is True
    ]
    assert len(found) == 1, f"line {transaction_id} is in {len(found)} living questions"
    return found[0]


def _seed_question(world, client, period_id, state, sign, lines, **extra):
    """Insert one question and its lines; `lines` is [(transaction_id, viva), ...]."""
    scope = (world.firm_id("ESC-1"), world.client_id(client))
    question_id = uuid4()
    with psycopg.connect(**world.database.conninfo(SUPERUSER), autocommit=True) as db:
        db.execute(
            "INSERT INTO pergunta (escritorio_id, cliente_id, id, competencia_id, padrao,"
            " sinal, situacao, resposta, criada_em, respondida_em, cancelada_por,"
            " cancelada_em) VALUES (%s, %s, %s, %s, 'PADRAO SINTETICO', %s, %s, NULL,"
            " %s, NULL, %s, %s)",
            (*scope, question_id, period_id, sign, state, NOW,
             extra.get("cancelled_by"), extra.get("cancelled_at")),
        )
        for transaction_id, alive in lines:
            db.execute(
                "INSERT INTO pergunta_movimentacao (escritorio_id, cliente_id, id,"
                " pergunta_id, movimentacao_id, viva) VALUES (%s, %s, %s, %s, %s, %s)",
                (*scope, uuid4(), question_id, transaction_id, alive),
            )
    return str(question_id)


def _period_of(world, statement_id):
    return _sql(world, "SELECT competencia_id FROM extrato WHERE id = %s", statement_id)[0][0]


def _review(world, transaction_id):
    """The accountant changed the line: it is reviewed (row in `revisao`)."""
    with psycopg.connect(**world.database.conninfo(SUPERUSER), autocommit=True) as db:
        db.execute(
            "INSERT INTO revisao (escritorio_id, cliente_id, movimentacao_id, acao,"
            " conta_de, conta_para, membro_id, revisada_em)"
            " VALUES (%s, %s, %s, 'trocar', NULL, '4102', %s, %s)",
            (world.firm_id("ESC-1"), world.client_id("EMP-1"), transaction_id,
             world.member_id("contador_a"), NOW),
        )


def _december(world, entries, ai=None):
    """Statement of 12/2026 seeded, link issued and classified: the questions exist."""
    app = _app(world, ai or FakeAI())
    statement_id, period_id, transactions = seed_statement(world, entries, month=DECEMBER)
    code = _issue_link(world, app, DECEMBER_PERIOD)
    _classify(world, app, statement_id)
    return SimpleNamespace(
        app=app,
        code=code,
        statement_id=statement_id,
        period_id=period_id,
        ids={description: transaction_id for transaction_id, description, _ in transactions},
    )


def _upload_emp_1(world, folder):
    """Rules of tarifa and imposto set, link issued, OFX sent, AI says "não sei"."""
    app = _app(world, FakeAI())
    _set_rule(world, RuleKind.BANK_FEE, "4101")
    _set_rule(world, RuleKind.TAX, "2102")
    code = _issue_link(world, app, OCTOBER_PERIOD)
    response = _send_ofx(world, app, code, folder)
    assert response.status_code == 201, response.text
    return app, code


def _expected_groups(lines, suggestions):
    """Distinct (pattern, sign) among the lines left without account, counted by the test.

    A line whose pattern has no name (only the transfer prefix and CPF/CNPJ/AG/CC) is a
    group of its own; a line that only lacks the account of a rule is not asked.
    """
    groups = set()
    for line in lines:
        suggestion = suggestions[line.transaction_id]
        if suggestion.source != SuggestionSource.NONE:
            continue
        if suggestion.missing_rule_kind in RULES_WITHOUT_QUESTION:
            continue
        pattern = normalize_pattern(line.description)
        rest = pattern
        for prefix in TRANSFER_PREFIXES:
            if pattern.startswith(prefix):
                rest = pattern[len(prefix):]
                break
        has_name = any(word not in NAME_STOP_WORDS for word in rest.split())
        sign = "entrada" if line.amount_cents > 0 else "saida"
        groups.add((pattern, sign) if has_name else (line.transaction_id, sign))
    return groups


# ---------------------------------------------------------------------------
# c1: what was left becomes one grouped question
# ---------------------------------------------------------------------------


def test_per01_c1_sobrou_vira_pergunta_agrupada(demo_world, synthetic_fixtures_dir):
    world = demo_world
    _upload_emp_1(world, synthetic_fixtures_dir)
    _, lines, suggestions = _read_statement(world, OCTOBER)

    expected = _expected_groups(lines, suggestions)
    assert len(expected) >= 4, "the answer key must leave several groups without account"
    questions = _open(world)
    assert len(questions) == len(expected)

    by_description = {line.description: line.transaction_id for line in lines}
    credit_90 = by_description["PIX RECEBIDO CONTRAPARTE 90"]
    credit_59 = by_description["PIX RECEBIDO CONTRAPARTE 59"]
    assert _question_of(world, credit_90)["id"] == _question_of(world, credit_59)["id"]
    alive = [tx for question in questions for tx, living in question["lines"].items() if living]
    assert len(alive) == len(set(alive)), "a line is in one question only"


def test_per01_c1_tarifa_sem_conta_fica_sem_pergunta(demo_world):
    world = demo_world
    setup = _december(
        world,
        [("TARIFA PACOTE SERVICOS", -4417), ("PIX ENVIADO CONTRAPARTE 31", -7000)],
    )

    fee = setup.ids["TARIFA PACOTE SERVICOS"]
    suggestion = _suggestions(world, [fee])[fee]
    assert suggestion.source == SuggestionSource.NONE
    assert suggestion.missing_rule_kind == RuleKind.BANK_FEE
    assert [q["id"] for q in _open(world)] == [
        _question_of(world, setup.ids["PIX ENVIADO CONTRAPARTE 31"])["id"]
    ]
    assert not [q for q in _questions(world) if fee in q["lines"]]


# ---------------------------------------------------------------------------
# c2: classifying again does not duplicate
# ---------------------------------------------------------------------------


def test_per01_c2_reclassificar_nao_duplica(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app, _ = _upload_emp_1(world, synthetic_fixtures_dir)
    statement, _lines, _ = _read_statement(world, OCTOBER)
    before = _open(world)
    assert before

    _classify(world, app, statement.statement_id)
    _classify(world, app, statement.statement_id)

    after = _questions(world)
    assert [q["id"] for q in after] == [q["id"] for q in before]
    assert {q["id"]: q["lines"] for q in after} == {q["id"]: q["lines"] for q in before}


# ---------------------------------------------------------------------------
# c3: the client sees only the open ones, with the options of the sign
# ---------------------------------------------------------------------------


def test_per01_c3_cliente_ve_so_abertas_opcoes_sinal(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app, code = _upload_emp_1(world, synthetic_fixtures_dir)
    statement, lines, _ = _read_statement(world, OCTOBER)
    open_ids = {q["id"] for q in _open(world)}
    assert open_ids
    cancelled = _seed_question(
        world, "EMP-1", _period_of(world, statement.statement_id), "cancelada", "saida",
        [(lines[0].transaction_id, False)],
        cancelled_by=world.member_id("contador_a"), cancelled_at=NOW,
    )

    response = _get_questions(world, app, code)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "pronto"
    assert {item["question_id"] for item in body["questions"]} == open_ids
    assert cancelled not in {item["question_id"] for item in body["questions"]}
    signs = set()
    for item in body["questions"]:
        assert set(item) == {"question_id", "description", "total_cents", "lines", "options"}
        for line in item["lines"]:
            assert set(line) == {
                "posted_on", "amount_cents", "description", "bank_account_nickname",
            }
        assert item["total_cents"] == sum(line["amount_cents"] for line in item["lines"])
        sign = "entrada" if item["total_cents"] > 0 else "saida"
        signs.add(sign)
        offered = [(option["kind"], option["label"]) for option in item["options"]]
        assert offered == [(o.kind.value, o.label) for o in ANSWER_OPTIONS[sign]]
        assert all(set(option) == {"kind", "label"} for option in item["options"])
        assert UNKNOWN_LABEL in [label for _, label in offered]
        assert (CREDIT_LABEL in [label for _, label in offered]) == (sign == "entrada")
        assert (DEBIT_LABEL in [label for _, label in offered]) == (sign == "saida")
    assert signs == {"entrada", "saida"}


# ---------------------------------------------------------------------------
# c4: while it classifies
# ---------------------------------------------------------------------------


def test_per01_c4_enquanto_classifica(demo_world):
    world = demo_world
    app = _app(world, FakeAI())
    statement_id, _, _ = seed_statement(world, CREDITS + DEBITS, month=DECEMBER)
    code = _issue_link(world, app, DECEMBER_PERIOD)

    waiting = _get_questions(world, app, code)

    assert waiting.status_code == 200, waiting.text
    assert waiting.json() == {"status": "classificando", "questions": []}
    _classify(world, app, statement_id)
    done = _get_questions(world, app, code)
    assert done.json()["status"] == "pronto"
    assert len(done.json()["questions"]) == 2


# ---------------------------------------------------------------------------
# c5 to c7: the answer
# ---------------------------------------------------------------------------


def test_per01_c5_resposta_conta(demo_world):
    world = demo_world
    setup = _december(world, CREDITS + DEBITS)
    _set_rule(world, RuleKind.INCOME, "3101")
    ids = [setup.ids[description] for description, _ in CREDITS]
    question = _question_of(world, ids[0])
    assert set(question["lines"]) == set(ids)

    response = _post_answer(world, setup.app, setup.code, question["id"], "receita")

    assert response.status_code == 200, response.text
    assert response.json() == {"updated": 3}
    for suggestion in _suggestions(world, ids).values():
        assert suggestion.account_code == "3101"
        assert suggestion.source == SuggestionSource.CLIENT
        assert suggestion.confidence == Confidence.MEDIUM
    answered = _sql(
        world,
        "SELECT situacao, resposta, respondida_em IS NOT NULL, link_id IS NOT NULL"
        " FROM pergunta WHERE id = %s",
        question["id"],
    )
    assert answered == [("respondida", "receita", True, True)]
    assert question["id"] not in {
        item["question_id"] for item in _get_questions(world, setup.app, setup.code).json()["questions"]
    }


def test_per01_c6_resposta_sem_conta(demo_world):
    world = demo_world
    setup = _december(world, CREDITS + DEBITS)
    debit = setup.ids["PIX ENVIADO CONTRAPARTE 21"]
    question = _question_of(world, debit)

    response = _post_answer(world, setup.app, setup.code, question["id"], "despesa")

    assert response.status_code == 200, response.text
    assert response.json() == {"updated": 0}

    async def operation(session, firm_id, client_id):
        return await answers_for(session, firm_id, client_id, [debit])

    answer = _in_db(world, operation)[debit]
    assert answer.kind.value == "despesa"
    assert answer.label == DEBIT_LABEL
    suggestion = _suggestions(world, [debit])[debit]
    assert suggestion.source == SuggestionSource.NONE
    assert suggestion.account_code is None


def test_per01_c7_socio_pela_direcao(demo_world):
    world = demo_world
    entries = [("PIX ENVIADO CONTRAPARTE 41", -8000), ("PIX ENVIADO CONTRAPARTE 42", -9000)]
    setup = _december(world, entries)
    _set_partner_outflow(world, "4104")
    ids = [setup.ids[description] for description, _ in entries]
    question = _question_of(world, ids[0])

    response = _post_answer(world, setup.app, setup.code, question["id"], "socio")

    assert response.status_code == 200, response.text
    assert response.json() == {"updated": 2}
    for suggestion in _suggestions(world, ids).values():
        assert suggestion.account_code == "4104"
        assert suggestion.source == SuggestionSource.CLIENT


# ---------------------------------------------------------------------------
# c8: refusals
# ---------------------------------------------------------------------------


def test_per01_c8_recusas(demo_world):
    world = demo_world
    setup = _december(world, CREDITS + DEBITS)
    credit = _question_of(world, setup.ids["PIX RECEBIDO CONTRAPARTE 11"])
    debit = _question_of(world, setup.ids["PIX ENVIADO CONTRAPARTE 21"])

    # An exit option for a credit: 422.
    wrong = _post_answer(world, setup.app, setup.code, credit["id"], "despesa")
    assert wrong.status_code == 422, wrong.text
    assert wrong.json()["detail"] == MSG_OPTION
    assert [q["state"] for q in _questions(world) if q["id"] == credit["id"]] == ["aberta"]

    # A question that does not exist, of another client or of another period: the same 404.
    _, other_period, other_lines = seed_statement(
        world, [("PIX ENVIADO CONTRAPARTE 51", -1000)], month=DECEMBER, client="EMP-2"
    )
    foreign = _seed_question(
        world, "EMP-2", other_period, "aberta", "saida", [(other_lines[0][0], True)]
    )
    _, november_period, november_lines = seed_statement(
        world, [("PIX ENVIADO CONTRAPARTE 52", -2000)], month=NOVEMBER
    )
    earlier = _seed_question(
        world, "EMP-1", november_period, "aberta", "saida", [(november_lines[0][0], True)]
    )
    missing = _post_answer(world, setup.app, setup.code, str(uuid4()), "despesa")
    assert missing.status_code == 404, missing.text
    for question_id in (foreign, earlier):
        refused = _post_answer(world, setup.app, setup.code, question_id, "despesa")
        assert refused.status_code == 404, refused.text
        assert refused.json() == missing.json()
    assert [q["state"] for q in _questions(world, "EMP-2")] == ["aberta"]

    # Already answered: 409, and the first answer stays.
    first = _post_answer(world, setup.app, setup.code, debit["id"], "despesa")
    assert first.status_code == 200, first.text
    again = _post_answer(world, setup.app, setup.code, debit["id"], "socio")
    assert again.status_code == 409, again.text
    assert again.json()["detail"] == MSG_CLOSED
    assert [q["answer"] for q in _questions(world) if q["id"] == debit["id"]] == ["despesa"]

    # Expired link: the 404 of the link, the same as an unknown code.
    later = _app(world, FakeAI(), clock=NOW + timedelta(days=30))
    expired = _post_answer(world, later, setup.code, credit["id"], "receita")
    unknown = _post_answer(world, later, "codigo-inexistente", credit["id"], "receita")
    assert expired.status_code == 404, expired.text
    assert expired.json() == unknown.json()
    assert _get_questions(world, later, setup.code).status_code == 404
    assert [q["state"] for q in _questions(world) if q["id"] == credit["id"]] == ["aberta"]


# ---------------------------------------------------------------------------
# c9: a reviewed line stays out
# ---------------------------------------------------------------------------


def test_per01_c9_linha_revisada_fica_fora(demo_world):
    world = demo_world
    entries = CREDITS[:2]
    setup = _december(world, entries)
    _set_rule(world, RuleKind.INCOME, "3101")
    reviewed, open_line = (setup.ids[description] for description, _ in entries)
    question = _question_of(world, reviewed)
    _review(world, reviewed)

    response = _post_answer(world, setup.app, setup.code, question["id"], "receita")

    assert response.status_code == 200, response.text
    assert response.json() == {"updated": 1}
    suggestions = _suggestions(world, [reviewed, open_line])
    assert suggestions[open_line].account_code == "3101"
    assert suggestions[open_line].source == SuggestionSource.CLIENT
    assert suggestions[reviewed].source != SuggestionSource.CLIENT


# ---------------------------------------------------------------------------
# c10 and c11: classifying again
# ---------------------------------------------------------------------------


def test_per01_c10_reclassificar_preserva_resposta(demo_world):
    world = demo_world
    unanswered = ("PIX RECEBIDO OUTRA FONTE", 7000)
    setup = _december(world, CREDITS + DEBITS + [unanswered])
    _set_rule(world, RuleKind.INCOME, "3101")
    credits = [setup.ids[description] for description, _ in CREDITS]
    debit = setup.ids["PIX ENVIADO CONTRAPARTE 21"]
    assert _post_answer(
        world, setup.app, setup.code, _question_of(world, credits[0])["id"], "receita"
    ).json() == {"updated": 3}
    assert _post_answer(
        world, setup.app, setup.code, _question_of(world, debit)["id"], "despesa"
    ).json() == {"updated": 0}

    second = FakeAI(
        answers={amount: "4101" for _, amount in [*CREDITS, *DEBITS, unanswered]}
    )
    setup.app.state.llm_client = second
    _classify(world, setup.app, setup.statement_id)

    suggestions = _suggestions(world, [*credits, debit, setup.ids[unanswered[0]]])
    for transaction_id in credits:
        assert suggestions[transaction_id].account_code == "3101"
        assert suggestions[transaction_id].source == SuggestionSource.CLIENT
    assert suggestions[debit].source == SuggestionSource.NONE
    assert suggestions[setup.ids[unanswered[0]]].source == SuggestionSource.AI
    sent = [entry.amount_cents for request in second.requests for entry in request.entries]
    assert sent == [unanswered[1]]


def test_per01_c11_linha_resolvida_sai_pergunta(demo_world):
    world = demo_world
    setup = _december(world, CREDITS[:2] + DEBITS)
    credits = [setup.ids[description] for description, _ in CREDITS[:2]]
    credit_question = _question_of(world, credits[0])
    assert set(credit_question["lines"]) == set(credits)

    setup.app.state.llm_client = FakeAI(answers={10000: "3101", 20000: "3101"})
    _classify(world, setup.app, setup.statement_id)

    suggestions = _suggestions(world, credits)
    assert {s.source for s in suggestions.values()} == {SuggestionSource.AI}
    resolved = next(q for q in _questions(world) if q["id"] == credit_question["id"])
    assert resolved["state"] == "resolvida"
    assert resolved["lines"] == {credits[0]: False, credits[1]: False}
    shown = _get_questions(world, setup.app, setup.code).json()["questions"]
    assert [item["question_id"] for item in shown] == [
        _question_of(world, setup.ids["PIX ENVIADO CONTRAPARTE 21"])["id"]
    ]


# ---------------------------------------------------------------------------
# c12 to c14: no name, description per line, ceiling
# ---------------------------------------------------------------------------


def test_per01_c12_padrao_sem_nome(demo_world):
    world = demo_world
    first = "TED ENVIADA CPF 111.222.333-00 CNPJ 11.222.333/0001-00 AG 0001 CC 12345-0"
    second = "TED ENVIADA CPF 111.222.444-00 CNPJ 11.222.444/0001-00 AG 0002 CC 54321-0"
    setup = _december(world, [(first, -15000), (second, -25000)])

    questions = _open(world)

    assert len(questions) == 2
    assert {tuple(q["lines"]) for q in questions} == {
        (setup.ids[first],), (setup.ids[second],),
    }
    _classify(world, setup.app, setup.statement_id)
    assert len(_open(world)) == 2


def test_per01_c13_descricao_linha(demo_world):
    world = demo_world
    setup = _december(world, CREDITS + DEBITS)

    response = _get_questions(world, setup.app, setup.code)

    assert response.status_code == 200, response.text
    by_total = {item["total_cents"]: item for item in response.json()["questions"]}
    group = by_total[sum(amount for _, amount in CREDITS)]
    assert {line["description"] for line in group["lines"]} == {
        description for description, _ in CREDITS
    }
    assert group["description"] in {description for description, _ in CREDITS}
    assert {line["bank_account_nickname"] for line in group["lines"]} == {"Conta movimento"}
    assert [line["description"] for line in by_total[-5000]["lines"]] == [
        "PIX ENVIADO CONTRAPARTE 21"
    ]


def test_per01_c14_teto(demo_world):
    world = demo_world
    names = [f"FORNECEDOR {a}{b}" for a, b in product(string.ascii_uppercase[:6], repeat=2)]
    entries = [(name, -(1000 + index * 100)) for index, name in enumerate(names[:35])]
    setup = _december(world, entries)

    asked = _open(world)

    assert len(asked) == 30
    left_out = [setup.ids[name] for name, _ in entries[:5]]
    in_questions = {tx for q in _questions(world) for tx in q["lines"]}
    assert in_questions == {setup.ids[name] for name, _ in entries[5:]}
    for suggestion in _suggestions(world, left_out).values():
        assert suggestion.source == SuggestionSource.NONE
    _classify(world, setup.app, setup.statement_id)
    assert len(_open(world)) == 30
    assert {tx for q in _questions(world) for tx in q["lines"]} == in_questions
