"""LEI-03: synthetic Santander PJ statement and public-link upload proofs."""

import sys
from datetime import date
from pathlib import Path

import pytest

from lastro.parsing.contracts import UnreadableStatementError
from lastro.parsing.pdf_text import PDF_INCOMPLETE, PDF_UNKNOWN
from lastro.parsing.service import read_statement

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "tools", ROOT / "tests" / "uploads"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import pdf_sintetico
from env01_support import PUBLIC, app_at, counts, issue_link


def _page(*lines: str) -> list[tuple[float, float, str]]:
    """Print independent synthetic lines far enough apart for pdfplumber."""
    return [(30.0, 790.0 - index * 22.0, line) for index, line in enumerate(lines)]


def _pages() -> list[list[tuple[float, float, str]]]:
    """Three-page PJ model; dates, money and descriptions are invented."""
    return [
        _page(
            "EXTRATO CONSOLIDADO INTELIGENTE",
            "dezembro/2026",
            "Extrato_PJ_A4_Inteligente 1.0",
            "Resumo",
            "(=) Saldo de Conta Corrente em 30/11 100,00",
            "(+) Total de Créditos 1.900,00",
            "(-) Total de Débitos 300,00",
            "(=) Saldo de Conta Corrente em 31/12 1.700,00",
            "Conta Corrente",
            "Movimentação",
            "Data Descrição Nº Documento Movimento (R$) Saldo (R$)",
            "SALDO EM 30/11 100,00",
            "01/12 PIX RECEBIDO - 1.700,00 1.800,00",
            "NOME FICTICIO",
            "02/12 PAGAMENTO DARF EM CANAIS - 200,00- 1.600,00",
            "INTERNET SIMPLES NACIONAL",
        ),
        _page(
            "EXTRATO CONSOLIDADO INTELIGENTE",
            "Conta Corrente",
            "Data Descrição Nº Documento Movimento (R$) Saldo (R$)",
            "02/12 PIX ENVIADO - 100,00- 1.500,00",
        ),
        _page(
            "EXTRATO CONSOLIDADO INTELIGENTE",
            "Conta Corrente",
            "Data Descrição Nº Documento Movimento (R$) Saldo (R$)",
            "PIX RECEBIDO - 200,00 1.700,00",
            "SALDO EM 31/12 1.700,00",
            "Investimentos",
            "Data Aplicação Resgate Rendimento",
            "03/12 APLICACAO - 9.999,00 10.000,00",
        ),
    ]


EXPECTED = [
    (date(2026, 12, 1), 170_000, "PIX RECEBIDO NOME FICTICIO"),
    (date(2026, 12, 2), -20_000, "PAGAMENTO DARF EM CANAIS INTERNET SIMPLES NACIONAL"),
    (date(2026, 12, 2), -10_000, "PIX ENVIADO"),
    (date(2026, 12, 2), 20_000, "PIX RECEBIDO"),
]


def _pdf(pages=None) -> bytes:
    return pdf_sintetico.write_text_pdf(pages if pages is not None else _pages())


def _rows(statement):
    return [
        (line.posted_on, line.amount_cents, line.description)
        for line in statement.transactions
    ]


def _replace(pages, old: str, new: str) -> None:
    for page in pages:
        for index, (x, y, text) in enumerate(page):
            if old in text:
                page[index] = (x, y, text.replace(old, new, 1))
                return
    raise AssertionError(f"Synthetic line not found: {old}")


def _refusal(data: bytes) -> str:
    with pytest.raises(UnreadableStatementError) as refused:
        read_statement(data)
    return refused.value.message


