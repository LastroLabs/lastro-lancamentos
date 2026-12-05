"""Fixtures shared by every test module.

`synthetic_fixtures_dir` (HAR-03, plan answer 3): the synthetic data that `hx fixtures build`
writes, generated once per test session in a temporary folder. Tests of any module use it
instead of reading `fixtures/` at the repository root, which is not versioned and does not
exist in a clean CI checkout.

Treat the folder as read-only: it is shared by the whole session. A test that needs to change
a file copies it to its own `tmp_path` first.

`postgres_server` (NUC-01): the disposable PostgreSQL, defined only here so that every folder
shares one container per test process (issue #93, DECISIONS §12, V1). Its helpers stay in
`tests/core/conftest.py`, loaded below under its own name, as `access` and `registry` do.
"""

import contextlib
import importlib
import importlib.util
import os
import secrets
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from _pytest.nodeid import coerce_node_id

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
GENERATOR_MODULE = "fixtures_sinteticas"  # tools/fixtures_sinteticas.py (HAR-03, D1)
FIXTURES_FOLDER = "fixtures"  # same name as the root folder, so `hx fixtures build --check` works

# Parallel runs (issue #93, plan D6, DECISIONS §12 V2): rules for tests in CODING_STANDARDS.md.
MAX_TEST_PROCESSES = 4
WEB_TESTS_DIR = Path(__file__).resolve().parent / "web"
WEB_GROUP = "web"

_CORE_MODULE = "_lastro_core_fixtures"
_CORE_PATH = Path(__file__).resolve().parent / "core" / "conftest.py"
_CORE_SPEC = importlib.util.spec_from_file_location(_CORE_MODULE, _CORE_PATH)
assert _CORE_SPEC is not None and _CORE_SPEC.loader is not None
_CORE = importlib.util.module_from_spec(_CORE_SPEC)
sys.modules[_CORE_MODULE] = _CORE
_CORE_SPEC.loader.exec_module(_CORE)


def pytest_xdist_auto_num_workers(config):
    """Processes for `-n auto` (pyproject addopts): up to 4 for a suite or folder.

    One file or one test (`path.py` or `path.py::name`, as each criterion of
    `hx feature verify`) runs in series: starting workers would cost more than it saves.
    """
    for argument in config.args:
        if "::" in argument or argument.endswith(".py"):
            return 0
    cpus = os.cpu_count() or 1
    return min(MAX_TEST_PROCESSES, cpus) if cpus > 1 else 0


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    """The WEB-01 tests share web/node_modules and web/dist: one group, so one process."""
    for item in items:
        if item.path.is_relative_to(WEB_TESTS_DIR):
            item.add_marker(pytest.mark.xdist_group(WEB_GROUP))


@pytest.hookimpl(trylast=True, specname="pytest_collection_modifyitems")
def pytest_apply_xdist_group(items):
    """Make `--dist loadgroup` work with pytest 9.2 (DECISIONS §17).

    pytest-xdist 3.8 writes the `@group` suffix to `item._nodeid`, which pytest 9.2 no longer
    reads: without this, the grouped tests spread over the processes. Runs after xdist's hook
    and is a no-op when the node id already has the suffix.
    """
    for item in items:
        grouped = getattr(item, "_nodeid", None)  # set only by pytest-xdist
        if grouped and grouped != item.nodeid:
            item._id = coerce_node_id(grouped)


def _own_network(container):
    """Compose network of the container running the tests; None outside a container.

    Inside the `dev` service the host name is the container id, which the docker-proxy lets us
    inspect.
    """
    if not Path("/.dockerenv").exists():
        return None
    client = container.get_docker_client().client
    networks = client.containers.get(socket.gethostname()).attrs["NetworkSettings"]["Networks"]
    return next(iter(networks), None)


