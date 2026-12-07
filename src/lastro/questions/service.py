"""Public interface of the questions to the client (NUC-06, PER-01; REV-02 and CAD-09 fill the rest).

The reads (`open_questions_for`, `answers_for`, `count_open`) are real since NUC-06 (R13).
The PER-01 makes `create_questions` real and adds the client's side: `list_public_questions` and
`answer_question`. `cancel_question` and `reapply_answers` live in their own files and are
re-exported here. This module never imports `review` (R17) nor `access` (D2): what it needs
from them comes by parameter.
"""

import logging
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.classification import service as classification
from lastro.classification.contracts import SuggestionSource
from lastro.questions import repository
from lastro.questions.cancel import cancel_question
from lastro.questions.contracts import (
    ANSWER_OPTIONS,
    AnswerKind,
    ClientAnswer,
    InvalidAnswerError,
    LinkScope,
    PublicQuestion,
    PublicQuestionLine,
    QuestionClosedError,
    QuestionNotFoundError,
    QuestionsView,
)
from lastro.questions.reapply import reapply_answers
from lastro.registry import service as registry
from lastro.registry.contracts import RuleKind
from lastro.uploads import service as uploads
from lastro.uploads.contracts import StoredTransaction

__all__ = [
    "MAX_OPEN_QUESTIONS",
    "RULE_KINDS_WITHOUT_QUESTION",
    "answer_question",
    "answers_for",
    "cancel_question",
    "count_open",
    "create_questions",
    "list_public_questions",
    "open_questions_for",
    "reapply_answers",
]

logger = logging.getLogger(__name__)

# At most this many open questions per period of a client (D22): the largest sums are asked.
MAX_OPEN_QUESTIONS = 30

# A line without account only because the accountant did not configure the account of these
# rules is not the client's to answer: the accountant sees the rule warning (plan, question 2).
# Add `RuleKind.CARD_MACHINE` here if one day the card machine must not be asked either.
RULE_KINDS_WITHOUT_QUESTION = frozenset(
    {RuleKind.BANK_FEE, RuleKind.TAX, RuleKind.IOF, RuleKind.INVESTMENT}
)

# Words that follow a transfer prefix without being a name (CPF, CNPJ, branch, account).
_NOT_A_NAME = frozenset({"CPF", "CNPJ", "AG", "CC"})


async def create_questions(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    statement_id: str,
    now: datetime,
    reviewed_ids: Callable,
) -> int:
    """Group the statement's lines without account into questions; return how many were created.

    First, the lines of the period's open questions that another layer resolved leave them; an
    open question left without lines becomes `resolvida` (plan 4.3, item 5). Then the lines of
    the statement still `nenhuma`, not reviewed, in no living question, never cancelled and not
    only lacking the account of a rule in `RULE_KINDS_WITHOUT_QUESTION` are grouped by
    (pattern, sign): a group with an open question of the period joins it; the others become new
    questions, the largest absolute sums first, up to `MAX_OPEN_QUESTIONS` open in the period.
    A pattern without a name is one question per line, which never receives another line.

    `reviewed_ids` is `review.service.reviewed_transaction_ids`, passed by `api/` (R17). Commits
    once at the end.
    """
    found = await uploads.statement_period(db, firm_id, client_id, statement_id)
    if found is None:
        return 0
    period_id = UUID(found[0])
    firm, client = UUID(firm_id), UUID(client_id)
    await registry.lock_client(db, firm_id, client_id)

    open_questions = await _drop_resolved_lines(db, firm, client, period_id)

    lines = await uploads.list_transactions(db, firm_id, client_id, statement_id=statement_id)
    candidates = await _lines_to_ask(db, firm_id, client_id, lines, reviewed_ids)

    named_open = {
        (question.pattern, question.sign): question.id
        for question in open_questions
        if _has_name(question.pattern)
    }
    # Key: (pattern, sign); a pattern without a name is keyed by the line, alone in its group.
    groups: dict[tuple[str, str, str], list[tuple[int, StoredTransaction]]] = (
        defaultdict(list)
    )
    for order, line in candidates:
        pattern = classification.normalize_pattern(line.description)
        alone = "" if _has_name(pattern) else line.transaction_id
        groups[(pattern, _sign(line.amount_cents), alone)].append((order, line))

    new_groups = []
    for (pattern, sign, alone), members in groups.items():
        existing = None if alone else named_open.get((pattern, sign))
        if existing is not None:
            ids = [UUID(line.transaction_id) for _, line in members]
            await repository.add_lines(db, firm, client, existing, ids)
            continue
        new_groups.append((pattern, sign, members))

    new_groups.sort(
        key=lambda group: (
            -abs(sum(line.amount_cents for _, line in group[2])),
            group[0],
            min((line.posted_on, order) for order, line in group[2]),
        )
    )
    room = max(0, MAX_OPEN_QUESTIONS - len(open_questions))
    created = 0
    for pattern, sign, members in new_groups[:room]:
        question_id = await repository.add_question(
            db, firm, client, period_id, pattern, sign, now
        )
        await repository.add_lines(
            db, firm, client, question_id, [UUID(line.transaction_id) for _, line in members]
        )
        created += 1
    await db.commit()
    logger.info(
        "Questions: %d created, %d groups over the ceiling",
        created,
        len(new_groups) - created,
    )
    return created


