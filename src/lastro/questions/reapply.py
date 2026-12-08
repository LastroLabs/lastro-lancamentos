"""Turn the client's answers into suggestions once the account exists (CAD-09, plan 4.3 item 6).

Kept apart from `service.py` so the CAD-09 works in this file and not in the PER-01's one
(R11); `questions.service` re-exports it. The rule that picks the account of an answer is the
one of `service._answer_account`, repeated here because `service.py` imports this module.
"""

import logging
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.classification import service as classification
from lastro.classification.contracts import SuggestionSource
from lastro.questions import repository
from lastro.questions.contracts import AnswerKind
from lastro.registry import service as registry
from lastro.registry.contracts import PartnerAccounts, RuleKind
from lastro.uploads import service as uploads

logger = logging.getLogger(__name__)


def _account_of(
    answer: str, sign: str, rules: dict[RuleKind, str], partners: PartnerAccounts
) -> str | None:
    """Analytic account of the current chart for the answer and the sign, or None."""
    try:
        kind = AnswerKind(answer)
    except ValueError:
        return None
    if kind is AnswerKind.UNKNOWN:
        return None
    if kind is AnswerKind.PARTNER:
        return partners.inflow_code if sign == "entrada" else partners.outflow_code
    try:
        return rules.get(RuleKind(kind.value))
    except ValueError:
        return None


async def reapply_answers(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    now: datetime,
    reviewed_ids: Callable,
) -> int:
    """Reapply the answers of the statement's questions; return how many lines became `cliente`.

    A line is reapplied when its question was answered with something other than "não sei",
    its current suggestion is still `nenhuma`, the answer now has an analytic account in the
    current chart (the rule of the kind; for `socio`, the partners' inflow or outflow account
    by the sign) and the accountant did not review it. Nothing else changes, and the history
    learns nothing from it (D-N).

    `reviewed_ids` is `review.service.reviewed_transaction_ids`, passed by `api/` (R17: this
    module never imports `review`). It is called only when some line is still a candidate.

    Returns:
        How many lines became a `cliente` suggestion.
    """
    firm, client = UUID(firm_id), UUID(client_id)
    lines = await uploads.list_transactions(db, firm_id, client_id, statement_id=statement_id)
    if not lines:
        return 0
    answered = await repository.list_answered_lines(
        db, firm, client, {UUID(line.transaction_id) for line in lines}
    )
    if not answered:
        return 0
    rules = await registry.get_rule_accounts(db, firm_id, client_id)
    partners = await registry.get_partner_accounts(db, firm_id, client_id)
    # The lines come oldest answer first: a line in two answered questions keeps the latest.
    account_of_line = {
        str(line.transaction_id): _account_of(line.answer, line.sign, rules, partners)
        for line in answered
    }
    wanted = [tx for tx, account in account_of_line.items() if account is not None]
    if not wanted:
        return 0

    try:
        # Same order as every writer of the client's lines: the client first.
        await registry.lock_client(db, firm_id, client_id)
        current = await classification.current_suggestions(db, firm_id, client_id, wanted)
        candidates = [
            tx
            for tx in wanted
            if (suggestion := current.get(tx)) is not None
            and suggestion.source == SuggestionSource.NONE
        ]
        reviewed = await reviewed_ids(db, firm_id, client_id, candidates) if candidates else set()
        by_account = defaultdict(list)
        for tx in candidates:
            if tx not in reviewed:
                by_account[account_of_line[tx]].append(tx)
        for account, transaction_ids in by_account.items():
            await classification.set_client_suggestion(
                db, firm_id, client_id, transaction_ids, account, now
            )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    reapplied = sum(len(transaction_ids) for transaction_ids in by_account.values())
    logger.info(
        "Answers reapplied: %d answered lines, %d candidates, %d reapplied",
        len(wanted),
        len(candidates),
        reapplied,
    )
    return reapplied
