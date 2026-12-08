"""CAD-09 c10: the review warns that an account is missing for every rule type (RF-CLA-10).

Today the keyword layer only recognizes tax, bank fee, IOF and investment; the other types come
with the CLA-04. So the suggestions "recognized without account" are written straight into the
database, as the layer will write them, and the board of the month is read by the route.
Only invented descriptions.
"""

from datetime import UTC, datetime

from nuc06_support import DECEMBER, seed_statement, superuser

from lastro.api.app import create_app
from lastro.api.routes import get_clock

NOW = datetime(2026, 12, 7, 10, tzinfo=UTC)
PREFIX = "Falta indicar a conta de "
TAX = "Falta indicar a conta de imposto deste cliente: 1 movimentação seguiu para as outras camadas."
CARD = (
    "Falta indicar a conta de vendas na maquininha de cartão deste cliente: "
    "2 movimentações seguiram para as outras camadas."
)
TRANSFER = (
    "Falta indicar a conta de transferência entre contas da empresa deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
INCOME = (
    "Falta indicar a conta de vendas e recebimentos de clientes deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
EXPENSE = (
    "Falta indicar a conta de despesas gerais deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
LOAN = (
    "Falta indicar a conta de empréstimos e financiamentos deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
BANK_FEE_ONE = (
    "Falta indicar a conta de tarifa bancária deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
BANK_FEE_TWO = (
    "Falta indicar a conta de tarifa bancária deste cliente: "
    "2 movimentações seguiram para as outras camadas."
)
IOF = (
    "Falta indicar a conta de IOF deste cliente: "
    "1 movimentação seguiu para as outras camadas."
)
INVESTMENT_TWO = (
    "Falta indicar a conta de aplicação deste cliente: "
    "2 movimentações seguiram para as outras camadas."
)
LINES = [
    ("PAGTO SINTETICO UM", -1100),
    ("CREDITO SINTETICO DOIS", 2200),
    ("CREDITO SINTETICO TRES", 3300),
    ("TRANSF SINTETICA QUATRO", -4400),
    ("RECEBIMENTO SINTETICO CINCO", 5500),
    ("PAGAMENTO SINTETICO SEIS", -6600),
    ("EMPRESTIMO SINTETICO SETE", 7700),
]


def _without_account(world, transaction_id, kind):
    with superuser(world) as db:
        db.execute(
            "INSERT INTO sugestao (escritorio_id, cliente_id, movimentacao_id, conta_codigo,"
            " origem, confianca, tipo_regra_sem_conta, atual, criada_em)"
            " VALUES (%s, %s, %s, NULL, 'nenhuma', 'baixa', %s, true, %s)",
            (world.firm_id("ESC-1"), world.client_id("EMP-1"), transaction_id, kind, NOW),
        )


def _notices(world):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    with world.client_as("contador_a", app) as member:
        response = member.get(
            f"/api/v1/clients/{world.client_id('EMP-1')}/review?period=12/2026"
        )
    assert response.status_code == 200, response.text
    return [notice for notice in response.json()["notices"] if notice.startswith(PREFIX)]


def test_cad09_c10_aviso_conta_faltando(demo_world):
    world = demo_world
    _, _, transactions = seed_statement(world, LINES, month=DECEMBER)
    ids = [transaction_id for transaction_id, _, _ in transactions]
    assert len(set(ids)) == len(LINES)

    # The four old types keep their notice, with the same text and order.
    _without_account(world, ids[0], "imposto")
    assert _notices(world) == [TAX]

    # Two card machine lines and one transfer: plural and singular, in the order of the types.
    _without_account(world, ids[1], "maquininha")
    _without_account(world, ids[2], "maquininha")
    _without_account(world, ids[3], "transferencia")
    assert _notices(world) == [TAX, CARD, TRANSFER]

    # The other three new types are warned about too.
    _without_account(world, ids[4], "receita")
    _without_account(world, ids[5], "despesa")
    _without_account(world, ids[6], "emprestimo")
    assert _notices(world) == [TAX, CARD, TRANSFER, INCOME, EXPENSE, LOAN]


def test_cad09_c10_avisos_antigos_nao_mudam(demo_world):
    """Bank fee, IOF and investment keep their text, singular and plural, in the order of the types."""
    world = demo_world
    lines = [
        ("TARIFA SINTETICA UM", -100),
        ("TARIFA SINTETICA DOIS", -200),
        ("IOF SINTETICO TRES", -300),
        ("APLICACAO SINTETICA QUATRO", -400),
        ("APLICACAO SINTETICA CINCO", -500),
        ("IMPOSTO SINTETICO SEIS", -600),
    ]
    _, _, transactions = seed_statement(world, lines, month=DECEMBER)
    ids = [transaction_id for transaction_id, _, _ in transactions]
    assert len(set(ids)) == len(lines)

    _without_account(world, ids[0], "tarifa_bancaria")
    assert _notices(world) == [BANK_FEE_ONE]

    _without_account(world, ids[1], "tarifa_bancaria")
    _without_account(world, ids[2], "iof")
    _without_account(world, ids[3], "aplicacao")
    _without_account(world, ids[4], "aplicacao")
    _without_account(world, ids[5], "imposto")
    assert _notices(world) == [TAX, BANK_FEE_TWO, IOF, INVESTMENT_TWO]
