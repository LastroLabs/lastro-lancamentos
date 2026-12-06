"""LEI-01: read the OFX statement of any bank (RF-LEI-01, RF-LEI-02, RF-LEI-04).

The seven tests are the ones named in `features/LEI-01.json` for c1 to c7. c1 reads the
synthetic `ofx/EMP-1-01.ofx` of `synthetic_fixtures_dir` (HAR-03) and compares it with its
answer key; the others build a minimal OFX 1.x in memory, so each test changes only the field
it is about. `read_ofx` is a pure function: no database and no container service is needed.

Every value is invented; no real statement, name or document (docs/SECURITY.md).
"""

import json
from datetime import date

import pytest

from lastro.parsing.contracts import (
    ParsedStatement,
    ParsedTransaction,
    UnreadableStatementError,
)
from lastro.parsing.service import read_ofx

# Messages of the ficha (c2, c3, c5), word for word.
MSG_PDF = "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."
MSG_NOT_OFX = (
    "Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato OFX"
    " e envie de novo."
)
MSG_NO_TRANSACTIONS = (
    "O arquivo não tem movimentações. Confira se exportou o período certo."
)
MSG_TWO_ACCOUNTS = (
    "O arquivo tem mais de uma conta. Exporte o extrato de uma conta por vez."
)
MSG_BAD_AMOUNT = "O arquivo tem um valor que não conseguimos ler (linha {line}). Exporte o extrato de novo."
MSG_BAD_DATE = "O arquivo tem uma data que não conseguimos ler (linha {line}). Exporte o extrato de novo."

SGML_HEADER = (
    "OFXHEADER:100",
    "DATA:OFXSGML",
    "VERSION:102",
    "SECURITY:NONE",
    "ENCODING:USASCII",
    "CHARSET:1252",
    "COMPRESSION:NONE",
    "OLDFILEUID:NONE",
    "NEWFILEUID:NONE",
)
DEFAULT_TRANSACTION = {
    "TRNTYPE": "DEBIT",
    "DTPOSTED": "20261005",
    "TRNAMT": "-10.00",
    "FITID": "F000000001",
    "MEMO": "TARIFA",
}


# ---------------------------------------------------------------------------
# Minimal OFX built in memory
# ---------------------------------------------------------------------------


def _statement_lines(
    transactions: list[dict],
    *,
    bank_id: str | None = "001",
    with_ledger: bool = True,
) -> list[str]:
    """One STMTRS with the given transactions; each dict maps a leaf tag to its value."""
    lines = ["<STMTRS>", "<CURDEF>BRL", "<BANKACCTFROM>"]
    if bank_id is not None:
        lines.append(f"<BANKID>{bank_id}")
    lines += [
        "<BRANCHID>0001",
        "<ACCTID>123456",
        "<ACCTTYPE>CHECKING",
        "</BANKACCTFROM>",
        "<BANKTRANLIST>",
        "<DTSTART>20261001",
        "<DTEND>20261031",
    ]
    for transaction in transactions:
        lines.append("<STMTTRN>")
        lines += [f"<{tag}>{value}" for tag, value in transaction.items()]
        lines.append("</STMTTRN>")
    lines.append("</BANKTRANLIST>")
    if with_ledger:
        lines += ["<LEDGERBAL>", "<BALAMT>-100.00", "<DTASOF>20261031", "</LEDGERBAL>"]
    lines.append("</STMTRS>")
    return lines


def _ofx_lines(
    transactions: list[dict] | None = None,
    *,
    header: tuple[str, ...] = SGML_HEADER,
    bank_id: str | None = "001",
    with_ledger: bool = True,
    statements: int = 1,
) -> list[str]:
    """Lines of a whole OFX 1.x file in SGML (leaf tags without a closing tag)."""
    if transactions is None:
        transactions = [dict(DEFAULT_TRANSACTION)]
    lines = [*header, "", "<OFX>", "<BANKMSGSRSV1>", "<STMTTRNRS>", "<TRNUID>1"]
    for _ in range(statements):
        lines += _statement_lines(
            transactions, bank_id=bank_id, with_ledger=with_ledger
        )
    lines += ["</STMTTRNRS>", "</BANKMSGSRSV1>", "</OFX>"]
    return lines


