"""The accountant cancels a question (REV-02).

Kept apart from `service.py` so the REV-02 works in this file and not in the PER-01's one
(R11); `questions.service` re-exports it.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.questions import repository
from lastro.questions.contracts import QuestionClosedError, QuestionNotFoundError
from lastro.registry.service import lock_client


async def cancel_question(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    question_id: str,
    member_id: str,
    now: datetime,
) -> None:
    """Cancel an open question of the client: its lines leave it and go back to the review.

    The client lock comes before the question update, like question creation. The state change
    and the removal of living lines commit together. Raises `QuestionNotFoundError` for ids
    outside the client and `QuestionClosedError` for a question no longer open.
    """
    try:
        wanted = UUID(question_id)
    except TypeError, ValueError, AttributeError:
        raise QuestionNotFoundError from None
    firm, client = UUID(firm_id), UUID(client_id)
    try:
        await lock_client(db, firm_id, client_id)
        question = await repository.find_question(db, firm, client, wanted)
        if question is None:
            raise QuestionNotFoundError
        if not await repository.record_cancel(
            db, firm, client, wanted, UUID(member_id), now
        ):
            raise QuestionClosedError
        await repository.deactivate_question_lines(db, firm, client, wanted)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
