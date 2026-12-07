"""EXP-01: monthly export to the Domínio spreadsheet (criteria c1 to c10).

Tests follow the mandatory names in `features/EXP-01.json` and use only synthetic
data from `demo_world` and `synthetic_fixtures_dir` (`docs/SECURITY.md`).
No file is written outside `tmp_path` so the suite remains safe under `pytest-xdist`.
"""

import asyncio
import hashlib
import io
import json
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import openpyxl
import psycopg
import yaml

from lastro.access.service import INVALID_PERIOD_MESSAGE
from lastro.ai.contracts import NameProtectionLevel
from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.core.db import Database, use_firm
from lastro.export import service as export_service
from lastro.registry.contracts import RuleKind
from lastro.uploads.contracts import UploadOrigin, UploadScope

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LAYOUT_PATH = REPO_ROOT / "layouts" / "dominio.yaml"

NOW = datetime(2026, 12, 6, 15, 0, tzinfo=UTC)
PERIOD = "10/2026"
EMPTY_PERIOD = "11/2026"
MONTH = date(2026, 10, 1)
SUPERUSER = "postgres"
FIRM = "ESC-1"
CLIENT = "EMP-1"
MAIN_ACCOUNT = "Conta movimento"
SECOND_ACCOUNT = "Conta reserva"
RULE_ACCOUNTS = {RuleKind.BANK_FEE: "4101", RuleKind.TAX: "2102"}

PROBLEM_JSON = "application/problem+json"
NO_ACCESS = "Você não tem acesso a este cliente."
NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
SIGN_IN_REQUIRED = "Entre para continuar."

EXPECTED_HEADERS = [
    "Data",
    "Cód. Conta Débito",
    "Cód. Conta Crédito",
    "Valor",
    "Cód. Histórico",
    "Complemento Histórico",
    "Inicia Lote",
]
PENDING_PREFIX = "PENDENTE - "
EXPECTED_FILENAME = "lancamentos_2026-10.xlsx"
SHEET_XML_PATH = "xl/worksheets/sheet1.xml"
SHEET_NS = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


class _UnknownAI:
    """Fake AI: answers 'não sei' for every entry without touching the network."""

    def suggest(self, request):
        return [None] * len(request.entries)


def _app_at(world, now=NOW):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: now
    return app


def _run_in_db(world, operation, firm=FIRM):
    """Run a service operation in a fresh app-role session with RLS set to `firm`."""

    async def run():
        database = Database(world.settings.database_url)
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, UUID(world.firm_id(firm)))
                return await operation(session)
        finally:
            await database.dispose()

    return asyncio.run(run())


def _assert_problem(response, status):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    body = response.json()
    assert body["status"] == status
    assert body["type"] == "about:blank"
    return body


def _readiness_url(world, client=CLIENT, period=PERIOD):
    return f"/api/v1/clients/{world.client_id(client)}/exports/readiness?period={period}"


def _exports_url(world, client=CLIENT, period=None):
    base = f"/api/v1/clients/{world.client_id(client)}/exports"
    return base if period is None else f"{base}?period={period}"


def _file_url(world, export_id, client=CLIENT):
    return f"/api/v1/clients/{world.client_id(client)}/exports/{export_id}/file"


def _ledger_account_url(world, account_id, client=CLIENT):
    return f"/api/v1/clients/{world.client_id(client)}/bank-accounts/{account_id}/ledger-account"


def _transitory_url(world, client=CLIENT):
    return f"/api/v1/clients/{world.client_id(client)}/transitory-account"


def _answer_key(folder):
    return json.loads((folder / "gabaritos" / "EMP-1-01.json").read_text(encoding="utf-8"))[
        "movimentacoes"
    ]


def _reduced_codes(folder, client_key=CLIENT):
    registry = json.loads((folder / "cadastro.json").read_text(encoding="utf-8"))
    for firm in registry["escritorios"]:
        for client in firm["clientes"]:
            if client["id"] == client_key:
                return {entry["classificacao"]: entry["reduzido"] for entry in client["plano"]}
    raise AssertionError(f"client {client_key} not found in synthetic cadastro.json")


