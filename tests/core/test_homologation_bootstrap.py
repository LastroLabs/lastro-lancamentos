"""Exercise the hosted privilege setup in a disposable PostgreSQL database."""

import os
import subprocess
import sys

from conftest import OWNER_ROLE, REPO_ROOT, SUPERUSER, connect

BOOTSTRAP = REPO_ROOT / "migrations" / "bootstrap"


def test_homologation_bootstrap_limits_access(fresh_database):
    """API keeps its explicit grants, and worker and Data API roles get no business access."""
    with connect(fresh_database.conninfo(SUPERUSER), autocommit=False) as admin:
        admin.execute("CREATE ROLE anon")
        admin.execute("CREATE ROLE authenticated")
        admin.execute("CREATE ROLE service_role")
        admin.execute("CREATE TABLE public.provider_probe (id integer)")
        admin.execute("GRANT SELECT ON public.provider_probe TO anon")
        roles_sql = (BOOTSTRAP / "create_homologation_worker.sql").read_text(encoding="utf-8")
        admin.execute(roles_sql)
        admin.execute(roles_sql)
        admin.execute(f"SET ROLE {OWNER_ROLE}")
        admin.execute("CREATE TABLE public.business_probe (id integer)")
        admin.execute("GRANT SELECT ON public.business_probe TO lastro_app, anon")
        admin.execute("CREATE TABLE public.alembic_version (version_num text)")
        admin.execute("GRANT SELECT ON public.alembic_version TO lastro_app")
        admin.execute(
            "CREATE FUNCTION public.lookup_probe() RETURNS integer "
            "LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog AS 'SELECT 1'"
        )
        admin.execute("GRANT EXECUTE ON FUNCTION public.lookup_probe() TO lastro_app, service_role")
        admin.execute(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO authenticated"
        )
        privilege_sql = (BOOTSTRAP / "restrict_homologation_privileges.sql").read_text(
            encoding="utf-8"
        )
        admin.execute(privilege_sql)
        admin.execute(privilege_sql)
        admin.execute("CREATE TABLE public.future_probe (id integer)")
        admin.execute("CREATE FUNCTION public.future_lookup() RETURNS integer AS 'SELECT 1' LANGUAGE sql")

        assert admin.execute(
            """
            SELECT rolcanlogin AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb),
                   has_database_privilege(oid, current_database(), 'CONNECT'),
                   has_schema_privilege(oid, 'public', 'CREATE')
              FROM pg_roles WHERE rolname = 'lastro_worker'
            """
        ).fetchone() == (True, True, False)
        for role in ("lastro_worker", "anon", "authenticated", "service_role"):
            assert admin.execute(
                """
                SELECT has_table_privilege(%s, 'public.business_probe', 'SELECT'),
                       has_table_privilege(%s, 'public.future_probe', 'SELECT'),
                       has_function_privilege(%s, 'public.lookup_probe()', 'EXECUTE'),
                       has_function_privilege(%s, 'public.future_lookup()', 'EXECUTE')
                """,
                (role, role, role, role),
            ).fetchone() == (False, False, False, False)
        assert admin.execute(
            """
            SELECT has_table_privilege('lastro_app', 'public.business_probe', 'SELECT'),
                   has_table_privilege('lastro_app', 'public.alembic_version', 'SELECT'),
                   has_function_privilege('lastro_app', 'public.lookup_probe()', 'EXECUTE'),
                   has_table_privilege('anon', 'public.provider_probe', 'SELECT')
            """
        ).fetchone() == (True, False, True, True)
        admin.rollback()


def test_alembic_upgrades_with_only_the_migration_url(fresh_database):
    """Migration jobs need no API credentials, for an empty database or an upgrade."""
    env = {**os.environ, "MIGRATIONS_DATABASE_URL": fresh_database.migrations_database_url}
    env.pop("DATABASE_URL", None)

    def alembic(*args):
        result = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        assert result.returncode == 0, "Alembic command failed"
        return result.stdout.strip()

    head = alembic("heads").split()[0]
    alembic("upgrade", head + "-1")
    with connect(fresh_database.conninfo(OWNER_ROLE)) as owner:
        owner.execute("CREATE TABLE public.upgrade_probe (id integer PRIMARY KEY)")
        owner.execute("INSERT INTO public.upgrade_probe VALUES (197)")
    alembic("upgrade", "head")
    alembic("upgrade", "head")
    assert head in alembic("current")
    with connect(fresh_database.conninfo(OWNER_ROLE)) as owner:
        assert owner.execute("SELECT id FROM public.upgrade_probe").fetchone() == (197,)