@pytest.fixture(scope="session")
def postgres_server():
    postgres_module = _CORE._require("testcontainers.postgres", "plan D1")
    admin_pw = _CORE._new_pw()
    container = postgres_module.PostgresContainer(
        _CORE.POSTGRES_IMAGE,
        username=_CORE.SUPERUSER,
        password=admin_pw,
        dbname="postgres",
        driver=None,
    )
    # Thrown away at the end of the session: no need to survive a crash (DECISIONS §17).
    container.with_command(
        "postgres -c fsync=off -c synchronous_commit=off -c full_page_writes=off"
    )
    # The finally also covers a failed start or wait: with Ryuk disabled (plan D1), nothing
    # else would remove a container that was created but never became ready.
    try:
        try:
            # On the same network, each query skips the round trip through the Docker host
            # (about ten times faster on Docker Desktop; DECISIONS §17).
            network = _own_network(container)
            if network:
                container.with_kwargs(network=network)
            container.start()
        except Exception as error:  # noqa: BLE001 (docker, proxy or timeout: all become one clear failure)
            pytest.fail(
                "Could not start the test PostgreSQL through Testcontainers. Check that Docker is "
                "running and that the 'docker-proxy' service (profile 'dev') is up and allows "
                f"creating containers. Cause: {type(error).__name__}: {error}"
            )
        if network:
            host, port = container.get_wrapped_container().name, 5432
        else:
            host, port = container.get_container_host_ip(), int(container.get_exposed_port(5432))
        server = _CORE.PostgresServer(
            host=host,
            port=port,
            superuser_password=admin_pw,
            owner_password=_CORE._new_pw(),
            app_password=_CORE._new_pw(),
        )
        roles_sql = _CORE.CREATE_ROLES_SQL
        if not roles_sql.is_file():
            pytest.fail(f"Missing roles script: {roles_sql.relative_to(REPO_ROOT)} (plan D5)")
        admin = _CORE.FreshDatabase(server=server, name="postgres").conninfo(_CORE.SUPERUSER)
        with _CORE.connect(admin) as conn, conn.cursor() as cursor:
            cursor.execute(roles_sql.read_text(encoding="utf-8"))
            _CORE._set_password(cursor, _CORE.OWNER_ROLE, server.owner_password)
            _CORE._set_password(cursor, _CORE.APP_ROLE, server.app_password)
        yield server
    finally:
        container.stop()


class _DatabaseTemplates:
    """One migrated database per Alembic revision, cloned for each test (issue #93, plan D3).

    Running the migrations costs ~5 s per database; `CREATE DATABASE ... TEMPLATE` copies a
    migrated one in a fraction of a second. A template is migrated the first time a revision
    is asked for, by the same `alembic upgrade` the fixtures ran before, then closed to
    connections, because the copy needs it idle. Tests that move between revisions keep using
    `fresh_database` and run Alembic themselves: that is what they prove.
    """

    def __init__(self, server):
        self._server = server
        self._names = {}

    def _database(self, name):
        return _CORE.FreshDatabase(server=self._server, name=name)

    def _execute(self, query):
        with _CORE.connect(self._database("postgres").conninfo(_CORE.SUPERUSER)) as conn:
            conn.execute(query)

    def _template(self, revision):
        if revision in self._names:
            return self._names[revision]
        sql = _CORE._psycopg().sql
        name = f"template_{revision}_{secrets.token_hex(4)}"
        self._execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(name), sql.Identifier(_CORE.OWNER_ROLE)
            )
        )
        result = _alembic_upgrade(self._database(name), revision)
        if result.returncode != 0:
            pytest.fail(
                f"ERRO: o banco-modelo na revisão {revision} não foi criado.\n"
                f"MOTIVO: `alembic upgrade {revision}` falhou (saída abaixo).\n"
                f"CORREÇÃO: rode `pytest -n 0 <teste>` para ver a falha em série e corrija "
                f"a migração.\n"
                f"{_CORE.process_output(result)}"
            )
        self._execute(
            sql.SQL("ALTER DATABASE {} WITH ALLOW_CONNECTIONS false").format(sql.Identifier(name))
        )
        self._names[revision] = name
        return name

    @contextlib.contextmanager
    def cloned(self, revision):
        """New database at `revision`, owned by `lastro_owner`, dropped when the block ends."""
        sql = _CORE._psycopg().sql
        template = self._template(revision)
        name = f"test_{secrets.token_hex(6)}"
        self._execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE {} OWNER {}").format(
                sql.Identifier(name), sql.Identifier(template), sql.Identifier(_CORE.OWNER_ROLE)
            )
        )
        try:
            yield self._database(name)
        finally:
            self._drop(name)

    def _drop(self, name):
        sql = _CORE._psycopg().sql
        self._execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))

    def drop_templates(self):
        for name in self._names.values():
            self._drop(name)
        self._names.clear()


def _alembic_upgrade(database, revision):
    """`alembic upgrade <revision>` as the migration owner, as the fixtures ran it before."""
    return subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", revision],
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


@pytest.fixture(scope="session")
def database_templates(postgres_server):
    """Factory of migrated databases: `with database_templates.cloned("head") as db: ...`."""
    templates = _DatabaseTemplates(postgres_server)
    try:
        yield templates
    finally:
        templates.drop_templates()


@pytest.fixture(scope="session")
def synthetic_fixtures_dir(tmp_path_factory):
    """Folder with the files of the default seed, the same bytes `hx fixtures build` writes."""
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    # Imported here, not at the top: modules that never ask for the fixture do not load it.
    generator = importlib.import_module(GENERATOR_MODULE)

    folder = tmp_path_factory.mktemp("synthetic") / FIXTURES_FOLDER
    for relative, data in generator.gerar_arquivos().items():
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return folder