def _prepare_classified_emp1(world, folder):
    """Receive and classify EMP-1-01.ofx for 10/2026 using real services."""
    from lastro.classification.contracts import TransactionToClassify
    from lastro.classification.service import classify_transactions
    from lastro.registry.service import (
        get_rule_accounts,
        list_ledger_accounts,
        partner_names,
        set_rule_account,
    )
    from lastro.uploads.service import (
        list_transactions,
        receive_statement,
        set_classification_state,
    )

    firm_id = world.firm_id(FIRM)
    client_id = world.client_id(CLIENT)
    member_id = world.member_id("contador_a")

    async def configure_rules(db):
        for kind, code in RULE_ACCOUNTS.items():
            await set_rule_account(db, firm_id, client_id, kind, code, member_id, NOW)

    _run_in_db(world, configure_rules)

    with world.client_as("contador_a", _app_at(world)) as member:
        link_res = member.post(
            f"/api/v1/clients/{client_id}/links", json={"period": PERIOD}
        )
    assert link_res.status_code == 201, link_res.text
    link = link_res.json()
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        period_id = conn.execute(
            "SELECT competencia_id FROM link_cliente WHERE id = %s", (link["id"],)
        ).fetchone()[0]

    scope = UploadScope(
        firm_id=firm_id,
        client_id=client_id,
        period_id=str(period_id),
        month=MONTH,
        origin=UploadOrigin.LINK,
        link_id=link["id"],
        member_id=None,
    )
    ofx_bytes = (folder / "ofx" / "EMP-1-01.ofx").read_bytes()
    received = _run_in_db(
        world,
        lambda db: receive_statement(
            db,
            scope,
            world.bank_account_id(CLIENT, MAIN_ACCOUNT),
            "EMP-1-01.ofx",
            ofx_bytes,
            NOW,
        ),
    )

    async def classify(db):
        lines = await list_transactions(
            db, firm_id, client_id, statement_id=received.statement_id
        )
        await classify_transactions(
            db,
            firm_id,
            client_id,
            [
                TransactionToClassify(line.transaction_id, line.description, line.amount_cents)
                for line in lines
            ],
            await list_ledger_accounts(db, firm_id, client_id),
            await get_rule_accounts(db, firm_id, client_id),
            await partner_names(db, firm_id, client_id),
            _UnknownAI(),
            NOW,
            level=NameProtectionLevel.STRICT,
        )
        await set_classification_state(
            db, firm_id, client_id, received.statement_id, "concluida", True
        )

    _run_in_db(world, classify)
    return received.statement_id


def _review_emp1_lines(world, folder, *, leave_unreviewed=0):
    """Review EMP-1-01 lines by the real review API (26 with account, 4 pending when 0 left).

    Returns the list of unreviewed `(transaction_id, account_code_or_none)` entries when
    `leave_unreviewed > 0`, so tests can finish reviewing them step by step.
    """
    client_id = world.client_id(CLIENT)
    expected_by_key = {
        (line["data"], line["valor_centavos"], line["descricao"]): line["conta_correta"].replace(
            ".", ""
        )
        for line in _answer_key(folder)
    }

    with world.client_as("contador_a", _app_at(world)) as member:
        board_res = member.get(f"/api/v1/clients/{client_id}/review?period={PERIOD}")
        assert board_res.status_code == 200, board_res.text
        board = board_res.json()

        ready_items = board["groups"]["ready"]["items"]
        pending_items = board["groups"]["pending"]["items"]
        assert len(ready_items) + len(pending_items) == 30

        accept_ids = [item["transaction_id"] for item in ready_items]
        accept_res = member.post(
            f"/api/v1/clients/{client_id}/review/accept",
            json={"transaction_ids": accept_ids},
        )
        assert accept_res.status_code == 200, accept_res.text

        to_process = []
        for item in pending_items:
            key = (item["posted_on"], item["amount_cents"], item["description"])
            code = expected_by_key[key]
            to_process.append((item["transaction_id"], None if code == "9999" else code))

        cutoff = len(to_process) - leave_unreviewed
        for transaction_id, code in to_process[:cutoff]:
            payload = (
                {"action": "pendente"}
                if code is None
                else {"action": "trocar", "account_code": code}
            )
            res = member.post(
                f"/api/v1/clients/{client_id}/transactions/{transaction_id}/review",
                json=payload,
            )
            assert res.status_code == 200, res.text

    return to_process[cutoff:]


def _set_transitory(world, code="9999"):
    with world.client_as("contador_a", _app_at(world)) as member:
        res = member.put(_transitory_url(world), json={"classification": code})
    assert res.status_code == 200, res.text
    return res.json()


def _set_bank_ledger(world, code="1101", nickname=MAIN_ACCOUNT):
    account_id = world.bank_account_id(CLIENT, nickname)
    with world.client_as("contador_a", _app_at(world)) as member:
        res = member.put(_ledger_account_url(world, account_id), json={"account_code": code})
    assert res.status_code == 200, res.text
    return res.json()


def _prepare_ready_emp1(world, folder):
    """Prepare EMP-1 in 10/2026: 26 lines with account, 4 pending, bank 1101, transitory 9999."""
    _prepare_classified_emp1(world, folder)
    _review_emp1_lines(world, folder, leave_unreviewed=0)
    _set_transitory(world, "9999")
    _set_bank_ledger(world, "1101")


