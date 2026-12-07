"""DB-05 c1 to c8: the 7 tables of the demo (migration 0009), their row level security and models.

The seed is written as the container superuser, which ignores row level security. Every check of
isolation runs as `lastro_app`, the role the API uses, in a transaction that names the firm the way
the server does (`SELECT set_config('app.firm_id', '<uuid>', true)`), as in `test_isolamento_banco.py`.

Shape of the tables (migration 0009, `docs/contexto/DB-05.md` §4.1): every table has the primary key
(escritorio_id, cliente_id, id). Columns are written in the seed by name, so a missing column or table
fails the test with the database error, not with an import error. The models of c8 are imported inside
the test, so c1 to c7 do not depend on them.

Only invented data: ESC-1, ESC-2, EMP-1, EMP-2, random CNPJs made at run time, the bank id
`F220920030` and the pattern `PAGTO ALUGUEL`. No real data. Each test makes its own databases.
"""

import asyncio
import importlib
import os
import secrets
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import (
    APP_ROLE,
    OWNER_ROLE,
    REPO_ROOT,
    SUPERUSER,
    connect,
    process_output,
)
from psycopg import errors, sql

FIRM_SETTING = "app.firm_id"
POLICY = "isolamento_escritorio"
# NUC-05 (R16, D4): validate the DB-05 tables at 0010. The c7 downgrade to 0008
# removes both 0010 and 0009.
SCHEMA_REVISION = "0010"
PREVIOUS = "0008"
TABLES = (
    "envio",
    "extrato",
    "movimentacao",
    "sugestao",
    "regra_historico",
    "conta_regra_cliente",
    "revisao",
)
OCTOBER = date(2026, 10, 1)
NOVEMBER = date(2026, 11, 1)
BANK_ID = "F220920030"
PATTERN = "PAGTO ALUGUEL"
RLS_MESSAGE = "row-level security"


# ---------------------------------------------------------------------------
# seed (superuser) and helpers
# ---------------------------------------------------------------------------


@dataclass
class Firm:
    id: UUID
    member: UUID
    client: UUID
    account: UUID
    account2: UUID
    period: UUID
    period_nov: UUID
    other_client: UUID
    other_account: UUID


def _now():
    return datetime.now(UTC)


def _cnpj_check_digit(digits):
    """One CNPJ check digit (modulo 11) for the given digits."""
    weights = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2][-len(digits) :]
    rest = sum(int(d) * w for d, w in zip(digits, weights)) % 11
    return "0" if rest < 2 else str(11 - rest)


def _fake_cnpj():
    """14 random digits whose second check digit is always wrong (docs/SECURITY.md §3)."""
    base = "".join(secrets.choice("0123456789") for _ in range(12))
    first = _cnpj_check_digit(base)
    second = _cnpj_check_digit(base + first)
    return base + first + str((int(second) + 1) % 10)


def _insert(conn, table, values):
    """INSERT one row by column name and return its `id`."""
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(name) for name in values),
        sql.SQL(", ").join(sql.Placeholder() for _ in values),
    )
    return conn.execute(query, list(values.values())).fetchone()[0]


