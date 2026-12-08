"""EXP-02: the exported file follows the Domínio import layout confirmed by the accountant.

Synthetic answer key built from layout 214 "Excel (3.1)" and her answers (07/12/2026):
text separated by ';', decimal comma, no thousands separator, no header row, columns
Data | Cód. Conta Débito | Cód. Conta Crédito | Valor | Cód. Histórico | Complemento,
history code empty, description in upper case, encoded cp1252. No real data.
"""

import re
from datetime import date

import psycopg
import yaml
from test_export_spreadsheet import (  # same folder: tests/ is not a package (see tests/access)
    CLIENT,
    DEFAULT_LAYOUT_PATH,
    EXPECTED_FILENAME,
    FIRM,
    MONTH,
    NOW,
    PERIOD,
    SUPERUSER,
    _app_at,
    _create_and_download,
    _exports_url,
    _prepare_ready_emp1,
    _readiness_url,
    _reduced_codes,
    _run_in_db,
)

from lastro.export import service as export_service
from lastro.export import spreadsheet

_DATE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_CODE = re.compile(r"^\d+$")
_AMOUNT = re.compile(r"^\d+,\d{2}$")


def test_exp02_c1_arquivo_gerado_segue_layout_confirmado_pela(demo_world, synthetic_fixtures_dir):
    """c1: same columns, types and order as the synthetic answer key; no header; cp1252."""
    layout = yaml.safe_load(DEFAULT_LAYOUT_PATH.read_text(encoding="utf-8"))
    assert layout["file_type"] == "csv"
    assert layout["header"] is False
    assert [column["field"] for column in layout["columns"]] == [
        "date",
        "debit_account",
        "credit_account",
        "amount",
        "history_code",
        "history_complement",
    ]

    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    reduced = _reduced_codes(synthetic_fixtures_dir)
    summary, content = _create_and_download(demo_world)
    assert summary["filename"] == EXPECTED_FILENAME

    text = content.decode("cp1252")
    lines = text.split("\r\n")
    assert lines[-1] == ""
    rows = [line.split(";") for line in lines[:-1]]
    assert len(rows) == summary["lines"] == 30

    # First line is already a posting: a title row makes the Domínio import fail.
    assert _DATE.match(rows[0][0])
    for row in rows:
        assert len(row) == 6
        data, debit, credit, amount, history, complement = row
        assert _DATE.match(data)
        assert _CODE.match(debit) and _CODE.match(credit)
        assert debit != credit
        assert _AMOUNT.match(amount), amount
        assert history == ""
        assert complement and complement == complement.upper()
        assert '"' not in complement

    # Bank fee of the answer key: 01/10/2026, -R$ 44,17, debit 4101, credit bank 1101.
    assert rows[2] == [
        "01/10/2026",
        reduced["4101"],
        reduced["1101"],
        "44,17",
        "",
        "TARIFA PACOTE SERVICOS",
    ]


def test_exp02_c2_csv_maiusculo_acentos_e_separador():
    """c2: upper case keeps accents in cp1252; ';' and line breaks never split a field."""
    layout = spreadsheet.load_layout(DEFAULT_LAYOUT_PATH)
    lines = [
        spreadsheet.JournalLine(
            posted_on=date(2026, 10, 5),
            debit_account="0000045",
            credit_account="0000012",
            amount_cents=-123456,
            description="Pagamento à vista; ação\nfinal",
            is_pending=True,
        )
    ]
    content = spreadsheet.render(lines, layout)
    assert content == (
        "05/10/2026;0000045;0000012;1234,56;;PENDENTE - PAGAMENTO À VISTA  AÇÃO FINAL\r\n"
    ).encode("cp1252")


def test_exp02_csv_aspas_na_descricao_nao_quebram():
    """Regression (review of EXP-02): a double quote in a bank description goes out literally.

    With QUOTE_NONE the csv module still treats the default quotechar as special and would
    raise "need to escape" (HTTP 500 on export); the layout has no text delimiter.
    """
    layout = spreadsheet.load_layout(DEFAULT_LAYOUT_PATH)
    lines = [
        spreadsheet.JournalLine(
            posted_on=date(2026, 10, 7),
            debit_account="0000045",
            credit_account="0000012",
            amount_cents=-990,
            description='Pagto "Loja Teste"',
            is_pending=False,
        )
    ]
    content = spreadsheet.render(lines, layout)
    assert content == '07/10/2026;0000045;0000012;9,90;;PAGTO "LOJA TESTE"\r\n'.encode("cp1252")


def test_exp02_c3_conta_sem_reduzido_bloqueia_exportacao(demo_world, synthetic_fixtures_dir):
    """c3: an account with no reduced code is a readiness gap (409), never its classification.

    Layout 214 reads the account only by its reduced code: a classification such as 4102
    in that field could match another account's reduced code (D23 revised).
    """
    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        conn.execute(
            "UPDATE conta_contabil SET codigo_reduzido = NULL WHERE id = %s",
            (demo_world.ledger_account_id(CLIENT, "4102"),),
        )
    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        readiness = member.get(_readiness_url(demo_world)).json()
        assert readiness["ready"] is False
        assert readiness["missing"] == [
            "A conta 4102 não tem código reduzido. O Domínio importa só pelo reduzido. Carregue de novo o plano de contas com o código reduzido dessa conta."
        ]
        refused = member.post(_exports_url(demo_world), json={"period": PERIOD})
        assert refused.status_code == 409, refused.text
        assert "4102" in refused.text


def test_exp02_prontidao_le_o_mesmo_layout_da_geracao(
    demo_world, synthetic_fixtures_dir, tmp_path
):
    """Review of EXP-02: readiness and generation read the same layout (`layout_path`).

    With a layout that still falls back to the classification (D23), an account with no
    reduced code is not a gap; with the default layout (`reduced_only`) it is.
    """
    layout_doc = yaml.safe_load(DEFAULT_LAYOUT_PATH.read_text(encoding="utf-8"))
    layout_doc["account_code_rule"] = "reduced_or_classification"
    fallback_layout = tmp_path / "dominio.yaml"
    fallback_layout.write_text(
        yaml.safe_dump(layout_doc, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )

    _prepare_ready_emp1(demo_world, synthetic_fixtures_dir)
    with psycopg.connect(**demo_world.database.conninfo(SUPERUSER), autocommit=True) as conn:
        conn.execute(
            "UPDATE conta_contabil SET codigo_reduzido = NULL WHERE id = %s",
            (demo_world.ledger_account_id(CLIENT, "4102"),),
        )
    firm, client = demo_world.firm_id(FIRM), demo_world.client_id(CLIENT)

    default = _run_in_db(
        demo_world, lambda db: export_service.check_readiness(db, firm, client, MONTH)
    )
    assert default.ready is False

    custom = _run_in_db(
        demo_world,
        lambda db: export_service.check_readiness(
            db, firm, client, MONTH, layout_path=fallback_layout
        ),
    )
    assert custom.ready is True, custom.missing

    summary = _run_in_db(
        demo_world,
        lambda db: export_service.generate_export(
            db,
            firm,
            client,
            MONTH,
            demo_world.member_id("contador_a"),
            NOW,
            layout_path=fallback_layout,
        ),
    )
    assert summary.lines == 30
