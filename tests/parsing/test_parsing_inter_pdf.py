"""LEI-02 c1 to c7: the monthly PDF statement of Banco Inter, read by code (RF-LEI-03, D-H).

The reader turns the PDF into the same `ParsedStatement` as the OFX and proves it read every line:
the balance after each line = the balance before + the value, and the last balance = "Saldo total"
(D-I). A PDF that fails the proof is refused with `PDF_INCOMPLETE`. Nothing of the statement goes
to a log (c7).

The PDFs come from the synthetic generator `tools/pdf_sintetico_inter.py` (plan LEI-02, D1). This
file fixes its contract, because the tests are written before it:

- `gerar_extrato_inter(inicio, fim)` returns an object with:
  - `paginas`: 3 lists of items `(x, y, texto)`, the input of `pdf_sintetico.write_text_pdf`; the
    items of one printed line share the same `y`;
  - `pdf`: `write_text_pdf(paginas)`; `ofx`: the equivalent OFX, `MEMO` only (D2);
  - `gabarito`: `banco` ("077"), `inicio` and `fim` (ISO), `titular` (invented name),
    `saldo_total_centavos`, and `movimentacoes`, in the order of the PDF, each with `data` (ISO),
    `valor_centavos`, `descricao` (spaces collapsed, as the reader returns it), `saldo_centavos`
    (balance after the line) and `pagina` (1 to 3).
- Money is printed as `R$ 1.234,56`, with `-R$` for a negative value or balance (measured in a
  real statement, plan §4).
- The balance block is as in the real statement (plan §4): a line with the labels "Saldo total",
  "Saldo disponível:" and "Saldo bloqueado:", and below it a line with three values in this order
  (total, available, blocked).

Only invented data; no real statement, name or document (docs/SECURITY.md).
"""

import logging
import re
import sys
from datetime import date
from pathlib import Path

import pytest

from lastro.parsing.contracts import UnreadableStatementError

