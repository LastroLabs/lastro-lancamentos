"""CLA-04: card machine, partner, own transfer and rule by type of operation (plan 4.2, 9.16).

Plan: `planos/CLA-04/plan.md` (D1 to D7 and the answers of 07/12) and `tasks.md` (T1). The
tests go through `classify_transactions` with the `demo_world`, a chart published for the test
(1104, 1199 and 2301 are not in the synthetic chart; D7) and a fake AI that counts the lines.

"Segue" (the line goes on) means: the suggestion is not `regra` and the fake AI received the
line. Only invented accounts, names and descriptions.
"""

import asyncio

from nuc06_support import (
    DECEMBER,
    NOVEMBER,
    NOW,
    client_session,
    publish_chart,
    seed_statement,
)

from lastro.ai.contracts import NameProtectionLevel
from lastro.classification.contracts import TransactionToClassify
from lastro.classification.service import classify_transactions, learn
from lastro.registry.contracts import PartnerAccounts, RuleKind
from lastro.registry.service import list_ledger_accounts

CHART = [
    ("1", "Ativo", "S"),
    ("11", "Ativo circulante", "S"),
    ("1103", "Clientes a receber", "A"),
    ("1104", "Cartoes a receber", "A"),
    ("1199", "Transferencias entre contas", "A"),
    ("2", "Passivo", "S"),
    ("23", "Socios", "S"),
    ("2301", "Aporte de socio", "A"),
    ("3", "Receitas", "S"),
    ("31", "Receitas operacionais", "S"),
    ("3101", "Receita de vendas", "A"),
    ("4", "Despesas", "S"),
    ("41", "Despesas operacionais", "S"),
    ("4101", "Despesas bancarias", "A"),
    ("4102", "Aluguel", "A"),
    ("4103", "Energia", "A"),
    ("4104", "Retirada de socio", "A"),
]
PARTNER = "SOCIO TESTE DA SILVA OLIVEIRA"
CLIENT = "CLIENTE SINTETICO 1"


class FakeAI:
    """Answers by amount (unique within each test) and records what it received."""

    def __init__(self, answers=None):
        self.requests = []
        self.answers = answers or {}

    def suggest(self, request):
        self.requests.append(request)
        return [self.answers.get(entry.amount_cents) for entry in request.entries]

    @property
    def sent(self):
        return sorted(entry.amount_cents for request in self.requests for entry in request.entries)


def _run(world, entries, *, rules=None, partners=(), partner_accounts=None, client_name="",
         learned=(), answers=None, second=False):
    """Classify `entries` (description, amount) and return (suggestions in order, fake AI).

    `second=True` for a second run in the same test: another month and chart version.
    """
    _, _, lines = seed_statement(world, entries, month=NOVEMBER if second else DECEMBER)
    fake = FakeAI(answers)

    async def run():
        async with client_session(world) as scope:
            session, firm_id, client_id = scope
            member_id = world.member_id("contador_a")
            await publish_chart(scope, 3 if second else 2, member_id, CHART)
            for description, code in learned:
                await learn(session, firm_id, client_id, description, code, member_id,
                            "aceite", NOW)
            await session.commit()
            outcome = await classify_transactions(
                session, firm_id, client_id,
                [TransactionToClassify(*line) for line in lines],
                await list_ledger_accounts(session, firm_id, client_id),
                rules or {}, list(partners), fake, NOW,
                level=NameProtectionLevel.STRICT,
                partner_accounts=partner_accounts,
                client_name=client_name,
            )
            return outcome.suggestions

    return asyncio.run(run()), fake


def _key(suggestion):
    return (suggestion.account_code, suggestion.source.value, suggestion.confidence.value)


def _goes_on(suggestion, amount, fake):
    return suggestion.source.value != "regra" and amount in fake.sent


# ---------------------------------------------------------------------------
# c1: card machine
# ---------------------------------------------------------------------------


