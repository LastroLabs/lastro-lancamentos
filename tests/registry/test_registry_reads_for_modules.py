import asyncio
from uuid import UUID

from sqlalchemy import text

from lastro.core.db import Database, use_firm


def test_cla01_plano_atual_e_socios_sem_membership(demo_world):
    asyncio.run(_check_registry_reads(demo_world))


async def _check_registry_reads(demo_world):
    from lastro.registry.service import list_ledger_accounts, partner_names

    firm_id = demo_world.firm_id("ESC-1")
    other_firm_id = demo_world.firm_id("ESC-2")
    client_id = demo_world.client_id("EMP-1")
    database = Database(demo_world.settings.database_url)

    try:
        async with database.sessionmaker() as session:
            await use_firm(session, UUID(firm_id))
            accounts = await list_ledger_accounts(session, firm_id, client_id)
            assert len(accounts) == 23
            assert sum(account.kind == "A" for account in accounts) == 13
            assert {account.kind for account in accounts} == {"A", "S"}
            codes = [account.classification for account in accounts]
            assert codes == sorted(codes)
            assert all(code.isdecimal() for code in codes)
            account = next(
                account for account in accounts if account.classification == "2102"
            )
            assert account.name == "Impostos a recolher"
            assert account.account_id == demo_world.ledger_account_id("EMP-1", "2102")
            assert account.parent_classification == "21"
            assert account.reduced_code is not None
            assert account.reduced_code.isdecimal()
            assert await partner_names(session, firm_id, client_id) == [
                "SOCIO TESTE 01",
                "SOCIO TESTE 02",
            ]

        async with database.sessionmaker() as session:
            await use_firm(session, UUID(other_firm_id))
            assert await list_ledger_accounts(session, other_firm_id, client_id) == []
            assert await partner_names(session, other_firm_id, client_id) == []
            assert await list_ledger_accounts(session, firm_id, client_id) == []
            assert await partner_names(session, firm_id, client_id) == []

        async with database.sessionmaker() as session:
            await use_firm(session, UUID(firm_id))
            await session.execute(
                text("""
                    UPDATE cliente
                    SET plano_atual_id = NULL,
                        conta_transitoria_id = NULL,
                        conta_entrada_socio_id = NULL,
                        conta_saida_socio_id = NULL
                    WHERE escritorio_id = :firm_id AND id = :client_id
                    """),
                {"firm_id": UUID(firm_id), "client_id": UUID(client_id)},
            )
            assert await list_ledger_accounts(session, firm_id, client_id) == []
    finally:
        await database.dispose()


def test_cla01_leituras_ignoram_ids_de_tipo_errado():
    """Revisão do PR #137: as leituras do `registry` tratam ids como `current_suggestions`.

    Um id que não é texto (None, número) não derruba a leitura: a resposta é vazia e nada é
    travado, sem tocar no banco.
    """
    from lastro.registry.service import (
        get_rule_accounts,
        list_ledger_accounts,
        lock_client,
        partner_names,
    )

    valid = "00000000-0000-4000-8000-000000000001"

    async def run():
        results = []
        for bad in (None, 123):
            for firm_id, client_id in ((bad, valid), (valid, bad)):
                results.append(await list_ledger_accounts(None, firm_id, client_id))
                results.append(await partner_names(None, firm_id, client_id))
                results.append(await get_rule_accounts(None, firm_id, client_id))
                results.append(await lock_client(None, firm_id, client_id))
        return results

    assert asyncio.run(run()) == [[], [], {}, None] * 4
