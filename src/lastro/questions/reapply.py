"""Turn the client's answers into suggestions once the account exists (CAD-09, plan 4.3 item 6).

Stub published by NUC-06. Kept apart from `service.py` so the CAD-09 works in this file and
not in the PER-01's one (R11); `questions.service` re-exports it.
"""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession


async def reapply_answers(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    now: datetime,
    reviewed_ids: Callable,
) -> int:
    """Reapply the answers of the statement's questions; return how many lines became `cliente`.

    `reviewed_ids` is `review.service.reviewed_transaction_ids`, passed by `api/` (R17: this
    module never imports `review`).

    Returns:
        0 until the CAD-09 implements it.
    """
    return 0
