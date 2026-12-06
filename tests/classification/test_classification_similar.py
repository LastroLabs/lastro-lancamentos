"""CLA-02: the `parecidas` layer (trigram similarity, plan 9.13 and D15).

Plan: `planos/CLA-02/plan.md` (D1 to D6) and `tasks.md` (T1). The tests go through
`classify_transactions` with the `demo_world`, rules taught by `learn` and a fake AI.

"Segue" (the line goes on) means: the suggestion is not `parecidas` and the fake AI received
the line. The AI request may hide names, so the tests count the lines sent, not their text.

Interface fixed by D6: `lastro.classification.similarity` has `similarity(a, b) -> Fraction`,
`THRESHOLD == Fraction(3, 5)` and `has_transfer_prefix(pattern) -> bool`. Only invented
accounts (`fixtures/planos/EMP-1.txt`) and invented descriptions.
"""

import asyncio
from fractions import Fraction

from nuc06_support import DECEMBER, NOVEMBER, NOW, client_session, seed_statement

from lastro.ai.contracts import NameProtectionLevel
from lastro.classification.contracts import TransactionToClassify
from lastro.classification.rules import normalize_pattern
from lastro.classification.service import classify_transactions, learn
from lastro.registry.service import list_ledger_accounts, partner_names


class FakeAI:
    """Answers "não sei" to everything and records what it received."""

    def __init__(self):
        self.requests = []

    def suggest(self, request):
        self.requests.append(request)
        return [None for _ in request.entries]

    @property
    def sent(self):
        return sum(len(request.entries) for request in self.requests)


async def _teach(world, session, firm_id, client_id, rules):
    """Teach each (description, account) as an active learned rule, like the accountant."""
    member_id = world.member_id("contador_a")
    for description, code in rules:
        await learn(session, firm_id, client_id, description, code, member_id, "aceite", NOW)
    await session.commit()


async def _classify(session, firm_id, client_id, lines, fake):
    outcome = await classify_transactions(
        session, firm_id, client_id,
        [TransactionToClassify(*line) for line in lines],
        await list_ledger_accounts(session, firm_id, client_id),
        {}, await partner_names(session, firm_id, client_id),
        fake, NOW, level=NameProtectionLevel.STRICT,
    )
    return [
        (item.account_code, item.source.value, item.confidence.value)
        for item in outcome.suggestions
    ]


def _run_case(world, rules, description, month=DECEMBER):
    """One line against the taught rules: returns (suggestion key, fake AI)."""
    _, _, lines = seed_statement(world, [(description, -1_000)], month=month)
    fake = FakeAI()

    async def run():
        async with client_session(world) as (session, firm_id, client_id):
            await _teach(world, session, firm_id, client_id, rules)
            return await _classify(session, firm_id, client_id, lines, fake)

    return asyncio.run(run())[0], fake


def _assert_goes_on(key, fake):
    assert key[1] != "parecidas"
    assert fake.sent == 1


def _score(rule, description):
    from lastro.classification.similarity import similarity

    return similarity(normalize_pattern(rule), normalize_pattern(description))


def test_cla02_c1_parecida_antes_ia(demo_world):
    from lastro.classification.similarity import THRESHOLD, similarity

    assert THRESHOLD == Fraction(3, 5)
    assert similarity("PAGTO ALUGUEL", "PAGTO ALUGUEL SALA") == Fraction(14, 19)
    assert similarity("CONTA ENERGIA", "CONTA ENERGIA ELETRICA") == Fraction(7, 11)
    assert similarity("MARIA SOUZA", "MARIA SOUSA") == THRESHOLD  # the limit itself passes

    key, fake = _run_case(demo_world, [("PAGTO ALUGUEL", "4102")], "PAGTO ALUGUEL SALA")

    assert key == ("4102", "parecidas", "media")
    assert fake.requests == []


def test_cla02_c2_prefixo_nao_sugere(demo_world):
    from lastro.classification.similarity import THRESHOLD, has_transfer_prefix

    # Plan 1 and D6: the whole pattern is above the limit, so only the prefix stops it.
    assert _score("PIX RECEBIDO JOAO EXEMPLO", "PIX RECEBIDO JOSE EXEMPLO") >= THRESHOLD
    assert has_transfer_prefix(normalize_pattern("PIX RECEBIDO JOSE EXEMPLO"))
    key, fake = _run_case(
        demo_world, [("PIX RECEBIDO JOAO EXEMPLO", "1103")], "PIX RECEBIDO JOSE EXEMPLO"
    )
    _assert_goes_on(key, fake)

    # Regression kept from the old example of the ficha (below the limit anyway).
    key, fake = _run_case(
        demo_world,
        [("PIX RECEBIDO CLIENTE", "1103")],
        "PIX RECEBIDO CONTRAPARTE",
        month=NOVEMBER,  # December of the client already holds the case above
    )
    _assert_goes_on(key, fake)


