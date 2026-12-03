"""Classification of a received statement, in the background (ENV-01 hook, INT-01).

`schedule_classification` only schedules; `classify_statement` opens its own session (the
request's one is closed by then), serves the firm with `use_firm`, leaves out what the
accountant already reviewed and never lets an error reach the upload.
"""

import logging
from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from fastapi import BackgroundTasks, Request

from lastro.ai.contracts import LLMClient, NameProtectionLevel
from lastro.classification.contracts import SuggestionSource, TransactionToClassify
from lastro.classification.service import classify_transactions
from lastro.core.db import Database, use_firm
from lastro.registry import service as registry
from lastro.review.service import reviewed_transaction_ids
from lastro.uploads import service as uploads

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
        The count of the new suggestions by source: regra, historico, ia, nenhuma.
        None when the classification failed (the statement is then marked `falhou`), so a
        caller that answers the accountant does not mistake a failure for "nothing to do".
    """
    try:
        async with database.sessionmaker() as db:
            await use_firm(db, UUID(firm_id))
            lines = await uploads.list_transactions(
                db, firm_id, client_id, statement_id=statement_id
            )
            reviewed = await reviewed_transaction_ids(
                db, firm_id, client_id, [line.transaction_id for line in lines]
            )
            to_classify = [
                TransactionToClassify(
                    line.transaction_id, line.description, line.amount_cents
                )
                for line in lines
                if line.transaction_id not in reviewed
            ]
            outcome = await classify_transactions(
                db,
                firm_id,
                client_id,
                to_classify,
                await registry.list_ledger_accounts(db, firm_id, client_id),
                await registry.get_rule_accounts(db, firm_id, client_id),
                await registry.partner_names(db, firm_id, client_id),
                llm_client,
                datetime.now(UTC),
                level,
            )
            await uploads.set_classification_state(
                db, firm_id, client_id, statement_id, "concluida", outcome.ai_enabled
            )
        by_source = Counter(str(item.source) for item in outcome.suggestions)
        counts = {source.value: by_source[source.value] for source in _SOURCES}
        logger.info(
            "Statement classified: %s, ai_failed=%s", counts, outcome.ai_failed
        )
    except Exception as error:  # noqa: BLE001 - nothing here may reach the upload
        logger.error("Statement classification failed (%s)", type(error).__name__)
        await _mark_failed(database, firm_id, client_id, statement_id)
        return None
    return counts


_SOURCES = (
    SuggestionSource.RULE,
    SuggestionSource.HISTORY,
    SuggestionSource.AI,
    SuggestionSource.NONE,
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
