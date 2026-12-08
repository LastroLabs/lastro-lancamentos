import asyncio
import json
import re
from collections import Counter
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from lastro.ai.contracts import InvalidLLMResponseError, NameProtectionLevel
from lastro.core.db import Database, use_firm
from lastro.registry.contracts import RuleKind
from lastro.registry.service import list_ledger_accounts, partner_names


def test_cla01_tipo_por_palavra_inteira_das_e_precedencia():
    from lastro.classification.rules import match_rule_kind, normalize_pattern
    from lastro.registry.contracts import RuleKind

    cases = (
        ("PIX RECEBIDO MARIA DAS DORES TESTE", None),
        ("PAGTO DAS SIMPLES", RuleKind.TAX),
        ("TARIFA IOF", RuleKind.IOF),
        ("PAGTO DARF IMPOSTOS", RuleKind.TAX),
        ("TAR PACOTE", RuleKind.BANK_FEE),
        ("PIX TARDE", None),
        ("RESGATE APLICACAO CDB", RuleKind.INVESTMENT),
    )
    for description, expected_kind in cases:
        assert match_rule_kind(description) is expected_kind, description

    assert normalize_pattern("Pagto Aluguel - Out/2026") == "PAGTO ALUGUEL OUT"


NOW = datetime(2026, 12, 2, tzinfo=UTC)
RULE_ACCOUNTS = {RuleKind.BANK_FEE: "4101", RuleKind.TAX: "2102"}
RULE_DESCRIPTIONS = {
    "TARIFA PACOTE SERVICOS": RuleKind.BANK_FEE,
    "PAGTO DARF IMPOSTOS": RuleKind.TAX,
}


class FakeAI:
    def __init__(self, answers=None, error=None):
        self.requests = []
        self.answers = answers or {}
        self.error = error

    def suggest(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return [self.answers.get(entry.description) for entry in request.entries]


@asynccontextmanager
async def _client_session(world, client="EMP-1"):
    database = Database(world.settings.database_url)
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id(client)
    try:
        async with database.sessionmaker() as session:
            await use_firm(session, UUID(firm_id))
            yield session, firm_id, client_id
    finally:
        await database.dispose()


def _seed_statement(world, entries, client="EMP-1"):
    import psycopg

    firm_id, client_id = world.firm_id("ESC-1"), world.client_id(client)
    bank_id = world.bank_account_id(client, "Conta movimento")
    member_id = world.member_id("contador_a" if client == "EMP-1" else "contador_b")
    month = date(2026, 12, 1)
    period_id, upload_id, statement_id = uuid4(), uuid4(), uuid4()
    data = b"SYNTHETIC CLA-01"
    scope = (firm_id, client_id)
    with psycopg.connect(**world.database.conninfo("postgres")) as db:
        db.execute(
            "INSERT INTO competencia (escritorio_id, cliente_id, id, mes)"
            " VALUES (%s, %s, %s, %s)",
            (*scope, period_id, month),
        )
        db.execute(
            "INSERT INTO envio (escritorio_id, cliente_id, id, competencia_id,"
            " conta_bancaria_id, origem, enviado_por, nome_arquivo, tamanho_bytes,"
            " sha256, conteudo, recebido_em)"
            " VALUES (%s, %s, %s, %s, %s, 'contador', %s, 'cla-01.ofx', %s, %s, %s, %s)",
            (*scope, upload_id, period_id, bank_id, member_id, len(data), sha256(data).hexdigest(), data, NOW),
        )
        db.execute(
            "INSERT INTO extrato (escritorio_id, cliente_id, id, envio_id,"
            " conta_bancaria_id, competencia_id, mes, soma_centavos, criado_em)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (*scope, statement_id, upload_id, bank_id, period_id, month,
             sum(amount for _, amount in entries), NOW),
        )
        transactions = []
        for index, (description, amount) in enumerate(entries, start=1):
            transaction_id = uuid4()
            db.execute(
                "INSERT INTO movimentacao (escritorio_id, cliente_id, id,"
                " extrato_id, conta_bancaria_id, ordem, data, valor_centavos, descricao)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (*scope, transaction_id, statement_id, bank_id, index, month, amount, description),
            )
            transactions.append((str(transaction_id), description, amount))
    return transactions


