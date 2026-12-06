"""Data shared by the classification layers (NUC-06, plan 4.2 and D1).

Internal to `classification`: each layer of this package exposes
`async def suggest(context, pending) -> dict[int, Suggestion]`, resolving only the lines it
recognizes. The orchestration in `classification.service` calls the layers in order, gives each
one the lines still pending and fills what is left with `nenhuma`.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from lastro.ai.contracts import CandidateAccount, LLMClient, NameProtectionLevel
from lastro.registry.contracts import PartnerAccounts, RuleKind


@dataclass(frozen=True, slots=True)
class PendingLine:
    """A transaction no layer has resolved yet.

    Attributes:
        index: position of the transaction in the batch being classified.
        transaction_id: id of the stored transaction.
        description: description as read from the statement (kept out of `repr`).
        amount_cents: signed amount in cents.
        missing_rule_kind: keyword rule recognized without a configured account, or `None`.
    """

    index: int
    transaction_id: str
    description: str = field(repr=False)
    amount_cents: int
    missing_rule_kind: RuleKind | None


@dataclass(slots=True)
class LayerContext:
    """What the layers know about the client while one batch is classified.

    Not frozen: the AI layer records `sent_to_ai` and `ai_failed` here (plan 4.2).

    Attributes:
        db: session of the firm; the layers only read.
        firm_id: firm of the session.
        client_id: client being classified.
        candidates: analytic accounts of the current chart, by classification code.
        rule_accounts: account code configured for each keyword rule.
        partners: names of the active partners of the client.
        partner_accounts: accounts for money the partners put in or took out, or `None`.
        transitory_code: code of the client's transitory account, or `None`.
        client_name: name of the client (own transfers are recognized by it), or `""`.
        llm_client: AI provider, or `None` when the AI is off.
        level: name protection level sent to the AI gateway.
        sent_to_ai: how many lines went to the AI in this batch.
        ai_failed: whether the AI call failed in this batch.
    """

    db: AsyncSession
    firm_id: str
    client_id: str
    candidates: Mapping[str, CandidateAccount]
    rule_accounts: Mapping[RuleKind, str]
    partners: tuple[str, ...]
    partner_accounts: PartnerAccounts | None
    transitory_code: str | None
    client_name: str
    llm_client: LLMClient | None
    level: NameProtectionLevel | None
    sent_to_ai: int = 0
    ai_failed: bool = False
