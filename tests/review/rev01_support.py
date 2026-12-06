"""Synthetic starting state shared by the REV-01 proofs (plan REV-01, D9).

The state is built by the real services, as close to the demo as possible: rule accounts by
`set_rule_account`, the statement by `receive_statement` with origin link, the suggestions by
`classify_transactions` with a fake AI that always answers "não sei" (or no AI at all) and the
statement state by `set_classification_state`. No network, only the synthetic fixtures.
"""

import asyncio
from datetime import UTC, date, datetime
from uuid import UUID

import psycopg

from lastro.ai.contracts import NameProtectionLevel
from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.core.db import Database, use_firm
from lastro.registry.contracts import RuleKind
from lastro.uploads.contracts import UploadOrigin, UploadScope

NOW = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
PERIOD = "10/2026"
MONTH = date(2026, 10, 1)
SUPERUSER = "postgres"
FIRM = "ESC-1"
RESPONSIBLE = {"EMP-1": "contador_a", "EMP-2": "contador_b"}
RULE_ACCOUNTS = {RuleKind.BANK_FEE: "4101", RuleKind.TAX: "2102"}

NO_ACCESS = "Você não tem acesso a este cliente."
NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."


class UnknownAI:
    """Fake AI: answers "não sei" for every entry and records the requests."""

    def __init__(self):
        self.requests = []

    def suggest(self, request):
        self.requests.append(request)
        return [None] * len(request.entries)


def app_at(world, now=NOW):
    """App with a fixed clock (`get_clock`, ACE-05)."""
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: now
    return app


def run_in_db(world, operation):
    """Run a service operation in a fresh app-role session serving ESC-1 (RLS on)."""

    async def run():
        database = Database(world.settings.database_url)
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, UUID(world.firm_id(FIRM)))
                return await operation(session)
        finally:
            await database.dispose()

    return asyncio.run(run())


def link_scope(world, client="EMP-1"):
    """Issue the client link by the real route and build the link-origin upload scope."""
    with world.client_as(RESPONSIBLE[client], app_at(world)) as member:
        response = member.post(
            f"/api/v1/clients/{world.client_id(client)}/links", json={"period": PERIOD}
        )
    assert response.status_code == 201, response.text
    link = response.json()
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        period_id = conn.execute(
            "SELECT competencia_id FROM link_cliente WHERE id = %s", (link["id"],)
        ).fetchone()[0]
    return UploadScope(
        firm_id=world.firm_id(FIRM),
        client_id=world.client_id(client),
        period_id=str(period_id),
        month=MONTH,
        origin=UploadOrigin.LINK,
        link_id=link["id"],
        member_id=None,
    )


def set_rule_accounts(world, client="EMP-1"):
    """Bank fee → 4101 and tax → 2102, as the accountant would configure them."""
    from lastro.registry.service import set_rule_account

    async def operation(db):
        for kind, code in RULE_ACCOUNTS.items():
            await set_rule_account(
                db,
                world.firm_id(FIRM),
                world.client_id(client),
                kind,
                code,
                world.member_id(RESPONSIBLE[client]),
                NOW,
            )

    run_in_db(world, operation)


def receive(world, folder, scope, name, nickname, client="EMP-1"):
    """Receive one synthetic OFX through the ENV-01 service; returns the statement id."""
    from lastro.uploads.service import receive_statement

    data = (folder / "ofx" / f"{name}.ofx").read_bytes()
    received = run_in_db(
        world,
        lambda db: receive_statement(
            db,
            scope,
            world.bank_account_id(client, nickname),
            f"{name}.ofx",
            data,
            NOW,
        ),
    )
    return received.statement_id


def classify(world, statement_id, ai_on=True, client="EMP-1"):
    """Classify one statement (CLA-01) and mark it `concluida`, as INT-01 will."""
    from lastro.classification.contracts import TransactionToClassify
    from lastro.classification.service import classify_transactions
    from lastro.registry.service import (
        get_rule_accounts,
        list_ledger_accounts,
        partner_names,
    )
    from lastro.uploads.service import list_transactions, set_classification_state

    firm_id, client_id = world.firm_id(FIRM), world.client_id(client)

    async def operation(db):
        lines = await list_transactions(db, firm_id, client_id, statement_id=statement_id)
        await classify_transactions(
            db,
            firm_id,
            client_id,
            [
                TransactionToClassify(line.transaction_id, line.description, line.amount_cents)
                for line in lines
            ],
            await list_ledger_accounts(db, firm_id, client_id),
            await get_rule_accounts(db, firm_id, client_id),
            await partner_names(db, firm_id, client_id),
            UnknownAI() if ai_on else None,
            NOW,
            level=NameProtectionLevel.STRICT,
        )
        await set_classification_state(
            db, firm_id, client_id, statement_id, "concluida", ai_on
        )

    run_in_db(world, operation)


def prepare_emp1(world, folder, rules=True, ai_on=True):
    """EMP-1 with EMP-1-01 received by link and classified; returns the statement id."""
    if rules:
        set_rule_accounts(world)
    scope = link_scope(world)
    statement_id = receive(world, folder, scope, "EMP-1-01", "Conta movimento")
    classify(world, statement_id, ai_on=ai_on)
    return statement_id


def board_url(world, client="EMP-1", period=PERIOD):
    return f"/api/v1/clients/{world.client_id(client)}/review?period={period}"


def action_url(world, transaction_id, client="EMP-1"):
    return f"/api/v1/clients/{world.client_id(client)}/transactions/{transaction_id}/review"


def accept_url(world, client="EMP-1"):
    return f"/api/v1/clients/{world.client_id(client)}/review/accept"


def get_board(world, handle="contador_a", now=NOW):
    """The board of EMP-1 in 10/2026, read as `handle`; asserts 200."""
    with world.client_as(handle, app_at(world, now)) as member:
        response = member.get(board_url(world))
    assert response.status_code == 200, response.text
    return response.json()


def items(board):
    """Every item of the three groups, with the group name."""
    return [
        (group, item)
        for group, content in board["groups"].items()
        for item in content["items"]
    ]


def find(board, description, posted_on=None):
    """(group, item) of the first line with this description (and date, if given)."""
    for group, item in items(board):
        if item["description"] == description and (
            posted_on is None or item["posted_on"] == posted_on
        ):
            return group, item
    raise AssertionError(f"line not on the board: {description} {posted_on}")


def reviews(world, client="EMP-1"):
    """Rows of `revisao` of the client, oldest first (superuser, RLS out of the way)."""
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        return conn.execute(
            "SELECT movimentacao_id::text, acao, conta_de, conta_para, membro_id::text,"
            " revisada_em FROM revisao WHERE cliente_id = %s ORDER BY revisada_em, id",
            (world.client_id(client),),
        ).fetchall()


def history(world, client="EMP-1", active_only=True):
    """Learned rules of the client: {pattern: (account, origin)}; active ones by default."""
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        rows = conn.execute(
            "SELECT padrao, conta_codigo, origem FROM regra_historico"
            " WHERE cliente_id = %s" + (" AND ativa" if active_only else ""),
            (world.client_id(client),),
        ).fetchall()
    return {pattern: (code, origin) for pattern, code, origin in rows}


def history_patterns(world, client="EMP-1"):
    """Every pattern ever learned for the client, active or not."""
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        rows = conn.execute(
            "SELECT padrao FROM regra_historico WHERE cliente_id = %s",
            (world.client_id(client),),
        ).fetchall()
    return [pattern for (pattern,) in rows]