def test_cla04_c1_maquininha(demo_world):
    from lastro.classification.rules import match_rule_kind

    # Whole words, credits only; without the amount nothing changes (D1); precedence (D2).
    assert match_rule_kind("PIX RECEBIDO CIELO", 30_000) is RuleKind.CARD_MACHINE
    assert match_rule_kind("CREDITO MERCADO PAGO", 1_000) is RuleKind.CARD_MACHINE
    assert match_rule_kind("CREDITO MERCADOPAGO", 1_000) is RuleKind.CARD_MACHINE
    assert match_rule_kind("CREDITO MERCADO LIVRE", 1_000) is None
    assert match_rule_kind("PIX RECEBIDO CIELOS", 1_000) is None
    assert match_rule_kind("PIX RECEBIDO CIELO", -30_000) is None
    assert match_rule_kind("PIX RECEBIDO CIELO") is None
    assert match_rule_kind("VENDA CARTAO LOTE 46", 5_000) is None
    assert match_rule_kind("IOF STONE", 1_000) is RuleKind.IOF
    assert match_rule_kind("APLICACAO GETNET", 1_000) is RuleKind.CARD_MACHINE
    assert match_rule_kind("TARIFA CIELO", -1_000) is RuleKind.BANK_FEE

    entries = [
        ("PIX RECEBIDO CIELO", 30_000),
        ("PIX RECEBIDO CIELO", -30_001),
        ("VENDA CARTAO LOTE 46", 5_000),
    ]
    suggestions, fake = _run(
        demo_world, entries, rules={RuleKind.CARD_MACHINE: "1104"}
    )
    assert _key(suggestions[0]) == ("1104", "regra", "alta")
    assert _goes_on(suggestions[1], -30_001, fake)
    assert _goes_on(suggestions[2], 5_000, fake)

    # Without the account: marked `maquininha` (credits only) and passed on.
    suggestions, fake = _run(demo_world, entries[:2], second=True)
    assert suggestions[0].missing_rule_kind is RuleKind.CARD_MACHINE
    assert suggestions[1].missing_rule_kind is None
    assert fake.sent == [-30_001, 30_000]


# ---------------------------------------------------------------------------
# c2 and c3: partner
# ---------------------------------------------------------------------------


def test_cla04_c2_socio_truncamento_fim(demo_world):
    suggestions, fake = _run(
        demo_world,
        [
            ("PIX RECEBIDO SOCIO TESTE DA SILVA OLIV", 10_000),
            ("PIX ENVIADO SOCIO TESTE DA SILVA OLIVEIRA", -20_000),
            ("PIX RECEBIDO SOCIO TESTE DA SIL OUTRO", 30_000),
        ],
        partners=[PARTNER],
        partner_accounts=PartnerAccounts("2301", "4104"),
    )
    assert _key(suggestions[0]) == ("2301", "regra", "alta")
    assert _key(suggestions[1]) == ("4104", "regra", "alta")
    assert _goes_on(suggestions[2], 30_000, fake)

    # Pró-labore is not a partner withdrawal: no transfer prefix (answer 2 of 07/12).
    # Without the account of the direction, the line goes on.
    suggestions, fake = _run(
        demo_world,
        [
            ("PRO LABORE SOCIO TESTE 1", -40_000),
            ("PIX ENVIADO SOCIO TESTE 01", -50_000),
            ("PIX RECEBIDO SOCIO TESTE 01", 60_000),
        ],
        partners=["SOCIO TESTE 01"],
        partner_accounts=PartnerAccounts(None, "4104"),
        second=True,
    )
    assert _goes_on(suggestions[0], -40_000, fake)
    assert _key(suggestions[1]) == ("4104", "regra", "alta")
    assert _goes_on(suggestions[2], 60_000, fake)


