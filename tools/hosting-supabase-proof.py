"""Apply Lastro migration SQL against a disposable Supabase database and roll it back."""

from __future__ import annotations

import argparse
import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

import certifi
import psycopg

ROOT = Path(__file__).resolve().parents[1]
HEAD = "0010"

BOOTSTRAP = """
CREATE ROLE lastro_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION;
CREATE ROLE lastro_app NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION;
GRANT lastro_owner, lastro_app TO postgres;
GRANT USAGE, CREATE ON SCHEMA public TO lastro_owner;
GRANT USAGE ON SCHEMA public TO lastro_app;
SET LOCAL ROLE lastro_owner;
SET LOCAL search_path TO public, pg_catalog;
"""


def migration_sql(span: str) -> str:
    """Generate SQL from the actual revision chain without connecting to a database."""
    offline_url = "postgresql+psycopg://lastro_probe@127.0.0.1/lastro_probe"
    env = {
        **os.environ,
        "DATABASE_URL": offline_url,
        "MIGRATIONS_DATABASE_URL": offline_url,
        "PYTHONPATH": str(ROOT / "src"),
    }
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", span, "--sql"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = result.stdout.strip().splitlines()
    if lines[0] != "BEGIN;" or lines[-1] != "COMMIT;":
        raise RuntimeError("O SQL do Alembic não tem o envelope transacional esperado.")
    if any(line.strip() in {"BEGIN;", "COMMIT;", "ROLLBACK;"} for line in lines[1:-1]):
        raise RuntimeError("O SQL do Alembic tem uma transação interna inesperada.")
    return "\n".join(lines[1:-1])


def check_empty(conn: psycopg.Connection) -> None:
    """Abort unless the target is an unused PostgreSQL 17 database."""
    row = conn.execute(
        """
        SELECT current_user, current_setting('server_version_num')::int / 10000,
               (SELECT count(*) FROM pg_tables WHERE schemaname = 'public'),
               (SELECT count(*) FROM pg_roles WHERE rolname IN ('lastro_owner', 'lastro_app'))
        """
    ).fetchone()
    if row != ("postgres", 17, 0, 0):
        raise RuntimeError("A prova exige PostgreSQL 17, papel postgres e esquema público vazio.")


def check_runtime(conn: psycopg.Connection) -> None:
    """Verify grants and office isolation using two synthetic rows."""
    revision = conn.execute("SELECT version_num FROM public.alembic_version").fetchall()
    if revision != [(HEAD,)]:
        raise RuntimeError("O esquema não chegou à revisão 0010.")
    grants = conn.execute(
        """
        SELECT has_schema_privilege('lastro_app', 'public', 'CREATE'),
               has_table_privilege('lastro_app', 'public.escritorio', 'SELECT'),
               has_table_privilege('anon', 'public.escritorio', 'SELECT'),
               has_table_privilege('authenticated', 'public.escritorio', 'SELECT'),
               (SELECT rolbypassrls FROM pg_roles WHERE rolname = 'lastro_app'),
               (SELECT relrowsecurity AND relforcerowsecurity FROM pg_class
                WHERE oid = 'public.escritorio'::regclass)
        """
    ).fetchone()
    if grants != (False, True, False, False, False, True):
        raise RuntimeError("As permissões ou a RLS de escritorio não correspondem ao esperado.")
    offices = conn.execute(
        "INSERT INTO public.escritorio (nome) VALUES (%s), (%s) RETURNING id",
        ("ESCRITORIO_TESTE_A", "ESCRITORIO_TESTE_B"),
    ).fetchall()
    conn.execute("SET LOCAL ROLE lastro_app")
    if conn.execute("SELECT id FROM public.escritorio").fetchall():
        raise RuntimeError("O papel de runtime enxergou registros sem contexto.")
    for (office_id,) in offices:
        conn.execute("SELECT set_config('app.firm_id', %s, true)", (str(office_id),))
        visible = conn.execute("SELECT id FROM public.escritorio").fetchall()
        if visible != [(office_id,)]:
            raise RuntimeError("O papel de runtime enxergou dados fora do escritório.")


def prove(conn: psycopg.Connection) -> None:
    """Test clean install and incremental upgrade in independent transactions."""
    check_empty(conn)
    version = conn.execute("SHOW server_version").fetchone()
    print(f"PostgreSQL gerenciado: {version[0]} | TLS com certificado e hostname verificados.")
    for spans in (("base:head",), ("base:0009", "0009:0010")):
        scripts = [migration_sql(span) for span in spans]
        with conn.transaction(force_rollback=True), psycopg.ClientCursor(conn) as cursor:
            cursor.execute("SET LOCAL statement_timeout = '60s'")
            cursor.execute(BOOTSTRAP)
            for span, sql in zip(spans, scripts, strict=True):
                print(f"Aplicando SQL do Alembic: {span}...", flush=True)
                cursor.execute(sql)
                if span == "base:0009":
                    cursor.execute(
                        "INSERT INTO public.escritorio (nome) VALUES ('ESCRITORIO_TESTE_UPGRADE')"
                    )
            if len(spans) == 2:
                retained = conn.execute(
                    "SELECT count(*) FROM public.escritorio WHERE nome = %s",
                    ("ESCRITORIO_TESTE_UPGRADE",),
                ).fetchone()
                if retained != (1,):
                    raise RuntimeError("O upgrade não preservou o registro sintético.")
                conn.execute(
                    "DELETE FROM public.escritorio WHERE nome = %s",
                    ("ESCRITORIO_TESTE_UPGRADE",),
                )
            check_runtime(conn)
        check_empty(conn)
        print("OK: revisão 0010, papéis, RLS e rollback verificados.", flush=True)


def main() -> int:
    """Run the operator's proof without recording the database password."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="Host do Session pooler, sem usuário ou senha")
    parser.add_argument("--project-ref", required=True, help="Referência do projeto descartável")
    parser.add_argument("--ssl-root-cert", default=certifi.where(), help="Arquivo CA, se necessário")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9.-]+\.pooler\.supabase\.com", args.host):
        parser.error("Informe o host do Session pooler mostrado no painel do Supabase.")
    if not re.fullmatch(r"[a-z0-9]{20}", args.project_ref):
        parser.error("A referência do projeto Supabase deve ter 20 caracteres alfanuméricos.")
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    password = getpass.getpass("Senha do banco de prova (entrada oculta): ")
    if not password:
        print("A senha do banco ficou vazia.", file=sys.stderr)
        return 1
    phase = "conexão com o pooler"
    try:
        with psycopg.connect(
            host=args.host,
            port=5432,
            user=f"postgres.{args.project_ref}",
            dbname="postgres",
            password=password,
            sslmode="verify-full",
            sslrootcert=args.ssl_root_cert,
            connect_timeout=12,
            autocommit=True,
            prepare_threshold=None,
        ) as conn:
            phase = "execução das migrações e checagens"
            prove(conn)
    except subprocess.CalledProcessError:
        print("Falha ao gerar SQL do Alembic no ambiente local.", file=sys.stderr)
        return 1
    except (psycopg.Error, RuntimeError) as exc:
        primary = exc.diag.message_primary if isinstance(exc, psycopg.Error) else None
        detail = (primary or str(exc).strip() or type(exc).__name__).replace(password, "[oculta]")
        print(f"Falha na etapa de {phase}: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
