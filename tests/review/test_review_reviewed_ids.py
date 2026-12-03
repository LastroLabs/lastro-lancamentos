"""Seam of INT-01 and REV-01: which transactions the accountant already reviewed.

`review.service.reviewed_transaction_ids` is the single definition of "reviewed" for both
features: INT-01 does not classify those lines again (c5) and REV-01 counts them in
`reviewed_count` (c1). "Reviewed" means at least one row in `revisao`, whatever the action,
including `pendente`.

The starting state is written as superuser (no upload or classification service needed):
one period, upload and statement per client, with synthetic transactions.
"""

import asyncio
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from sqlalchemy import text

from lastro.core.db import Database, use_firm
from lastro.review import service as review_service

SUPERUSER = "postgres"
RESPONSIBLE = {"EMP-1": "contador_a", "EMP-2": "contador_b", "EMP-9": "contador_x"}
FIRM_OF = {"EMP-1": "ESC-1", "EMP-2": "ESC-1", "EMP-9": "ESC-2"}
REPO_SRC = Path(__file__).resolve().parents[2] / "src"


# ---------------------------------------------------------------------------
# Starting state, written as superuser
# ---------------------------------------------------------------------------


def _superuser(world):
    return psycopg.connect(**world.database.conninfo(SUPERUSER), autocommit=True)


def _seed_transactions(world, client_key, total):
    """Period 10/2026, one upload and one statement of `client_key` with `total` lines."""
    firm = world.firm_id(FIRM_OF[client_key])
    client = world.client_id(client_key)
    bank = world.bank_account_id(client_key, "Conta movimento")
    member = world.member_id(RESPONSIBLE[client_key])

    def one(conn, query, params):
        return str(conn.execute(query, params).fetchone()[0])

    with _superuser(world) as conn:
        period = one(
            conn,
            "INSERT INTO competencia (escritorio_id, cliente_id, mes)"
            " VALUES (%s, %s, '2026-10-01') RETURNING id",
            (firm, client),
        )
        upload = one(
            conn,
            "INSERT INTO envio (escritorio_id, cliente_id, competencia_id,"
            " conta_bancaria_id, origem, enviado_por, nome_arquivo, tamanho_bytes, sha256,"
            " conteudo, recebido_em) VALUES (%s, %s, %s, %s, 'contador', %s,"
            " 'sintetico.ofx', 1, %s, %s, now()) RETURNING id",
            (firm, client, period, bank, member, "0" * 64, b"x"),
        )
        statement = one(
            conn,
            "INSERT INTO extrato (escritorio_id, cliente_id, envio_id, conta_bancaria_id,"
            " competencia_id, mes, soma_centavos, criado_em)"
            " VALUES (%s, %s, %s, %s, %s, '2026-10-01', 0, now()) RETURNING id",
            (firm, client, upload, bank, period),
        )
        return [
            one(
                conn,
                "INSERT INTO movimentacao (escritorio_id, cliente_id, extrato_id,"
                " conta_bancaria_id, ordem, data, valor_centavos, descricao)"
                " VALUES (%s, %s, %s, %s, %s, '2026-10-01', -100, 'LANCAMENTO SINTETICO')"
                " RETURNING id",
                (firm, client, statement, bank, order),
            )
            for order in range(total)
        ]


def _review(world, client_key, transaction_id, action):
    """One decision of the client's responsible on the transaction."""
    with _superuser(world) as conn:
        conn.execute(
            "INSERT INTO revisao (escritorio_id, cliente_id, movimentacao_id, acao,"
            " conta_de, conta_para, membro_id, revisada_em)"
            " VALUES (%s, %s, %s, %s, NULL, %s, %s, now())",
            (
                world.firm_id(FIRM_OF[client_key]),
                world.client_id(client_key),
                transaction_id,
                action,
                None if action == "pendente" else "4102",
                world.member_id(RESPONSIBLE[client_key]),
            ),
        )


def _count_reviews(world):
    with _superuser(world) as conn:
        return conn.execute("SELECT count(*) FROM revisao").fetchone()[0]


# ---------------------------------------------------------------------------
# Calling the service as the API would: `lastro_app`, with `use_firm`
# ---------------------------------------------------------------------------


def _ask(world, session_firm_key, firm_id, client_id, transaction_ids):
    """Call the service in a session of `session_firm_key`, with the given arguments."""

    async def run():
        database = Database(world.settings.database_url)
        try:
            async with database.sessionmaker() as db:
                if session_firm_key is not None:
                    await use_firm(db, UUID(world.firm_id(session_firm_key)))
                return await review_service.reviewed_transaction_ids(
                    db, firm_id, client_id, transaction_ids
                )
        finally:
            await database.dispose()

    return asyncio.run(run())


def _ask_as_responsible(world, client_key, transaction_ids):
    firm_key = FIRM_OF[client_key]
    return _ask(
        world,
        firm_key,
        world.firm_id(firm_key),
        world.client_id(client_key),
        transaction_ids,
    )


