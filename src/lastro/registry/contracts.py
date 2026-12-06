"""Contracts of the registry module (CAD-01, CAD-02, CAD-03, CAD-04, CAD-05, CAD-07).

Immutable data exchanged between `registry.service` and the modules that consume
registry domain operations (such as client and partner registration, chart of
accounts import, and the API layer).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


@dataclass(frozen=True, slots=True)
class CnpjValidationResult:
    """Outcome of validating and normalizing a numeric or alphanumeric CNPJ.

    Attributes:
        is_valid: Whether the input passed format and check-digit validation.
        normalized: 14-character uppercase CNPJ without mask when valid; `None`
            otherwise.
        error_message: Plain-Portuguese message explaining why the input was
            refused when invalid; `None` when valid.
    """

    is_valid: bool
    normalized: str | None
    error_message: str | None


@dataclass(frozen=True, slots=True)
class ClientSummary:
    """Client of the signed-in member's firm, as shown in the list and after creation (CAD-03).

    Contract in version 0 (plan CAD-03, D5). The firm id is never part of it.

    Attributes:
        client_id: id of the client.
        name: name of the client, without surrounding spaces.
        cnpj: 14-character uppercase CNPJ without mask.
    """

    client_id: str
    name: str
    cnpj: str


@dataclass(frozen=True, slots=True)
class PartnerSummary:
    """Active partner of a client, as shown on the client sheet and partners list (CAD-07).

    Contract in version 0 (plan CAD-07, D5). The firm id is never part of it.

    Attributes:
        partner_id: id of the partner.
        name: name of the partner, without surrounding spaces.
    """

    partner_id: str
    name: str


@dataclass(frozen=True, slots=True)
class ClientDetail:
    """Client sheet of the signed-in member's firm, including active partners (CAD-07).

    Contract in version 0 (plan CAD-07, D5). The firm id is never part of it.

    Attributes:
        client_id: id of the client.
        name: name of the client, without surrounding spaces.
        cnpj: 14-character uppercase CNPJ without mask.
        partners: active partners of the client, ordered by name and then by id.
    """

    client_id: str
    name: str
    cnpj: str
    partners: tuple[PartnerSummary, ...]


class InvalidClientDataError(Exception):
    """The name or the CNPJ of the client was refused; nothing was written.

    Attributes:
        message: plain-Portuguese message that says what to fix.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ManagerOnlyError(Exception):
    """Only the manager of the firm may do this (P-02); nothing was written."""


class ClientNotFoundError(Exception):
    """The client does not exist or belongs to another firm; both look the same (P-01)."""


class ClientNotAssignedError(Exception):
    """The manager of the same firm is not the responsible member of the client (P-09)."""


class DuplicateCnpjError(Exception):
    """The firm already has a client with this CNPJ; nothing was written."""


@dataclass(frozen=True, slots=True)
class BankAccountSummary:
    """Bank account of a client, as shown in the list and after saving (CAD-04).

    Contract in version 0 (plan CAD-04, D6). The firm id is never part of it.

    Attributes:
        account_id: id of the account.
        bank: 3-digit bank code.
        bank_name: name of the bank, taken from the versioned list.
        nickname: nickname as typed, without surrounding spaces.
        currency: currency of the account; `BRL`.
        first_month: first month of use as `AAAA-MM`, or None.
        last_month: last month of use as `AAAA-MM`, or None.
    """

    account_id: str
    bank: str
    bank_name: str
    nickname: str
    currency: str
    first_month: str | None
    last_month: str | None