def _create_and_download(world):
    """POST /exports and GET /exports/{id}/file as `contador_a`; returns (summary, bytes)."""
    with world.client_as("contador_a", _app_at(world)) as member:
        create_res = member.post(_exports_url(world), json={"period": PERIOD})
        assert create_res.status_code == 201, create_res.text
        summary = create_res.json()
        file_res = member.get(_file_url(world, summary["export_id"]))
        assert file_res.status_code == 200, file_res.text
    return summary, file_res.content


def _load_sheet_rows(xlsx_bytes):
    """Load the active worksheet with openpyxl; returns (header_values, data_cell_rows)."""
    workbook = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
    sheet = workbook.active
    rows = list(sheet.iter_rows())
    headers = [cell.value for cell in rows[0]]
    return headers, rows[1:]


def _format_br_date(iso_date):
    day = date.fromisoformat(iso_date)
    return day.strftime("%d/%m/%Y")


def _swap_layout_columns(layout_doc, index_a, index_b):
    """Swap two column entries in a parsed dominio.yaml copy, regardless of top-level key."""
    if isinstance(layout_doc, list):
        layout_doc[index_a], layout_doc[index_b] = layout_doc[index_b], layout_doc[index_a]
        return layout_doc
    if isinstance(layout_doc, dict):
        for key in ("columns", "colunas"):
            if isinstance(layout_doc.get(key), list):
                cols = layout_doc[key]
                cols[index_a], cols[index_b] = cols[index_b], cols[index_a]
                return layout_doc
        for value in layout_doc.values():
            if isinstance(value, list) and len(value) > max(index_a, index_b):
                value[index_a], value[index_b] = value[index_b], value[index_a]
                return layout_doc
    raise AssertionError("could not find the column list in layouts/dominio.yaml")


def test_exp01_c1_mes_pronto_gera_planilha(demo_world, synthetic_fixtures_dir):
    """c1: ready month (26 with account, 4 pending) exports 30 rows in layout order."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    reduced = _reduced_codes(synthetic_fixtures_dir)
    key = _answer_key(synthetic_fixtures_dir)

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        session_info = member.get("/api/v1/session").json()
        readiness_res = member.get(_readiness_url(demo_world))
        assert readiness_res.status_code == 200, readiness_res.text
        readiness = readiness_res.json()
        assert readiness["ready"] is True
        assert readiness["to_review"] == 0
        assert readiness["missing"] == []
        accounts_by_name = {
            item["nickname"]: item["account_code"] for item in readiness["bank_accounts"]
        }
        assert accounts_by_name == {MAIN_ACCOUNT: "1101", SECOND_ACCOUNT: None}

        create_res = member.post(_exports_url(demo_world), json={"period": PERIOD})
        assert create_res.status_code == 201, create_res.text
        summary = create_res.json()
        assert summary["month"] == PERIOD
        assert summary["format"] == "planilha_dominio"
        assert summary["filename"] == EXPECTED_FILENAME
        assert summary["lines"] == 30
        assert summary["transitory_lines"] == 4
        assert summary["generated_by_name"] == session_info["name"]
        assert len(summary["sha256"]) == 64

        list_res = member.get(_exports_url(demo_world, period=PERIOD))
        assert list_res.status_code == 200, list_res.text
        listed = list_res.json()
        assert len(listed) == 1
        assert listed[0]["export_id"] == summary["export_id"]
        assert listed[0]["sha256"] == summary["sha256"]

        file_res = member.get(_file_url(demo_world, summary["export_id"]))
        assert file_res.status_code == 200, file_res.text

    assert DEFAULT_LAYOUT_PATH.is_file(), "layouts/dominio.yaml must exist (I-11)"
    headers, data_rows = _load_sheet_rows(file_res.content)
    assert headers == EXPECTED_HEADERS
    assert len(data_rows) == 30

    # Rows follow the original statement order of EMP-1-01.ofx.
    for row_cells, expected in zip(data_rows, key, strict=True):
        assert row_cells[0].value == _format_br_date(expected["data"])
        complement = row_cells[5].value
        assert isinstance(complement, str)
        assert len(complement) <= 200
        assert row_cells[4].value in (None, "")
        assert row_cells[6].value in (1, "1")

    # Bank fee line (01/10/2026, -4417): debit = reduced(4101), credit = reduced(1101), 44.17.
    fee_row = data_rows[2]
    assert fee_row[0].value == "01/10/2026"
    assert fee_row[1].value == reduced["4101"]
    assert fee_row[2].value == reduced["1101"]
    assert Decimal(str(fee_row[3].value)) == Decimal("44.17")
    assert fee_row[3].number_format == "0.00"
    assert fee_row[5].value == "TARIFA PACOTE SERVICOS"

    # The 4 pending lines go to the transitory account (reduced of 9999) with "PENDENTE - ".
    pending_rows = [
        (row_cells, expected)
        for row_cells, expected in zip(data_rows, key, strict=True)
        if row_cells[5].value.startswith(PENDING_PREFIX)
    ]
    assert len(pending_rows) == 4
    for row_cells, expected in pending_rows:
        assert expected["conta_correta"] == "9.9.99"
        assert row_cells[5].value == f"{PENDING_PREFIX}{expected['descricao']}"[:200]
        if expected["valor_centavos"] < 0:
            assert row_cells[1].value == reduced["9999"]
            assert row_cells[2].value == reduced["1101"]
        else:
            assert row_cells[1].value == reduced["1101"]
            assert row_cells[2].value == reduced["9999"]

    # Non-pending lines do not carry the prefix nor the transitory account.
    non_pending = [row for row in data_rows if not row[5].value.startswith(PENDING_PREFIX)]
    assert len(non_pending) == 26
    for row_cells in non_pending:
        assert reduced["9999"] not in (row_cells[1].value, row_cells[2].value)


def test_exp01_c2_entrada_inverte(demo_world, synthetic_fixtures_dir):
    """c2: inflow swaps debit/credit: debit = bank (1101), credit = transaction account (1103)."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    reduced = _reduced_codes(synthetic_fixtures_dir)
    _, xlsx_bytes = _create_and_download(demo_world)
    _, data_rows = _load_sheet_rows(xlsx_bytes)

    # EMP-1-01 line 26: PIX RECEBIDO CLIENTE 50 (+491218, 25/10/2026) changed to 1103.
    inflow_rows = [row for row in data_rows if row[5].value == "PIX RECEBIDO CLIENTE 50"]
    assert len(inflow_rows) == 1
    inflow = inflow_rows[0]
    assert inflow[0].value == "25/10/2026"
    assert inflow[1].value == reduced["1101"]
    assert inflow[2].value == reduced["1103"]
    assert Decimal(str(inflow[3].value)) == Decimal("4912.18")

    # Contrast with an outflow on the same sheet: CONTA ENERGIA (-48626, 4103).
    outflow = data_rows[0]
    assert outflow[5].value == "CONTA ENERGIA"
    assert outflow[1].value == reduced["4103"]
    assert outflow[2].value == reduced["1101"]


