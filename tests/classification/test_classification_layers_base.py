"""NUC-06: layers of the classification and the contracts published for the final wave.

c2 (new layers are neutral), c3 (the import rule reaches `layers/`), c9 (transfer prefixes)
and c10 (contracts published). Plan: `planos/NUC-06/plan.md` (D1, D3, D5 and section 5).

Layer interface assumed by these tests (plan 4.2 and D1): each module of
`lastro.classification.layers` has `async def suggest(context, pending)` returning
`dict[int, Suggestion]`; `PendingLine` and `LayerContext` live in `layers/base.py`.
"""

import asyncio
import importlib
import importlib.util
import inspect
import os
import shutil
import subprocess
import sys
from dataclasses import fields
from datetime import date
from pathlib import Path
from uuid import UUID

import pytest
from nuc06_support import NOW, client_session, seed_statement

SRC = Path(__file__).resolve().parents[2] / "src"
CLASSIFICATION = SRC / "lastro" / "classification"
BOUNDARIES = Path(__file__).resolve().parent / "test_classification_boundaries.py"

NEUTRAL_LAYERS = ("partner", "own_transfer", "similar", "operation")

# Plan 9.13 (14) plus the 4 types of `leitores_pdf.md` §6.3 (plan NUC-06, section 5).
PREFIXES_9_13 = (
    "PIX RECEBIDO", "PIX RECEBIDA", "PIX ENVIADO", "PIX ENVIADO DEVOLVIDO", "PIX TRANSF",
    "TED RECEBIDA", "TED ENVIADA", "DOC RECEBIDO", "DOC ENVIADO",
    "TRANSFERENCIA RECEBIDA", "TRANSFERENCIA ENVIADA", "TRANSF RECEBIDA", "TRANSF ENVIADA",
    "COMPRA NO DEBITO",
)
PREFIXES_ADDED = (
    "PAGAMENTO DE BOLETO OUTROS BANCOS", "PAGAMENTO DE BOLETO",
    "TRANSFERENCIA ENTRE CONTAS", "TRANSF VALOR P CONTA DIF TITULAR",
)


# ---------------------------------------------------------------------------
# c2: with the optional data at their defaults, the four new layers resolve nothing


def test_nuc06_c2_camadas_novas_neutras(demo_world):
    from lastro.ai.contracts import CandidateAccount, NameProtectionLevel
    from lastro.classification.layers.base import LayerContext, PendingLine
    from lastro.registry.service import list_ledger_accounts, partner_names

    # Lines that a finished layer could match only with data the defaults leave out:
    # partners without partner accounts, no rule account for an operation, and nothing
    # learned for `similar`.
    _, _, lines = seed_statement(
        demo_world,
        [
            ("PIX ENVIADO SOCIO TESTE 01", -50_000),
            ("PIX RECEBIDO SOCIO TESTE 02", 80_000),
            ("PIX RECEBIDO CONTRAPARTE EXEMPLO", 25_000),
            ("PAGTO FORNECEDOR EXEMPLO", -7_500),
        ],
    )
    pending = [
        PendingLine(index, tx_id, description, amount, None)
        for index, (tx_id, description, amount) in enumerate(lines)
    ]

    async def run():
        async with client_session(demo_world) as (session, firm_id, client_id):
            accounts = await list_ledger_accounts(session, firm_id, client_id)
            context = LayerContext(
                db=session,
                firm_id=firm_id,
                client_id=client_id,
                candidates={
                    account.classification: CandidateAccount(
                        account.classification, account.name
                    )
                    for account in accounts
                    if account.kind == "A"
                },
                rule_accounts={},
                partners=tuple(await partner_names(session, firm_id, client_id)),
                partner_accounts=None,
                transitory_code=None,
                client_name="",
                llm_client=None,
                level=NameProtectionLevel.STRICT,
            )
            results = {}
            for name in NEUTRAL_LAYERS:
                layer = importlib.import_module(f"lastro.classification.layers.{name}")
                results[name] = await layer.suggest(context, pending)
            return results, context

    results, context = asyncio.run(run())

    assert results == {name: {} for name in NEUTRAL_LAYERS}
    assert (context.sent_to_ai, context.ai_failed) == (0, False)