# ---------------------------------------------------------------------------
# HAR-06: `demo_world`, the shared test world of the demo
# ---------------------------------------------------------------------------

DEMO_SEED = 1  # the default seed of the generator, the one `hx fixtures build` writes
DEMO_BASE_URL = (
    "https://testserver"  # the session cookie is `Secure`: plain http drops it
)
DEMO_SESSION_PATH = "/api/v1/session"
DEMO_TOOLS_MODULE = "demo"  # tools/demo.py (HAR-06)


def _demo_partner_key(name):
    """Same normalization as the CAD-07 partner route: upper case, no accent, single spaces."""
    import unicodedata

    decomposed = unicodedata.normalize("NFKD", name.upper())
    return " ".join(
        "".join(c for c in decomposed if not unicodedata.combining(c)).split()
    )


def _demo_parent(classification, present):
    """Longest proper prefix of the classification present in the chart (CAD-02, T2)."""
    for length in range(len(classification) - 1, 0, -1):
        if classification[:length] in present:
            return classification[:length]
    return None


class DemoWorld:
    """What `demo_world` wrote: ids by synthetic name and signed-in clients by person.

    Ids are `str`. Names are the ones of `cadastro.json` (`ESC-1`, `contador_a`, `EMP-1`,
    `Conta movimento`) and ledger codes go without dots (`2102`).
    """

    __slots__ = (
        "_bank_accounts",
        "_clients",
        "_firms",
        "_ledger_accounts",
        "_members",
        "_passwords",
        "database",
        "settings",
    )

    def __init__(
        self,
        database,
        settings,
        firms,
        members,
        clients,
        bank_accounts,
        ledger_accounts,
        passwords,
    ):
        self.database = database
        self.settings = settings
        self._firms = dict(firms)
        self._members = dict(members)
        self._clients = dict(clients)
        self._bank_accounts = dict(bank_accounts)
        self._ledger_accounts = dict(ledger_accounts)
        self._passwords = dict(passwords)

    def __repr__(self):
        return f"DemoWorld(database={self.database.name!r})"  # never the passwords

    @staticmethod
    def _lookup(table, key, what):
        try:
            return table[key]
        except KeyError:
            raise KeyError(
                f"{what} {key!r} is not in the demo world ({sorted(table)})"
            ) from None

    def firm_id(self, firm):
        return self._lookup(self._firms, firm, "firm")

    def member_id(self, handle):
        return self._lookup(self._members, handle, "person")

    def client_id(self, client):
        return self._lookup(self._clients, client, "client")

    def bank_account_id(self, client, nickname):
        return self._lookup(self._bank_accounts, (client, nickname), "bank account")

    def ledger_account_id(self, client, code):
        return self._lookup(
            self._ledger_accounts, (client, code.replace(".", "")), "account"
        )

    def app_client(self, app=None):
        """A `TestClient` without a session (public routes). Pass `app` to override deps."""
        from fastapi.testclient import TestClient

        from lastro.api.app import create_app

        return TestClient(
            app if app is not None else create_app(settings=self.settings),
            base_url=DEMO_BASE_URL,
        )

    def client_as(self, handle, app=None):
        """A new `TestClient` signed in as `handle`; each call opens its own session."""
        password = self._lookup(self._passwords, handle, "person")
        client = self.app_client(app)
        response = client.post(
            DEMO_SESSION_PATH, json={"username": handle, "password": password}
        )
        if response.status_code != 200:
            client.close()
            raise RuntimeError(
                f"demo_world: sign-in of {handle} failed ({response.status_code})"
            )
        return client