def _encode(lines: list[str], encoding: str = "ascii") -> bytes:
    return ("\r\n".join(lines) + "\r\n").encode(encoding)


def _ofx(transactions: list[dict] | None = None, **options) -> bytes:
    return _encode(_ofx_lines(transactions, **options))


def _line_of(lines: list[str], text: str) -> int:
    """1-based number of the only line equal to `text`."""
    matches = [number for number, line in enumerate(lines, start=1) if line == text]
    assert len(matches) == 1, (text, matches)
    return matches[0]


def _transaction(**fields) -> dict:
    return {**DEFAULT_TRANSACTION, **fields}


def _only(statement: ParsedStatement) -> ParsedTransaction:
    assert len(statement.transactions) == 1, statement
    return statement.transactions[0]


def _refusal(data: bytes) -> str:
    with pytest.raises(UnreadableStatementError) as raised:
        read_ofx(data)
    return raised.value.message


# ---------------------------------------------------------------------------
# c1: the whole OFX 1.x, each transaction equal to the answer key
# ---------------------------------------------------------------------------


def test_lei01_le_ofx_inteiro_igual_ao_gabarito(synthetic_fixtures_dir):
    data = (synthetic_fixtures_dir / "ofx" / "EMP-1-01.ofx").read_bytes()
    key = json.loads(
        (synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json").read_text(
            encoding="utf-8"
        )
    )

    statement = read_ofx(data)

    assert isinstance(statement, ParsedStatement)
    assert statement.bank_code == "001"
    assert statement.start_date == date(2026, 10, 1)
    assert statement.end_date == date(2026, 10, 31)
    assert statement.closing_balance_cents == -1000033
    assert len(statement.transactions) == 30
    assert sum(t.amount_cents for t in statement.transactions) == -2021425
    first = statement.transactions[0]
    assert (
        first.posted_on,
        first.amount_cents,
        first.description,
        first.external_id,
    ) == (
        date(2026, 10, 1),
        -48626,
        "CONTA ENERGIA",
        "F220920001",
    )
    expected = [
        (
            date.fromisoformat(line["data"]),
            line["valor_centavos"],
            line["descricao"],
            line["id_transacao"],
        )
        for line in key["movimentacoes"]
    ]
    got = [
        (t.posted_on, t.amount_cents, t.description, t.external_id)
        for t in statement.transactions
    ]
    assert got == expected
    for transaction in statement.transactions:
        assert type(transaction.amount_cents) is int


# ---------------------------------------------------------------------------
# c2: the amount becomes cents by text, never by float
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("amount", "cents"),
    [
        ("-611.63", -61163),
        ("-611,63", -61163),
        ("1500", 150000),
        ("0.1", 10),
        ("+25.00", 2500),
        ("-0,05", -5),
    ],
)
def test_lei01_valor_em_centavos_por_texto(amount, cents):
    transaction = _only(read_ofx(_ofx([_transaction(TRNAMT=amount)])))

    assert transaction.amount_cents == cents
    assert type(transaction.amount_cents) is int

    lines = _ofx_lines([_transaction(TRNAMT="12.345")])
    message = _refusal(_encode(lines))
    assert message == MSG_BAD_AMOUNT.format(line=_line_of(lines, "<TRNAMT>12.345"))


# ---------------------------------------------------------------------------
# c3: the date uses only the first 8 digits, with or without time and zone
# ---------------------------------------------------------------------------


