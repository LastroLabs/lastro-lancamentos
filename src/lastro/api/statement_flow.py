"""Classification of a received statement, in the background (ENV-01 hook, INT-01, NUC-06).

`schedule_classification` only schedules; `classify_statement` opens its own session (the
request's one is closed by then), serves the firm with `use_firm`, leaves out what the
accountant already reviewed and never lets an error reach the upload.

Order (NUC-06): classification context -> `classify_transactions` -> questions (create, then
reapply answers) -> `concluida`. Each step commits on its own: the suggestions are stored before
the questions are created, and a failure in the questions still ends `concluida`.
"""

import logging
from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from fastapi import BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.ai.contracts import LLMClient, NameProtectionLevel
from lastro.classification.contracts import SuggestionSource, TransactionToClassify
from lastro.classification.service import classify_transactions, current_suggestions
from lastro.core.db import Database, use_firm
from lastro.questions import service as questions
from lastro.registry import service as registry
from lastro.review.service import reviewed_transaction_ids
from lastro.uploads import service as uploads
from lastro.uploads.contracts import StoredTransaction

logger = logging.getLogger(__name__)


def schedule_classification(
    request: Request,
    background_tasks: BackgroundTasks,
    firm_id: str,
    client_id: str,
    statement_id: str,
) -> None:
    """Schedule the classification of a received statement after the response is sent."""
    state = request.app.state
    background_tasks.add_task(
        classify_statement,
        state.database,
        state.llm_client,
        state.name_protection_level,
        firm_id,
        client_id,
        statement_id,
    )


async def classify_statement(
    database: Database,
    llm_client: LLMClient | None,
    level: NameProtectionLevel | None,
    firm_id: str,
    client_id: str,
    statement_id: str,
) -> dict[str, int] | None:
    """Classify the statement's movements not yet reviewed and record the result.

    Returns:
        The count of the new suggestions by source (`_SOURCES`); `cliente` counts the lines
        the client's answers turned into suggestions.
        None when the classification failed (the statement is then marked `falhou`), so a
        caller that answers the accountant does not mistake a failure for "nothing to do".
    """
    try:
        async with database.sessionmaker() as db:
            await use_firm(db, UUID(firm_id))
            now = datetime.now(UTC)
            lines = await uploads.list_transactions(
                db, firm_id, client_id, statement_id=statement_id
            )
            kept = await _kept_out(db, firm_id, client_id, lines)
            to_classify = [
                TransactionToClassify(
                    line.transaction_id, line.description, line.amount_cents
                )
                for line in lines
                if line.transaction_id not in kept
            ]
            context = await registry.classification_context(db, firm_id, client_id)
            outcome = await classify_transactions(
                db,
                firm_id,
                client_id,
                to_classify,
                context.accounts,
                context.rule_accounts,
                context.partners,
                llm_client,
                now,
                level,
                partner_accounts=context.partner_accounts,
                transitory_code=context.transitory_code,
                client_name=context.client_name,
            )
            reapplied = await _questions_step(db, firm_id, client_id, statement_id, now)
            await uploads.set_classification_state(
                db, firm_id, client_id, statement_id, "concluida", outcome.ai_enabled
            )
        by_source = Counter(str(item.source) for item in outcome.suggestions)
        counts = {source.value: by_source[source.value] for source in _SOURCES}
        counts[SuggestionSource.CLIENT.value] = reapplied
        logger.info(
            "Statement classified: %s, ai_failed=%s", counts, outcome.ai_failed
        )
    except Exception as error:  # noqa: BLE001 - nothing here may reach the upload
        logger.error("Statement classification failed (%s)", type(error).__name__)
        await _mark_failed(database, firm_id, client_id, statement_id)
        return None
    return counts


async def _kept_out(
    db: AsyncSession, firm_id: str, client_id: str, lines: list[StoredTransaction]
) -> set[str]:
    """Lines not classified again: reviewed by the accountant, or resolved by the client.

    The client resolved a line when its current suggestion is `cliente` or its question was
    answered, even without an account (PER-01, c10): classifying again never undoes it.
    """
    ids = [line.transaction_id for line in lines]
    kept = set(await reviewed_transaction_ids(db, firm_id, client_id, ids))
    current = await current_suggestions(db, firm_id, client_id, ids)
    kept.update(
        tx for tx, suggestion in current.items()
        if suggestion.source == SuggestionSource.CLIENT
    )
    kept.update(await questions.answers_for(db, firm_id, client_id, ids))
    return kept


async def _questions_step(
    db: AsyncSession, firm_id: str, client_id: str, statement_id: str, now: datetime
) -> int:
    """Create the questions and reapply answers; return the lines the answers resolved.

    The suggestions are already committed. A failure here is logged with the error type only,
    rolled back (or the session stays "transaction aborted") and the statement still ends
    `concluida`: nothing of the classification is lost.
    """
    try:
        await questions.create_questions(
            db, firm_id, client_id, statement_id, now, reviewed_ids=reviewed_transaction_ids
        )
        return await questions.reapply_answers(
            db, firm_id, client_id, statement_id, now, reviewed_ids=reviewed_transaction_ids
        )
    except Exception as error:  # noqa: BLE001 - the questions must not undo the classification
        await db.rollback()
        logger.error("Creating the questions failed (%s)", type(error).__name__)
        return 0


_SOURCES = (
    SuggestionSource.RULE,
    SuggestionSource.HISTORY,
    SuggestionSource.SIMILAR,
    SuggestionSource.AI,
    SuggestionSource.NONE,
    SuggestionSource.CLIENT,
)


async def _mark_failed(
    database: Database, firm_id: str, client_id: str, statement_id: str
) -> None:
    try:
        async with database.sessionmaker() as db:
            await use_firm(db, UUID(firm_id))
            await uploads.set_classification_state(
                db, firm_id, client_id, statement_id, "falhou", None
            )
    except Exception as error:  # noqa: BLE001
        logger.error("Marking classification as failed did not work (%s)", type(error).__name__)
