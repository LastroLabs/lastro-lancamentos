"""INT-01 c1 to c7: the statement is classified right after the upload (plan INT-01, T1).

Every test builds the same world: `demo_world` (synthetic registry of seed 1), the rule accounts
of EMP-1 written through the registry service (tarifa 4101, imposto 2102), an app made by
`create_app` with a fake AI in `app.state.llm_client` (never the network) and a link issued by
the responsible accountant. The client sends `EMP-1-01.ofx` through the public route; the
`TestClient` runs the background task before `post(...)` returns.

The rows in `revisao` of c5 are written straight to the database (the review routes belong to
REV-01). Only invented names (EMP-1, EMP-2, contador_a). No real data (docs/SECURITY.md).
"""

import asyncio
import json
import logging
import re
from collections import Counter
from dataclasses import asdict
from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import UUID

import psycopg
from fastapi import BackgroundTasks

from lastro.ai.contracts import NameProtectionLevel
from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.api.statement_flow import schedule_classification
from lastro.classification.service import current_suggestions
from lastro.core.db import Database, use_firm
from lastro.registry.contracts import RuleKind
from lastro.registry.service import set_rule_account
from lastro.uploads.service import list_transactions, list_uploads

SUPERUSER = "postgres"
NOW = datetime(2026, 12, 2, 17, 5, tzinfo=UTC)
PERIOD = "10/2026"
MONTH = date(2026, 10, 1)
PUBLIC = "/api/v1/publico"
CLIENTS = "/api/v1/clients"
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
MSG_NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
MSG_PERIOD = "Informe a competência no formato MM/AAAA."
TRANSITORY = "9.9.99"
TED_FOR_AI = "TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]"


class FakeAI:
    """Records every request; answers by amount (amounts are unique in the answer key)."""

    def __init__(self, answers=None, error=None):
        self.requests = []
        self.answers = answers or {}
        self.error = error

    def suggest(self, request):
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        return [self.answers.get(entry.amount_cents) for entry in request.entries]


def _answer_key(folder, name="EMP-1-01"):
    path = folder / "gabaritos" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))["movimentacoes"]


def _ofx(folder, name="EMP-1-01"):
    return (folder / "ofx" / f"{name}.ofx").read_bytes()


def _app(world, ai, level=NameProtectionLevel.STRICT):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    app.state.llm_client = ai
    app.state.name_protection_level = level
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


def _set_rule_accounts(world):
    async def operation(session, firm_id, client_id):
        for kind, code in ((RuleKind.BANK_FEE, "4101"), (RuleKind.TAX, "2102")):
            await set_rule_account(session, firm_id, client_id, kind, code, None, NOW)

    _in_db(world, operation)


def _issue_link(world, app, client="EMP-1", responsible="contador_a"):
    with world.client_as(responsible, app) as member:
        response = member.post(
            f"{CLIENTS}/{world.client_id(client)}/links", json={"period": PERIOD}
        )
    assert response.status_code == 201, response.text
    return response.json()["code"]


def _send(world, app, code, data, account, filename="EMP-1-01.ofx"):
    with world.app_client(app) as client:
        return client.post(
            f"{PUBLIC}/{code}/statements",
            data={"bank_account_id": account},
            files={"file": (filename, data, "application/octet-stream")},
        )


def _upload_emp_1(world, app, folder):
    """Rules configured, link issued, OFX sent: the c1 flow. Returns the response and the code."""
    _set_rule_accounts(world)
    code = _issue_link(world, app)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    return _send(world, app, code, _ofx(folder), account), code


def _read_statement(world, client="EMP-1", firm="ESC-1"):
    """The statement of the month, its movements and their current suggestions."""

    async def operation(session, firm_id, client_id):
        uploads = await list_uploads(session, firm_id, client_id, MONTH)
        assert len(uploads) == 1, uploads
        statement = uploads[0]
        lines = await list_transactions(
            session, firm_id, client_id, statement_id=statement.statement_id
        )
        suggestions = await current_suggestions(
            session, firm_id, client_id, [line.transaction_id for line in lines]
        )
        return statement, lines, suggestions

    return _in_db(world, operation, firm=firm, client=client)


