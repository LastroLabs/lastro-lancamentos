"""Public contracts of the questions to the client (NUC-06, plan 4.3 and 6; version 0).

Immutable data exchanged between `questions.service` and its consumers (`api/`, `review`,
`export`). The firm id is never part of them.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Literal, Protocol


class AnswerKind(StrEnum):
    """What the client said a group of transactions is (plan 4.3, D21)."""

    INCOME = "receita"
    EXPENSE = "despesa"
    PARTNER = "socio"
    OWN_TRANSFER = "transferencia"
    LOAN = "emprestimo"
    UNKNOWN = "nao_sei"


class QuestionState(StrEnum):
    """State of a question; `resolvida` = every line was resolved by another layer."""

    OPEN = "aberta"
    ANSWERED = "respondida"
    CANCELLED = "cancelada"
    RESOLVED = "resolvida"


@dataclass(frozen=True, slots=True)
class AnswerOption:
    """One option the client can choose, with the text shown on the phone."""

    kind: AnswerKind
    label: str


# Options by the sign of the amount (plan 4.3): money in is `entrada`, money out is `saida`.
# The PER-01 shows these and `answers_for` reads the label back from them.
ANSWER_OPTIONS: Mapping[str, tuple[AnswerOption, ...]] = MappingProxyType(
    {
        "entrada": (
            AnswerOption(AnswerKind.INCOME, "Venda ou recebimento de cliente"),
            AnswerOption(AnswerKind.PARTNER, "Dinheiro que o sócio colocou na empresa"),
            AnswerOption(
                AnswerKind.OWN_TRANSFER, "Transferência entre contas da própria empresa"
            ),
            AnswerOption(AnswerKind.LOAN, "Empréstimo ou financiamento recebido"),
            AnswerOption(AnswerKind.UNKNOWN, "Não sei"),
        ),
        "saida": (
            AnswerOption(
                AnswerKind.EXPENSE, "Pagamento de fornecedor ou despesa da empresa"
            ),
            AnswerOption(AnswerKind.PARTNER, "Dinheiro que o sócio retirou"),
            AnswerOption(
                AnswerKind.OWN_TRANSFER, "Transferência entre contas da própria empresa"
            ),
            AnswerOption(AnswerKind.LOAN, "Pagamento de empréstimo ou financiamento"),
            AnswerOption(AnswerKind.UNKNOWN, "Não sei"),
        ),
    }
)


@dataclass(frozen=True, slots=True)
class PublicQuestionLine:
    """A transaction of a question, as the client sees it (RF-PER-03)."""

    posted_on: date
    amount_cents: int
    description: str = field(repr=False)
    bank_account_nickname: str


@dataclass(frozen=True, slots=True)
class PublicQuestion:
    """An open question shown to the client.

    Attributes:
        question_id: id of the question.
        description: description of the most recent line of the group.
        total_cents: sum of the lines, in cents.
        lines: the lines of the group still in the question.
        options: options for the sign of the group (`ANSWER_OPTIONS`).
    """

    question_id: str
    description: str = field(repr=False)
    total_cents: int
    lines: tuple[PublicQuestionLine, ...]
    options: tuple[AnswerOption, ...]


@dataclass(frozen=True, slots=True)
class QuestionsView:
    """What the client's page shows: still classifying, or the open questions."""

    status: Literal["classificando", "pronto"]
    questions: tuple[PublicQuestion, ...]


@dataclass(frozen=True, slots=True)
class ClientAnswer:
    """The client's answer for one transaction, shown to the accountant in the review."""

    transaction_id: str
    kind: AnswerKind
    label: str
    answered_at: datetime


class LinkScope(Protocol):
    """Firm, client and period of a live client link (PER-01, D2).

    `access.contracts.ClientLinkScope` satisfies it; `questions` never imports `access`.
    """

    @property
    def firm_id(self) -> str: ...

    @property
    def client_id(self) -> str: ...

    @property
    def period_id(self) -> str: ...

    @property
    def month(self) -> date: ...

    @property
    def link_id(self) -> str: ...


class QuestionNotFoundError(Exception):
    """No question with this id in the link's client and period (the route answers 404).

    One error for unknown, malformed, of another client and of another period, so the
    refusal never tells which one it was.
    """


class QuestionClosedError(Exception):
    """The question is no longer open: already answered, cancelled or resolved (409)."""


class InvalidAnswerError(Exception):
    """The chosen option is not one of the options for the question's sign (422)."""
