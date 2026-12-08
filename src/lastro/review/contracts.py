"""Contracts of the review module (REV-01): the board of the month and the actions on it.

Contract in version 0 (rule 11). Consumers: `api/review_routes.py` and, through the API types,
WEB-05. Changing a name: open a `contrato:` issue first.
"""

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from lastro.questions.contracts import ClientAnswer
from lastro.registry.contracts import LedgerAccountSummary
from lastro.uploads.contracts import UploadSummary


class ReviewAction(StrEnum):
    """What the accountant decides about one transaction (`revisao.acao`)."""

    ACCEPT = "aceitar"
    CHANGE = "trocar"
    PENDING = "pendente"


class ReviewState(StrEnum):
    """Situation of a transaction: its last review, or none yet."""

    TO_REVIEW = "a_revisar"
    ACCEPTED = "aceita"
    CHANGED = "trocada"
    PENDING = "pendente"


class ReviewGroup(StrEnum):
    """Group of the board; each transaction is in exactly one (RF-REV-01)."""

    READY = "ready"
    CLIENT_CONFIRMED = "client_confirmed"
    PENDING = "pending"


@dataclass(frozen=True, slots=True)
class ReviewItem:
    """One transaction on the board; its description stays out of repr and logs (R9).

    Attributes:
        transaction_id: id of the transaction, canonical lower-case text.
        posted_on: day of the transaction.
        amount_cents: amount in centavos (negative for outflows).
        description: description from the bank file.
        bank_account_nickname: nickname of the client's bank account.
        account_code: effective account (plan D5), or None.
        account_name: name of that account in the current chart, or None when it left the
            chart (P-11) or when there is no account.
        source: layer of the current suggestion (`classification.SuggestionSource`).
        confidence: confidence of the current suggestion (`classification.Confidence`).
        state: last review of the transaction.
    """

    transaction_id: str
    posted_on: date
    amount_cents: int
    description: str = field(repr=False)
    bank_account_nickname: str
    account_code: str | None
    account_name: str | None
    source: str
    confidence: str
    state: ReviewState
    client_answer: ClientAnswer | None = None
    open_question_id: str | None = None


@dataclass(frozen=True, slots=True)
class ReviewBoard:
    """The month of one client, for the accountant's review.

    Attributes:
        period: first day of the month.
        statements: statements received in the month, in the order of `list_uploads`.
        ready: transactions with an effective account and a last review other than pending.
        client_confirmed: answered by the client; always empty until RF-PER.
        pending: left pending, or without any account.
        accounts: analytic accounts of the current chart, for the change.
        reviewed_count: transactions with at least one review (`reviewed_transaction_ids`).
        total_count: transactions of the month.
        notices: what is missing or still running, in plain Portuguese (plan D7).
    """

    period: date
    statements: tuple[UploadSummary, ...]
    ready: tuple[ReviewItem, ...]
    client_confirmed: tuple[ReviewItem, ...]
    pending: tuple[ReviewItem, ...]
    accounts: tuple[LedgerAccountSummary, ...]
    reviewed_count: int
    total_count: int
    notices: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReviewProgress:
    """How many transactions of a client's month already have a review (ENV-06)."""

    reviewed: int
    total: int


class ReviewRefusedError(Exception):
    """Nothing was written; ``message`` is safe to show to the accountant (422)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class TransactionNotFoundError(Exception):
    """Malformed, unknown or of another client: the API answers like a missing client (404)."""
