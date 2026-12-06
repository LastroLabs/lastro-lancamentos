"""Reads and writes of `pergunta` and `pergunta_movimentacao` (NUC-06, I-7).

Every query takes the firm and the client of the caller. The caller owns the transaction:
nothing here commits.
"""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.questions.models import Question, QuestionLine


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
