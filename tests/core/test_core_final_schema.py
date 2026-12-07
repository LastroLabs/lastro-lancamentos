"""NUC-05 c1, c2, c3 and c7: migration 0010 (questions and exports), new dependencies, DB-05 intact.

Shape of the new tables (plan of the final wave, §5; `planos/NUC-05/plan.md`): every table has the
primary key (escritorio_id, cliente_id, id) and forced row level security, like the 0009.

- `pergunta`: competencia_id, padrao, sinal ('entrada','saida'), situacao ('aberta','respondida',
  'cancelada','resolvida'), resposta, link_id, criada_em, respondida_em, cancelada_por, cancelada_em.
- `pergunta_movimentacao`: pergunta_id, movimentacao_id, viva; one live row per transaction.
- `exportacao`: competencia_id, mes, formato, nome_arquivo, conteudo, sha256, linhas,
  linhas_transitoria, entradas_centavos, saidas_centavos, gerada_por, gerada_em.
- `sugestao.candidatas` TEXT[] (plan answer 5); new rule types and the origin `cliente`.

The seed reuses the helpers of the DB-05 test (`test_core_demo_schema.py`) and is written as the
container superuser; every isolation check runs as `lastro_app` naming the firm like the server.

Only invented data: ESC-1, ESC-2, EMP-1, random CNPJs with a wrong check digit, the pattern
`PAGTO TESTE` and an invented file name. No real data.
"""

import hashlib
import importlib
import secrets
import shutil
import subprocess
import tomllib

import pytest
from conftest import (
    APP_ROLE,
    OWNER_ROLE,
    REPO_ROOT,
    process_output,
)
from psycopg import errors
from test_core_demo_schema import (
    OCTOBER,
    POLICY,
    RLS_MESSAGE,
    _alembic,
    _app,
    _count,
    _insert,
    _now,
    _recorded_revisions,
    _rule_account,
    _seed_firm,
    _statement,
    _suggestion,
    _superuser,
    _transaction,
)
from test_core_demo_schema import TABLES as DB05_TABLES

SCHEMA_REVISION = "0010"
PREVIOUS = "0009"
NEW_TABLES = ("pergunta", "pergunta_movimentacao", "exportacao")
NEW_RULE_TYPES = ("maquininha", "transferencia", "receita", "despesa", "emprestimo")
OWNER_POLICY = "acesso_do_dono"


# ---------------------------------------------------------------------------
# seed of the new tables (superuser)
# ---------------------------------------------------------------------------


def _question(conn, firm, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "competencia_id": firm.period,
        "padrao": "PAGTO TESTE",
        "sinal": "saida",
        "situacao": "aberta",
        "resposta": None,
        "link_id": None,
        "criada_em": _now(),
        "respondida_em": None,
        "cancelada_por": None,
        "cancelada_em": None,
    }
    values.update(override)
    return _insert(conn, "pergunta", values)


def _question_line(conn, firm, question, transaction, **override):
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "pergunta_id": question,
        "movimentacao_id": transaction,
        "viva": True,
    }
    values.update(override)
    return _insert(conn, "pergunta_movimentacao", values)


def _export(conn, firm, **override):
    content = b"planilha de teste"
    values = {
        "escritorio_id": firm.id,
        "cliente_id": firm.client,
        "competencia_id": firm.period,
        "mes": OCTOBER,
        "formato": "planilha_dominio",
        "nome_arquivo": "exportacao-teste.xlsx",
        "conteudo": content,
        "sha256": hashlib.sha256(content).hexdigest(),
        "linhas": 3,
        "linhas_transitoria": 1,
        "entradas_centavos": 150000,
        "saidas_centavos": 48626,
        "gerada_por": firm.member,
        "gerada_em": _now(),
    }
    values.update(override)
    return _insert(conn, "exportacao", values)


def _tables_present(database, names):
    with _superuser(database) as conn:
        return {
            row[0]
            for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename = ANY(%s)",
                (list(names),),
            )
        }


def _column(database, table, column):
    """(data_type, is_nullable) of a column, or None when it does not exist."""
    with _superuser(database) as conn:
        row = conn.execute(
            "SELECT data_type, is_nullable FROM information_schema.columns"
            " WHERE table_schema = 'public' AND table_name = %s AND column_name = %s",
            (table, column),
        ).fetchone()
    return None if row is None else (row[0], row[1])


def _rls_flags(database, names):
    with _superuser(database) as conn:
        return {
            row[0]: (row[1], row[2])
            for row in conn.execute(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class"
                " WHERE relname = ANY(%s) AND relkind = 'r'",
                (list(names),),
            )
        }


def _policies(database, names):
    with _superuser(database) as conn:
        return {
            (row[0], row[1]): row[2]
            for row in conn.execute(
                "SELECT tablename, policyname, roles::text[] FROM pg_policies WHERE tablename = ANY(%s)",
                (list(names),),
            )
        }