# ---------------------------------------------------------------------------
# What counts as reviewed
# ---------------------------------------------------------------------------


def test_seam_every_action_counts_as_reviewed_including_pending(demo_world):
    accepted, changed, left_pending, untouched = _seed_transactions(
        demo_world, "EMP-1", 4
    )
    _review(demo_world, "EMP-1", accepted, "aceitar")
    _review(demo_world, "EMP-1", changed, "trocar")
    _review(demo_world, "EMP-1", left_pending, "pendente")

    found = _ask_as_responsible(
        demo_world, "EMP-1", [accepted, changed, left_pending, untouched]
    )

    assert found == {accepted, changed, left_pending}


def test_seam_several_reviews_of_one_line_count_once(demo_world):
    first, second = _seed_transactions(demo_world, "EMP-1", 2)
    for action in ("pendente", "trocar", "aceitar", "pendente"):
        _review(demo_world, "EMP-1", first, action)

    found = _ask_as_responsible(demo_world, "EMP-1", [first, second])

    assert found == {first}
    assert isinstance(found, set)


def test_seam_answers_only_about_the_ids_asked(demo_world):
    asked, reviewed_but_not_asked = _seed_transactions(demo_world, "EMP-1", 2)
    _review(demo_world, "EMP-1", reviewed_but_not_asked, "aceitar")

    assert _ask_as_responsible(demo_world, "EMP-1", [asked]) == set()


def test_seam_nothing_reviewed_gives_an_empty_set(demo_world):
    ids = _seed_transactions(demo_world, "EMP-1", 3)

    assert _ask_as_responsible(demo_world, "EMP-1", ids) == set()


# ---------------------------------------------------------------------------
# Input edges
# ---------------------------------------------------------------------------


