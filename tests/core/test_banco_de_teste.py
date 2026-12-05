"""The disposable PostgreSQL of the suite is set up for speed (DECISIONS §17).

It is thrown away at the end of the session, so it does not need to survive a crash. Inside the
`dev` container it is reached over the Compose network, not through the Docker host, where each
query cost about ten times more.
"""

from pathlib import Path

from conftest import SUPERUSER, FreshDatabase, connect

DURABILITY_SETTINGS = ("fsync", "synchronous_commit", "full_page_writes")


def test_banco_de_teste_nao_forca_gravacao_em_disco(postgres_server):
    admin = FreshDatabase(server=postgres_server, name="postgres").conninfo(SUPERUSER)
    with connect(admin) as conn:
        values = {
            name: conn.execute("SELECT current_setting(%s)", (name,)).fetchone()[0]
            for name in DURABILITY_SETTINGS
        }
    assert values == {name: "off" for name in DURABILITY_SETTINGS}


def test_banco_de_teste_usa_a_rede_do_conteiner(postgres_server):
    if not Path("/.dockerenv").exists():
        return  # outside a container there is no shared network to use
    assert postgres_server.host != "host.docker.internal"
    assert postgres_server.port == 5432