def _seed_firm(conn, name):
    """A firm with one member, two clients, bank accounts and two periods (October, November)."""
    firm = conn.execute("INSERT INTO escritorio (nome) VALUES (%s) RETURNING id", (name,)).fetchone()[0]
    login = f"chefe_{secrets.token_hex(4)}"
    user = conn.execute(
        "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
        " VALUES (%s, 'Pessoa Teste', NULL) RETURNING id",
        (login,),
    ).fetchone()[0]
    member = conn.execute(
        "INSERT INTO membro (escritorio_id, usuario_id, papel) VALUES (%s, %s, 'chefe') RETURNING id",
        (firm, user),
    ).fetchone()[0]
    clients = []
    for client_name in ("EMP-1", "EMP-2"):
        clients.append(
            conn.execute(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (firm, client_name, _fake_cnpj()),
            ).fetchone()[0]
        )
    client, other_client = clients

    def account(owner, nickname):
        return conn.execute(
            "INSERT INTO conta_bancaria (escritorio_id, cliente_id, banco, apelido)"
            " VALUES (%s, %s, '001', %s) RETURNING id",
            (firm, owner, nickname),
        ).fetchone()[0]

    def period(owner, month):
        return conn.execute(
            "INSERT INTO competencia (escritorio_id, cliente_id, mes) VALUES (%s, %s, %s) RETURNING id",
            (firm, owner, month),
        ).fetchone()[0]

    return Firm(
        id=firm,
        member=member,
        client=client,
        account=account(client, "CONTA TESTE 1"),
        account2=account(client, "CONTA TESTE 2"),
        period=period(client, OCTOBER),
        period_nov=period(client, NOVEMBER),
        other_client=other_client,
        other_account=account(other_client, "CONTA TESTE 3"),
    )


def _upload(conn, firm, *, account=None, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "competencia_id": firm.period,
        "conta_bancaria_id": account or firm.account,
        "origem": "contador",
        "link_id": None,
        "enviado_por": firm.member,
        "nome_arquivo": "extrato-teste.ofx",
        "tamanho_bytes": 100,
        "sha256": secrets.token_hex(32),
        "conteudo": b"conteudo de teste",
        "recebido_em": _now(),
    }
    values.update(override)
    return _insert(conn, "envio", values)


def _statement(conn, firm, *, account=None, month=OCTOBER, **override):
    """One upload and the statement made from it; returns the statement id."""
    account = account or firm.account
    period = firm.period if month == OCTOBER else firm.period_nov
    upload = _upload(conn, firm, account=account, competencia_id=period)
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "envio_id": upload,
        "conta_bancaria_id": account,
        "competencia_id": period,
        "mes": month,
        "banco": "001",
        "inicio": month,
        "fim": date(month.year, month.month, 28),
        "saldo_final_centavos": 100000,
        "soma_centavos": 100000,
        "criado_em": _now(),
    }
    values.update(override)
    return _insert(conn, "extrato", values)


def _transaction(conn, firm, statement, *, account=None, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "extrato_id": statement,
        "conta_bancaria_id": account or firm.account,
        "ordem": secrets.randbelow(1_000_000),
        "data": date(2026, 10, 5),
        "valor_centavos": -48626,
        "descricao": "CONTA ENERGIA TESTE",
        "id_externo": None,
    }
    values.update(override)
    return _insert(conn, "movimentacao", values)


def _suggestion(conn, firm, transaction, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "movimentacao_id": transaction,
        "conta_codigo": "2102",
        "origem": "regra",
        "confianca": "alta",
        "tipo_regra_sem_conta": None,
        "atual": True,
        "criada_em": _now(),
    }
    values.update(override)
    return _insert(conn, "sugestao", values)


def _history_rule(conn, firm, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "padrao": PATTERN,
        "conta_codigo": "2102",
        "origem": "aceite",
        "membro_id": firm.member,
        "ativa": True,
        "criada_em": _now(),
    }
    values.update(override)
    return _insert(conn, "regra_historico", values)


def _rule_account(conn, firm, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "tipo": "imposto",
        "conta_codigo": "2102",
        "atualizada_por": firm.member,
        "atualizada_em": _now(),
    }
    values.update(override)
    return _insert(conn, "conta_regra_cliente", values)


def _review(conn, firm, transaction, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "movimentacao_id": transaction,
        "acao": "aceitar",
        "conta_de": "2102",
        "conta_para": "2102",
        "membro_id": firm.member,
        "revisada_em": _now(),
    }
    values.update(override)
    return _insert(conn, "revisao", values)


