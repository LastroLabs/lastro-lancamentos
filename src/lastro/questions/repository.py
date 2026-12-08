"""Reads and writes of `pergunta` and `pergunta_movimentacao` (NUC-06, I-7).

Every query takes the firm and the client of the caller. The caller owns the transaction:
nothing here commits.
"""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.questions.models import Question, QuestionLine


@dataclass(frozen=True, slots=True)
class OpenQuestion:
    """An open question of a period, with the lines still alive in it (PER-01)."""

    id: UUID
    pattern: str
    sign: str
    transaction_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class QuestionRow:
    """One question of the client, as the answer needs it (PER-01)."""

    id: UUID
    period_id: UUID
    sign: str
    state: str


@dataclass(frozen=True, slots=True)
class AnsweredLine:
    """A line of an answered question, with the answer."""

    transaction_id: UUID
    sign: str
    answer: str
    answered_at: datetime


def _lines_of_questions(*columns):
    """Select `columns` from the lines joined to their question."""
    return select(*columns).select_from(QuestionLine).join(
        Question,
        (Question.escritorio_id == QuestionLine.escritorio_id)
        & (Question.cliente_id == QuestionLine.cliente_id)
        & (Question.id == QuestionLine.pergunta_id),
    )


async def list_open_question_ids(
    db: AsyncSession, firm_id: UUID, client_id: UUID, transaction_ids: Collection[UUID]
) -> dict[UUID, UUID]:
    """Transaction -> id of the open question where the line is still alive."""
    if not transaction_ids:
        return {}
    rows = await db.execute(
        _lines_of_questions(QuestionLine.movimentacao_id, Question.id).where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.movimentacao_id.in_(transaction_ids),
            QuestionLine.viva.is_(True),
            Question.situacao == "aberta",
        )
    )
    return {transaction_id: question_id for transaction_id, question_id in rows}


async def list_answered_lines(
    db: AsyncSession, firm_id: UUID, client_id: UUID, transaction_ids: Collection[UUID]
) -> list[AnsweredLine]:
    """Lines of answered questions, alive or not (the answer stays for the review)."""
    if not transaction_ids:
        return []
    rows = await db.execute(
        _lines_of_questions(
            QuestionLine.movimentacao_id,
            Question.sinal,
            Question.resposta,
            Question.respondida_em,
        )
        .where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.movimentacao_id.in_(transaction_ids),
            Question.situacao == "respondida",
        )
        .order_by(Question.respondida_em)
    )
    return [AnsweredLine(*row) for row in rows]


async def count_open_questions(
    db: AsyncSession, firm_id: UUID, client_id: UUID, period_id: UUID
) -> int:
    """Number of open questions of one period of the client."""
    return (
        await db.execute(
            select(func.count())
            .select_from(Question)
            .where(
                Question.escritorio_id == firm_id,
                Question.cliente_id == client_id,
                Question.competencia_id == period_id,
                Question.situacao == "aberta",
            )
        )
    ).scalar_one()


# ---------------------------------------------------------------------------
# PER-01: create, list and answer
# ---------------------------------------------------------------------------


async def list_open_questions(
    db: AsyncSession, firm_id: UUID, client_id: UUID, period_id: UUID
) -> list[OpenQuestion]:
    """Open questions of one period, oldest first, each with its living lines."""
    rows = await db.execute(
        select(Question.id, Question.padrao, Question.sinal)
        .where(
            Question.escritorio_id == firm_id,
            Question.cliente_id == client_id,
            Question.competencia_id == period_id,
            Question.situacao == "aberta",
        )
        .order_by(Question.criada_em, Question.id)
    )
    questions = [tuple(row) for row in rows]
    if not questions:
        return []
    lines: dict[UUID, list[UUID]] = {question_id: [] for question_id, _, _ in questions}
    for question_id, transaction_id in await db.execute(
        select(QuestionLine.pergunta_id, QuestionLine.movimentacao_id).where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.pergunta_id.in_(lines),
            QuestionLine.viva.is_(True),
        )
    ):
        lines[question_id].append(transaction_id)
    return [
        OpenQuestion(question_id, pattern, sign, tuple(lines[question_id]))
        for question_id, pattern, sign in questions
    ]


async def drop_lines(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    question_ids: Collection[UUID],
    transaction_ids: Collection[UUID],
) -> None:
    """The lines leave the given questions (`viva = false`); the row stays as a record."""
    if not question_ids or not transaction_ids:
        return
    await db.execute(
        update(QuestionLine)
        .where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.pergunta_id.in_(question_ids),
            QuestionLine.movimentacao_id.in_(transaction_ids),
            QuestionLine.viva.is_(True),
        )
        .values(viva=False)
    )