async def list_public_questions(
    db: AsyncSession, scope: LinkScope, reviewed_ids: Callable
) -> QuestionsView:
    """What the client sees through the link: the open questions of its client and period.

    `classificando` while any statement of the period waits for the classification. Lines the
    accountant already reviewed are not shown, and a question left without lines is not shown.
    Never the account code. `reviewed_ids` is `review.service.reviewed_transaction_ids` (R17).
    Nothing is written.
    """
    firm_id, client_id = scope.firm_id, scope.client_id
    received = await uploads.list_uploads(db, firm_id, client_id, scope.month)
    if any(upload.classification == "aguardando" for upload in received):
        return QuestionsView("classificando", ())
    questions = await repository.list_open_questions(
        db, UUID(firm_id), UUID(client_id), UUID(scope.period_id)
    )
    if not questions:
        return QuestionsView("pronto", ())
    nicknames = {upload.bank_account_id: upload.nickname for upload in received}
    lines = {
        line.transaction_id: (order, line)
        for order, line in enumerate(
            await uploads.list_transactions(db, firm_id, client_id, month=scope.month)
        )
    }
    reviewed = await reviewed_ids(
        db,
        firm_id,
        client_id,
        [str(tx) for question in questions for tx in question.transaction_ids],
    )
    shown = []
    for question in questions:
        members = sorted(
            (
                lines[str(tx)]
                for tx in question.transaction_ids
                if str(tx) in lines and str(tx) not in reviewed
            ),
            key=lambda item: (item[1].posted_on, item[0]),
        )
        if not members:
            continue
        shown.append(
            PublicQuestion(
                question_id=str(question.id),
                description=members[-1][1].description,
                total_cents=sum(line.amount_cents for _, line in members),
                lines=tuple(
                    PublicQuestionLine(
                        line.posted_on,
                        line.amount_cents,
                        line.description,
                        nicknames.get(line.bank_account_id, ""),
                    )
                    for _, line in members
                ),
                options=ANSWER_OPTIONS[question.sign],
            )
        )
    shown.sort(key=lambda item: -abs(item.total_cents))
    return QuestionsView("pronto", tuple(shown))


async def answer_question(
    db: AsyncSession,
    scope: LinkScope,
    question_id: str,
    kind: str,
    now: datetime,
    reviewed_ids: Callable,
) -> int:
    """Record the client's answer; return how many lines got the `cliente` suggestion.

    The answer is recorded once, with the time and the link. When the kind has an analytic
    account of the current chart (the rule of the kind; for `socio`, the partners' inflow or
    outflow account by the sign), each living line not yet reviewed gets that account as a
    `cliente` suggestion (RF-PER-05); otherwise the lines stay pending with the answer as a
    note. One transaction: the answer and the suggestions commit together (D4). The client is
    locked first (before the question), the order of every writer of the questions.

    Raises:
        QuestionNotFoundError: no such question in the link's client and period.
        InvalidAnswerError: the option is not one of the question's sign.
        QuestionClosedError: the question is no longer open (a second answer included).
    """
    firm_id, client_id = scope.firm_id, scope.client_id
    firm, client = UUID(firm_id), UUID(client_id)
    try:
        # Same order as `create_questions` and the cancel of REV-02: client first, then the
        # question. Taking the question first and the client later could deadlock with them.
        await registry.lock_client(db, firm_id, client_id)
        try:
            wanted = UUID(question_id)
        except TypeError, ValueError, AttributeError:
            raise QuestionNotFoundError from None
        question = await repository.find_question(db, firm, client, wanted)
        if question is None or str(question.period_id) != str(scope.period_id):
            raise QuestionNotFoundError
        try:
            answer = AnswerKind(kind)
        except ValueError:
            raise InvalidAnswerError from None
        if answer not in {option.kind for option in ANSWER_OPTIONS[question.sign]}:
            raise InvalidAnswerError
        if not await repository.record_answer(
            db, firm, client, wanted, answer.value, UUID(scope.link_id), now
        ):
            raise QuestionClosedError
        account = await _answer_account(db, firm_id, client_id, answer, question.sign)
        updated = 0
        if account is not None:
            living = [
                str(tx)
                for tx in await repository.list_living_lines(db, firm, client, wanted)
            ]
            reviewed = await reviewed_ids(db, firm_id, client_id, living)
            targets = [tx for tx in living if tx not in reviewed]
            await classification.set_client_suggestion(
                db, firm_id, client_id, targets, account, now
            )
            updated = len(targets)
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
    return updated


