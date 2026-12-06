"""NUC-05 c4, c5 and c6: one entry point for statements (`read_statement`) and the PDF refusals.

`read_statement` sends a PDF (by `ofx._is_pdf`: BOM and leading spaces allowed) to the PDF path and
everything else to `read_ofx`, unchanged. In the NUC-05 no bank PDF is read yet: a PDF without the
marks of a known bank, unreadable or with no text is refused with a sentence that says what to do.
`read_ofx` keeps its own message for PDFs (`test_parsing_ofx.py`).

The PDFs are built in memory: the refusal PDF of the HAR-06 (`tools/demo.py`), a hand-written PDF
of one blank page, broken bytes and the synthetic generator of `tools/pdf_sintetico.py` (c6).

Only invented data; no real statement, name or document (docs/SECURITY.md).
"""

import sys
from pathlib import Path

import pytest

from lastro.parsing.contracts import UnreadableStatementError
from lastro.parsing.service import read_ofx

# `tools/` is not on the path of the tests (plan, trap of the context §9).
TOOLS_DIR = Path(__file__).resolve().parents[2] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

# Messages decided in the plan (answer 1), word for word.
PDF_UNKNOWN = (
    "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter"
    " ou do Santander."
)
PDF_NO_TEXT = (
    "Este PDF é uma imagem e não dá para ler. Envie o extrato em OFX ou o PDF original baixado"
    " do banco."
)
PDF_INCOMPLETE = (
    "Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX ou baixe o PDF"
    " de novo."
)
MSG_PDF = "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."
MSG_NOT_OFX = (
    "Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato OFX"
    " e envie de novo."
)
UTF8_BOM = b"\xef\xbb\xbf"


def _read_statement():
    # Imported here: the other tests of the folder must not depend on the new entry point.
    from lastro.parsing.service import read_statement

    return read_statement


def _refusal(data):
    with pytest.raises(UnreadableStatementError) as refused:
        _read_statement()(data)
    return refused.value.message


def _blank_page_pdf():
    """A valid PDF 1.4 of one page whose content stream draws nothing (like a scanned page)."""
    content = b"q Q"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    out += b"startxref\n%d\n%%%%EOF\n" % xref
    return bytes(out)


# ---------------------------------------------------------------------------
# c4: OFX goes through the dispatcher unchanged
# ---------------------------------------------------------------------------


def test_nuc05_c4_ofx_continua_igual_pelo_despachante(synthetic_fixtures_dir):
    read_statement = _read_statement()
    data = (synthetic_fixtures_dir / "ofx" / "EMP-1-01.ofx").read_bytes()

    assert read_statement(data) == read_ofx(data)

    # What is not a PDF keeps the refusals of the OFX reader.
    not_ofx = b"data;valor\n05/10/2026;-10,00\n"
    with pytest.raises(UnreadableStatementError) as by_ofx:
        read_ofx(not_ofx)
    assert by_ofx.value.message == MSG_NOT_OFX
    assert _refusal(not_ofx) == MSG_NOT_OFX

    # `read_ofx` keeps its own PDF message; only the dispatcher uses the new ones.
    with pytest.raises(UnreadableStatementError) as old:
        read_ofx(b"%PDF-1.4\nexemplo")
    assert old.value.message == MSG_PDF


# ---------------------------------------------------------------------------
# c5: PDF refusals
# ---------------------------------------------------------------------------


def test_nuc05_c5_recusas_pdf():
    from demo import pdf_de_demonstracao

    from lastro.parsing import service

    # The messages are public in `parsing`, as decided.
    assert service.PDF_UNKNOWN == PDF_UNKNOWN
    assert service.PDF_NO_TEXT == PDF_NO_TEXT
    assert service.PDF_INCOMPLETE == PDF_INCOMPLETE

    # The refusal PDF of the HAR-06 has text but no bank marks → unknown.
    har06 = pdf_de_demonstracao()
    assert _refusal(har06) == PDF_UNKNOWN

    # A PDF whose pages have no text → it is an image.
    assert _refusal(_blank_page_pdf()) == PDF_NO_TEXT

    # Broken PDFs → unknown; no exception of the PDF library escapes (pytest.raises would let it).
    for broken in (
        b"%PDF-1.4\nexemplo",
        b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog",
    ):
        assert _refusal(broken) == PDF_UNKNOWN

    # BOM or spaces before `%PDF` → still treated as a PDF (never the OFX messages).
    assert _refusal(UTF8_BOM + har06) == PDF_UNKNOWN
    assert _refusal(b"  \r\n" + har06) == PDF_UNKNOWN
    assert _refusal(UTF8_BOM + _blank_page_pdf()) == PDF_NO_TEXT


# ---------------------------------------------------------------------------
# c6: synthetic generator
# ---------------------------------------------------------------------------


def test_nuc05_c6_gerador_sintetico():
    from pdf_sintetico import write_text_pdf

    from lastro.parsing.pdf_text import extract_lines

    # Lines 14 pt apart (at least 8 pt, or pdfplumber interleaves them).
    pages = [
        [
            (40, 800, "EXTRATO TESTE"),
            (40, 786, "Período: 01/10/2026 a 31/10/2026"),
            (40, 772, "Saldo anterior 1.000,00"),
        ],
        [
            (40, 800, "Aplicação em ação de teste"),
            (40, 786, "Tarifa de débito -10,00"),
        ],
    ]
    data = write_text_pdf(pages)

    assert data.startswith(b"%PDF-1.4")
    # Same input, same bytes: no date or random id inside.
    assert write_text_pdf(pages) == data

    assert extract_lines(data) == [
        ["EXTRATO TESTE", "Período: 01/10/2026 a 31/10/2026", "Saldo anterior 1.000,00"],
        ["Aplicação em ação de teste", "Tarifa de débito -10,00"],
    ]