def test_exp01_c3_codigo_reduzido(demo_world, synthetic_fixtures_dir):
    """c3: reduced code with leading zeros ('0000045') is written as text; missing falls back."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        conn.execute(
            "UPDATE conta_contabil SET codigo_reduzido = %s WHERE id = %s",
            ("0000045", demo_world.ledger_account_id(CLIENT, "4101")),
        )
        conn.execute(
            "UPDATE conta_contabil SET codigo_reduzido = NULL WHERE id = %s",
            (demo_world.ledger_account_id(CLIENT, "4102"),),
        )

    _, xlsx_bytes = _create_and_download(demo_world)
    _, data_rows = _load_sheet_rows(xlsx_bytes)

    fee_rows = [row for row in data_rows if row[5].value == "TARIFA PACOTE SERVICOS"]
    assert len(fee_rows) > 0
    for row in fee_rows:
        debit_cell = row[1]
        credit_cell = row[2]
        assert isinstance(debit_cell.value, str)
        assert debit_cell.value == "0000045"
        assert debit_cell.data_type == "s"
        assert debit_cell.number_format == "@"
        assert isinstance(credit_cell.value, str)
        assert credit_cell.number_format == "@"

    # Without reduced code, the classification code is used as text (D23).
    rent_rows = [row for row in data_rows if row[5].value == "PAGTO ALUGUEL"]
    assert len(rent_rows) == 1
    assert isinstance(rent_rows[0][1].value, str)
    assert rent_rows[0][1].value == "4102"
    assert rent_rows[0][1].number_format == "@"


def test_exp01_c4_faltas(demo_world, synthetic_fixtures_dir):
    """c4: readiness reports every blocking condition and POST /exports answers 409."""
    # 1. Month without any statement received.
    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        empty_res = member.get(_readiness_url(demo_world, period=EMPTY_PERIOD))
        assert empty_res.status_code == 200, empty_res.text
        empty_readiness = empty_res.json()
        assert empty_readiness["ready"] is False
        assert f"Nenhum extrato recebido em {EMPTY_PERIOD}." in empty_readiness["missing"]

        empty_post = member.post(_exports_url(demo_world), json={"period": EMPTY_PERIOD})
        empty_problem = _assert_problem(empty_post, 409)
        assert f"Nenhum extrato recebido em {EMPTY_PERIOD}." in empty_problem["detail"]

        invalid_readiness = member.get(_readiness_url(demo_world, period="invalido"))
        invalid_problem = _assert_problem(invalid_readiness, 422)
        assert invalid_problem["detail"] == INVALID_PERIOD_MESSAGE

        invalid_post = member.post(_exports_url(demo_world), json={"period": "13/2026"})
        assert _assert_problem(invalid_post, 422)["detail"] == INVALID_PERIOD_MESSAGE

    # 2. 3 transactions left unreviewed, no transitory, and bank without ledger account.
    _prepare_classified_emp1(demo_world, synthetic_fixtures_dir)
    remaining = _review_emp1_lines(demo_world, synthetic_fixtures_dir, leave_unreviewed=3)
    assert len(remaining) == 3

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        res = member.get(_readiness_url(demo_world))
        assert res.status_code == 200, res.text
        readiness = res.json()
        assert readiness["ready"] is False
        assert readiness["to_review"] == 3
        assert f"Faltam 3 movimentações para revisar em {PERIOD}." in readiness["missing"]
        assert "Indique a conta transitória deste cliente." in readiness["missing"]
        assert (
            f"Indique a conta contábil da conta bancária {MAIN_ACCOUNT}." in readiness["missing"]
        )
        # Conta reserva has no statement in 10/2026, so it must not block readiness (D1).
        assert all(SECOND_ACCOUNT not in msg for msg in readiness["missing"])

        conflict = _assert_problem(member.post(_exports_url(demo_world), json={"period": PERIOD}), 409)
        assert f"Faltam 3 movimentações para revisar em {PERIOD}." in conflict["detail"]

        # 3. Review 2 of the 3 remaining -> singular message for 1 transaction left.
        client_id = demo_world.client_id(CLIENT)
        for tx_id, code in remaining[:2]:
            payload = (
                {"action": "pendente"}
                if code is None
                else {"action": "trocar", "account_code": code}
            )
            assert (
                member.post(
                    f"/api/v1/clients/{client_id}/transactions/{tx_id}/review", json=payload
                ).status_code
                == 200
            )
        one_left = member.get(_readiness_url(demo_world)).json()
        assert one_left["ready"] is False
        assert one_left["to_review"] == 1
        assert f"Falta 1 movimentação para revisar em {PERIOD}." in one_left["missing"]

        # Finish reviewing the last transaction (0 left to review).
        last_tx_id, last_code = remaining[2]
        last_payload = (
            {"action": "pendente"}
            if last_code is None
            else {"action": "trocar", "account_code": last_code}
        )
        assert (
            member.post(
                f"/api/v1/clients/{client_id}/transactions/{last_tx_id}/review",
                json=last_payload,
            ).status_code
            == 200
        )

    # 4. Bank without ledger account (transitory configured, all reviewed).
    _set_transitory(world=demo_world, code="9999")
    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        no_bank = member.get(_readiness_url(demo_world)).json()
        assert no_bank["ready"] is False
        assert no_bank["to_review"] == 0
        assert no_bank["missing"] == [
            f"Indique a conta contábil da conta bancária {MAIN_ACCOUNT}."
        ]
        conflict = _assert_problem(
            member.post(_exports_url(demo_world), json={"period": PERIOD}), 409
        )
        assert f"Indique a conta contábil da conta bancária {MAIN_ACCOUNT}." in conflict["detail"]

    # 5. Missing transitory account alone (bank configured, all reviewed).
    _set_bank_ledger(demo_world, "1101")
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        conn.execute(
            "UPDATE cliente SET conta_transitoria_id = NULL WHERE id = %s",
            (demo_world.client_id(CLIENT),),
        )
    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        no_transitory = member.get(_readiness_url(demo_world)).json()
        assert no_transitory["ready"] is False
        assert no_transitory["missing"] == ["Indique a conta transitória deste cliente."]
        conflict = _assert_problem(
            member.post(_exports_url(demo_world), json={"period": PERIOD}), 409
        )
        assert "Indique a conta transitória deste cliente." in conflict["detail"]

    # 6. Transaction classified into the bank's own ledger account (debit == credit).
    _set_transitory(demo_world, "9999")
    client_id = demo_world.client_id(CLIENT)
    with demo_world.client_as("contador_a", _app_at(demo_world, NOW + timedelta(minutes=1))) as member:
        board = member.get(f"/api/v1/clients/{client_id}/review?period={PERIOD}").json()
        fee_item = next(
            item
            for item in board["groups"]["ready"]["items"]
            if item["description"] == "TARIFA PACOTE SERVICOS"
            and item["posted_on"] == "2026-10-01"
        )
        change_res = member.post(
            f"/api/v1/clients/{client_id}/transactions/{fee_item['transaction_id']}/review",
            json={"action": "trocar", "account_code": "1101"},
        )
        assert change_res.status_code == 200, change_res.text

        same_account = member.get(_readiness_url(demo_world)).json()
        expected_msg = (
            "A movimentação de 01/10/2026 (R$ -44,17) está na conta do próprio banco. "
            "Troque a conta."
        )
        assert same_account["ready"] is False
        assert expected_msg in same_account["missing"]
        conflict = _assert_problem(
            member.post(_exports_url(demo_world), json={"period": PERIOD}), 409
        )
        assert expected_msg in conflict["detail"]


def test_exp01_c5_totais_hash(demo_world, synthetic_fixtures_dir):
    """c5: inflow_cents/outflow_cents match statement totals and sha256 matches downloaded file."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    key = _answer_key(synthetic_fixtures_dir)
    expected_inflow = sum(item["valor_centavos"] for item in key if item["valor_centavos"] > 0)
    expected_outflow = sum(-item["valor_centavos"] for item in key if item["valor_centavos"] < 0)

    summary, downloaded = _create_and_download(demo_world)
    assert type(summary["inflow_cents"]) is int
    assert type(summary["outflow_cents"]) is int
    assert summary["inflow_cents"] == expected_inflow
    assert summary["outflow_cents"] == expected_outflow
    assert hashlib.sha256(downloaded).hexdigest() == summary["sha256"]

    # Persisted snapshot via export.service.last_export matches the API summary.
    stored = _run_in_db(
        demo_world,
        lambda db: export_service.last_export(
            db, demo_world.firm_id(FIRM), demo_world.client_id(CLIENT), MONTH
        ),
    )
    assert stored is not None
    assert stored.export_id == summary["export_id"]
    assert stored.month == MONTH
    assert stored.inflow_cents == expected_inflow
    assert stored.outflow_cents == expected_outflow
    assert stored.sha256 == summary["sha256"]

    # Immutability (I-10): changing a review afterwards does not alter the saved snapshot.
    client_id = demo_world.client_id(CLIENT)
    with demo_world.client_as("contador_a", _app_at(demo_world, NOW + timedelta(minutes=1))) as member:
        board = member.get(f"/api/v1/clients/{client_id}/review?period={PERIOD}").json()
        first_ready = board["groups"]["ready"]["items"][0]
        assert (
            member.post(
                f"/api/v1/clients/{client_id}/transactions/{first_ready['transaction_id']}/review",
                json={"action": "trocar", "account_code": "4102"},
            ).status_code
            == 200
        )
        redownloaded = member.get(_file_url(demo_world, summary["export_id"]))
        assert redownloaded.status_code == 200
        assert redownloaded.content == downloaded
        assert hashlib.sha256(redownloaded.content).hexdigest() == summary["sha256"]