def test_cla04_c3_nome_parecido_nao_socio(demo_world):
    suggestions, fake = _run(
        demo_world,
        [
            ("PIX RECEBIDO ANA TESTEMUNHA LTDA", 10_000),
            ("PIX RECEBIDO ANA TESTEMUNHA", 20_000),
            ("PIX ENVIADO ANA TESTE", -30_000),
        ],
        partners=["ANA TESTE"],
        partner_accounts=PartnerAccounts("2301", "4104"),
    )
    assert _goes_on(suggestions[0], 10_000, fake)
    assert _goes_on(suggestions[1], 20_000, fake)
    assert _key(suggestions[2]) == ("4104", "regra", "alta")


# ---------------------------------------------------------------------------
# c4: own transfer
# ---------------------------------------------------------------------------


def test_cla04_c4_transferencia_propria(demo_world):
    suggestions, fake = _run(
        demo_world,
        [
            ('Pix enviado: "Cp :00000000-CLIENTE SINTETICO 1"', -10_000),
            ("TRANSFERENCIA ENTRE CONTAS", 20_000),
            ("TRANSF VALOR P/ CONTA DIF TITULAR", -30_000),
        ],
        rules={RuleKind.OWN_TRANSFER: "1199"},
        client_name=CLIENT,
    )
    assert _key(suggestions[0]) == ("1199", "regra", "alta")
    assert _key(suggestions[1]) == ("1199", "regra", "alta")
    assert _goes_on(suggestions[2], -30_000, fake)


# ---------------------------------------------------------------------------
# c5 to c7: rule by type of operation
# ---------------------------------------------------------------------------


def test_cla04_c5_pix_terceiro(demo_world):
    suggestions, fake = _run(
        demo_world,
        [
            ("PIX RECEBIDO NOME FICTICIO", 20_000),
            ("TED RECEBIDA NOME FICTICIO", 21_000),
            ("PIX ENVIADO NOME FICTICIO", -22_000),
        ],
        rules={RuleKind.INCOME: "3101"},
    )
    assert _key(suggestions[0]) == ("3101", "regra", "media")
    assert _key(suggestions[1]) == ("3101", "regra", "media")
    assert fake.sent == [-22_000]


def test_cla04_c6_historico_ganha(demo_world):
    suggestions, fake = _run(
        demo_world,
        [("PIX RECEBIDO NOME FICTICIO", 20_000)],
        rules={RuleKind.INCOME: "3101"},
        learned=[("PIX RECEBIDO NOME FICTICIO", "1103")],
    )
    assert _key(suggestions[0]) == ("1103", "historico", "alta")
    assert fake.sent == []


def test_cla04_c7_sem_conta_segue(demo_world):
    suggestions, fake = _run(
        demo_world, [("PIX RECEBIDO NOME FICTICIO", 20_000)]
    )
    assert _goes_on(suggestions[0], 20_000, fake)

    # D5: a partner or an own transfer without its account never becomes income.
    suggestions, fake = _run(
        demo_world,
        [
            ("PIX RECEBIDO SOCIO TESTE DA SILVA OLIVEIRA", 30_000),
            ("PIX RECEBIDO CP CLIENTE SINTETICO 1", 40_000),
        ],
        rules={RuleKind.INCOME: "3101"},
        partners=[PARTNER],
        client_name=CLIENT,
        second=True,
    )
    assert _goes_on(suggestions[0], 30_000, fake)
    assert _goes_on(suggestions[1], 40_000, fake)


# ---------------------------------------------------------------------------
# c8: order of the layers (plan 4.2)
# ---------------------------------------------------------------------------


