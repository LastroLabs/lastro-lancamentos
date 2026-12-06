"""CLA-03: the AI never receives the transitory account (D-L).

c1 (configured transitory is not sent), c2 (an answer naming it becomes "não sei") and
c3 (reserve by name when none is configured). Plan: `planos/CLA-03/plan.md` (D1 to D4b).

The tests call `layers.ai.suggest` directly with a hand-made `LayerContext` (the AI layer
does not use `db`) and a fake LLM client. Only invented accounts and descriptions.
"""

import asyncio

from lastro.ai.contracts import CandidateAccount, NameProtectionLevel
from lastro.classification.contracts import SuggestionSource
from lastro.classification.layers import ai as ai_layer
from lastro.classification.layers.base import LayerContext, PendingLine

FIRM_ID = "firm-synthetic"
CLIENT_ID = "client-synthetic"


class FakeAI:
    def __init__(self, answers=None):
        self.requests = []
        self.answers = answers or {}

    def suggest(self, request):
        self.requests.append(request)
        return [self.answers.get(entry.description) for entry in request.entries]


def _context(accounts, transitory_code, fake):
    return LayerContext(
        db=None,  # the AI layer does not read the database
        firm_id=FIRM_ID,
        client_id=CLIENT_ID,
        candidates={code: CandidateAccount(code, name) for code, name in accounts},
        rule_accounts={},
        partners=(),
        partner_accounts=None,
        transitory_code=transitory_code,
        client_name="",
        llm_client=fake,
        level=NameProtectionLevel.STRICT,
    )


def _pending(*descriptions):
    return [
        PendingLine(index, f"tx-{index}", description, -1_000 * (index + 1), None)
        for index, description in enumerate(descriptions)
    ]


def _run(context, pending):
    return asyncio.run(ai_layer.suggest(context, pending))


def _sent_codes(fake):
    assert len(fake.requests) == 1
    return {account.code for account in fake.requests[0].accounts}


def test_cla03_c1_ia_nao_recebe_transitoria_configurada():
    fake = FakeAI()
    context = _context(
        [("4101", "Despesas bancárias"), ("9999", "Valores a classificar")], "9999", fake
    )

    _run(context, _pending("PAGTO ALUGUEL"))

    assert _sent_codes(fake) == {"4101"}
    assert set(context.candidates) == {"4101", "9999"}  # the context is not changed


def test_cla03_c1_fiacao_por_classify_transactions(demo_world):
    from nuc06_support import NOW, client_session, seed_statement

    from lastro.classification.contracts import TransactionToClassify
    from lastro.classification.service import classify_transactions
    from lastro.registry.service import list_ledger_accounts, partner_names

    _, _, lines = seed_statement(demo_world, [("PAGTO ALUGUEL", -1_000)])
    fake = FakeAI()

    async def run():
        async with client_session(demo_world) as (session, firm_id, client_id):
            await classify_transactions(
                session, firm_id, client_id,
                [TransactionToClassify(*line) for line in lines],
                await list_ledger_accounts(session, firm_id, client_id),
                {}, await partner_names(session, firm_id, client_id),
                fake, NOW, level=NameProtectionLevel.STRICT, transitory_code="9999",
            )

    asyncio.run(run())

    assert "9999" not in _sent_codes(fake)
    assert len(_sent_codes(fake)) == 12


def test_cla03_c2_resposta_transitoria_vira_nao_sei():
    fake = FakeAI({"PAGTO ALUGUEL": "9999", "CONTA ENERGIA": "4101"})
    context = _context(
        [("4101", "Despesas bancárias"), ("9999", "Valores a classificar")], "9999", fake
    )
    pending = [
        PendingLine(0, "tx-0", "PAGTO ALUGUEL", -1_000, None),
        PendingLine(1, "tx-1", "CONTA ENERGIA", -2_000, None),
    ]

    resolved = _run(context, pending)

    assert 0 not in resolved  # no suggestion: the line stays with no account
    assert resolved[1].account_code == "4101"
    assert resolved[1].source is SuggestionSource.AI


def test_cla03_c3_reserva_pelo_nome():
    fake = FakeAI({"PAGTO ALUGUEL": "9998"})
    context = _context([("4101", "Despesas bancárias"), ("9998", "CONTA TRANSITORIA")], None, fake)

    resolved = _run(context, _pending("PAGTO ALUGUEL"))

    assert _sent_codes(fake) == {"4101"}
    assert resolved == {}


def test_cla03_c3_reserva_ignora_caixa_e_acento():
    fake = FakeAI()
    context = _context([("4102", "Aluguel"), ("9998", "Transitória")], None, fake)

    _run(context, _pending("PAGTO ALUGUEL"))

    assert _sent_codes(fake) == {"4102"}


def test_cla03_reserva_nao_roda_com_transitoria_configurada():
    fake = FakeAI()
    context = _context(
        [("4102", "Aluguel"), ("9998", "Transitória de ativo"), ("9999", "Valores a classificar")],
        "9999",
        fake,
    )

    _run(context, _pending("PAGTO ALUGUEL"))

    assert _sent_codes(fake) == {"4102", "9998"}


def test_cla03_so_a_transitoria_nao_chama_a_ia():
    fake = FakeAI()
    context = _context([("9999", "Valores a classificar")], "9999", fake)

    resolved = _run(context, _pending("PAGTO ALUGUEL"))

    assert resolved == {}
    assert fake.requests == []
    assert context.sent_to_ai == 0
