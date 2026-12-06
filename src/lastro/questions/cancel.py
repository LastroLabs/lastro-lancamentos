"""The accountant cancels a question (REV-02). Stub published by NUC-06.

Kept apart from `service.py` so the REV-02 works in this file and not in the PER-01's one
(R11); `questions.service` re-exports it.
"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession


async def cancel_question(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    question_id: str,
    member_id: str,
    now: datetime,
) -> None:
    """Cancel an open question of the client: its lines leave it and go back to the review.

    Raises:
        NotImplementedError: always, until the REV-02 implements it (the route answers 501).
    """
    raise NotImplementedError("cancel_question is implemented by REV-02")