def test_lei01_data_com_e_sem_hora_e_fuso():
    plain = _only(read_ofx(_ofx([_transaction(DTPOSTED="20261027")])))
    with_zone = _only(read_ofx(_ofx([_transaction(DTPOSTED="20261027120000[-3:BRT]")])))

    assert plain.posted_on == date(2026, 10, 27)
    assert with_zone.posted_on == date(2026, 10, 27)

    lines = _ofx_lines([_transaction(DTPOSTED="20261332")])
    message = _refusal(_encode(lines))
    assert message == MSG_BAD_DATE.format(line=_line_of(lines, "<DTPOSTED>20261332"))


# ---------------------------------------------------------------------------
# c4: the encoding of the header keeps the accent
# ---------------------------------------------------------------------------


def test_lei01_codificacao_do_cabecalho_preserva_acento():
    memo = "PAGTO ALUGUEL ESCRITÓRIO"
    transactions = [_transaction(MEMO=memo)]
    utf8_header = tuple(
        "ENCODING:UTF-8"
        if line.startswith("ENCODING:")
        else "CHARSET:NONE"
        if line.startswith("CHARSET:")
        else line
        for line in SGML_HEADER
    )
    bare_header = tuple(
        line for line in SGML_HEADER if not line.startswith(("ENCODING:", "CHARSET:"))
    )

    cp1252 = _encode(_ofx_lines(transactions), "cp1252")
    utf8 = _encode(_ofx_lines(transactions, header=utf8_header), "utf-8")
    utf8_without_header = _encode(_ofx_lines(transactions, header=bare_header), "utf-8")

    assert cp1252 != utf8  # the accent really is written in two different byte forms
    for data in (cp1252, utf8, utf8_without_header):
        assert _only(read_ofx(data)).description == memo


# ---------------------------------------------------------------------------
# c5: a file that is not a readable OFX statement is refused with a plain sentence
# ---------------------------------------------------------------------------


def test_lei01_recusa_o_que_nao_e_ofx_legivel():
    assert _refusal(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n") == MSG_PDF
    assert _refusal(b"um texto qualquer, sem extrato\n") == MSG_NOT_OFX
    assert _refusal(b"") == MSG_NOT_OFX
    assert _refusal(_ofx([])) == MSG_NO_TRANSACTIONS
    assert _refusal(_ofx(statements=2)) == MSG_TWO_ACCOUNTS


# ---------------------------------------------------------------------------
# c6: the description joins NAME and MEMO, and the identifier comes from FITID
# ---------------------------------------------------------------------------


def test_lei01_descricao_e_identificador():
    only_name = {"TRNTYPE": "DEBIT", "DTPOSTED": "20261005", "TRNAMT": "-1.00"}
    cases = [
        ({**only_name, "NAME": "ENERGIA  SA", "FITID": "F1"}, "ENERGIA SA"),
        (
            {**only_name, "NAME": "LOJA", "MEMO": "COMPRA 12", "FITID": "F2"},
            "LOJA COMPRA 12",
        ),
        ({**only_name, "NAME": "TARIFA", "MEMO": "TARIFA", "FITID": "F3"}, "TARIFA"),
    ]
    for transaction, description in cases:
        assert _only(read_ofx(_ofx([transaction]))).description == description

    with_fitid = _only(read_ofx(_ofx([_transaction(FITID="F220920030")])))
    without_fitid = {k: v for k, v in DEFAULT_TRANSACTION.items() if k != "FITID"}

    assert with_fitid.external_id == "F220920030"
    assert _only(read_ofx(_ofx([without_fitid]))).external_id is None


# ---------------------------------------------------------------------------
# c7: the bank is normalized to 3 digits and a missing closing balance is not an error
# ---------------------------------------------------------------------------


def test_lei01_banco_normalizado_e_saldo_ausente():
    assert read_ofx(_ofx(bank_id="1")).bank_code == "001"
    assert read_ofx(_ofx(bank_id="0001")).bank_code == "001"
    assert read_ofx(_ofx(bank_id="077")).bank_code == "077"
    assert read_ofx(_ofx(bank_id=None)).bank_code is None

    without_ledger = read_ofx(_ofx(with_ledger=False))
    assert without_ledger.closing_balance_cents is None
    assert len(without_ledger.transactions) == 1