def _seed_all_tables(conn, firm):
    """One row in each of the 7 tables; returns the statement and the transaction ids."""
    statement = _statement(conn, firm)
    transaction = _transaction(conn, firm, statement, id_externo=BANK_ID)
    _suggestion(conn, firm, transaction)
    _history_rule(conn, firm)
    _rule_account(conn, firm)
    _review(conn, firm, transaction)
    return statement, transaction


@contextmanager
def _superuser(database):
    with connect(database.conninfo(SUPERUSER)) as conn:
        yield conn


@contextmanager
def _app(database, firm_id=None):
    """`lastro_app` in one transaction; with `firm_id`, the firm is named like the server does."""
    conn = psycopg.connect(**database.conninfo(APP_ROLE), autocommit=False)
    try:
        if firm_id is not None:
            conn.execute("SELECT set_config(%s, %s, true)", (FIRM_SETTING, str(firm_id)))
        yield conn
    finally:
        conn.rollback()
        conn.close()


def _count(conn, table):
    return conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))).fetchone()[0]


def _alembic(database, *arguments):
    """Run `alembic <arguments>` from the repo root, as the migration owner."""
    return subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=REPO_ROOT,
        env={
            **os.environ,
            "PYTHONPATH": str(REPO_ROOT / "src"),
            "DATABASE_URL": database.database_url,
            "MIGRATIONS_DATABASE_URL": database.migrations_database_url,
        },
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def _recorded_revisions(database):
    with connect(database.conninfo(OWNER_ROLE)) as conn:
        return [row[0] for row in conn.execute("SELECT version_num FROM alembic_version")]


def _existing_tables(database):
    with _superuser(database) as conn:
        return {
            row[0]
            for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename = ANY(%s)",
                (list(TABLES),),
            )
        }


# ---------------------------------------------------------------------------
# c1: seven tables, money in BIGINT
# ---------------------------------------------------------------------------


def test_db05_sete_tabelas_com_dinheiro_bigint(database_at_0010):
    alembic_config = importlib.import_module("alembic.config")
    alembic_script = importlib.import_module("alembic.script")
    config = alembic_config.Config(str(REPO_ROOT / "alembic.ini"))
    assert alembic_script.ScriptDirectory.from_config(config).get_heads() == ["0011"]
    assert _recorded_revisions(database_at_0010) == [SCHEMA_REVISION]

    assert _existing_tables(database_at_0010) == set(TABLES)

    with _superuser(database_at_0010) as conn:
        columns = {
            (row[0], row[1]): (row[2], row[3])
            for row in conn.execute(
                "SELECT table_name, column_name, data_type, is_nullable FROM information_schema.columns"
                " WHERE table_schema = 'public' AND table_name = ANY(%s)",
                (list(TABLES),),
            )
        }
    assert columns[("extrato", "saldo_final_centavos")] == ("bigint", "YES")
    assert columns[("extrato", "soma_centavos")][0] == "bigint"
    assert columns[("movimentacao", "valor_centavos")][0] == "bigint"
    # Money is never a float or a numeric: no column of the 7 tables has such a type.
    assert [key for key, (kind, _) in columns.items() if kind in ("real", "double precision", "numeric")] == []


# ---------------------------------------------------------------------------
# c2: forced RLS; without a firm in the session nothing is seen or written
# ---------------------------------------------------------------------------


def test_db05_rls_forcada_sem_escritorio_nada_e_visto(migrated_database):
    with _superuser(migrated_database) as conn:
        firm = _seed_firm(conn, "ESC-1")
        statement, _ = _seed_all_tables(conn, firm)
        # The seed is there: only the missing firm hides it.
        assert all(_count(conn, table) >= 1 for table in TABLES)

    with _app(migrated_database) as conn:
        assert {table: _count(conn, table) for table in TABLES} == dict.fromkeys(TABLES, 0)

    with _app(migrated_database) as conn, pytest.raises(errors.InsufficientPrivilege) as refused:
        _transaction(conn, firm, statement)
    assert RLS_MESSAGE in str(refused.value)

    with _superuser(migrated_database) as conn:
        flags = {
            row[0]: (row[1], row[2])
            for row in conn.execute(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class"
                " WHERE relname = ANY(%s) AND relkind = 'r'",
                (list(TABLES),),
            )
        }
        policies = {
            (row[0], row[1]): row[2:]
            for row in conn.execute(
                "SELECT tablename, policyname, roles::text[], qual, with_check FROM pg_policies"
                " WHERE tablename = ANY(%s)",
                (list(TABLES),),
            )
        }
    assert flags == dict.fromkeys(TABLES, (True, True))
    for table in TABLES:
        roles, using, with_check = policies[(table, POLICY)]
        assert APP_ROLE in roles
        assert using is not None
        assert with_check is not None