def _sources(suggestions):
    return Counter(str(item.source) for item in suggestions.values())


def _count(world, sql, *params):
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        return conn.execute(sql, params).fetchone()


# ---------------------------------------------------------------------------
# c1: the statement sent through the link is already classified, without waiting for the AI
# ---------------------------------------------------------------------------


def test_int01_extrato_recebido_ja_sai_classificado(demo_world, synthetic_fixtures_dir):
    world = demo_world

    # The hook only schedules: it adds one task and runs nothing (plan, question 4).
    state = SimpleNamespace(database=None, llm_client=FakeAI(), name_protection_level=None)
    hook_ai = state.llm_client
    request = SimpleNamespace(app=SimpleNamespace(state=state))
    tasks = BackgroundTasks()
    schedule_classification(
        request, tasks, world.firm_id("ESC-1"), world.client_id("EMP-1"), str(UUID(int=1))
    )
    assert len(tasks.tasks) == 1, "schedule_classification must add one background task"
    assert hook_ai.requests == []

    fake = FakeAI()
    app = _app(world, fake)
    response, _ = _upload_emp_1(world, app, synthetic_fixtures_dir)
    assert response.status_code == 201, response.text

    statement, lines, suggestions = _read_statement(world)
    assert len(lines) == 30
    assert len(suggestions) == 30
    assert _sources(suggestions) == {"regra": 13, "nenhuma": 17}
    assert statement.classification == "concluida"
    assert statement.ai_enabled is True
    assert len(fake.requests) == 1
    assert len(fake.requests[0].entries) == 17

    with world.client_as("contador_a", app) as member:
        listed = member.get(
            f"{CLIENTS}/{world.client_id('EMP-1')}/statements", params={"period": PERIOD}
        )
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1
    item = listed.json()[0]
    assert item["statement_id"] == statement.statement_id
    assert item["classification"] == "concluida"
    assert item["ai_enabled"] is True
    assert item["transaction_count"] == 30


# ---------------------------------------------------------------------------
# c2: a refused file neither classifies nor calls the AI
# ---------------------------------------------------------------------------


def test_int01_recusado_nao_classifica_nem_chama_ia(demo_world, synthetic_fixtures_dir):
    world = demo_world
    fake = FakeAI()
    app = _app(world, fake)
    _set_rule_accounts(world)
    code = _issue_link(world, app)
    account = world.bank_account_id("EMP-1", "Conta movimento")

    response = _send(world, app, code, b"%PDF-1.4\nexemplo sintetico", account, "extrato.pdf")

    assert response.status_code == 422, response.text
    assert fake.requests == []
    assert _count(world, "SELECT count(*) FROM sugestao")[0] == 0
    assert _count(world, "SELECT count(*) FROM extrato")[0] == 0

    # Proof that the refusal is what kept it quiet, not a classifier that never runs:
    # the same link, with the right file, is classified (fails until INT-01 is implemented).
    accepted = _send(world, app, code, _ofx(synthetic_fixtures_dir), account)
    assert accepted.status_code == 201, accepted.text
    statement, _, suggestions = _read_statement(world)
    assert statement.classification == "concluida"
    assert _sources(suggestions) == {"regra": 13, "nenhuma": 17}
    assert len(fake.requests) == 1


# ---------------------------------------------------------------------------
# c3: without an AI configured the rule and history layers still run
# ---------------------------------------------------------------------------


