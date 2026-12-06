"""Public interface of the questions to the client (NUC-06; PER-01, REV-02 and CAD-09 fill it).

The reads (`open_questions_for`, `answers_for`, `count_open`) are real since NUC-06 (R13).
`create_questions` is neutral until the PER-01; `cancel_question` and `reapply_answers` live in
their own files and are re-exported here. This module never imports `review` (R17): what it
needs from the review comes by parameter.
"""

from collections.abc import Callable, Sequence
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.questions import repository
from lastro.questions.cancel import cancel_question
from lastro.questions.contracts import ANSWER_OPTIONS, AnswerKind, ClientAnswer
from lastro.questions.reapply import reapply_answers
from lastro.uploads import service as uploads

__all__ = [
    "answers_for",
    "cancel_question",
    "count_open",
    "create_questions",
    "open_questions_for",
    "reapply_answers",
]


async def create_questions(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    now: datetime,
    reviewed_ids: Callable,
) -> int:
    """Group the statement's lines without account into questions; return how many were created.

    Also takes out of the open questions the lines another layer resolved (plan 4.3, item 5).
    `reviewed_ids` is `review.service.reviewed_transaction_ids`, passed by `api/` (R17).

    Returns:
        0 until the PER-01 implements it.
    """
    return 0


async def open_questions_for(
    db: AsyncSession, firm_id: str, client_id: str, transaction_ids: Sequence[str]
) -> dict[str, str]:
    """Transaction -> id of the open question where the line is still alive.

    For an authorized caller. Malformed ids are ignored; a malformed firm or client reads `{}`.
    Nothing is written.
    """
    scope = _scope(firm_id, client_id)
    if scope is None:
        return {}
    found = await repository.list_open_question_ids(db, *scope, _uuids(transaction_ids))
    return {str(line): str(question) for line, question in found.items()}


async def answers_for(
    db: AsyncSession, firm_id: str, client_id: str, transaction_ids: Sequence[str]
) -> dict[str, ClientAnswer]:
    """Transaction -> the client's answer, for the lines of answered questions.

    A line resolved after the answer keeps it, so the review can show what the client said.
    For an authorized caller. Malformed ids are ignored; a malformed firm or client reads `{}`.
    Nothing is written.
    """
    scope = _scope(firm_id, client_id)
    if scope is None:
        return {}
    answers = {}
    for line in await repository.list_answered_lines(db, *scope, _uuids(transaction_ids)):
        kind = AnswerKind(line.answer)
        transaction_id = str(line.transaction_id)
        answers[transaction_id] = ClientAnswer(
            transaction_id, kind, _label(line.sign, kind), line.answered_at
        )
    return answers


async def count_open(db: AsyncSession, firm_id: str, client_id: str, month: date) -> int:
    """Number of open questions of the client's month (day 1), for an authorized caller.

    A malformed id, or a month without a received statement, reads 0. Nothing is written.
    """
    scope = _scope(firm_id, client_id)
    if scope is None:
        return 0
    period_id = await uploads.month_period(db, firm_id, client_id, month)
    if period_id is None:
        return 0
    return await repository.count_open_questions(db, *scope, UUID(period_id))


def _label(sign: str, kind: AnswerKind) -> str:
    """Text of the option the client chose; the `socio` text depends on the sign (D5)."""
    return next(
        (option.label for option in ANSWER_OPTIONS.get(sign, ()) if option.kind == kind),
        str(kind),
    )


def _scope(firm_id: str, client_id: str) -> tuple[UUID, UUID] | None:
    try:
        return UUID(firm_id), UUID(client_id)
    except TypeError, ValueError, AttributeError:
        return None


def _uuids(values: Sequence[str]) -> set[UUID]:
    parsed = set()
    for value in values:
        try:
            parsed.add(UUID(value))
        except TypeError, ValueError, AttributeError:
            continue
    return parsed
