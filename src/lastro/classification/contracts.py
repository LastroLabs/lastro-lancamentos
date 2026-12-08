"""Public contracts for classification and its consumers."""

from dataclasses import dataclass, field
from enum import StrEnum

from lastro.registry.contracts import RuleKind


class SuggestionSource(StrEnum):
    """Layer that found the account."""

    RULE = "regra"
    HISTORY = "historico"
    SIMILAR = "parecidas"
    AI = "ia"
    NONE = "nenhuma"
    CLIENT = "cliente"


class Confidence(StrEnum):
    """Confidence displayed with a suggestion."""

    HIGH = "alta"
    MEDIUM = "media"
    LOW = "baixa"


@dataclass(frozen=True, slots=True)
class TransactionToClassify:
    """Stored transaction accepted by the classifier."""

    transaction_id: str
    description: str = field(repr=False)
    amount_cents: int


@dataclass(frozen=True, slots=True)
class Suggestion:
    """Account suggestion and the reason the classifier selected it."""

    transaction_id: str
    account_code: str | None
    source: SuggestionSource
    confidence: Confidence
    missing_rule_kind: RuleKind | None


@dataclass(frozen=True, slots=True)
class ClassificationOutcome:
    """Current suggestions and status of the attempted AI batch."""

    suggestions: tuple[Suggestion, ...]
    sent_to_ai: int
    ai_enabled: bool
    ai_failed: bool
