"""NUC-06 c6: order of the steps in `statement_flow.classify_statement`.

The statement is `concluida` only after the questions step; a failure there keeps the
suggestions and still ends `concluida`. Plan D2: `statement_flow` calls
`lastro.questions.service` through the module, so the test swaps `create_questions`.
"""

import asyncio
import logging

from nuc06_support import DECEMBER, NOVEMBER, seed_statement, superuser
from sqlalchemy.exc import IntegrityError

from lastro.core.db import Database

SOURCES = {"regra", "historico", "parecidas", "ia", "nenhuma", "cliente"}
ENTRIES = [("TARIFA PACOTE SERVICOS", -1_500), ("PIX RECEBIDO CONTRAPARTE EXEMPLO", 25_000)]


def _state(world, statement_id):
    with superuser(world) as db:
        return db.execute(
            "SELECT classificacao FROM extrato WHERE id = %s", (statement_id,)
        ).fetchone()[0]


def _current_suggestions(world, statement_id):
    with superuser(world) as db:
        return db.execute(
            "SELECT count(*) FROM sugestao s JOIN movimentacao m"
            " ON m.escritorio_id = s.escritorio_id AND m.id = s.movimentacao_id"
            " WHERE m.extrato_id = %s AND s.atual",
            (statement_id,),
        ).fetchone()[0]


def _classify(world, statement_id):
    from lastro.api.statement_flow import classify_statement

    async def run():
        database = Database(world.settings.database_url)
        try:
            return await classify_statement(
                database, None, None, world.firm_id("ESC-1"), world.client_id("EMP-1"),
                statement_id,
            )
        finally:
            await database.dispose()

    return asyncio.run(run())


def test_nuc06_c6_ordem_statement_flow(demo_world, monkeypatch, caplog):
    from lastro.questions import service as questions

    # 1. The questions step sees the suggestions stored and the statement not yet ready.
    statement_id, _, _ = seed_statement(demo_world, ENTRIES, month=DECEMBER)
    seen = []

    async def recording_create_questions(
        db, firm_id, client_id, statement, now, reviewed_ids
    ):
        assert callable(reviewed_ids)
        seen.append(
            (statement, _state(demo_world, statement), _current_suggestions(demo_world, statement))
        )
        return 0

    monkeypatch.setattr(questions, "create_questions", recording_create_questions)
    counts = _classify(demo_world, statement_id)

    assert seen == [(statement_id, "aguardando", 2)]
    assert _state(demo_world, statement_id) == "concluida"
    assert counts is not None and set(counts) == SOURCES
    assert counts["nenhuma"] == 2 and counts["cliente"] == 0

    # 2. A database error while creating questions: suggestions kept, statement ready.
    statement_id, _, _ = seed_statement(demo_world, ENTRIES, month=NOVEMBER)

    async def failing_create_questions(*_args, **_kwargs):
        raise IntegrityError("INSERT INTO pergunta", {}, Exception("DETALHE-SINTETICO-NUC06"))

    monkeypatch.setattr(questions, "create_questions", failing_create_questions)
    with caplog.at_level(logging.INFO):
        counts = _classify(demo_world, statement_id)

    assert _state(demo_world, statement_id) == "concluida"
    assert _current_suggestions(demo_world, statement_id) == 2
    assert counts is not None and set(counts) == SOURCES
    assert "IntegrityError" in caplog.text
    assert "DETALHE-SINTETICO-NUC06" not in caplog.text  # only the type of the error