def test_cla04_c8_ordem(demo_world):
    entries = [
        ("TARIFA PACOTE SERVICOS", -1_500),
        ("PIX RECEBIDO CIELO", 30_000),
        ("PIX RECEBIDO SOCIO TESTE DA SILVA OLIV", 40_000),
        ("TRANSFERENCIA ENTRE CONTAS", -50_000),
        ("CONTA ENERGIA", -6_000),
        ("PAGTO ALUGUEL SALA", -70_000),
        ("PIX RECEBIDO NOME FICTICIO", 20_000),
        ("BOLETO PAGO FORNECEDOR", -8_000),
        ("SAQUE AVULSO", -9_000),
    ]
    suggestions, fake = _run(
        demo_world,
        entries,
        rules={
            RuleKind.BANK_FEE: "4101",
            RuleKind.CARD_MACHINE: "1104",
            RuleKind.OWN_TRANSFER: "1199",
            RuleKind.INCOME: "3101",
        },
        partners=[PARTNER],
        partner_accounts=PartnerAccounts("2301", "4104"),
        client_name=CLIENT,
        learned=[("CONTA ENERGIA", "4103"), ("PAGTO ALUGUEL", "4102")],
        answers={-8_000: "4102"},
    )
    assert [_key(item) for item in suggestions] == [
        ("4101", "regra", "alta"),
        ("1104", "regra", "alta"),
        ("2301", "regra", "alta"),
        ("1199", "regra", "alta"),
        ("4103", "historico", "alta"),
        ("4102", "parecidas", "media"),
        ("3101", "regra", "media"),
        ("4102", "ia", "media"),
        (None, "nenhuma", "baixa"),
    ]
    assert fake.sent == [-9_000, -8_000]


# ---------------------------------------------------------------------------
# Second review (10/12): D8 and the limit of the truncation (D3)
# ---------------------------------------------------------------------------


def test_cla04_d8_maquininha_sem_conta_nao_vira_receita(demo_world):
    # D8: a card machine credit without its account takes the same path with or without
    # the rule `receita` (it mirrors D5).
    entries = [("PIX RECEBIDO CIELO", 30_000)]
    without_income, fake_without = _run(demo_world, entries)
    with_income, fake_with = _run(
        demo_world, entries, rules={RuleKind.INCOME: "3101"}, second=True
    )
    assert _key(with_income[0]) == _key(without_income[0])
    assert with_income[0].missing_rule_kind is RuleKind.CARD_MACHINE
    assert without_income[0].missing_rule_kind is RuleKind.CARD_MACHINE
    assert fake_with.sent == fake_without.sent == [30_000]


def test_cla04_d3_nome_de_duas_palavras_cortado_no_fim_nao_casa(demo_world):
    # D3: the truncation needs k >= 2 complete words before the cut, so a two-word name only
    # matches whole.
    suggestions, fake = _run(
        demo_world,
        [("PIX RECEBIDO ANA TES", 10_000), ("PIX RECEBIDO ANA TESTE", 20_000)],
        partners=["ANA TESTE"],
        partner_accounts=PartnerAccounts("2301", "4104"),
    )
    assert _goes_on(suggestions[0], 10_000, fake)
    assert _key(suggestions[1]) == ("2301", "regra", "alta")


def test_cla04_d3_corte_com_uma_letra_da_palavra_seguinte_casa(demo_world):
    # D3: the complete words may be followed by the beginning of the next one, even one letter.
    suggestions, fake = _run(
        demo_world,
        [("PIX RECEBIDO SOCIO TESTE DA SILVA O", 10_000)],
        partners=[PARTNER],
        partner_accounts=PartnerAccounts("2301", "4104"),
    )
    assert _key(suggestions[0]) == ("2301", "regra", "alta")
    assert fake.sent == []


def test_cla04_aviso_maquininha_sem_conta_no_quadro(demo_world):
    # Suggestion 1 of the second review: the board warns about the card machine without its
    # account, like the other keyword rules (REV-01, plan D7).
    from lastro.review.service import get_board

    _run(demo_world, [("PIX RECEBIDO CIELO", 30_000), ("CREDITO STONE", 31_000)])

    async def board():
        async with client_session(demo_world) as (session, firm_id, client_id):
            return await get_board(session, firm_id, client_id, DECEMBER)

    notices = asyncio.run(board()).notices
    assert (
        "Falta indicar a conta de vendas na maquininha de cartão deste cliente: "
        "2 movimentações seguiram para as outras camadas."
    ) in notices