# ---------------------------------------------------------------------------
# c3: the boundary test (CLA-01) also reads the files inside `layers/`


def _boundary_module():
    spec = importlib.util.spec_from_file_location("_nuc06_c3_boundaries", BOUNDARIES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_nuc06_c3_regra_imports_vale_camadas(tmp_path, monkeypatch):
    boundaries = _boundary_module()
    rule = boundaries.test_cla01_reaches_other_modules_only_by_service_and_contracts

    assert (CLASSIFICATION / "layers").is_dir(), "classification/layers/ does not exist"
    rule()  # the real tree, layers included, respects the rule

    # A copy of the module with a layer reaching inside `access` (plan D3: nothing is
    # written under src/).
    copy = tmp_path / "classification"
    shutil.copytree(CLASSIFICATION, copy, ignore=shutil.ignore_patterns("__pycache__"))
    (copy / "layers").mkdir(exist_ok=True)
    (copy / "layers" / "ruim.py").write_text(
        "from lastro.access.repository import find_member\n", encoding="utf-8"
    )
    monkeypatch.setattr(boundaries, "CLASSIFICATION", copy)

    with pytest.raises(AssertionError):
        rule()
    # The module is loaded without pytest's assert rewriting, so the message is empty:
    # prove the cause by taking the bad layer out.
    (copy / "layers" / "ruim.py").unlink()
    rule()


# ---------------------------------------------------------------------------
# c9: transfer prefixes published by the classification service


def test_nuc06_c9_prefixos_publicados():
    from lastro.classification import rules
    from lastro.classification.service import TRANSFER_PREFIXES, normalize_pattern

    assert normalize_pattern is rules.normalize_pattern
    assert isinstance(TRANSFER_PREFIXES, tuple)
    assert all(isinstance(prefix, str) for prefix in TRANSFER_PREFIXES)
    assert len(set(TRANSFER_PREFIXES)) == len(TRANSFER_PREFIXES), "repeated prefix"
    missing = set(PREFIXES_9_13 + PREFIXES_ADDED) - set(TRANSFER_PREFIXES)
    assert missing == set()
    for prefix in TRANSFER_PREFIXES:
        assert normalize_pattern(prefix) == prefix, prefix
    # The longer prefix comes first, so `PIX ENVIADO DEVOLVIDO` is not read as `PIX ENVIADO`.
    position = {prefix: index for index, prefix in enumerate(TRANSFER_PREFIXES)}
    for longer in TRANSFER_PREFIXES:
        for shorter in TRANSFER_PREFIXES:
            if longer.startswith(shorter + " "):
                assert position[longer] < position[shorter], (longer, shorter)


# ---------------------------------------------------------------------------
# c10: contracts, stubs and the `--socio` command published for the other features


def _params(function):
    return list(inspect.signature(function).parameters)


def _field_names(cls):
    return [field.name for field in fields(cls)]


def test_nuc06_c10_contratos_publicados(demo_world):
    from lastro.access import service as access
    from lastro.classification import service as classification
    from lastro.classification.contracts import SuggestionSource
    from lastro.classification.layers import base
    from lastro.export import contracts as export_contracts
    from lastro.export import service as export
    from lastro.questions import cancel, reapply
    from lastro.questions import contracts as question_contracts
    from lastro.questions import service as questions
    from lastro.registry import contracts as registry_contracts
    from lastro.registry import service as registry
    from lastro.registry.contracts import RuleKind
    from lastro.uploads import service as uploads

    # classification (plan 4.2 and 6)
    assert SuggestionSource.CLIENT == "cliente"
    assert {source.value for source in SuggestionSource} == {
        "regra", "historico", "parecidas", "ia", "nenhuma", "cliente",
    }
    assert _field_names(base.PendingLine) == [
        "index", "transaction_id", "description", "amount_cents", "missing_rule_kind",
    ]
    assert {
        "db", "firm_id", "client_id", "candidates", "rule_accounts", "partners",
        "partner_accounts", "transitory_code", "client_name", "llm_client", "level",
        "sent_to_ai", "ai_failed",
    } <= set(_field_names(base.LayerContext))
    signature = inspect.signature(classification.classify_transactions)
    assert list(signature.parameters)[:10] == [
        "db", "firm_id", "client_id", "transactions", "accounts", "rule_accounts",
        "partners", "llm_client", "now", "level",
    ]
    assert signature.parameters["partner_accounts"].default is None
    assert signature.parameters["transitory_code"].default is None
    assert signature.parameters["client_name"].default == ""
    for name in ("keyword", "partner", "own_transfer", "history", "similar", "operation", "ai"):
        layer = importlib.import_module(f"lastro.classification.layers.{name}")
        assert inspect.iscoroutinefunction(layer.suggest), name

    # registry
    assert {kind.value for kind in RuleKind} >= {
        "maquininha", "transferencia", "receita", "despesa", "emprestimo",
    }
    assert RuleKind.CARD_MACHINE == "maquininha"
    assert RuleKind.OWN_TRANSFER == "transferencia"
    assert RuleKind.INCOME == "receita"
    assert RuleKind.EXPENSE == "despesa"
    assert RuleKind.LOAN == "emprestimo"
    assert _field_names(registry_contracts.PartnerAccounts) == ["inflow_code", "outflow_code"]
    assert _field_names(registry_contracts.ClassificationContext) == [
        "accounts", "rule_accounts", "partners", "partner_accounts", "transitory_code",
        "client_name", "bank_accounts",
    ]
    assert _params(registry.classification_context) == ["db", "firm_id", "client_id"]
    assert _params(registry.get_partner_accounts) == ["db", "firm_id", "client_id"]
    assert _params(registry.get_configured_rule_codes) == ["db", "firm_id", "client_id"]
    assert _params(registry.set_partner_account) == [
        "db", "firm_id", "client_id", "direction", "account_code", "member_id", "now",
    ]

    # questions (plan 4.3 and 6; D5)
    assert {kind.value for kind in question_contracts.AnswerKind} == {
        "receita", "despesa", "socio", "transferencia", "emprestimo", "nao_sei",
    }
    assert {state.value for state in question_contracts.QuestionState} == {
        "aberta", "respondida", "cancelada", "resolvida",
    }
    assert _field_names(question_contracts.AnswerOption) == ["kind", "label"]
    assert _field_names(question_contracts.PublicQuestionLine) == [
        "posted_on", "amount_cents", "description", "bank_account_nickname",
    ]
    assert _field_names(question_contracts.PublicQuestion) == [
        "question_id", "description", "total_cents", "lines", "options",
    ]
    assert _field_names(question_contracts.QuestionsView) == ["status", "questions"]
    assert _field_names(question_contracts.ClientAnswer) == [
        "transaction_id", "kind", "label", "answered_at",
    ]
    options = {
        sign: {(str(option.kind), option.label) for option in choices}
        for sign, choices in question_contracts.ANSWER_OPTIONS.items()
    }
    assert options == {
        "entrada": {
            ("receita", "Venda ou recebimento de cliente"),
            ("socio", "Dinheiro que o sócio colocou na empresa"),
            ("transferencia", "Transferência entre contas da própria empresa"),
            ("emprestimo", "Empréstimo ou financiamento recebido"),
            ("nao_sei", "Não sei"),
        },
        "saida": {
            ("despesa", "Pagamento de fornecedor ou despesa da empresa"),
            ("socio", "Dinheiro que o sócio retirou"),
            ("transferencia", "Transferência entre contas da própria empresa"),
            ("emprestimo", "Pagamento de empréstimo ou financiamento"),
            ("nao_sei", "Não sei"),
        },
    }
    question_signature = [
        "db", "firm_id", "client_id", "statement_id", "now", "reviewed_ids",
    ]
    assert _params(questions.create_questions) == question_signature
    assert _params(questions.reapply_answers) == question_signature
    assert questions.reapply_answers is reapply.reapply_answers
    assert questions.cancel_question is cancel.cancel_question
    assert _params(questions.cancel_question) == [
        "db", "firm_id", "client_id", "question_id", "member_id", "now",
    ]
    for read in (questions.open_questions_for, questions.answers_for):
        assert _params(read) == ["db", "firm_id", "client_id", "transaction_ids"]
    assert _params(questions.count_open) == ["db", "firm_id", "client_id", "month"]

    # export
    assert _field_names(export_contracts.ExportSummary) == [
        "export_id", "month", "format", "filename", "lines", "transitory_lines",
        "inflow_cents", "outflow_cents", "sha256", "generated_at", "generated_by_name",
    ]
    assert _field_names(export_contracts.ExportReadiness) == [
        "ready", "to_review", "missing", "bank_accounts",
    ]
    assert _field_names(export_contracts.BankAccountLedger) == [
        "account_id", "nickname", "ledger_code",
    ]
    assert _params(export.last_export) == ["db", "firm_id", "client_id", "month"]

    # reads that support the others
    assert _params(access.member_names) == ["db", "firm_id", "member_ids"]
    assert _params(uploads.statement_period) == ["db", "firm_id", "client_id", "statement_id"]
    assert _params(uploads.month_period) == ["db", "firm_id", "client_id", "month"]

    statement_id, period_id, _ = seed_statement(demo_world, [("PIX RECEBIDO TESTE", 100)])

    async def run():
        async with client_session(demo_world) as (session, firm_id, client_id):
            created = await questions.create_questions(
                session, firm_id, client_id, statement_id, NOW, lambda *_: set()
            )
            reapplied = await questions.reapply_answers(
                session, firm_id, client_id, statement_id, NOW, lambda *_: set()
            )
            with pytest.raises(question_contracts.QuestionNotFoundError):
                await questions.cancel_question(
                    session, firm_id, client_id, str(UUID(int=1)),
                    demo_world.member_id("contador_a"), NOW,
                )
            return (
                created,
                reapplied,
                await uploads.statement_period(session, firm_id, client_id, statement_id),
                await uploads.month_period(session, firm_id, client_id, date(2026, 12, 1)),
                await uploads.month_period(session, firm_id, client_id, date(2020, 1, 1)),
                await uploads.statement_period(session, firm_id, client_id, "abc"),
            )

    created, reapplied, period, month, empty_month, malformed = asyncio.run(run())
    assert (created, reapplied) == (0, 0)
    assert period == (period_id, date(2026, 12, 1))
    assert month == period_id
    assert (empty_month, malformed) == (None, None)

    # `--socio` of the rule-account command (plan B of CAD-09 and path of `hx demo setup`)
    command = [
        sys.executable, "-m", "lastro.registry.rule_accounts",
        "--escritorio-id", demo_world.firm_id("ESC-1"),
        "--cliente-id", demo_world.client_id("EMP-1"),
    ]
    env = {**os.environ, "DATABASE_URL": demo_world.settings.database_url}

    def call(*args):
        return subprocess.run(
            [*command, *args], env=env, capture_output=True, text=True,
            encoding="utf-8", check=False, timeout=30,
        )

    saved = call("--socio", "saida", "--conta", "4104")
    assert saved.returncode == 0, saved.stderr
    group = call("--socio", "entrada", "--conta", "41")
    assert group.returncode == 1
    assert (
        "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."
        in group.stderr.splitlines()
    )
    both = call("--socio", "saida", "--tipo", "imposto", "--conta", "4104")
    assert both.returncode == 2, "--socio and --tipo are exclusive"

    async def read_partner_accounts():
        async with client_session(demo_world) as scope:
            return await registry.get_partner_accounts(*scope)

    assert asyncio.run(read_partner_accounts()) == registry_contracts.PartnerAccounts(
        None, "4104"
    )