def test_exp01_c6_valor_sem_float(demo_world, synthetic_fixtures_dir):
    """c6: sheet1.xml contains exact <v>486.26</v> for -48626 (read directly from XML)."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    key = _answer_key(synthetic_fixtures_dir)
    _, xlsx_bytes = _create_and_download(demo_world)

    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as archive:
        sheet_xml = archive.read(SHEET_XML_PATH).decode("utf-8")

    assert "<v>486.26</v>" in sheet_xml

    root = ET.fromstring(sheet_xml)
    value_cells = {}
    for row in root.findall(".//main:sheetData/main:row", SHEET_NS):
        row_num = int(row.attrib["r"])
        if row_num < 2:
            continue
        for cell in row.findall("main:c", SHEET_NS):
            ref = cell.attrib.get("r", "")
            if ref.startswith("D"):
                v_node = cell.find("main:v", SHEET_NS)
                assert v_node is not None and v_node.text is not None
                value_cells[row_num] = v_node.text

    assert value_cells[2] == "486.26"
    assert len(value_cells) == len(key)
    for row_index, expected in enumerate(key, start=2):
        raw_text = value_cells[row_index]
        if "." in raw_text:
            assert len(raw_text.split(".", 1)[1]) <= 2, f"float noise in XML: {raw_text}"
        expected_decimal = Decimal(abs(expected["valor_centavos"])) / Decimal(100)
        assert Decimal(raw_text) == expected_decimal


def test_exp01_c7_layout_fora_codigo(demo_world, synthetic_fixtures_dir, tmp_path):
    """c7: swapping two columns in a test dominio.yaml changes the exported column order."""
    assert DEFAULT_LAYOUT_PATH.is_file(), "layouts/dominio.yaml must exist (I-11)"
    layout_doc = yaml.safe_load(DEFAULT_LAYOUT_PATH.read_text(encoding="utf-8"))
    swapped_doc = _swap_layout_columns(layout_doc, 0, 3)
    custom_layout = tmp_path / "dominio.yaml"
    custom_layout.write_text(
        yaml.safe_dump(swapped_doc, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    reduced = _reduced_codes(synthetic_fixtures_dir)

    summary = _run_in_db(
        demo_world,
        lambda db: export_service.generate_export(
            db,
            demo_world.firm_id(FIRM),
            demo_world.client_id(CLIENT),
            MONTH,
            demo_world.member_id("contador_a"),
            NOW,
            layout_path=custom_layout,
        ),
    )

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        file_res = member.get(_file_url(demo_world, summary.export_id))
        assert file_res.status_code == 200, file_res.text

    headers, data_rows = _load_sheet_rows(file_res.content)
    expected_swapped_headers = list(EXPECTED_HEADERS)
    expected_swapped_headers[0], expected_swapped_headers[3] = (
        expected_swapped_headers[3],
        expected_swapped_headers[0],
    )
    assert headers == expected_swapped_headers

    # Row 1 (CONTA ENERGIA, 01/10/2026, -48626, 4103): Valor moved to col 0 and Data to col 3.
    first_row = data_rows[0]
    assert Decimal(str(first_row[0].value)) == Decimal("486.26")
    assert first_row[0].number_format == "0.00"
    assert first_row[1].value == reduced["4103"]
    assert first_row[2].value == reduced["1101"]
    assert first_row[3].value == "01/10/2026"


def test_exp01_c8_baixar(demo_world, synthetic_fixtures_dir):
    """c8: GET .../file delivers lancamentos_2026-10.xlsx with identical immutable content."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        create_res = member.post(_exports_url(demo_world), json={"period": PERIOD})
        assert create_res.status_code == 201, create_res.text
        summary = create_res.json()

        first = member.get(_file_url(demo_world, summary["export_id"]))
        second = member.get(_file_url(demo_world, summary["export_id"]))

        assert first.status_code == 200, first.text
        assert second.status_code == 200, second.text
        disposition = first.headers.get("content-disposition", "")
        assert "attachment" in disposition
        assert f'filename="{EXPECTED_FILENAME}"' in disposition
        assert first.content == second.content
        assert hashlib.sha256(first.content).hexdigest() == summary["sha256"]

        # Unknown and malformed export ids return the same generic 404 (P-01).
        missing = _assert_problem(member.get(_file_url(demo_world, str(uuid.uuid4()))), 404)
        malformed = _assert_problem(member.get(_file_url(demo_world, "nao-e-uuid")), 404)
        assert missing == malformed

    # Stored bytes in `exportacao.conteudo` match the downloaded bytes exactly.
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER)) as conn:
        stored_bytes = conn.execute(
            "SELECT conteudo FROM exportacao WHERE id = %s", (summary["export_id"],)
        ).fetchone()[0]
    assert bytes(stored_bytes) == first.content