@pytest.fixture
def statement(demo_world, synthetic_fixtures_dir):
    entries = json.loads(
        (synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json").read_text(encoding="utf-8")
    )["movimentacoes"]
    return _seed_statement(
        demo_world, [(entry["descricao"], entry["valor_centavos"]) for entry in entries]
    )


async def _classify(scope, transactions, fake, rules=None, now=NOW):
    from lastro.classification.contracts import TransactionToClassify
    from lastro.classification.service import classify_transactions

    session, firm_id, client_id = scope
    return await classify_transactions(
        session, firm_id, client_id,
        [TransactionToClassify(*transaction) for transaction in transactions],
        await list_ledger_accounts(session, firm_id, client_id),
        rules if rules is not None else RULE_ACCOUNTS,
        await partner_names(session, firm_id, client_id),
        fake, now, level=NameProtectionLevel.STRICT,
    )


def _key(suggestion):
    return suggestion.account_code, suggestion.source, suggestion.confidence


def test_cla01_palavra_chave_com_conta_resolve_alta(demo_world, statement):
    async def run():
        async with _client_session(demo_world) as scope:
            outcome = await _classify(scope, statement, FakeAI())
            descriptions = {tx_id: description for tx_id, description, _ in statement}
            rules = [item for item in outcome.suggestions if item.source == "regra"]
            assert Counter(item.account_code for item in rules) == {"4101": 6, "2102": 7}
            for item in rules:
                assert _key(item) == (
                    RULE_ACCOUNTS[RULE_DESCRIPTIONS[descriptions[item.transaction_id]]],
                    "regra", "alta",
                )

    asyncio.run(run())


def test_cla01_tipo_sem_conta_passa_adiante_marcado(demo_world, statement):
    async def run():
        fake = FakeAI()
        async with _client_session(demo_world) as scope:
            outcome = await _classify(scope, statement, fake, rules={})
            session, _, client_id = scope
            descriptions = {tx_id: description for tx_id, description, _ in statement}
            assert all(item.source != "regra" for item in outcome.suggestions)
            marked = {
                item.transaction_id: item.missing_rule_kind
                for item in outcome.suggestions if item.missing_rule_kind is not None
            }
            assert len(marked) == 13
            assert marked == {
                tx_id: RULE_DESCRIPTIONS[desc]
                for tx_id, desc in descriptions.items() if desc in RULE_DESCRIPTIONS
            }
            rows = await session.execute(
                text("""
                    SELECT movimentacao_id, tipo_regra_sem_conta
                    FROM sugestao
                    WHERE cliente_id = :id AND atual AND tipo_regra_sem_conta IS NOT NULL
                """),
                {"id": UUID(client_id)},
            )
            assert {str(tx_id): kind for tx_id, kind in rows} == marked
            assert len(fake.requests) == 1
            assert Counter(entry.description for entry in fake.requests[0].entries)[
                "TARIFA PACOTE SERVICOS"
            ] == 6
            assert Counter(entry.description for entry in fake.requests[0].entries)[
                "PAGTO DARF IMPOSTOS"
            ] == 7

    asyncio.run(run())


def test_cla01_historico_antes_da_ia_ignorando_digitos(demo_world):
    transactions = _seed_statement(demo_world, [("BOLETO PAGO FORNECEDOR 37", -500)])

    async def run():
        from lastro.classification.service import learn

        fake = FakeAI()
        async with _client_session(demo_world) as scope:
            session, _, _ = scope
            await learn(*scope, "BOLETO PAGO FORNECEDOR 22", "2101",
                        demo_world.member_id("contador_a"), "aceite", NOW)
            await session.commit()
            outcome = await _classify(scope, transactions, fake)
            assert [_key(item) for item in outcome.suggestions] == [("2101", "historico", "alta")]
            assert fake.requests == []

    asyncio.run(run())


def test_cla01_ia_recebe_so_o_resto_analiticas_anonimizado(demo_world, statement):
    async def run():
        fake = FakeAI()
        async with _client_session(demo_world) as scope:
            session, firm_id, client_id = scope
            outcome = await _classify(scope, statement, fake)
            assert outcome.sent_to_ai == 17
            assert len(fake.requests) == 1
            request = fake.requests[0]
            assert len(request.entries) == 17
            # CLA-03 (R16): the transitory account (9999) is no longer sent to the AI.
            assert len(request.accounts) == 12
            assert {account.code for account in request.accounts} == {
                account.classification
                for account in await list_ledger_accounts(session, firm_id, client_id)
                if account.kind == "A" and account.classification != "9999"
            }
            descriptions = {entry.description for entry in request.entries}
            assert "TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]" in descriptions
            assert "PAGTO ALUGUEL" in descriptions
            payload = json.dumps(asdict(request), ensure_ascii=False)
            for forbidden in (firm_id, client_id, "firm_id", "client_id",
                              "SOCIO TESTE 01", "SOCIO TESTE 02"):
                assert forbidden not in payload
            ted = next(desc for _, desc, _ in statement if desc.startswith("TED ENVIADA"))
            assert all(token not in payload for token in re.findall(r"\d[\d./-]+\d", ted))

    asyncio.run(run())


def test_cla01_resposta_da_ia_vira_media_ou_nao_sei(demo_world):
    transactions = _seed_statement(demo_world, [
        ("CONTA ENERGIA", -100), ("PAGTO ALUGUEL", -200), ("FOLHA PAGAMENTO", -300),
    ])

    async def run():
        fake = FakeAI({"CONTA ENERGIA": "4103", "PAGTO ALUGUEL": "41", "FOLHA PAGAMENTO": "7777"})
        async with _client_session(demo_world) as scope:
            outcome = await _classify(scope, transactions, fake)
            assert [_key(item) for item in outcome.suggestions] == [
                ("4103", "ia", "media"), (None, "nenhuma", "baixa"), (None, "nenhuma", "baixa"),
            ]

    asyncio.run(run())


def test_cla01_falha_ou_ia_desligada_nao_derruba(demo_world, statement):
    async def run():
        async with _client_session(demo_world) as scope:
            session, _, client_id = scope
            for fake in (FakeAI(error=InvalidLLMResponseError(17, 0)),
                         FakeAI(error=RuntimeError("TEST")), None):
                outcome = await _classify(scope, statement, fake)
                assert outcome.ai_enabled is (fake is not None)
                assert outcome.ai_failed is (fake is not None)
                if fake is None:
                    assert outcome.sent_to_ai == 0
                assert Counter((item.source, item.account_code is None) for item in outcome.suggestions) == {
                    ("regra", False): 13, ("nenhuma", True): 17,
                }
                rows = await session.execute(
                    text("SELECT origem, conta_codigo FROM sugestao WHERE cliente_id = :id AND atual"),
                    {"id": UUID(client_id)},
                )
                assert Counter((origin, code is None) for origin, code in rows) == {
                    ("regra", False): 13, ("nenhuma", True): 17,
                }

    asyncio.run(run())


def test_cla01_aprendizado_por_cliente_correcao_substitui(demo_world):
    transactions = _seed_statement(demo_world, [("PAGTO ALUGUEL", -500)], client="EMP-2")

    async def run():
        from lastro.classification.service import learn

        member_id = demo_world.member_id("contador_a")
        async with _client_session(demo_world) as scope:
            await learn(*scope, "PAGTO ALUGUEL", "4102", member_id, "aceite", NOW)
            await scope[0].commit()
        async with _client_session(demo_world, "EMP-2") as scope:
            result = await _classify(scope, transactions, None)
            assert [_key(item) for item in result.suggestions] == [(None, "nenhuma", "baixa")]
        async with _client_session(demo_world) as scope:
            await learn(*scope, "PAGTO ALUGUEL", "4103", member_id, "correcao", NOW)
            await learn(*scope, "12345", "4103", member_id, "aceite", NOW)
            await scope[0].commit()
            rows = await scope[0].execute(
                text("SELECT padrao, conta_codigo, ativa FROM regra_historico WHERE cliente_id = :id"),
                {"id": UUID(scope[2])},
            )
            assert sorted(map(tuple, rows)) == [
                ("PAGTO ALUGUEL", "4102", False), ("PAGTO ALUGUEL", "4103", True),
            ]

    asyncio.run(run())


def test_cla01_reclassificar_uma_sugestao_atual(demo_world):
    transactions = _seed_statement(demo_world, [("PAGTO DARF IMPOSTOS", -500)])
    tx_id = transactions[0][0]

    async def run():
        from lastro.classification.service import current_suggestions

        async with _client_session(demo_world) as scope:
            first = await _classify(scope, transactions, None)
            await _classify(
                scope, transactions, None, rules={RuleKind.TAX: "2101"},
                now=NOW + timedelta(seconds=1),
            )
            assert [_key(item) for item in first.suggestions] == [("2102", "regra", "alta")]
            rows = await scope[0].execute(
                text("SELECT conta_codigo, atual FROM sugestao WHERE movimentacao_id = :id"),
                {"id": UUID(tx_id)},
            )
            assert sorted(map(tuple, rows)) == [("2101", True), ("2102", False)]
            current = await current_suggestions(*scope, [tx_id])
            assert list(current) == [tx_id]
            assert _key(current[tx_id]) == ("2101", "regra", "alta")

    asyncio.run(run())
