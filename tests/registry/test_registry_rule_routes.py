"""CAD-09 c1 to c5: the routes that read and set the accounts of the rules and of the partners.

Synthetic world of `demo_world` (ESC-1, EMP-1 of `contador_a`, EMP-2 of `contador_b`; the
chart of the client has 4101 "Despesas bancárias", 4102, 4103, 4104, 1101 to 1103 and the
groups 41 and 11). Only invented data; no network.
"""

import asyncio
from datetime import UTC, datetime

from nuc06_support import client_session, superuser

from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.registry.contracts import RuleKind
from lastro.registry.service import (
    get_partner_accounts,
    get_rule_accounts,
    set_rule_account,
)

NOW = datetime(2026, 12, 7, 10, tzinfo=UTC)
NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
NO_ACCESS = "Você não tem acesso a este cliente."
INVALID_TITLE = "Dados inválidos"
GROUP_MESSAGE = "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."
MISSING_MESSAGE = "A conta 7777 não está no plano do cliente."
KINDS = [kind.value for kind in RuleKind]


def _app(world):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: NOW
    return app


def _base(world, client="EMP-1"):
    return f"/api/v1/clients/{world.client_id(client)}"


def _rule_accounts(world):
    async def run():
        async with client_session(world) as (session, firm_id, client_id):
            return await get_rule_accounts(session, firm_id, client_id)

    return asyncio.run(run())


def _partner_accounts(world):
    async def run():
        async with client_session(world) as (session, firm_id, client_id):
            return await get_partner_accounts(session, firm_id, client_id)

    return asyncio.run(run())


def _configure(world, kind, code):
    async def run():
        async with client_session(world) as (session, firm_id, client_id):
            await set_rule_account(session, firm_id, client_id, kind, code, None, NOW)

    asyncio.run(run())


def _put(world, path, code, handle="contador_a"):
    with world.client_as(handle, _app(world)) as member:
        return member.put(f"{_base(world)}{path}", json={"account_code": code})


def _get(world, handle="contador_a"):
    with world.client_as(handle, _app(world)) as member:
        return member.get(f"{_base(world)}/rule-accounts")


def test_cad09_c1_ler(demo_world):
    _configure(demo_world, RuleKind.BANK_FEE, "4101")

    response = _get(demo_world)

    assert response.status_code == 200, response.text
    body = response.json()
    assert [rule["kind"] for rule in body["rules"]] == KINDS
    assert len(body["rules"]) == 9
    by_kind = {rule["kind"]: rule for rule in body["rules"]}
    assert by_kind["tarifa_bancaria"] == {
        "kind": "tarifa_bancaria",
        "account_code": "4101",
        "account_name": "Despesas bancárias",
        "missing_code": None,
    }
    for kind in KINDS:
        if kind != "tarifa_bancaria":
            assert by_kind[kind] == {
                "kind": kind,
                "account_code": None,
                "account_name": None,
                "missing_code": None,
            }
    assert body["partner_accounts"] == {"inflow": None, "outflow": None}

    # A code that is no longer in the current chart is shown as such, not hidden (D4).
    with superuser(demo_world) as db:
        db.execute(
            "INSERT INTO conta_regra_cliente (escritorio_id, cliente_id, tipo, conta_codigo,"
            " atualizada_em) VALUES (%s, %s, 'aplicacao', '8888', %s)",
            (demo_world.firm_id("ESC-1"), demo_world.client_id("EMP-1"), NOW),
        )
    left = {rule["kind"]: rule for rule in _get(demo_world).json()["rules"]}
    assert left["aplicacao"] == {
        "kind": "aplicacao",
        "account_code": None,
        "account_name": None,
        "missing_code": "8888",
    }
    assert left["tarifa_bancaria"]["account_code"] == "4101"


def test_cad09_c2_gravar_regra(demo_world):
    response = _put(demo_world, "/rule-accounts/maquininha", "1103")

    assert response.status_code == 200, response.text
    assert response.json() == {"account_code": "1103", "account_name": "Clientes a receber"}
    assert _rule_accounts(demo_world)[RuleKind.CARD_MACHINE] == "1103"
    shown = {rule["kind"]: rule for rule in _get(demo_world).json()["rules"]}
    assert shown["maquininha"]["account_code"] == "1103"

    # Choosing again replaces the account of the same kind.
    assert _put(demo_world, "/rule-accounts/maquininha", "1102").status_code == 200
    assert _rule_accounts(demo_world)[RuleKind.CARD_MACHINE] == "1102"