# ---------------------------------------------------------------------------
# c3: a firm does not see or write the rows of another
# ---------------------------------------------------------------------------


def test_db05_escritorio_nao_ve_nem_grava_linha_de_outro(migrated_database):
    with _superuser(migrated_database) as conn:
        esc1 = _seed_firm(conn, "ESC-1")
        esc2 = _seed_firm(conn, "ESC-2")
        _, transaction1 = _seed_all_tables(conn, esc1)
        statement2, _ = _seed_all_tables(conn, esc2)

    with _app(migrated_database, esc1.id) as conn:
        rows = conn.execute("SELECT escritorio_id FROM movimentacao").fetchall()
        assert rows == [(esc1.id,)]
        for table in TABLES:
            assert _count(conn, table) == 1, table

    # Writing a row for ESC-2 in the session of ESC-1 is refused by the policy (WITH CHECK).
    with _app(migrated_database, esc1.id) as conn, pytest.raises(errors.InsufficientPrivilege) as refused:
        _transaction(conn, esc2, statement2)
    assert RLS_MESSAGE in str(refused.value)

    # Plan question 3: a foreign key carries the client too, so a row cannot point to the
    # statement or to the bank account of another client of the same firm.
    with _superuser(migrated_database) as conn:
        statement = _statement(conn, esc1, account=esc1.account2, month=NOVEMBER)
        with pytest.raises(errors.ForeignKeyViolation):
            _transaction(conn, esc1, statement, cliente_id=esc1.other_client)
        with pytest.raises(errors.ForeignKeyViolation):
            _upload(conn, esc1, account=esc1.other_account)
        with pytest.raises(errors.ForeignKeyViolation):
            _review(conn, esc1, transaction1, cliente_id=esc1.other_client)


# ---------------------------------------------------------------------------
# c4: the same bank transaction does not enter twice in the same account
# ---------------------------------------------------------------------------


def test_db05_mesma_transacao_bancaria_nao_entra_duas_vezes(migrated_database):
    with _superuser(migrated_database) as conn:
        firm = _seed_firm(conn, "ESC-1")
        statement = _statement(conn, firm)
        statement2 = _statement(conn, firm, account=firm.account2)

        _transaction(conn, firm, statement, id_externo=BANK_ID)
        with pytest.raises(errors.UniqueViolation):
            _transaction(conn, firm, statement, id_externo=BANK_ID)

        # The same id in another account is another transaction.
        _transaction(conn, firm, statement2, account=firm.account2, id_externo=BANK_ID)

        # A missing id never collides with another missing id (NULLs are distinct).
        _transaction(conn, firm, statement, id_externo=None)
        _transaction(conn, firm, statement, id_externo=None)
        nulls = conn.execute("SELECT count(*) FROM movimentacao WHERE id_externo IS NULL").fetchone()[0]
        assert nulls == 2


# ---------------------------------------------------------------------------
# c5: unique statement per account and month; unique current suggestion, active rule, rule account
# ---------------------------------------------------------------------------