def test_exp01_c9_p_09_isolamento(demo_world, synthetic_fixtures_dir):
    """c9: P-09 and firm isolation on all 5 export routes."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    summary, _ = _create_and_download(demo_world)
    export_id = summary["export_id"]
    bank_id = demo_world.bank_account_id(CLIENT, MAIN_ACCOUNT)

    routes = [
        ("PUT", _ledger_account_url(demo_world, bank_id), {"account_code": "1101"}),
        ("GET", _readiness_url(demo_world), None),
        ("POST", _exports_url(demo_world), {"period": PERIOD}),
        ("GET", _exports_url(demo_world, period=PERIOD), None),
        ("GET", _file_url(demo_world, export_id), None),
    ]

    # Anonymous caller -> 401 on every route.
    with demo_world.app_client(_app_at(demo_world)) as anonymous:
        for method, path, body in routes:
            problem_body = _assert_problem(anonymous.request(method, path, json=body), 401)
            assert problem_body["detail"] == SIGN_IN_REQUIRED

    # contador_b (same firm ESC-1, not responsible for EMP-1) -> 404.
    with demo_world.client_as("contador_b", _app_at(demo_world)) as other_accountant:
        for method, path, body in routes:
            problem_body = _assert_problem(other_accountant.request(method, path, json=body), 404)
            assert problem_body["detail"] == NO_ACCESS

        # Even through EMP-2 (which belongs to contador_b), EMP-1's export_id is 404.
        cross_client = _assert_problem(
            other_accountant.get(_file_url(demo_world, export_id, client="EMP-2")), 404
        )
        assert cross_client["detail"] == NO_ACCESS

    # chefe_1 (same firm ESC-1, not assigned to EMP-1) -> 403 (P-09).
    with demo_world.client_as("chefe_1", _app_at(demo_world)) as manager:
        for method, path, body in routes:
            problem_body = _assert_problem(manager.request(method, path, json=body), 403)
            assert problem_body["detail"] == NOT_ASSIGNED

    # ESC-2 (chefe_2 and contador_x) -> 404 with the same body as a missing client (P-01).
    missing_client_id = str(uuid.uuid4())
    for handle in ("chefe_2", "contador_x"):
        with demo_world.client_as(handle, _app_at(demo_world)) as outsider:
            missing_body = _assert_problem(
                outsider.get(f"/api/v1/clients/{missing_client_id}/exports/readiness?period={PERIOD}"),
                404,
            )
            for method, path, body in routes:
                got = _assert_problem(outsider.request(method, path, json=body), 404)
                assert got == missing_body


def test_exp01_c10_conta_banco(demo_world):
    """c10: PUT .../ledger-account saves analytic account, rejects group/missing, survives reassign."""
    bank_id = demo_world.bank_account_id(CLIENT, MAIN_ACCOUNT)
    emp2_bank_id = demo_world.bank_account_id("EMP-2", MAIN_ACCOUNT)

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        saved = member.put(_ledger_account_url(demo_world, bank_id), json={"account_code": "1101"})
        assert saved.status_code == 200, saved.text
        assert saved.json() == {"account_code": "1101", "account_name": "Caixa"}

        readiness = member.get(_readiness_url(demo_world))
        assert readiness.status_code == 200, readiness.text
        by_id = {
            item["bank_account_id"]: item["account_code"]
            for item in readiness.json()["bank_accounts"]
        }
        assert by_id[bank_id] == "1101"
        assert by_id[demo_world.bank_account_id(CLIENT, SECOND_ACCOUNT)] is None

        # Updating to another analytic account succeeds.
        updated = member.put(
            _ledger_account_url(demo_world, bank_id), json={"account_code": "1102"}
        )
        assert updated.status_code == 200, updated.text
        assert updated.json() == {
            "account_code": "1102",
            "account_name": "Bancos conta movimento",
        }

        # Synthetic group account ('41') -> 422.
        group_res = _assert_problem(
            member.put(_ledger_account_url(demo_world, bank_id), json={"account_code": "41"}),
            422,
        )
        assert "grupo" in group_res["detail"]

        # Account absent from the client's chart ('7777') -> 422.
        absent_res = _assert_problem(
            member.put(_ledger_account_url(demo_world, bank_id), json={"account_code": "7777"}),
            422,
        )
        assert "7777" in absent_res["detail"]

        # Bank account of another client (EMP-2) under EMP-1 -> 404.
        other_bank_res = member.put(
            _ledger_account_url(demo_world, emp2_bank_id), json={"account_code": "1101"}
        )
        _assert_problem(other_bank_res, 404)

    # Configuration belongs to the client and survives reassignment (RF-EXP-04).
    with demo_world.client_as("chefe_1", _app_at(demo_world)) as manager:
        reassign = manager.put(
            f"/api/v1/clients/{demo_world.client_id(CLIENT)}/assignment",
            json={"member_id": demo_world.member_id("contador_b")},
        )
        assert reassign.status_code == 200, reassign.text

    with demo_world.client_as("contador_b", _app_at(demo_world)) as new_owner:
        after = new_owner.get(_readiness_url(demo_world))
        assert after.status_code == 200, after.text
        by_id = {
            item["bank_account_id"]: item["account_code"] for item in after.json()["bank_accounts"]
        }
        assert by_id[bank_id] == "1102"


def test_exp01_transitoria_fora_do_plano_vira_falta_nao_erro(demo_world, synthetic_fixtures_dir):
    """Edge of c4: a transitory account that is not analytic must answer 409, never 500."""
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        updated = conn.execute(
            "UPDATE cliente SET conta_transitoria_id = ("
            "SELECT id FROM conta_contabil WHERE cliente_id = %s AND codigo = '41' "
            "AND tipo = 'S' AND plano_id = cliente.plano_atual_id) WHERE id = %s",
            (demo_world.client_id(CLIENT), demo_world.client_id(CLIENT)),
        ).rowcount
    assert updated == 1

    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        readiness = member.get(_readiness_url(demo_world)).json()
        assert readiness["ready"] is False
        assert readiness["missing"] == ["Indique a conta transitória deste cliente."]
        conflict = _assert_problem(
            member.post(_exports_url(demo_world), json={"period": PERIOD}), 409
        )
        assert "Indique a conta transitória deste cliente." in conflict["detail"]