class InvalidBankAccountDataError(Exception):
    """The bank, the nickname or the months of an account were refused; nothing was written.

    Attributes:
        message: plain-Portuguese message that says what to fix.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DuplicateNicknameError(Exception):
    """The client already has an account with this nickname; nothing was written."""


@dataclass(frozen=True, slots=True)
class ChartAccountEntry:
    """An accepted account of the chart of accounts text file (CAD-02, contract v1).

    Attributes:
        line_number: position of the line in the file; blank lines count.
        reduced_code: 7-digit code assigned by the accounting program.
        classification: digits only; the hierarchy comes from it.
        name: account name without surrounding spaces.
        kind: "S" (group, synthetic) or "A" (receives entries, analytic).
        parent_classification: longest proper prefix of `classification` present
            in the file; `None` for top-level accounts.
    """

    line_number: int
    reduced_code: str
    classification: str
    name: str
    kind: Literal["S", "A"]
    parent_classification: str | None


@dataclass(frozen=True, slots=True)
class ChartOfAccountsResult:
    """Outcome of reading the chart of accounts text file (CAD-02, contract v1).

    `api/` decides by `refusal`: filled means 422 (P-13) with the message; `None`
    means success, with `errors` and `warnings` in the response.

    Attributes:
        accounts: accepted accounts in file order; `()` when refused.
        errors: plain-Portuguese messages of tolerated lines, left out of
            `accounts`; `()` when refused.
        warnings: plain-Portuguese messages that do not block the load; `()` when
            refused.
        refusal: single plain-Portuguese refusal message; `None` when accepted.
    """

    accounts: tuple[ChartAccountEntry, ...]
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    refusal: str | None


@dataclass(frozen=True, slots=True)
class ChartLoadSummary:
    """Outcome of publishing a client's chart of accounts from a TXT file (CAD-05).

    Contract in version 0 (plan CAD-05, D5). The firm id is never part of it.

    Attributes:
        previous_count: number of accounts in the previous current chart, or 0
            when the client had none.
        current_count: number of accounts stored in the new published chart.
        errors: plain-Portuguese messages of tolerated lines left out of the load.
        warnings: plain-Portuguese warnings that did not block the load.
    """

    previous_count: int
    current_count: int
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LedgerAccountSummary:
    """Account in a client's current chart of accounts (CAD-05).

    Contract in version 0 (plan CAD-05, D5). The firm id is never part of it.

    Attributes:
        account_id: id of the account.
        reduced_code: 7-digit code assigned by the accounting program, or `None`.
        classification: digits-only classification code (`conta_contabil.codigo`).
        name: account name without surrounding spaces.
        kind: `"S"` (synthetic group) or `"A"` (analytic, receives entries).
        parent_classification: classification of the parent account in the same
            chart, or `None` for top-level accounts.
    """

    account_id: str
    reduced_code: str | None
    classification: str
    name: str
    kind: Literal["S", "A"]
    parent_classification: str | None


@dataclass(frozen=True, slots=True)
class TransitoryAccountSummary:
    """Analytic account selected as the client's transitory account (CAD-06)."""

    account_id: str
    classification: str
    name: str


class InvalidTransitoryAccountError(Exception):
    """The chosen classification is absent from the current chart or is a group."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RuleKind(StrEnum):
    """Identify the rule whose account is configured for a client."""

    BANK_FEE = "tarifa_bancaria"
    TAX = "imposto"
    IOF = "iof"
    INVESTMENT = "aplicacao"
    # Final wave (NUC-06): used by CLA-04 and by the client's answers (plan 4.3).
    CARD_MACHINE = "maquininha"
    OWN_TRANSFER = "transferencia"
    INCOME = "receita"
    EXPENSE = "despesa"
    LOAN = "emprestimo"


class InvalidRuleAccountError(Exception):
    """The chosen code is not an analytic account of the current chart."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass(frozen=True, slots=True)
class PartnerAccounts:
    """Accounts for money a partner put into the company or took out of it (NUC-06).

    Contract in version 0. Only analytic accounts of the current chart; `None` when not set.

    Attributes:
        inflow_code: classification of the account for money the partner put in.
        outflow_code: classification of the account for money the partner took out.
    """

    inflow_code: str | None
    outflow_code: str | None


@dataclass(frozen=True, slots=True)
class ClassificationContext:
    """What the classification needs to know about a client, in one read (NUC-06).

    Contract in version 0. The firm id is never part of it.

    Attributes:
        accounts: accounts of the current chart, ordered by classification.
        rule_accounts: rule kinds whose saved code is an analytic account of the current
            chart; a code that left the chart is absent (the line becomes "without account").
        partners: names of the active partners, in the order of `partner_names`.
        partner_accounts: the partners' inflow and outflow accounts.
        transitory_code: classification of the transitory account, or `None`.
        client_name: name of the active client, or `""`.
        bank_accounts: every bank account of the client, in creation order.
    """

    accounts: tuple[LedgerAccountSummary, ...]
    rule_accounts: dict[RuleKind, str]
    partners: tuple[str, ...]
    partner_accounts: PartnerAccounts
    transitory_code: str | None
    client_name: str
    bank_accounts: tuple[BankAccountSummary, ...]