def test_db05_unicidades_do_extrato_e_da_classificacao(migrated_database):
    with _superuser(migrated_database) as conn:
        firm = _seed_firm(conn, "ESC-1")

        # extrato: one per account and month, and one per upload
        statement = _statement(conn, firm)
        with pytest.raises(errors.UniqueViolation):
            _statement(conn, firm)
        upload = conn.execute("SELECT envio_id FROM extrato WHERE id = %s", (statement,)).fetchone()[0]
        with pytest.raises(errors.UniqueViolation):
            _statement(conn, firm, month=NOVEMBER, envio_id=upload)
        _statement(conn, firm, month=NOVEMBER)  # another month of the same account is fine

        # sugestao: a single current suggestion per transaction; past ones may pile up
        transaction = _transaction(conn, firm, statement)
        _suggestion(conn, firm, transaction, atual=True)
        with pytest.raises(errors.UniqueViolation):
            _suggestion(conn, firm, transaction, atual=True)
        _suggestion(conn, firm, transaction, atual=False)
        _suggestion(conn, firm, transaction, atual=False)

        # regra_historico: a single active rule per pattern; an inactive one may share it
        _history_rule(conn, firm, ativa=True)
        with pytest.raises(errors.UniqueViolation):
            _history_rule(conn, firm, ativa=True)
        _history_rule(conn, firm, ativa=False)
        _history_rule(conn, firm, padrao="PAGTO CONDOMINIO", ativa=True)

        # conta_regra_cliente: a single account per type and client
        _rule_account(conn, firm, tipo="imposto")
        with pytest.raises(errors.UniqueViolation):
            _rule_account(conn, firm, tipo="imposto", conta_codigo="3101")
        _rule_account(conn, firm, tipo="iof")


# ---------------------------------------------------------------------------
# c6: columns that depend on each other are checked by the database
# ---------------------------------------------------------------------------


def test_db05_colunas_dependentes_conferidas_pelo_banco(migrated_database):
    with _superuser(migrated_database) as conn:
        firm = _seed_firm(conn, "ESC-1")
        statement = _statement(conn, firm)
        transaction = _transaction(conn, firm, statement)

        refused = {
            "sugestao origem nenhuma com conta": lambda: _suggestion(
                conn, firm, transaction, origem="nenhuma", conta_codigo="2102"
            ),
            "sugestao sem origem nenhuma e sem conta": lambda: _suggestion(
                conn, firm, transaction, origem="regra", conta_codigo=None
            ),
            "sugestao conta com pontos": lambda: _suggestion(
                conn, firm, transaction, conta_codigo="2.1.02"
            ),
            "sugestao origem fora da lista": lambda: _suggestion(
                conn, firm, transaction, origem="palpite"
            ),
            "sugestao confianca fora da lista": lambda: _suggestion(
                conn, firm, transaction, confianca="altissima"
            ),
            "sugestao tipo de regra fora da lista": lambda: _suggestion(
                conn, firm, transaction, tipo_regra_sem_conta="outro"
            ),
            "envio origem link sem link": lambda: _upload(
                conn, firm, origem="link", link_id=None, enviado_por=None
            ),
            "envio origem contador sem membro": lambda: _upload(
                conn, firm, origem="contador", enviado_por=None
            ),
            "envio origem fora da lista": lambda: _upload(conn, firm, origem="fax"),
            "envio sha256 de 63 caracteres": lambda: _upload(conn, firm, sha256="a" * 63),
            "envio sha256 em maiusculas": lambda: _upload(conn, firm, sha256="A" * 64),
            "envio acima de 20 MiB": lambda: _upload(conn, firm, tamanho_bytes=20971521),
            "envio vazio": lambda: _upload(conn, firm, tamanho_bytes=0),
            "revisao trocar sem conta_para": lambda: _review(
                conn, firm, transaction, acao="trocar", conta_para=None
            ),
            "revisao acao fora da lista": lambda: _review(conn, firm, transaction, acao="apagar"),
            "extrato banco com 2 digitos": lambda: _statement(
                conn, firm, month=NOVEMBER, banco="12"
            ),
            "extrato mes fora do dia 1": lambda: _statement(
                conn, firm, month=NOVEMBER, mes=date(2026, 11, 15)
            ),
            "extrato classificacao fora da lista": lambda: _statement(
                conn, firm, month=NOVEMBER, classificacao="talvez"
            ),
            "regra padrao vazio": lambda: _history_rule(conn, firm, padrao=""),
            "regra conta com letras": lambda: _history_rule(conn, firm, conta_codigo="ABC"),
            "conta de regra tipo fora da lista": lambda: _rule_account(conn, firm, tipo="salario"),
        }
        for case, insert in refused.items():
            try:
                insert()
            except errors.CheckViolation:
                continue
            pytest.fail(f"the database accepted: {case}")

        # What is valid still goes in: a statement without a final balance, and the other branches.
        statement_nov = _statement(conn, firm, month=NOVEMBER, saldo_final_centavos=None)
        saldo = conn.execute(
            "SELECT saldo_final_centavos FROM extrato WHERE id = %s", (statement_nov,)
        ).fetchone()[0]
        assert saldo is None
        _suggestion(conn, firm, transaction, origem="nenhuma", conta_codigo=None, atual=False)
        _suggestion(conn, firm, transaction, atual=False, tipo_regra_sem_conta="imposto")
        _review(conn, firm, transaction, acao="pendente", conta_para=None)
        _upload(conn, firm, tamanho_bytes=20971520)