def _heads():
    alembic_config = importlib.import_module("alembic.config")
    alembic_script = importlib.import_module("alembic.script")
    config = alembic_config.Config(str(REPO_ROOT / "alembic.ini"))
    return alembic_script.ScriptDirectory.from_config(config).get_heads()


# ---------------------------------------------------------------------------
# c1: the 0010 goes up, isolates and goes down
# ---------------------------------------------------------------------------


def test_nuc05_c1_0010_sobe_isola_desce(fresh_database):
    # Own database: the downgrade changes it, so the shared template cannot be used.
    first = _alembic(fresh_database, "upgrade", SCHEMA_REVISION)
    assert first.returncode == 0, process_output(first)
    assert _heads() == ["0011"]
    assert _recorded_revisions(fresh_database) == [SCHEMA_REVISION]

    # Three new tables, forced RLS and the two policies of the 0009 pattern.
    assert _tables_present(fresh_database, NEW_TABLES) == set(NEW_TABLES)
    assert _rls_flags(fresh_database, NEW_TABLES) == dict.fromkeys(NEW_TABLES, (True, True))
    policies = _policies(fresh_database, NEW_TABLES)
    for table in NEW_TABLES:
        assert APP_ROLE in policies[(table, POLICY)]
        assert OWNER_ROLE in policies[(table, OWNER_POLICY)]

    # Columns the criteria do not name but the wave needs (plan answer 5).
    assert _column(fresh_database, "sugestao", "candidatas") == ("ARRAY", "YES")
    assert _column(fresh_database, "pergunta", "cancelada_em") is not None
    assert _column(fresh_database, "pergunta", "cancelada_em")[1] == "YES"
    # Money is BIGINT, never float or numeric.
    assert _column(fresh_database, "exportacao", "entradas_centavos")[0] == "bigint"
    assert _column(fresh_database, "exportacao", "saidas_centavos")[0] == "bigint"

    # downgrade -1 on a database with no new rows → 0009 without the new tables and column.
    down = _alembic(fresh_database, "downgrade", "-1")
    assert down.returncode == 0, process_output(down)
    assert _recorded_revisions(fresh_database) == [PREVIOUS]
    assert _tables_present(fresh_database, NEW_TABLES) == set()
    assert _column(fresh_database, "sugestao", "candidatas") is None
    assert _policies(fresh_database, NEW_TABLES) == {}
    with _superuser(fresh_database) as conn:
        firm = _seed_firm(conn, "ESC-1")
        # The CHECKs of the 0009 are back: the new rule type is refused again.
        with pytest.raises(errors.CheckViolation):
            _rule_account(conn, firm, tipo="maquininha")

    again = _alembic(fresh_database, "upgrade", SCHEMA_REVISION)
    assert again.returncode == 0, process_output(again)
    assert _recorded_revisions(fresh_database) == [SCHEMA_REVISION]

    # The widened CHECKs accept the new values.
    with _superuser(fresh_database) as conn:
        for kind in NEW_RULE_TYPES:
            _rule_account(conn, firm, tipo=kind)
        statement = _statement(conn, firm)
        by_client = _transaction(conn, firm, statement)
        _suggestion(conn, firm, by_client, origem="cliente", confianca="media")
        without_account = _transaction(conn, firm, statement)
        _suggestion(
            conn,
            firm,
            without_account,
            origem="nenhuma",
            conta_codigo=None,
            confianca="baixa",
            tipo_regra_sem_conta="maquininha",
        )

        # One row of each new table in ESC-1.
        question = _question(conn, firm)
        _question_line(conn, firm, question, by_client)
        _export(conn, firm)
        other = _seed_firm(conn, "ESC-2")

    # ESC-2 does not see the rows of ESC-1; ESC-1 sees its own.
    with _app(fresh_database, other.id) as conn:
        assert {table: _count(conn, table) for table in NEW_TABLES} == dict.fromkeys(NEW_TABLES, 0)
    with _app(fresh_database, firm.id) as conn:
        assert {table: _count(conn, table) for table in NEW_TABLES} == dict.fromkeys(NEW_TABLES, 1)
    # Without a firm in the session, nothing is seen.
    with _app(fresh_database) as conn:
        assert {table: _count(conn, table) for table in NEW_TABLES} == dict.fromkeys(NEW_TABLES, 0)

    # ESC-2 cannot write a row in the name of ESC-1.
    with _app(fresh_database, other.id) as conn, pytest.raises(errors.InsufficientPrivilege) as refused:
        _question(conn, firm)
    assert RLS_MESSAGE in str(refused.value)


# ---------------------------------------------------------------------------
# c2: new restrictions
# ---------------------------------------------------------------------------