def test_cla02_c3_empate(demo_world):
    from lastro.classification.similarity import THRESHOLD

    rules = [("MANUTENCAO PREDIO LESTE", "4102"), ("MANUTENCAO PREDIO OESTE", "4103")]
    assert _score("MANUTENCAO PREDIO LESTE", "MANUTENCAO PREDIO") >= THRESHOLD
    assert _score("MANUTENCAO PREDIO LESTE", "MANUTENCAO PREDIO") == _score(
        "MANUTENCAO PREDIO OESTE", "MANUTENCAO PREDIO"
    )

    # Tie between different accounts: the line goes on.
    _, _, lines = seed_statement(demo_world, [("MANUTENCAO PREDIO", -1_000)], month=DECEMBER)
    fake, same_account_fake = FakeAI(), FakeAI()

    async def run():
        async with client_session(demo_world) as (session, firm_id, client_id):
            await _teach(demo_world, session, firm_id, client_id, rules)
            tie = await _classify(session, firm_id, client_id, lines, fake)
            # Plan D5: a tie on the same account is not ambiguous, so it suggests.
            await _teach(
                demo_world, session, firm_id, client_id, [("MANUTENCAO PREDIO OESTE", "4102")]
            )
            same = await _classify(session, firm_id, client_id, lines, same_account_fake)
            return tie[0], same[0]

    tie, same = asyncio.run(run())

    assert tie[1] != "parecidas"
    assert fake.sent == 1
    assert same == ("4102", "parecidas", "media")
    assert same_account_fake.requests == []


def test_cla02_c4_nomes_diferentes(demo_world):
    from lastro.classification.similarity import THRESHOLD

    assert _score(
        "PIX RECEBIDO MARIA EXEMPLO SOUZA", "PIX RECEBIDO JOAO TESTE LIMA"
    ) < THRESHOLD
    key, fake = _run_case(
        demo_world,
        [("PIX RECEBIDO MARIA EXEMPLO SOUZA", "3101")],
        "PIX RECEBIDO JOAO TESTE LIMA",
    )
    _assert_goes_on(key, fake)


def test_cla02_c5_depois_historico(demo_world):
    from lastro.classification.similarity import THRESHOLD

    # A similar rule with another account exists, yet the exact history wins and is high.
    assert _score("CONTA ENERGIA ELETRICA", "CONTA ENERGIA 12") >= THRESHOLD
    key, fake = _run_case(
        demo_world,
        [("CONTA ENERGIA", "4103"), ("CONTA ENERGIA ELETRICA", "4102")],
        "CONTA ENERGIA 12",
    )

    assert key == ("4103", "historico", "alta")
    assert fake.requests == []


def test_cla02_c6_sobrenome_igual_nao_basta(demo_world):
    from lastro.classification.similarity import THRESHOLD

    assert _score("PIX RECEBIDO ANA LIMA", "PIX RECEBIDO JOAO LIMA") >= THRESHOLD
    key, fake = _run_case(
        demo_world, [("PIX RECEBIDO ANA LIMA", "3101")], "PIX RECEBIDO JOAO LIMA"
    )
    _assert_goes_on(key, fake)


def test_cla02_c7_prefixos_diferentes_nao_comparam(demo_world):
    from lastro.classification.similarity import THRESHOLD, has_transfer_prefix

    assert _score("PIX ENVIADO MARIA EXEMPLO", "PIX RECEBIDO MARIA EXEMPLO") < THRESHOLD
    assert has_transfer_prefix("PIX ENVIADO MARIA EXEMPLO")
    key, fake = _run_case(
        demo_world, [("PIX ENVIADO MARIA EXEMPLO", "4104")], "PIX RECEBIDO MARIA EXEMPLO"
    )
    _assert_goes_on(key, fake)


def test_cla02_c8_nome_parecido_inter(demo_world):
    from lastro.classification.similarity import THRESHOLD

    assert _score("PIX ENVIADO CP JOAO EXEMPLO", "PIX ENVIADO CP JOSE EXEMPLO") >= THRESHOLD
    key, fake = _run_case(
        demo_world, [("PIX ENVIADO CP JOAO EXEMPLO", "4104")], "PIX ENVIADO CP JOSE EXEMPLO"
    )
    _assert_goes_on(key, fake)


def test_cla02_c9_prefixo_novo_lista(demo_world):
    from lastro.classification.similarity import THRESHOLD, has_transfer_prefix

    assert _score("TRANSF RECEBIDA MARIA SILVA", "TRANSF RECEBIDA MARIO SILVA") >= THRESHOLD
    assert has_transfer_prefix("TRANSF RECEBIDA MARIO SILVA")
    key, fake = _run_case(
        demo_world, [("TRANSF RECEBIDA MARIA SILVA", "3101")], "TRANSF RECEBIDA MARIO SILVA"
    )
    _assert_goes_on(key, fake)