def test_int01_sem_ia_fluxo_segue(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = _app(world, None)
    assert app.state.llm_client is None

    response, _ = _upload_emp_1(world, app, synthetic_fixtures_dir)

    assert response.status_code == 201, response.text
    statement, _, suggestions = _read_statement(world)
    assert _sources(suggestions) == {"regra": 13, "nenhuma": 17}
    assert statement.classification == "concluida"
    assert statement.ai_enabled is False


# ---------------------------------------------------------------------------
# c4: a failing AI does not affect the upload and only the error type reaches the log
# ---------------------------------------------------------------------------


def test_int01_falha_da_ia_nao_afeta_envio(demo_world, synthetic_fixtures_dir, caplog):
    world = demo_world
    fake = FakeAI(error=TimeoutError())
    app = _app(world, fake)
    caplog.set_level(logging.DEBUG)

    response, code = _upload_emp_1(world, app, synthetic_fixtures_dir)

    assert response.status_code == 201, response.text
    assert len(fake.requests) == 1
    statement, _, suggestions = _read_statement(world)
    assert _sources(suggestions) == {"regra": 13, "nenhuma": 17}
    assert statement.classification == "concluida"

    log = "\n".join(record.getMessage() for record in caplog.records)
    assert "TimeoutError" in log
    assert re.search(r"\b13\b", log), "the log must carry the counts by source"
    assert re.search(r"\b17\b", log), "the log must carry the counts by source"
    for line in _answer_key(synthetic_fixtures_dir):
        assert line["descricao"] not in log
    assert "EMP-1-01.ofx" not in log
    assert code not in log


# ---------------------------------------------------------------------------
# c5: classifying again leaves alone what the accountant already reviewed
# ---------------------------------------------------------------------------


def _write_reviews(world, rows):
    """Straight into `revisao` as superuser; `rows` are (transaction_id, action, from, to)."""
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id("EMP-1")
    member_id = world.member_id("contador_a")
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        for transaction_id, action, account_from, account_to in rows:
            conn.execute(
                "INSERT INTO revisao (escritorio_id, cliente_id, movimentacao_id, acao,"
                " conta_de, conta_para, membro_id, revisada_em)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (firm_id, client_id, transaction_id, action, account_from, account_to,
                 member_id, NOW),
            )