def test_seam_empty_input_gives_an_empty_set(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")

    assert _ask_as_responsible(demo_world, "EMP-1", []) == set()
    assert _ask_as_responsible(demo_world, "EMP-1", ()) == set()


def test_seam_repeated_ids_are_answered_once(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")

    assert _ask_as_responsible(demo_world, "EMP-1", [line, line, line]) == {line}


def test_seam_malformed_and_unknown_ids_are_ignored_without_error(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")
    junk = ["", "abc", "1", "' OR 1=1 --", str(uuid4()), line + "0"]

    assert _ask_as_responsible(demo_world, "EMP-1", junk) == set()
    assert _ask_as_responsible(demo_world, "EMP-1", [*junk, line]) == {line}


def test_seam_ids_in_other_spellings_come_back_canonical(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")
    spellings = [line.upper(), line.replace("-", ""), f"{{{line}}}", UUID(line)]

    for spelling in spellings:
        assert _ask_as_responsible(demo_world, "EMP-1", [spelling]) == {line}, spelling


def test_seam_any_iterable_of_ids_is_accepted(demo_world):
    first, second = _seed_transactions(demo_world, "EMP-1", 2)
    _review(demo_world, "EMP-1", first, "aceitar")

    assert _ask_as_responsible(demo_world, "EMP-1", (first, second)) == {first}
    assert _ask_as_responsible(demo_world, "EMP-1", {first, second}) == {first}
    assert _ask_as_responsible(demo_world, "EMP-1", iter([first, second])) == {first}


def test_seam_many_ids_in_one_call(demo_world):
    ids = _seed_transactions(demo_world, "EMP-1", 40)
    reviewed = set(ids[::3])
    for line in reviewed:
        _review(demo_world, "EMP-1", line, "aceitar")
    noise = [str(uuid4()) for _ in range(5000)]

    assert _ask_as_responsible(demo_world, "EMP-1", [*noise, *ids]) == reviewed


def test_seam_more_ids_than_the_postgres_parameter_limit(demo_world):
    """PostgreSQL takes at most 65535 parameters per query: one per id would break here."""
    ids = _seed_transactions(demo_world, "EMP-1", 2)
    _review(demo_world, "EMP-1", ids[1], "aceitar")
    noise = [str(uuid4()) for _ in range(70_000)]

    assert _ask_as_responsible(demo_world, "EMP-1", [*noise, *ids]) == {ids[1]}


# ---------------------------------------------------------------------------
# Isolation: client, firm and the session's firm
# ---------------------------------------------------------------------------


def test_seam_reviews_of_another_client_of_the_same_firm_stay_out(demo_world):
    emp1 = _seed_transactions(demo_world, "EMP-1", 2)
    emp2 = _seed_transactions(demo_world, "EMP-2", 2)
    for client_key, lines in (("EMP-1", emp1), ("EMP-2", emp2)):
        for line in lines:
            _review(demo_world, client_key, line, "aceitar")

    assert _ask_as_responsible(demo_world, "EMP-1", [*emp1, *emp2]) == set(emp1)
    assert _ask_as_responsible(demo_world, "EMP-2", [*emp1, *emp2]) == set(emp2)


def test_seam_reviews_of_another_firm_stay_out(demo_world):
    emp1 = _seed_transactions(demo_world, "EMP-1", 1)
    emp9 = _seed_transactions(demo_world, "EMP-9", 1)
    _review(demo_world, "EMP-1", emp1[0], "aceitar")
    _review(demo_world, "EMP-9", emp9[0], "aceitar")
    esc1, esc2 = demo_world.firm_id("ESC-1"), demo_world.firm_id("ESC-2")
    emp1_id, emp9_id = demo_world.client_id("EMP-1"), demo_world.client_id("EMP-9")

    # The session of ESC-1 asking about the client of ESC-2, with either firm id.
    assert _ask(demo_world, "ESC-1", esc1, emp9_id, emp9) == set()
    assert _ask(demo_world, "ESC-1", esc2, emp9_id, emp9) == set()
    # The session of ESC-2 asking about the client of ESC-1, with either firm id.
    assert _ask(demo_world, "ESC-2", esc2, emp1_id, emp1) == set()
    assert _ask(demo_world, "ESC-2", esc1, emp1_id, emp1) == set()


def test_seam_session_without_firm_sees_nothing(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")

    found = _ask(
        demo_world,
        None,
        demo_world.firm_id("ESC-1"),
        demo_world.client_id("EMP-1"),
        [line],
    )

    assert found == set()


def test_seam_malformed_firm_or_client_gives_an_empty_set(demo_world):
    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    _review(demo_world, "EMP-1", line, "aceitar")
    firm, client = demo_world.firm_id("ESC-1"), demo_world.client_id("EMP-1")

    assert _ask(demo_world, "ESC-1", "abc", client, [line]) == set()
    assert _ask(demo_world, "ESC-1", firm, "abc", [line]) == set()
    assert _ask(demo_world, "ESC-1", firm, "", [line]) == set()
    assert _ask(demo_world, "ESC-1", firm, str(uuid4()), [line]) == set()


# ---------------------------------------------------------------------------
# Transaction: reads only, never commits, sees what the caller wrote
# ---------------------------------------------------------------------------


def test_seam_reads_only(demo_world):
    ids = _seed_transactions(demo_world, "EMP-1", 3)
    _review(demo_world, "EMP-1", ids[0], "aceitar")
    before = _count_reviews(demo_world)

    _ask_as_responsible(demo_world, "EMP-1", ids)

    assert _count_reviews(demo_world) == before


def test_seam_sees_an_uncommitted_review_and_does_not_commit_it(demo_world):
    """REV-01 writes the review and may ask in the same transaction; the caller commits."""
    from lastro.review.models import Review

    (line,) = _seed_transactions(demo_world, "EMP-1", 1)
    firm, client = demo_world.firm_id("ESC-1"), demo_world.client_id("EMP-1")

    async def run():
        database = Database(demo_world.settings.database_url)
        try:
            async with database.sessionmaker() as db:
                await use_firm(db, UUID(firm))
                db.add(
                    Review(
                        escritorio_id=UUID(firm),
                        cliente_id=UUID(client),
                        movimentacao_id=UUID(line),
                        acao="aceitar",
                        conta_de=None,
                        conta_para="4102",
                        membro_id=UUID(demo_world.member_id("contador_a")),
                        revisada_em=datetime.now(UTC),
                    )
                )
                await db.flush()
                inside = await review_service.reviewed_transaction_ids(
                    db, firm, client, [line]
                )
                still_open = db.in_transaction()
                await db.rollback()
                after = await review_service.reviewed_transaction_ids(
                    db, firm, client, [line]
                )
                setting = await db.scalar(
                    text("SELECT current_setting('app.firm_id', true)")
                )
                return inside, still_open, after, setting
        finally:
            await database.dispose()

    inside, still_open, after, setting = asyncio.run(run())

    assert inside == {line}
    assert still_open, "the service must not commit or close the caller's transaction"
    assert after == set()
    assert setting == firm
    assert _count_reviews(demo_world) == 0


# ---------------------------------------------------------------------------
# The ORM model of `revisao` works on its own
# ---------------------------------------------------------------------------


def test_seam_review_model_resolves_its_foreign_keys_when_imported_alone():
    """Writing a review through the ORM must not need another module to be imported first.

    Without it, the first flush of a `Review` fails with `NoReferencedTableError`, because
    `revisao` points to `movimentacao` (decision F4, `DECISIONS.md`).
    """
    script = (
        "from lastro.review.models import Review\n"
        "print(sorted({fk.column.table.name for fk in Review.__table__.foreign_keys}))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        env={**os.environ, "PYTHONPATH": str(REPO_SRC)},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr[-1500:]
    assert result.stdout.strip() == "['membro', 'movimentacao']"