def _seed_demo_world(conn, registry, cnpjs, hash_password, display_name):
    """Write the synthetic registry as superuser; returns the id tables of `DemoWorld`."""
    firms, members, clients, bank_accounts, ledger, passwords = {}, {}, {}, {}, {}, {}

    def one(query, params):
        return str(conn.execute(query, params).fetchone()[0])

    for firm in registry["escritorios"]:
        firm_id = one(
            "INSERT INTO escritorio (nome) VALUES (%s) RETURNING id", (firm["id"],)
        )
        firms[firm["id"]] = firm_id
        manager_id = None
        for person in firm["usuarios"]:
            handle = person["handle"]
            passwords[handle] = secrets.token_urlsafe(16)
            user_id = one(
                "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
                " VALUES (%s, %s, %s) RETURNING id",
                (handle, display_name(handle), hash_password(passwords[handle])),
            )
            members[handle] = one(
                "INSERT INTO membro (escritorio_id, usuario_id, papel) VALUES (%s, %s, %s)"
                " RETURNING id",
                (firm_id, user_id, person["papel"]),
            )
            if person["papel"] == "chefe":
                manager_id = members[handle]

        for client in firm["clientes"]:
            key = client["id"]
            client_id = one(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (firm_id, client["nome"], cnpjs[key]),
            )
            clients[key] = client_id
            responsible = members[client["responsavel"]]
            conn.execute(
                "INSERT INTO atribuicao (escritorio_id, cliente_id, membro_id, atribuido_por,"
                " inicio) VALUES (%s, %s, %s, %s, now())",
                (firm_id, client_id, responsible, manager_id),
            )
            for account in client["contas_bancarias"]:
                bank_accounts[(key, account["apelido"])] = one(
                    "INSERT INTO conta_bancaria (escritorio_id, cliente_id, banco, apelido)"
                    " VALUES (%s, %s, %s, %s) RETURNING id",
                    (firm_id, client_id, account["banco"], account["apelido"]),
                )
            for partner in client["socios"]:
                conn.execute(
                    "INSERT INTO socio (escritorio_id, cliente_id, nome, nome_normalizado)"
                    " VALUES (%s, %s, %s, %s)",
                    (
                        firm_id,
                        client_id,
                        partner["nome"],
                        _demo_partner_key(partner["nome"]),
                    ),
                )
            ledger.update(
                _seed_demo_chart(
                    conn, firm_id, client_id, key, responsible, client["plano"]
                )
            )
    return firms, members, clients, bank_accounts, ledger, passwords


def _seed_demo_chart(conn, firm_id, client_id, key, imported_by, chart):
    """Current chart stored as the CAD-05 load stores it (docs/modulos/registry.md).

    Version 1, `publicado`, imported and published at the same instant; parents before
    children, because the parent foreign key is not deferrable; `codigo` without dots;
    `cliente.plano_atual_id` set last. The transitory account is CAD-06's: left empty.
    """
    chart_id = str(
        conn.execute(
            "INSERT INTO plano_contas (escritorio_id, cliente_id, versao, importado_por,"
            " importado_em, publicado_em, situacao)"
            " VALUES (%s, %s, 1, %s, now(), now(), 'publicado') RETURNING id",
            (firm_id, client_id, imported_by),
        ).fetchone()[0]
    )
    present = {entry["classificacao"] for entry in chart}
    ids = {}
    for entry in sorted(
        chart, key=lambda item: (len(item["classificacao"]), item["classificacao"])
    ):
        code = entry["classificacao"]
        parent = _demo_parent(code, present)
        ids[code] = str(
            conn.execute(
                "INSERT INTO conta_contabil (escritorio_id, cliente_id, plano_id, codigo, nome,"
                " pai_id, codigo_reduzido, tipo) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
                " RETURNING id",
                (
                    firm_id,
                    client_id,
                    chart_id,
                    code,
                    entry["nome"],
                    ids[parent] if parent else None,
                    entry["reduzido"],
                    entry["tipo"],
                ),
            ).fetchone()[0]
        )
    conn.execute(
        "UPDATE cliente SET plano_atual_id = %s WHERE escritorio_id = %s AND id = %s",
        (chart_id, firm_id, client_id),
    )
    return {(key, code): account_id for code, account_id in ids.items()}


@pytest.fixture
def demo_world(database_templates, synthetic_fixtures_dir):
    """The synthetic registry of seed 1 written into a fresh `head` database (HAR-06, c1, c2).

    Firms, people (random password each), clients (CNPJ from `cnpjs_dos_clientes`, in memory
    only), assignments, bank accounts, partners and the current chart of each client. No
    period, link or upload: each feature builds its own starting state. Usage::

        def test_something(demo_world):
            with demo_world.client_as("contador_a") as client:
                client.get(f"/api/v1/clients/{demo_world.client_id('EMP-1')}")

    Function scope, because tests change the database; the clone of the `head` template is
    fast (issue #93). `lastro` is imported here, so modules that never ask for it skip the app.
    """
    import json

    from lastro.access.service import hash_password
    from lastro.core.config import Settings

    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    generator = importlib.import_module(GENERATOR_MODULE)
    demo_tools = importlib.import_module(DEMO_TOOLS_MODULE)

    registry = json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )
    cnpjs = generator.cnpjs_dos_clientes(DEMO_SEED)

    with database_templates.cloned("head") as database:
        # One transaction: a failed seed never leaves half a world behind.
        with _CORE.connect(
            database.conninfo(_CORE.SUPERUSER), autocommit=False
        ) as conn:
            ids = _seed_demo_world(
                conn, registry, cnpjs, hash_password, demo_tools.nome_de_exibicao
            )
        settings = Settings(
            database_url=database.database_url,
            migrations_database_url=database.migrations_database_url,
        )
        yield DemoWorld(database, settings, *ids)