async def mark_resolved(
    db: AsyncSession, firm_id: UUID, client_id: UUID, question_ids: Collection[UUID]
) -> None:
    """Open questions left without lines become `resolvida`."""
    if not question_ids:
        return
    await db.execute(
        update(Question)
        .where(
            Question.escritorio_id == firm_id,
            Question.cliente_id == client_id,
            Question.id.in_(question_ids),
            Question.situacao == "aberta",
        )
        .values(situacao="resolvida")
    )


async def list_transactions_kept_out(
    db: AsyncSession, firm_id: UUID, client_id: UUID, transaction_ids: Collection[UUID]
) -> set[UUID]:
    """Lines that never become a new question: alive in any question, or ever cancelled."""
    if not transaction_ids:
        return set()
    rows = await db.execute(
        _lines_of_questions(QuestionLine.movimentacao_id).where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.movimentacao_id.in_(transaction_ids),
            QuestionLine.viva.is_(True) | (Question.situacao == "cancelada"),
        )
    )
    return {transaction_id for (transaction_id,) in rows}


async def add_question(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    period_id: UUID,
    pattern: str,
    sign: str,
    now: datetime,
) -> UUID:
    """Insert one open question and return its id."""
    return (
        await db.execute(
            insert(Question)
            .values(
                escritorio_id=firm_id,
                cliente_id=client_id,
                competencia_id=period_id,
                padrao=pattern,
                sinal=sign,
                situacao="aberta",
                criada_em=now,
            )
            .returning(Question.id)
        )
    ).scalar_one()


async def add_lines(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    question_id: UUID,
    transaction_ids: Collection[UUID],
) -> None:
    """Put the lines, alive, in the question."""
    if not transaction_ids:
        return
    await db.execute(
        insert(QuestionLine.__table__),
        [
            {
                "escritorio_id": firm_id,
                "cliente_id": client_id,
                "pergunta_id": question_id,
                "movimentacao_id": transaction_id,
                "viva": True,
            }
            for transaction_id in transaction_ids
        ],
    )


async def find_question(
    db: AsyncSession, firm_id: UUID, client_id: UUID, question_id: UUID
) -> QuestionRow | None:
    """The question of the client, whatever its state, or None."""
    row = (
        await db.execute(
            select(
                Question.id, Question.competencia_id, Question.sinal, Question.situacao
            ).where(
                Question.escritorio_id == firm_id,
                Question.cliente_id == client_id,
                Question.id == question_id,
            )
        )
    ).first()
    return None if row is None else QuestionRow(*row)


async def record_answer(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    question_id: UUID,
    answer: str,
    link_id: UUID,
    now: datetime,
) -> bool:
    """Record the answer only if the question is still open; False when it was not (D4)."""
    result = await db.execute(
        update(Question)
        .where(
            Question.escritorio_id == firm_id,
            Question.cliente_id == client_id,
            Question.id == question_id,
            Question.situacao == "aberta",
        )
        .values(
            situacao="respondida", resposta=answer, respondida_em=now, link_id=link_id
        )
    )
    return result.rowcount == 1


async def record_cancel(
    db: AsyncSession,
    firm_id: UUID,
    client_id: UUID,
    question_id: UUID,
    member_id: UUID,
    now: datetime,
) -> bool:
    """Cancel an open question once; False means it is already closed."""
    result = await db.execute(
        update(Question)
        .where(
            Question.escritorio_id == firm_id,
            Question.cliente_id == client_id,
            Question.id == question_id,
            Question.situacao == "aberta",
        )
        .values(situacao="cancelada", cancelada_por=member_id, cancelada_em=now)
    )
    return result.rowcount == 1


async def deactivate_question_lines(
    db: AsyncSession, firm_id: UUID, client_id: UUID, question_id: UUID
) -> None:
    """Keep the question's lines as history but remove them from the live queue."""
    await db.execute(
        update(QuestionLine)
        .where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.pergunta_id == question_id,
            QuestionLine.viva.is_(True),
        )
        .values(viva=False)
    )


async def list_living_lines(
    db: AsyncSession, firm_id: UUID, client_id: UUID, question_id: UUID
) -> list[UUID]:
    """Lines still alive in the question."""
    rows = await db.execute(
        select(QuestionLine.movimentacao_id).where(
            QuestionLine.escritorio_id == firm_id,
            QuestionLine.cliente_id == client_id,
            QuestionLine.pergunta_id == question_id,
            QuestionLine.viva.is_(True),
        )
    )
    return [transaction_id for (transaction_id,) in rows]