# ---------------------------------------------------------------------------
# c7: downgrade goes back to 0008 and leaves nothing behind
# ---------------------------------------------------------------------------


def test_db05_downgrade_volta_a_0008_sem_sobras(fresh_database):
    # Own database: the downgrade changes it, so the shared template cannot be used (plan D6).
    first = _alembic(fresh_database, "upgrade", SCHEMA_REVISION)
    assert first.returncode == 0, process_output(first)
    assert _recorded_revisions(fresh_database) == [SCHEMA_REVISION]
    assert _existing_tables(fresh_database) == set(TABLES)

    down = _alembic(fresh_database, "downgrade", PREVIOUS)
    assert down.returncode == 0, process_output(down)
    assert _recorded_revisions(fresh_database) == [PREVIOUS]
    assert _existing_tables(fresh_database) == set()
    with _superuser(fresh_database) as conn:
        leftovers = conn.execute(
            "SELECT tablename, policyname FROM pg_policies WHERE tablename = ANY(%s)", (list(TABLES),)
        ).fetchall()
    assert leftovers == []

    again = _alembic(fresh_database, "upgrade", SCHEMA_REVISION)
    assert again.returncode == 0, process_output(again)
    assert _recorded_revisions(fresh_database) == [SCHEMA_REVISION]
    assert _existing_tables(fresh_database) == set(TABLES)


# ---------------------------------------------------------------------------
# c8: the ORM models write and read the new tables under use_firm
# ---------------------------------------------------------------------------


