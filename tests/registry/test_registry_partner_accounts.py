"""NUC-06: classification context, partner accounts and a rule account that left the chart.

c4 (context), c5 (partner accounts), c8 (rule whose account left the chart). Synthetic
registry of `fixtures/cadastro.json` (EMP-1, `SOCIO TESTE 01/02`). Plan: D4, D5, section 5.
"""

import asyncio

import pytest
from nuc06_support import (
    NOW,
    client_session,
    publish_chart,
    remove_chart,
    seed_statement,
    set_transitory,
)

from lastro.registry.contracts import RuleKind

GROUP_MESSAGE = "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."
NO_CHART_MESSAGE = (
    "Carregue o plano de contas do cliente antes de indicar as contas dos sócios."
)


def _is_empty(context):
    return (
        not context.accounts
        and not context.rule_accounts
        and not context.partners
        and context.partner_accounts.inflow_code is None
        and context.partner_accounts.outflow_code is None
        and context.transitory_code is None
        and context.client_name == ""
        and not context.bank_accounts
    )


# ---------------------------------------------------------------------------
# c4


def test_nuc06_c4_contexto(demo_world):
    from lastro.registry.contracts import ClassificationContext, PartnerAccounts
    from lastro.registry.service import (
        classification_context,
        get_rule_accounts,
        list_ledger_accounts,
    )

    set_transitory(demo_world, "9999")

    async def run():
        async with client_session(demo_world) as scope:
            return (
                await classification_context(*scope),
                await list_ledger_accounts(*scope),
                await get_rule_accounts(*scope),
                await classification_context(scope[0], scope[1], "abc"),
            )

    context, accounts, rules, malformed = asyncio.run(run())

    assert isinstance(context, ClassificationContext)
    assert context.transitory_code == "9999"
    assert tuple(context.partners) == ("SOCIO TESTE 01", "SOCIO TESTE 02")
    assert context.partner_accounts == PartnerAccounts(None, None)
    assert context.client_name == "CLIENTE SINTETICO 1"
    assert list(context.accounts) == accounts
    assert dict(context.rule_accounts) == rules
    assert "Conta movimento" in {account.nickname for account in context.bank_accounts}
    assert _is_empty(malformed)  # D4: a malformed id reads nothing

    async def other_firm():
        # ESC-2 asking for EMP-1 (row-level security): nothing of the other firm.
        async with client_session(demo_world, firm="ESC-2") as (session, firm_id, _):
            return await classification_context(
                session, firm_id, demo_world.client_id("EMP-1")
            )

    assert _is_empty(asyncio.run(other_firm()))


# ---------------------------------------------------------------------------
# c5


def test_nuc06_c5_contas_socio(demo_world):
    from lastro.registry.contracts import InvalidRuleAccountError, PartnerAccounts
    from lastro.registry.service import get_partner_accounts, set_partner_account

    member = demo_world.member_id("contador_a")

    async def run():
        async with client_session(demo_world) as scope:
            assert await get_partner_accounts(*scope) == PartnerAccounts(None, None)
            account = await set_partner_account(*scope, "saida", "4104", member, NOW)
            assert account.classification == "4104"
            for code, message in (
                ("41", GROUP_MESSAGE),
                ("7777", "A conta 7777 não está no plano do cliente."),
            ):
                with pytest.raises(InvalidRuleAccountError) as caught:
                    await set_partner_account(*scope, "entrada", code, member, NOW)
                assert str(caught.value) == message
            with pytest.raises(ValueError):
                await set_partner_account(*scope, "lado", "4104", member, NOW)

        # A new session reads what was committed; the refusals changed nothing.
        async with client_session(demo_world) as scope:
            assert await get_partner_accounts(*scope) == PartnerAccounts(None, "4104")
            await set_partner_account(*scope, "entrada", "1103", None, NOW)
            assert await get_partner_accounts(*scope) == PartnerAccounts("1103", "4104")

        remove_chart(demo_world, "EMP-2")
        async with client_session(demo_world, client="EMP-2") as scope:
            with pytest.raises(InvalidRuleAccountError) as caught:
                await set_partner_account(*scope, "saida", "4104", member, NOW)
            assert str(caught.value) == NO_CHART_MESSAGE
            assert await get_partner_accounts(*scope) == PartnerAccounts(None, None)

    asyncio.run(run())


# ---------------------------------------------------------------------------
# c8


def test_nuc06_c8_regra_saiu_plano(demo_world):
    from lastro.classification.contracts import TransactionToClassify
    from lastro.classification.service import classify_transactions
    from lastro.registry.service import (
        classification_context,
        get_configured_rule_codes,
        set_rule_account,
    )

    _, _, lines = seed_statement(demo_world, [("TARIFA PACOTE SERVICOS", -1_500)])
    new_chart = [
        ("4", "Despesas", "S"),
        ("41", "Despesas operacionais", "S"),
        ("4102", "Aluguel", "A"),
        ("9", "Transitoria", "S"),
        ("9999", "Transitoria", "A"),
    ]

    async def run():
        async with client_session(demo_world) as scope:
            await set_rule_account(*scope, RuleKind.BANK_FEE, "4101", None, NOW)
            before = await classification_context(*scope)
            await publish_chart(scope, 2, demo_world.member_id("contador_a"), new_chart)
            after = await classification_context(*scope)
            configured = await get_configured_rule_codes(*scope)
            outcome = await classify_transactions(
                *scope,
                [TransactionToClassify(*line) for line in lines],
                after.accounts,
                after.rule_accounts,
                after.partners,
                None,
                NOW,
                partner_accounts=after.partner_accounts,
                transitory_code=after.transitory_code,
                client_name=after.client_name,
            )
            return before, after, configured, outcome

    before, after, configured, outcome = asyncio.run(run())

    assert before.rule_accounts == {RuleKind.BANK_FEE: "4101"}
    assert RuleKind.BANK_FEE not in after.rule_accounts
    assert "4101" not in {account.classification for account in after.accounts}
    # The saved code is kept (not remapped), so CAD-09 can say it left the chart.
    assert configured == {RuleKind.BANK_FEE: "4101"}
    [suggestion] = outcome.suggestions
    assert suggestion.account_code is None
    assert str(suggestion.source) == "nenhuma"
    assert suggestion.missing_rule_kind is RuleKind.BANK_FEE
