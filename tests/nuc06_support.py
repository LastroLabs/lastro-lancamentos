"""Shared setup of the NUC-06 tests: session, seeded statement and a new published chart.

Only synthetic data: the `demo_world` of `fixtures/cadastro.json` (ESC-1, EMP-1, `Conta
movimento`) and invented descriptions. Inserts go through the `postgres` role, like
`tests/classification/test_classification_layers.py::_seed_statement`.
"""

from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import text

from lastro.core.db import Database, use_firm

NOW = datetime(2026, 12, 6, 10, tzinfo=UTC)
DECEMBER = date(2026, 12, 1)
NOVEMBER = date(2026, 11, 1)


@asynccontextmanager
async def client_session(world, firm="ESC-1", client="EMP-1"):
    """A session served as `firm`, with the ids of `firm` and `client` (as `str`)."""
    database = Database(world.settings.database_url)
    firm_id, client_id = world.firm_id(firm), world.client_id(client)
    try:
        async with database.sessionmaker() as session:
            await use_firm(session, UUID(firm_id))
            yield session, firm_id, client_id
    finally:
        await database.dispose()


def superuser(world):
    """A `psycopg` connection as `postgres` (no RLS), for seeding and checking."""
    import psycopg

    return psycopg.connect(**world.database.conninfo("postgres"), autocommit=True)


def seed_statement(world, entries, month=DECEMBER, client="EMP-1"):
    """Store one received statement of `month`, state `aguardando`.

    Returns:
        (statement_id, period_id, [(transaction_id, description, amount_cents), ...]),
        ids as `str`.
    """
    firm_id, client_id = world.firm_id("ESC-1"), world.client_id(client)
    bank_id = world.bank_account_id(client, "Conta movimento")
    member_id = world.member_id("contador_a" if client == "EMP-1" else "contador_b")
    period_id, upload_id, statement_id = uuid4(), uuid4(), uuid4()
    data = f"SYNTHETIC NUC-06 {month.isoformat()}".encode()
    scope = (firm_id, client_id)
    with superuser(world) as db:
        db.execute(
            "INSERT INTO competencia (escritorio_id, cliente_id, id, mes)"
            " VALUES (%s, %s, %s, %s)",
            (*scope, period_id, month),
        )
        db.execute(
            "INSERT INTO envio (escritorio_id, cliente_id, id, competencia_id,"
            " conta_bancaria_id, origem, enviado_por, nome_arquivo, tamanho_bytes,"
            " sha256, conteudo, recebido_em)"
            " VALUES (%s, %s, %s, %s, %s, 'contador', %s, 'nuc-06.ofx', %s, %s, %s, %s)",
            (*scope, upload_id, period_id, bank_id, member_id, len(data),
             sha256(data).hexdigest(), data, NOW),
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
                (*scope, transaction_id, statement_id, bank_id, index, month, amount,
                 description),
            )
            transactions.append((str(transaction_id), description, amount))
    return str(statement_id), str(period_id), transactions


def set_transitory(world, code, client="EMP-1"):
    """Point the client's transitory account to `code` of its current chart."""
    with superuser(world) as db:
        db.execute(
            "UPDATE cliente SET conta_transitoria_id = %s"
            " WHERE escritorio_id = %s AND id = %s",
            (world.ledger_account_id(client, code), world.firm_id("ESC-1"),
             world.client_id(client)),
        )


async def publish_chart(scope, version, member, codes):
    """Publish a new current chart with the given `(code, name, kind)`, as CAD-05 does.

    Same steps as `tests/registry/test_registry_rule_accounts.py::_publish_chart`: the old
    chart is replaced and the configured accounts (transitory, partners) are cleared.
    """
    session, firm_id, client_id = scope
    params = {
        "firm": UUID(firm_id), "client": UUID(client_id), "chart": uuid4(),
        "version": version, "member": UUID(member), "now": NOW,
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
    ids = {}
    for code, name, kind in sorted(codes, key=lambda item: (len(item[0]), item[0])):
        parent = next(
            (ids[code[:size]] for size in range(len(code) - 1, 0, -1) if code[:size] in ids),
            None,
        )
        ids[code] = uuid4()
        await session.execute(
            text("""
                INSERT INTO conta_contabil (
                    escritorio_id, cliente_id, id, plano_id, codigo, nome, tipo, pai_id
                )
                VALUES (:firm, :client, :id, :chart, :code, :name, :kind, :parent)
            """),
            {**params, "id": ids[code], "code": code, "name": name, "kind": kind,
             "parent": parent},
        )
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


def remove_chart(world, client="EMP-2"):
    """Leave the client without a current chart (and without configured accounts)."""
    with superuser(world) as db:
        db.execute(
            "UPDATE cliente SET plano_atual_id = NULL, conta_transitoria_id = NULL,"
            " conta_entrada_socio_id = NULL, conta_saida_socio_id = NULL"
            " WHERE escritorio_id = %s AND id = %s",
            (world.firm_id("ESC-1"), world.client_id(client)),
        )
