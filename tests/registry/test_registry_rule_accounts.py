import asyncio
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from lastro.core.db import Database, use_firm
from lastro.registry.contracts import RuleKind


NOW = datetime(2026, 12, 2, tzinfo=UTC)
GROUP_MESSAGE = "A conta 21 é um grupo. Escolha uma conta analítica do plano do cliente."


@asynccontextmanager
async def _client_session(world, firm="ESC-1", client="EMP-1"):
    database = Database(world.settings.database_url)
    firm_id, client_id = world.firm_id(firm), world.client_id(client)
    try:
        async with database.sessionmaker() as session:
            await use_firm(session, UUID(firm_id))
            yield session, firm_id, client_id
    finally:
        await database.dispose()


def test_cad08_gravar_trocar_e_ler_por_tipo(demo_world):
    async def run():
        from lastro.registry.service import get_rule_accounts, set_rule_account

        async with _client_session(demo_world) as scope:
            for kind, code in (
                (RuleKind.BANK_FEE, "4101"),
                (RuleKind.TAX, "2102"),
                (RuleKind.TAX, "2101"),
            ):
                account = await set_rule_account(*scope, kind, code, None, NOW)
                assert account.classification == code
        async with _client_session(demo_world) as scope:
            assert await get_rule_accounts(*scope) == {
                RuleKind.BANK_FEE: "4101", RuleKind.TAX: "2101",
            }
            session, _, client_id = scope
            rows = await session.execute(
                text("SELECT tipo, conta_codigo FROM conta_regra_cliente WHERE cliente_id = :id"),
                {"id": UUID(client_id)},
            )
            assert sorted(map(tuple, rows)) == [("imposto", "2101"), ("tarifa_bancaria", "4101")]
        async with _client_session(demo_world, firm="ESC-2") as scope:
            assert await get_rule_accounts(*scope) == {}

    asyncio.run(run())


async def _publish_chart(scope, version, member, *, include_fee):
    session, firm_id, client_id = scope
    params = {
        "firm": UUID(firm_id),
        "client": UUID(client_id),
        "chart": uuid4(),
        "version": version,
        "member": UUID(member),
        "now": NOW,
    }
    await session.execute(
        text("""
            UPDATE plano_contas SET situacao = 'substituido'
            WHERE escritorio_id = :firm AND cliente_id = :client AND situacao = 'publicado'
        """),
        params,
    )
    await session.execute(
        text("""
            INSERT INTO plano_contas (
                escritorio_id, cliente_id, id, versao, importado_por,
                importado_em, publicado_em, situacao
            )
            VALUES (:firm, :client, :chart, :version, :member, :now, :now, 'publicado')
        """),
        params,
    )
    accounts = [("4", "Despesas", "S"), ("41", "Despesas operacionais", "S")]
    accounts.append(("4101", "Tarifas", "A") if include_fee else ("4102", "Aluguel", "A"))
    parent_id = None
    for code, name, kind in accounts:
        account_id = uuid4()
        await session.execute(
            text("""
                INSERT INTO conta_contabil (
                    escritorio_id, cliente_id, id, plano_id, codigo, nome, tipo, pai_id
                )
                VALUES (:firm, :client, :id, :chart, :code, :name, :kind, :parent)
            """),
            {
                **params, "id": account_id, "code": code, "name": name,
                "kind": kind, "parent": parent_id,
            },
        )
        parent_id = account_id
    await session.execute(
        text("""
            UPDATE cliente
            SET plano_atual_id = :chart, conta_transitoria_id = NULL,
                conta_entrada_socio_id = NULL, conta_saida_socio_id = NULL
            WHERE escritorio_id = :firm AND id = :client
        """),
        params,
    )
    await session.commit()


def test_cad08_so_analitica_do_plano_atual_sem_remapear(demo_world):
    async def run():
        from lastro.registry.contracts import InvalidRuleAccountError
        from lastro.registry.service import get_rule_accounts, set_rule_account

        async with _client_session(demo_world) as scope:
            for code, message in (
                ("21", GROUP_MESSAGE),
                ("7777", "A conta 7777 não está no plano do cliente."),
            ):
                with pytest.raises(InvalidRuleAccountError) as caught:
                    await set_rule_account(*scope, RuleKind.TAX, code, None, NOW)
                assert str(caught.value) == message
            await set_rule_account(*scope, RuleKind.BANK_FEE, "4101", None, NOW)
            member = demo_world.member_id("contador_a")
            await _publish_chart(scope, 2, member, include_fee=False)
            assert await get_rule_accounts(*scope) == {}
            await _publish_chart(scope, 3, member, include_fee=True)
            assert await get_rule_accounts(*scope) == {RuleKind.BANK_FEE: "4101"}

        async with _client_session(demo_world, client="EMP-2") as scope:
            session, _, client_id = scope
            await session.execute(
                text("""
                    UPDATE cliente
                    SET plano_atual_id = NULL, conta_transitoria_id = NULL,
                        conta_entrada_socio_id = NULL, conta_saida_socio_id = NULL
                    WHERE id = :id
                """),
                {"id": UUID(client_id)},
            )
            await session.commit()
            with pytest.raises(InvalidRuleAccountError) as caught:
                await set_rule_account(*scope, RuleKind.TAX, "2102", None, NOW)
            assert str(caught.value) == (
                "Carregue o plano de contas do cliente antes de indicar as contas das regras."
            )

    asyncio.run(run())


def test_cad08_comando_grava_e_responde_em_portugues(demo_world):
    expected = (
        ("EMP-1", "2102", 0, "Conta das regras de imposto do cliente: 2102 Impostos a recolher."),
        ("EMP-1", "21", 1, GROUP_MESSAGE),
        ("EMP-9", "2102", 1, "Cliente não encontrado neste escritório."),
    )
    for client, code, returncode, message in expected:
        result = subprocess.run(
            [
                sys.executable, "-m", "lastro.registry.rule_accounts",
                "--escritorio-id", demo_world.firm_id("ESC-1"),
                "--cliente-id", demo_world.client_id(client),
                "--tipo", "imposto", "--conta", code,
            ],
            env={**os.environ, "DATABASE_URL": demo_world.settings.database_url},
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )
        assert result.returncode == returncode, result.stderr
        assert message in (result.stdout + result.stderr).splitlines()

    async def check_saved():
        async with _client_session(demo_world) as scope:
            session, _, client_id = scope
            saved = await session.execute(
                text("""
                    SELECT conta_codigo FROM conta_regra_cliente
                    WHERE cliente_id = :id AND tipo = 'imposto'
                """),
                {"id": UUID(client_id)},
            )
            assert saved.scalar_one() == "2102"

    asyncio.run(check_saved())