async def _drop_resolved_lines(
    db: AsyncSession, firm: UUID, client: UUID, period_id: UUID
) -> list[repository.OpenQuestion]:
    """Take out of the open questions the lines no longer `nenhuma`; return what stays open."""
    questions = await repository.list_open_questions(db, firm, client, period_id)
    living = [str(tx) for question in questions for tx in question.transaction_ids]
    if not living:
        return questions
    current = await classification.current_suggestions(db, str(firm), str(client), living)
    resolved = {
        UUID(tx)
        for tx in living
        if tx in current and current[tx].source != SuggestionSource.NONE
    }
    if not resolved:
        return questions
    touched = [q.id for q in questions if resolved & set(q.transaction_ids)]
    await repository.drop_lines(db, firm, client, touched, resolved)
    emptied = [q.id for q in questions if set(q.transaction_ids) <= resolved]
    await repository.mark_resolved(db, firm, client, emptied)
    logger.info("Questions: %d lines resolved, %d questions resolved", len(resolved), len(emptied))
    return [q for q in questions if q.id not in set(emptied)]


async def _lines_to_ask(
    db: AsyncSession,
    firm_id: str,
    client_id: str,
    lines: Sequence[StoredTransaction],
    reviewed_ids: Callable,
) -> list[tuple[int, StoredTransaction]]:
    """The statement's lines that may become a question, with their order in the file.

    The review and the questions are read only for the lines still `nenhuma`.
    """
    current = await classification.current_suggestions(
        db, firm_id, client_id, [line.transaction_id for line in lines]
    )
    pending = [
        (order, line)
        for order, line in enumerate(lines)
        if (suggestion := current.get(line.transaction_id)) is not None
        and suggestion.source == SuggestionSource.NONE
        and suggestion.missing_rule_kind not in RULE_KINDS_WITHOUT_QUESTION
        and line.amount_cents != 0
    ]
    if not pending:
        return []
    ids = [line.transaction_id for _, line in pending]
    reviewed = await reviewed_ids(db, firm_id, client_id, ids)
    kept_out = {
        str(tx)
        for tx in await repository.list_transactions_kept_out(
            db, UUID(firm_id), UUID(client_id), _uuids(ids)
        )
    }
    return [
        (order, line)
        for order, line in pending
        if line.transaction_id not in reviewed and line.transaction_id not in kept_out
    ]


async def _answer_account(
    db: AsyncSession, firm_id: str, client_id: str, answer: AnswerKind, sign: str
) -> str | None:
    """Analytic account of the current chart for the answer, or None (pending)."""
    if answer is AnswerKind.UNKNOWN:
        return None
    if answer is AnswerKind.PARTNER:
        partners = await registry.get_partner_accounts(db, firm_id, client_id)
        return partners.inflow_code if sign == "entrada" else partners.outflow_code
    rules = await registry.get_rule_accounts(db, firm_id, client_id)
    return rules.get(RuleKind(answer.value))


def _has_name(pattern: str) -> bool:
    """Whether something besides the transfer prefix and CPF/CNPJ/AG/CC is left (D5)."""
    rest = pattern
    for prefix in classification.TRANSFER_PREFIXES:
        if pattern.startswith(prefix):
            rest = pattern[len(prefix):]
            break
    return any(word not in _NOT_A_NAME for word in rest.split())


def _sign(amount_cents: int) -> str:
    return "entrada" if amount_cents > 0 else "saida"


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