def test_lei03_c1_le_sintetico():
    pages = _pages()
    assert len(pages) == 3
    assert _pdf(pages) == _pdf(_pages())

    statement = read_statement(_pdf(pages))

    assert statement.bank_code == "033"
    assert (statement.start_date, statement.end_date) == (
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert statement.closing_balance_cents == 170_000
    assert _rows(statement) == EXPECTED
    assert all(line.external_id is None for line in statement.transactions)
    assert all(type(line.amount_cents) is int for line in statement.transactions)


def test_lei03_c2_data_herdada_virada_pagina():
    statement = read_statement(_pdf())
    assert _rows(statement)[-1] == EXPECTED[-1]
    assert "02/12" not in _pages()[2][3][2]


def test_lei03_c3_complemento():
    statement = read_statement(_pdf())
    assert len(statement.transactions) == 4
    assert statement.transactions[0].description == EXPECTED[0][2]
    assert statement.transactions[1].description == EXPECTED[1][2]


def test_lei03_c4_sinal_documento(monkeypatch):
    # A single dash is an empty document, not a negative sign. A trailing dash is negative.
    statement = read_statement(_pdf())
    assert [line.amount_cents for line in statement.transactions] == [
        170_000,
        -20_000,
        -10_000,
        20_000,
    ]

    short = [
        _page(
            "EXTRATO CONSOLIDADO INTELIGENTE",
            "dezembro/2026",
            "Extrato_PJ_A4_Inteligente 1.0",
            "Resumo",
            "(=) Saldo de Conta Corrente em 30/11 0,00",
            "(+) Total de Créditos 200,00",
            "(-) Total de Débitos 1.700,00",
            "(=) Saldo de Conta Corrente em 31/12 1.500,00-",
            "Conta Corrente",
            "Movimentação",
            "Data Descrição Nº Documento Movimento (R$) Saldo (R$)",
            "SALDO EM 30/11 0,00",
            "05/12 CREDITO - 200,00 200,00",
            "05/12 DEBITO - 1.700,00- 1.500,00-",
            "SALDO EM 31/12 1.500,00-",
        )
    ]
    monkeypatch.setattr(pdf_sintetico, "TAMANHO_DA_FONTE", 14)
    larger = read_statement(_pdf(short))
    assert _rows(larger) == [
        (date(2026, 12, 5), 20_000, "CREDITO"),
        (date(2026, 12, 5), -170_000, "DEBITO"),
    ]
    assert larger.closing_balance_cents == -150_000


def test_lei03_c5_integridade():
    assert _rows(read_statement(_pdf())) == EXPECTED

    wrong_total = _pages()
    _replace(wrong_total, "Total de Créditos 1.900,00", "Total de Créditos 1.901,00")
    assert _refusal(_pdf(wrong_total)) == PDF_INCOMPLETE

    missing_line = _pages()
    missing_line[1] = [item for item in missing_line[1] if "PIX ENVIADO" not in item[2]]
    assert _refusal(_pdf(missing_line)) == PDF_INCOMPLETE


def test_lei03_c6_outros_modelos():
    assert _rows(read_statement(_pdf())) == EXPECTED

    personal = _pages()
    _replace(personal, "Extrato_PJ_A4_Inteligente", "Extrato_PF_A4_Inteligente")
    assert _refusal(_pdf(personal)) == PDF_UNKNOWN
    assert (
        _refusal(_pdf([_page("COMPROVANTE INTERNET BANKING", "200,00")])) == PDF_UNKNOWN
    )


def test_lei03_c7_investimentos_fora():
    statement = read_statement(_pdf())
    assert _rows(statement) == EXPECTED
    assert all("APLICACAO" not in line.description for line in statement.transactions)


def test_lei03_c8_ponta_ponta(demo_world):
    app = app_at(demo_world)
    client_id = demo_world.client_id("EMP-1")
    with demo_world.client_as("contador_a", app) as member:
        created = member.post(
            f"/api/v1/clients/{client_id}/bank-accounts",
            json={
                "bank": "033",
                "nickname": "Conta sintética 033",
                "first_month": "2026-12",
            },
        )
    assert created.status_code == 201, created.text
    account_id = created.json()["id"]
    link = issue_link(demo_world, period="12/2026", app=app)

    with demo_world.app_client(app) as client:
        response = client.post(
            f"{PUBLIC}/{link['code']}/statements",
            data={"bank_account_id": account_id},
            files={"file": ("extrato.pdf", _pdf(), "application/pdf")},
        )

    assert response.status_code == 201, response.text
    assert response.json()["transaction_count"] == len(EXPECTED)
    assert counts(demo_world) == (1, 1, len(EXPECTED))