def test_db05_modelos_gravam_e_leem_sob_use_firm(migrated_database):
    # Imported here: c1 to c7 must not depend on the models.
    from sqlalchemy import select

    from lastro.classification.models import HistoryRule, SuggestionRow
    from lastro.core.db import Database, use_firm
    from lastro.registry.models import RuleAccount
    from lastro.review.models import Review
    from lastro.uploads.models import BankTransaction, Statement, Upload

    with _superuser(migrated_database) as conn:
        esc1 = _seed_firm(conn, "ESC-1")
        esc2 = _seed_firm(conn, "ESC-2")

    models = (Upload, Statement, BankTransaction, SuggestionRow, HistoryRule, RuleAccount, Review)
    now = _now()
    ids = {name: uuid4() for name in ("upload", "statement", "transaction")}
    digest = secrets.token_hex(32)

    def scope():
        return {"escritorio_id": esc1.id, "cliente_id": esc1.client}

    async def write_and_read():
        database = Database(migrated_database.database_url)
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, esc1.id)
                session.add(
                    Upload(
                        **scope(),
                        id=ids["upload"],
                        competencia_id=esc1.period,
                        conta_bancaria_id=esc1.account,
                        origem="contador",
                        enviado_por=esc1.member,
                        nome_arquivo="extrato-teste.ofx",
                        tamanho_bytes=1234,
                        sha256=digest,
                        conteudo=b"conteudo de teste",
                        recebido_em=now,
                    )
                )
                await session.flush()
                session.add(
                    Statement(
                        **scope(),
                        id=ids["statement"],
                        envio_id=ids["upload"],
                        conta_bancaria_id=esc1.account,
                        competencia_id=esc1.period,
                        mes=OCTOBER,
                        banco="001",
                        inicio=OCTOBER,
                        fim=date(2026, 10, 31),
                        saldo_final_centavos=1021392,
                        soma_centavos=-48626,
                        classificacao="aguardando",
                        ia_ligada=False,
                        criado_em=now,
                    )
                )
                await session.flush()
                session.add(
                    BankTransaction(
                        **scope(),
                        id=ids["transaction"],
                        extrato_id=ids["statement"],
                        conta_bancaria_id=esc1.account,
                        ordem=1,
                        data=date(2026, 10, 5),
                        valor_centavos=-48626,
                        descricao="CONTA ENERGIA TESTE",
                        id_externo=BANK_ID,
                    )
                )
                await session.flush()
                session.add_all(
                    [
                        SuggestionRow(
                            **scope(),
                            movimentacao_id=ids["transaction"],
                            conta_codigo="2102",
                            origem="regra",
                            confianca="alta",
                            atual=True,
                            criada_em=now,
                        ),
                        HistoryRule(
                            **scope(),
                            padrao=PATTERN,
                            conta_codigo="2102",
                            origem="aceite",
                            membro_id=esc1.member,
                            ativa=True,
                            criada_em=now,
                        ),
                        RuleAccount(
                            **scope(),
                            tipo="imposto",
                            conta_codigo="2102",
                            atualizada_por=esc1.member,
                            atualizada_em=now,
                        ),
                        Review(
                            **scope(),
                            movimentacao_id=ids["transaction"],
                            acao="trocar",
                            conta_de="2102",
                            conta_para="3101",
                            membro_id=esc1.member,
                            revisada_em=now,
                        ),
                    ]
                )
                await session.commit()

            async with database.sessionmaker() as session:
                await use_firm(session, esc1.id)
                found = {model: (await session.scalars(select(model))).all() for model in models}
            async with database.sessionmaker() as session:
                await use_firm(session, esc2.id)
                other = {model: (await session.scalars(select(model))).all() for model in models}
            return found, other
        finally:
            await database.dispose()

    found, other = asyncio.run(write_and_read())

    assert {model: len(rows) for model, rows in found.items()} == dict.fromkeys(models, 1)
    upload = found[Upload][0]
    assert (upload.id, upload.sha256, upload.tamanho_bytes) == (ids["upload"], digest, 1234)
    assert bytes(upload.conteudo) == b"conteudo de teste"
    statement = found[Statement][0]
    assert (statement.saldo_final_centavos, statement.soma_centavos) == (1021392, -48626)
    assert statement.mes == OCTOBER
    transaction = found[BankTransaction][0]
    assert (transaction.valor_centavos, transaction.descricao, transaction.id_externo) == (
        -48626,
        "CONTA ENERGIA TESTE",
        BANK_ID,
    )
    assert isinstance(transaction.valor_centavos, int)
    suggestion = found[SuggestionRow][0]
    assert (suggestion.conta_codigo, suggestion.origem, suggestion.atual) == ("2102", "regra", True)
    assert found[HistoryRule][0].padrao == PATTERN
    assert found[RuleAccount][0].tipo == "imposto"
    review = found[Review][0]
    assert (review.acao, review.conta_para) == ("trocar", "3101")

    assert {model: len(rows) for model, rows in other.items()} == dict.fromkeys(models, 0)