def test_int01_classificar_de_novo_preserva_revisado(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = _app(world, FakeAI())
    response, _ = _upload_emp_1(world, app, synthetic_fixtures_dir)
    assert response.status_code == 201, response.text
    statement, lines, before = _read_statement(world)
    assert _sources(before) == {"regra": 13, "nenhuma": 17}

    key = _answer_key(synthetic_fixtures_dir)
    right = {line["valor_centavos"]: line["conta_correta"].replace(".", "") for line in key}
    assert len(right) == 30, "the answer key must have one amount per movement"
    transitory = {line["valor_centavos"] for line in key if line["conta_correta"] == TRANSITORY}
    assert len(transitory) == 4

    by_id = {line.transaction_id: line for line in lines}
    rule_ids = [tx for tx, item in before.items() if str(item.source) == "regra"]
    changed = next(
        tx for tx, item in before.items()
        if str(item.source) == "nenhuma" and by_id[tx].amount_cents not in transitory
    )
    reviewed = [*rule_ids, changed]
    assert len(reviewed) == 14
    _write_reviews(
        world,
        [(tx, "aceitar", before[tx].account_code, before[tx].account_code) for tx in rule_ids]
        + [(changed, "trocar", None, "4102")],
    )

    second = FakeAI(answers=right)
    app.state.llm_client = second
    with world.client_as("contador_a", app) as member:
        again = member.post(
            f"{CLIENTS}/{world.client_id('EMP-1')}/statements/{statement.statement_id}/classify"
        )

    assert again.status_code == 200, again.text
    assert again.json() == {
        # CLA-03: the AI answer 9999 (transitory) counts as "não sei", so 4 lines stay with no account.
        "regra": 0, "historico": 0, "parecidas": 0, "ia": 12, "nenhuma": 4, "cliente": 0,
    }
    assert len(second.requests) == 1
    assert len(second.requests[0].entries) == 16

    _, _, after = _read_statement(world)
    assert len(after) == 30
    assert _count(
        world,
        "SELECT count(*), count(DISTINCT movimentacao_id) FROM sugestao"
        " WHERE cliente_id = %s AND atual",
        world.client_id("EMP-1"),
    ) == (30, 30)
    for tx in reviewed:
        assert after[tx] == before[tx], "a reviewed movement keeps its previous suggestion"
    for tx, item in after.items():
        if tx in reviewed:
            continue
        if by_id[tx].amount_cents in transitory:  # CLA-03: transitory answer is discarded
            assert (str(item.source), item.account_code) == ("nenhuma", None)
            continue
        assert str(item.source) == "ia"
        assert item.account_code == right[by_id[tx].amount_cents]


# ---------------------------------------------------------------------------
# c6: the statement routes for the accountant follow the P-09 access rule
# ---------------------------------------------------------------------------


def test_int01_rotas_do_extrato_seguem_p09(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = _app(world, FakeAI())
    response, _ = _upload_emp_1(world, app, synthetic_fixtures_dir)
    assert response.status_code == 201, response.text
    code_2 = _issue_link(world, app, client="EMP-2", responsible="contador_b")
    other = _send(
        world, app, code_2, _ofx(synthetic_fixtures_dir, "EMP-2-01"),
        world.bank_account_id("EMP-2", "Conta movimento"), "EMP-2-01.ofx",
    )
    assert other.status_code == 201, other.text
    statement_1, _, _ = _read_statement(world)
    statement_2, _, _ = _read_statement(world, client="EMP-2")
    assert statement_1.statement_id != statement_2.statement_id

    emp_1 = world.client_id("EMP-1")
    listing = f"{CLIENTS}/{emp_1}/statements"

    def classify(statement_id):
        return f"{CLIENTS}/{emp_1}/statements/{statement_id}/classify"

    def call(handle, method, path, **kwargs):
        if handle is None:
            with world.app_client(app) as anonymous:
                return anonymous.request(method, path, **kwargs)
        with world.client_as(handle, app) as member:
            return member.request(method, path, **kwargs)

    expected = (
        ("contador_b", 404, MSG_NO_ACCESS),
        ("chefe_1", 403, MSG_NOT_ASSIGNED),
        (None, 401, None),
    )
    for handle, status, detail in expected:
        for method, path, kwargs in (
            ("GET", listing, {"params": {"period": PERIOD}}),
            ("POST", classify(statement_1.statement_id), {}),
        ):
            answer = call(handle, method, path, **kwargs)
            assert answer.status_code == status, (handle, method, answer.text)
            if detail is not None:
                assert answer.json()["detail"] == detail, (handle, method)

    # The access check comes before the validation of the period (P-09, item 5).
    assert call("contador_b", "GET", listing).status_code == 404
    assert call("chefe_1", "GET", listing).status_code == 403

    # The responsible sees the list; a bad or missing period is explained.
    assert call("contador_a", "GET", listing, params={"period": PERIOD}).status_code == 200
    for params in ({}, {"period": "2026-10"}):
        answer = call("contador_a", "GET", listing, params=params)
        assert answer.status_code == 422, answer.text
        assert answer.json()["detail"] == MSG_PERIOD

    # A statement of another client in the path: 404, same body as an unknown client.
    foreign = call("contador_a", "POST", classify(statement_2.statement_id))
    assert foreign.status_code == 404, foreign.text
    assert foreign.json()["detail"] == MSG_NO_ACCESS
    unknown = call("contador_a", "POST", classify(str(UUID(int=7))))
    assert unknown.status_code == 404, unknown.text


# ---------------------------------------------------------------------------
# c7: the request that goes to the AI is anonymized from end to end
# ---------------------------------------------------------------------------


def test_int01_pedido_a_ia_anonimizado_ponta_a_ponta(demo_world, synthetic_fixtures_dir):
    world = demo_world
    fake = FakeAI()
    app = _app(world, fake, level=NameProtectionLevel.STRICT)

    response, _ = _upload_emp_1(world, app, synthetic_fixtures_dir)

    assert response.status_code == 201, response.text
    assert len(fake.requests) == 1
    request = fake.requests[0]
    payload = json.dumps(asdict(request), ensure_ascii=False)
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id("EMP-1")
    ted = next(
        line["descricao"] for line in _answer_key(synthetic_fixtures_dir)
        if line["descricao"].startswith("TED ENVIADA")
    )
    sensitive = re.findall(r"\d[\d./-]+\d", ted)
    assert len(sensitive) == 4  # CPF, CNPJ, agency and account of the synthetic TED
    for forbidden in (firm_id, client_id, "firm_id", "client_id", "SOCIO TESTE 01",
                      "SOCIO TESTE 02", *sensitive):
        assert forbidden not in payload, forbidden
    assert TED_FOR_AI in {entry.description for entry in request.entries}