def test_cad09_c3_gravar_socio(demo_world):
    response = _put(demo_world, "/partner-accounts/saida", "4104")

    assert response.status_code == 200, response.text
    assert response.json() == {"account_code": "4104", "account_name": "Pró-labore"}
    partners = _partner_accounts(demo_world)
    assert (partners.inflow_code, partners.outflow_code) == (None, "4104")
    assert _get(demo_world).json()["partner_accounts"] == {"inflow": None, "outflow": "4104"}

    assert _put(demo_world, "/partner-accounts/entrada", "1101").status_code == 200
    assert _get(demo_world).json()["partner_accounts"] == {"inflow": "1101", "outflow": "4104"}


def test_cad09_c4_so_analitica(demo_world):
    for path in ("/rule-accounts/maquininha", "/partner-accounts/saida"):
        group = _put(demo_world, path, "41")
        assert group.status_code == 422, group.text
        assert group.headers["content-type"].startswith("application/problem+json")
        assert group.json()["title"] == INVALID_TITLE
        assert group.json()["detail"] == GROUP_MESSAGE

        missing = _put(demo_world, path, "7777")
        assert missing.status_code == 422, missing.text
        assert missing.json()["detail"] == MISSING_MESSAGE

    # Nothing was saved by the refusals.
    assert _rule_accounts(demo_world) == {}
    partners = _partner_accounts(demo_world)
    assert (partners.inflow_code, partners.outflow_code) == (None, None)

    # Other refusals decided in the plan (D3): after access, in Portuguese, nothing saved.
    unknown_kind = _put(demo_world, "/rule-accounts/income", "4101")
    assert unknown_kind.status_code == 422, unknown_kind.text
    assert unknown_kind.json()["title"] == INVALID_TITLE
    assert unknown_kind.json()["detail"] == "Escolha um dos tipos da lista."
    unknown_direction = _put(demo_world, "/partner-accounts/meio", "4104")
    assert unknown_direction.status_code == 422, unknown_direction.text
    assert unknown_direction.json()["detail"] == "Escolha entrada ou saída."
    blank = _put(demo_world, "/rule-accounts/despesa", "")
    assert blank.status_code == 422, blank.text
    assert blank.json()["detail"] == "Escolha uma conta do plano."
    assert _rule_accounts(demo_world) == {}


def test_cad09_c5_p_09(demo_world):
    routes = [
        ("GET", "/rule-accounts", None),
        ("PUT", "/rule-accounts/maquininha", {"account_code": "1103"}),
        ("PUT", "/partner-accounts/saida", {"account_code": "4104"}),
    ]
    # An invalid body must not change the answer: access is checked before the body (P-09, 5).
    wrong_body = {"nope": 1}

    for method, path, body in routes:
        url = f"{_base(demo_world)}{path}"

        with demo_world.client_as("contador_b", _app(demo_world)) as outsider:
            denied = outsider.request(method, url, json=body)
            blind = outsider.request(method, url, json=wrong_body if body else None)
        assert denied.status_code == 404, (method, path, denied.text)
        assert denied.json()["detail"] == NO_ACCESS
        assert blind.status_code == 404, (method, path, blind.text)

        with demo_world.client_as("chefe_1", _app(demo_world)) as manager:
            refused = manager.request(method, url, json=body)
            blind = manager.request(method, url, json=wrong_body if body else None)
        assert refused.status_code == 403, (method, path, refused.text)
        assert refused.json()["detail"] == NOT_ASSIGNED
        assert blind.status_code == 403, (method, path, blind.text)

        with demo_world.app_client(_app(demo_world)) as anonymous:
            unsigned = anonymous.request(method, url, json=body)
        assert unsigned.status_code == 401, (method, path, unsigned.text)

    # The refusals wrote nothing, and the responsible member still reads and writes.
    assert _rule_accounts(demo_world) == {}
    assert _get(demo_world).status_code == 200
    assert _put(demo_world, "/rule-accounts/maquininha", "1103").status_code == 200