def test_nuc05_c2_restricoes_novas(migrated_database):
    with _superuser(migrated_database) as conn:
        firm = _seed_firm(conn, "ESC-1")
        statement = _statement(conn, firm)
        transaction = _transaction(conn, firm, statement)

        # Baselines: each valid row is accepted, so every refusal below comes from one field.
        open_question = _question(conn, firm)
        _question(conn, firm, situacao="respondida", resposta="despesa", respondida_em=_now())
        _question(
            conn, firm, sinal="entrada", situacao="respondida", resposta="receita", respondida_em=_now()
        )
        _question(conn, firm, situacao="cancelada", cancelada_por=firm.member, cancelada_em=_now())
        _export(conn, firm)

        # Two live rows of the same transaction → UniqueViolation; a dead one is accepted.
        _question_line(conn, firm, open_question, transaction)
        second_question = _question(conn, firm)
        with pytest.raises(errors.UniqueViolation):
            _question_line(conn, firm, second_question, transaction)
        _question_line(conn, firm, second_question, transaction, viva=False)

        # Answered without an answer → CheckViolation.
        with pytest.raises(errors.CheckViolation):
            _question(conn, firm, situacao="respondida", resposta=None, respondida_em=_now())

        # `receita` on a debit question (and `despesa` on a credit one) → CheckViolation.
        with pytest.raises(errors.CheckViolation):
            _question(
                conn, firm, sinal="saida", situacao="respondida", resposta="receita", respondida_em=_now()
            )
        with pytest.raises(errors.CheckViolation):
            _question(
                conn, firm, sinal="entrada", situacao="respondida", resposta="despesa", respondida_em=_now()
            )

        # Export with 0 lines, or a sha256 of 63 characters → CheckViolation.
        with pytest.raises(errors.CheckViolation):
            _export(conn, firm, linhas=0, linhas_transitoria=0)
        with pytest.raises(errors.CheckViolation):
            _export(conn, firm, sha256=secrets.token_hex(32)[:63])

        # Cancelled without who cancelled → CheckViolation.
        with pytest.raises(errors.CheckViolation):
            _question(conn, firm, situacao="cancelada", cancelada_por=None)

        # Resolved by the reclassification has no member → accepted.
        _question(conn, firm, situacao="resolvida", cancelada_por=None)


# ---------------------------------------------------------------------------
# c3: dependencies (plan D2: the `runtime` image installs the main group with --no-dev)
# ---------------------------------------------------------------------------


def _package_name(requirement):
    name = requirement
    for separator in ("[", ">", "<", "=", "!", "~", ";", " "):
        name = name.split(separator, 1)[0]
    return name.strip().lower()


def test_nuc05_c3_dependencias():
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    main = {_package_name(item) for item in pyproject["project"]["dependencies"]}
    dev = {
        _package_name(item)
        for item in pyproject.get("dependency-groups", {}).get("dev", [])
        if isinstance(item, str)
    }
    for package in ("pdfplumber", "openpyxl"):
        assert package in main, f"{package} must be in [project].dependencies (the api image)"
        assert package not in dev, f"{package} must not be only in the dev group"

    importlib.import_module("pdfplumber")
    importlib.import_module("openpyxl")

    lock = REPO_ROOT / "uv.lock"
    lock_text = lock.read_text(encoding="utf-8")
    assert 'name = "pdfplumber"' in lock_text
    assert 'name = "openpyxl"' in lock_text

    uv = shutil.which("uv")
    assert uv is not None, "uv is not on the PATH of the test environment"
    before = hashlib.sha256(lock.read_bytes()).hexdigest()
    result = subprocess.run(
        [uv, "lock", "--locked"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, process_output(result)
    assert hashlib.sha256(lock.read_bytes()).hexdigest() == before


# ---------------------------------------------------------------------------
# c7: DB-05 still valid on top of the 0010
# ---------------------------------------------------------------------------


def test_nuc05_c7_db_05_continua_valida(database_at_0010):
    assert _recorded_revisions(database_at_0010) == [SCHEMA_REVISION]
    assert _tables_present(database_at_0010, DB05_TABLES) == set(DB05_TABLES)
    assert _rls_flags(database_at_0010, DB05_TABLES) == dict.fromkeys(DB05_TABLES, (True, True))
    policies = _policies(database_at_0010, DB05_TABLES)
    for table in DB05_TABLES:
        assert APP_ROLE in policies[(table, POLICY)]

    with _superuser(database_at_0010) as conn:
        firm = _seed_firm(conn, "ESC-1")
        statement = _statement(conn, firm)
        transaction = _transaction(conn, firm, statement)
        # The widened CHECKs still refuse what is outside the lists.
        with pytest.raises(errors.CheckViolation):
            _suggestion(
                conn,
                firm,
                transaction,
                origem="nenhuma",
                conta_codigo=None,
                confianca="baixa",
                tipo_regra_sem_conta="outro",
            )
        with pytest.raises(errors.CheckViolation):
            _suggestion(conn, firm, transaction, origem="outra")
        with pytest.raises(errors.CheckViolation):
            _rule_account(conn, firm, tipo="outro")
        # The old values are still accepted.
        _rule_account(conn, firm, tipo="tarifa_bancaria")
        _suggestion(conn, firm, transaction, origem="historico")
