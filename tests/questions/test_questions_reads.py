"""NUC-06 c7: reads published for REV-02, ENV-06 and EXP-01 (plan R13, D4 and D5).

`answers_for`, `count_open`, `open_questions_for` (questions) and `last_export` (export),
over questions and exports seeded straight into the 0010 tables. Synthetic data only.
"""

import asyncio
from datetime import date, timedelta
from hashlib import sha256
from uuid import uuid4

from nuc06_support import (
    DECEMBER,
    NOVEMBER,
    NOW,
    client_session,
    seed_statement,
    superuser,
)

EXPENSE_LABEL = "Pagamento de fornecedor ou despesa da empresa"


def _question(db, world, period_id, state, sign, lines, **extra):
    """Insert one question and its lines; `lines` is [(transaction_id, viva), ...]."""
    scope = (world.firm_id("ESC-1"), world.client_id("EMP-1"))
    question_id = uuid4()
    db.execute(
        "INSERT INTO pergunta (escritorio_id, cliente_id, id, competencia_id, padrao,"
        " sinal, situacao, resposta, criada_em, respondida_em, cancelada_por, cancelada_em)"
        " VALUES (%s, %s, %s, %s, 'PADRAO SINTETICO', %s, %s, %s, %s, %s, %s, %s)",
        (*scope, question_id, period_id, sign, state, extra.get("answer"), NOW,
         extra.get("answered_at"), extra.get("cancelled_by"), extra.get("cancelled_at")),
    )
    for transaction_id, alive in lines:
        db.execute(
            "INSERT INTO pergunta_movimentacao (escritorio_id, cliente_id, id, pergunta_id,"
            " movimentacao_id, viva) VALUES (%s, %s, %s, %s, %s, %s)",
            (*scope, uuid4(), question_id, transaction_id, alive),
        )
    return str(question_id)


def _export(db, world, period_id, month, generated_at, lines):
    scope = (world.firm_id("ESC-1"), world.client_id("EMP-1"))
    export_id = uuid4()
    content = f"PLANILHA SINTETICA {generated_at.isoformat()}".encode()
    db.execute(
        "INSERT INTO exportacao (escritorio_id, cliente_id, id, competencia_id, mes, formato,"
        " nome_arquivo, conteudo, sha256, linhas, linhas_transitoria, entradas_centavos,"
        " saidas_centavos, gerada_por, gerada_em)"
        " VALUES (%s, %s, %s, %s, %s, 'planilha_dominio', %s, %s, %s, %s, 1, 25000, 9000,"
        " %s, %s)",
        (*scope, export_id, period_id, month, f"exportacao-{lines}.xlsx", content,
         sha256(content).hexdigest(), lines, world.member_id("contador_a"), generated_at),
    )
    return str(export_id)


def test_nuc06_c7_leituras(demo_world):
    from lastro.export.service import last_export
    from lastro.questions.service import answers_for, count_open, open_questions_for

    _, december, lines = seed_statement(
        demo_world,
        [
            ("PAGTO FORNECEDOR EXEMPLO", -4_000),   # L1, answered question
            ("PAGTO FORNECEDOR EXEMPLO", -5_000),   # L2, answered question
            ("PIX RECEBIDO CONTRAPARTE", 25_000),   # L3, open question, alive
            ("PIX RECEBIDO CONTRAPARTE", 10_000),   # L4, open question, left it
            ("PIX ENVIADO CONTRAPARTE", -3_000),    # L5, cancelled question
            ("TARIFA PACOTE SERVICOS", -1_500),     # L6, no question
        ],
        month=DECEMBER,
    )
    _, november, [n1] = seed_statement(
        demo_world, [("PIX RECEBIDO OUTRO MES", 7_000)], month=NOVEMBER
    )
    l1, l2, l3, l4, l5, l6 = (line[0] for line in lines)
    answered_at = NOW + timedelta(hours=1)
    first, second = NOW + timedelta(hours=2), NOW + timedelta(hours=3)

    with superuser(demo_world) as db:
        _question(db, demo_world, december, "respondida", "saida", [(l1, True), (l2, True)],
                  answer="despesa", answered_at=answered_at)
        open_december = _question(
            db, demo_world, december, "aberta", "entrada", [(l3, True), (l4, False)]
        )
        _question(db, demo_world, december, "cancelada", "saida", [(l5, False)],
                  cancelled_by=demo_world.member_id("contador_a"), cancelled_at=NOW)
        open_november = _question(db, demo_world, november, "aberta", "entrada", [(n1[0], True)])
        _export(db, demo_world, december, DECEMBER, first, 6)
        latest = _export(db, demo_world, december, DECEMBER, second, 5)
        _export(db, demo_world, november, NOVEMBER, second + timedelta(days=1), 1)
        member_name = db.execute(
            "SELECT u.nome FROM membro m JOIN usuario u ON u.id = m.usuario_id"
            " WHERE m.id = %s",
            (demo_world.member_id("contador_a"),),
        ).fetchone()[0]

    every_line = [l1, l2, l3, l4, l5, l6, n1[0]]

    async def run():
        async with client_session(demo_world) as (session, firm_id, client_id):
            return (
                await answers_for(session, firm_id, client_id, every_line),
                await count_open(session, firm_id, client_id, DECEMBER),
                await count_open(session, firm_id, client_id, NOVEMBER),
                await count_open(session, firm_id, client_id, date(2026, 10, 1)),
                await open_questions_for(session, firm_id, client_id, every_line),
                await last_export(session, firm_id, client_id, DECEMBER),
                await last_export(session, firm_id, client_id, date(2026, 10, 1)),
                await answers_for(session, firm_id, client_id, ["abc"]),
                await open_questions_for(session, firm_id, "abc", every_line),
            )

    (answers, open_dec, open_nov, open_oct, open_lines, export, no_export,
     malformed_answers, malformed_open) = asyncio.run(run())

    assert set(answers) == {l1, l2}
    for transaction_id in (l1, l2):
        answer = answers[transaction_id]
        assert answer.transaction_id == transaction_id
        assert str(answer.kind) == "despesa"
        assert answer.label == EXPENSE_LABEL
        assert answer.answered_at == answered_at

    assert (open_dec, open_nov, open_oct) == (1, 1, 0)
    assert open_lines == {l3: open_december, n1[0]: open_november}

    assert export is not None
    assert export.export_id == latest
    assert export.month == DECEMBER
    assert str(export.format) == "planilha_dominio"
    assert export.filename == "exportacao-5.xlsx"
    assert (export.lines, export.transitory_lines) == (5, 1)
    assert (export.inflow_cents, export.outflow_cents) == (25_000, 9_000)
    assert len(export.sha256) == 64
    assert export.generated_at == second
    assert export.generated_by_name == member_name
    assert no_export is None

    assert (malformed_answers, malformed_open) == ({}, {})