TESTS_DIR = Path(__file__).resolve().parents[1]
# `tools/` and `tests/uploads/` are not on the path of this folder (plan D5).
for folder in (TESTS_DIR.parent / "tools", TESTS_DIR / "uploads"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

INICIO, FIM = date(2026, 10, 1), date(2026, 10, 31)

# Messages decided in the NUC-05 plan, word for word.
PDF_UNKNOWN = (
    "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter"
    " ou do Santander."
)
PDF_INCOMPLETE = (
    "Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX ou baixe o PDF"
    " de novo."
)
LOGGER = "lastro.parsing.inter_pdf"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _read_statement():
    from lastro.parsing.service import read_statement

    return read_statement


def _extrato(inicio=INICIO, fim=FIM):
    # Imported here: until the generator exists, each test fails on its own (T1).
    from pdf_sintetico_inter import gerar_extrato_inter

    return gerar_extrato_inter(inicio, fim)


def _write(paginas):
    from pdf_sintetico import write_text_pdf

    return write_text_pdf(paginas)


def _refusal(data):
    with pytest.raises(UnreadableStatementError) as refused:
        _read_statement()(data)
    return refused.value.message


def _brl(cents):
    """Money as the Inter prints it: `R$ 1.234,56`, `-R$ 15,00`."""
    reais = format(abs(cents) // 100, ",").replace(",", ".")
    return f"{'-' if cents < 0 else ''}R$ {reais},{abs(cents) % 100:02d}"


def _rows(statement):
    return [
        (t.posted_on, t.amount_cents, t.description) for t in statement.transactions
    ]


def _expected(gabarito):
    return [
        (date.fromisoformat(m["data"]), m["valor_centavos"], m["descricao"])
        for m in gabarito["movimentacoes"]
    ]


def _copy(paginas):
    return [list(page) for page in paginas]


def _lines(page):
    """The printed lines of a page, top to bottom: `(y, text of the items joined by x)`."""
    by_y = {}
    for x, y, texto in page:
        by_y.setdefault(y, []).append((x, texto))
    return [
        (y, " ".join(texto for _, texto in sorted(by_y[y])))
        for y in sorted(by_y, reverse=True)
    ]


def _collapsed(text):
    return " ".join(text.split())


def _movement_y(paginas, mov):
    """The `y` of the one line of the PDF that prints this movement."""
    page = paginas[mov["pagina"] - 1]
    found = [
        y
        for y, text in _lines(page)
        if mov["descricao"] in _collapsed(text)
        and _brl(mov["valor_centavos"]) in text
        and _brl(mov["saldo_centavos"]) in text
    ]
    assert len(found) == 1, "the movement must be printed on exactly one line"
    return found[0]


def _replace_on_line(page, y, old, new, occurrence=1):
    """Replace the n-th `old` of the line at `y`, reading the items from left to right."""
    seen = 0
    for index, (x, item_y, texto) in sorted(enumerate(page), key=lambda e: e[1][0]):
        if item_y != y:
            continue
        start = 0
        while (position := texto.find(old, start)) != -1:
            seen += 1
            if seen == occurrence:
                page[index] = (
                    x,
                    item_y,
                    texto[:position] + new + texto[position + len(old) :],
                )
                return
            start = position + len(old)
    raise AssertionError("text not found on the line")


def _balance_values_y(page):
    """The `y` of the line with the three values below the "Saldo total" labels."""
    lines = _lines(page)
    label = next(i for i, (_, text) in enumerate(lines) if "Saldo total" in text)
    return lines[label + 1][0]


def _middle(gabarito):
    """A movement in the middle: not the first of the file, of its page or of its day."""
    movs = gabarito["movimentacoes"]
    for index in range(len(movs) // 2, len(movs) - 1):
        before, mov = movs[index - 1], movs[index]
        if before["pagina"] == mov["pagina"] and before["data"] == mov["data"]:
            return mov
    raise AssertionError("the model needs a day with more than one movement")


# ---------------------------------------------------------------------------
# c1: reads the synthetic statement
# ---------------------------------------------------------------------------


def test_lei02_c1_le_sintetico():
    extrato = _extrato()
    gabarito = extrato.gabarito

    # The generator: 3 pages, deterministic, the PDF is made of the pages given to the tests.
    assert len(extrato.paginas) == 3
    assert extrato.pdf == _write(extrato.paginas)
    again = _extrato()
    assert (again.pdf, again.ofx) == (extrato.pdf, extrato.ofx)
    assert {m["pagina"] for m in gabarito["movimentacoes"]} == {1, 2, 3}

    # The model covers an accent and a double space inside a description. `pdfplumber` already
    # joins the spaces when it extracts the text (checked on 06/12), so the PDF cannot prove the
    # reader's own collapse; the reader keeps it anyway, as the OFX reader does.
    assert any(
        m["descricao"].startswith("Compra no débito") for m in gabarito["movimentacoes"]
    )
    assert any(
        "  " in text.split('"', 1)[-1]
        for page in extrato.paginas
        for _, text in _lines(page)
        if '"' in text
    )

    # The balance block as in the real statement: labels, then total, available and blocked.
    first_page = _lines(extrato.paginas[0])
    label = next(i for i, (_, text) in enumerate(first_page) if "Saldo total" in text)
    assert "Saldo disponível:" in first_page[label][1]
    assert "Saldo bloqueado:" in first_page[label][1]
    values = re.findall(r"-?R\$ [\d.]+,\d{2}", first_page[label + 1][1])
    assert len(values) == 3
    assert values[0] == _brl(gabarito["saldo_total_centavos"])

    statement = _read_statement()(extrato.pdf)

    assert statement.bank_code == "077" == gabarito["banco"]
    assert statement.start_date == date.fromisoformat(gabarito["inicio"]) == INICIO
    assert statement.end_date == date.fromisoformat(gabarito["fim"]) == FIM
    assert statement.closing_balance_cents == gabarito["saldo_total_centavos"]
    assert _rows(statement) == _expected(gabarito)
    assert all(t.external_id is None for t in statement.transactions)
    assert all(type(t.amount_cents) is int for t in statement.transactions)

    # "Saldo total" is the first value: changing the second ("disponível") changes nothing.
    paginas = _copy(extrato.paginas)
    y = _balance_values_y(paginas[0])
    total = gabarito["saldo_total_centavos"]
    second = re.findall(r"-?R\$ [\d.]+,\d{2}", first_page[label + 1][1])[1]
    occurrence = 2 if second == values[0] else 1
    _replace_on_line(paginas[0], y, second, _brl(total + 700), occurrence)
    changed = _read_statement()(_write(paginas))
    assert changed.closing_balance_cents == total
    assert _rows(changed) == _expected(gabarito)


# ---------------------------------------------------------------------------
# c2: PDF = OFX
# ---------------------------------------------------------------------------


def test_lei02_c2_pdf_ofx():
    extrato = _extrato()
    read_statement = _read_statement()

    from_pdf = read_statement(extrato.pdf)
    from_ofx = read_statement(extrato.ofx)

    assert from_ofx.bank_code == from_pdf.bank_code == "077"
    assert from_ofx.closing_balance_cents == from_pdf.closing_balance_cents
    assert len(from_ofx.transactions) == len(from_pdf.transactions)
    # Compared as a list sorted by (date, value, description): the OFX is newest first.
    assert sorted(_rows(from_pdf)) == sorted(_rows(from_ofx))


# ---------------------------------------------------------------------------
# c3: a day that crosses the page
# ---------------------------------------------------------------------------


def test_lei02_c3_dia_atravessa_pagina():
    extrato = _extrato()
    movs = extrato.gabarito["movimentacoes"]
    index = next(i for i, m in enumerate(movs) if m["pagina"] == 2)

    # The model really crosses the page: same day as the last line of page 1, and page 2 starts
    # with a movement, before any day line.
    assert index > 0
    assert movs[index - 1]["pagina"] == 1
    assert movs[index - 1]["data"] == movs[index]["data"]
    first_money_line = next(
        text for _, text in _lines(extrato.paginas[1]) if "R$" in text
    )
    assert "Saldo do dia:" not in first_money_line

    statement = _read_statement()(extrato.pdf)

    assert statement.transactions[index].posted_on == date.fromisoformat(
        movs[index]["data"]
    )
    assert (
        statement.transactions[index].posted_on
        == statement.transactions[index - 1].posted_on
    )


# ---------------------------------------------------------------------------
# c4: integrity
# ---------------------------------------------------------------------------


def test_lei02_c4_integridade():
    extrato = _extrato()
    gabarito = extrato.gabarito
    mov = _middle(gabarito)
    page_index = mov["pagina"] - 1
    y = _movement_y(extrato.paginas, mov)

    # A value changed (the printed balance stays): the chain breaks.
    paginas = _copy(extrato.paginas)
    value = mov["valor_centavos"]
    _replace_on_line(
        paginas[page_index],
        y,
        _brl(value),
        _brl(value - 100 if value < 0 else value + 100),
    )
    assert _refusal(_write(paginas)) == PDF_INCOMPLETE

    # A line in the middle removed (the first line cannot be caught: plan, question 3).
    paginas = _copy(extrato.paginas)
    paginas[page_index] = [item for item in paginas[page_index] if item[1] != y]
    assert _refusal(_write(paginas)) == PDF_INCOMPLETE

    # "Saldo total" different from the last balance.
    paginas = _copy(extrato.paginas)
    total = gabarito["saldo_total_centavos"]
    _replace_on_line(
        paginas[0], _balance_values_y(paginas[0]), _brl(total), _brl(total + 1)
    )
    assert _refusal(_write(paginas)) == PDF_INCOMPLETE

    # The untouched pages still read: the refusals come from the change only.
    assert len(_read_statement()(_write(extrato.paginas)).transactions) == len(
        gabarito["movimentacoes"]
    )


# ---------------------------------------------------------------------------
# c5: a negative balance in the middle of the day
# ---------------------------------------------------------------------------


def test_lei02_c5_saldo_negativo_meio_dia():
    extrato = _extrato()
    movs = extrato.gabarito["movimentacoes"]

    # The model has a negative balance followed by another line of the same day.
    assert any(
        movs[i]["saldo_centavos"] < 0 and movs[i + 1]["data"] == movs[i]["data"]
        for i in range(len(movs) - 1)
    )

    statement = _read_statement()(extrato.pdf)

    assert _rows(statement) == _expected(extrato.gabarito)


# ---------------------------------------------------------------------------
# c6: end to end, through the public link
# ---------------------------------------------------------------------------


def test_lei02_c6_ponta_ponta(demo_world):
    from env01_support import PUBLIC, app_at, counts, issue_link

    world = demo_world
    extrato = _extrato()
    count = len(extrato.gabarito["movimentacoes"])
    app = app_at(world)
    link = issue_link(world, period="10/2026", app=app)
    account = world.bank_account_id("EMP-1", "Conta reserva")  # bank 077

    with world.app_client(app) as client:
        response = client.post(
            f"{PUBLIC}/{link['code']}/statements",
            data={"bank_account_id": account},
            files={"file": ("extrato.pdf", extrato.pdf, "application/pdf")},
        )

    assert response.status_code == 201, response.text
    assert response.json() == {
        "result": "recebido",
        "message": f"Recebemos o extrato da Conta reserva de 10/2026: {count} movimentações. Obrigado!",
        "transaction_count": count,
        "warnings": [],
    }
    assert counts(world) == (1, 1, count)


# ---------------------------------------------------------------------------
# c7: nothing of the statement in the log
# ---------------------------------------------------------------------------


def _forbidden(gabarito):
    """Texts of the statement that no log may carry."""
    texts = {"R$", gabarito["titular"]}
    for mov in gabarito["movimentacoes"]:
        texts.add(mov["descricao"])
        texts.add(
            mov["descricao"].split('"')[1]
            if '"' in mov["descricao"]
            else mov["descricao"]
        )
        day = date.fromisoformat(mov["data"])
        texts.update({mov["data"], day.strftime("%d/%m/%Y")})
        texts.update(
            {_brl(mov["valor_centavos"]), _brl(abs(mov["valor_centavos"]))[3:]}
        )
    return {text for text in texts if text.strip()}


def _assert_clean(records, gabarito):
    forbidden = _forbidden(gabarito)
    for record in records:
        logged = record.getMessage() + " " + repr(record.args)
        leaked = sorted(text for text in forbidden if text in logged)
        assert not leaked, f"log of {record.name} carries content of the statement"


def test_lei02_c7_sem_conteudo_log(caplog):
    extrato = _extrato()
    gabarito = extrato.gabarito
    caplog.set_level(logging.INFO)

    # A good statement: nothing of it in any log.
    _read_statement()(extrato.pdf)
    _assert_clean(caplog.records, gabarito)

    # A broken chain: one record of the reader, with the reason and how many lines were read.
    caplog.clear()
    mov = _middle(gabarito)
    paginas = _copy(extrato.paginas)
    value = mov["valor_centavos"]
    _replace_on_line(
        paginas[mov["pagina"] - 1],
        _movement_y(extrato.paginas, mov),
        _brl(value),
        _brl(value - 100 if value < 0 else value + 100),
    )
    assert _refusal(_write(paginas)) == PDF_INCOMPLETE
    reader = [r for r in caplog.records if r.name == LOGGER]
    assert any(
        "cadeia" in r.getMessage() and re.search(r"linhas lidas: \d+", r.getMessage())
        for r in reader
    )
    _assert_clean(caplog.records, gabarito)

    # A different "Saldo total": the reason says so.
    caplog.clear()
    paginas = _copy(extrato.paginas)
    total = gabarito["saldo_total_centavos"]
    _replace_on_line(
        paginas[0], _balance_values_y(paginas[0]), _brl(total), _brl(total + 1)
    )
    assert _refusal(_write(paginas)) == PDF_INCOMPLETE
    reader = [r for r in caplog.records if r.name == LOGGER]
    assert any(
        "saldo_total" in r.getMessage()
        and re.search(r"linhas lidas: \d+", r.getMessage())
        for r in reader
    )
    _assert_clean(caplog.records, gabarito)


# ---------------------------------------------------------------------------
# Plan D4 (not in the `verificacao` of the card): Inter marks without the period
# ---------------------------------------------------------------------------


def test_lei02_d4_sem_periodo_nao_e_o_modelo():
    extrato = _extrato()
    paginas = _copy(extrato.paginas)
    paginas[0] = [item for item in paginas[0] if "Período" not in item[2]]
    assert all("Período" not in text for _, text in _lines(paginas[0]))

    assert _refusal(_write(paginas)) == PDF_UNKNOWN
