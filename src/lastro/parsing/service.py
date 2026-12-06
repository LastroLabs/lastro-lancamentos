"""Public interface of the parsing module (LEI-01, NUC-05).

`read_statement` is the one entry point for a statement file: a PDF goes to the reader of its
bank, anything else to `read_ofx`. Both are pure functions: no database, no network, no log of
the content.
"""

from lastro.parsing import ofx
from lastro.parsing.contracts import ParsedStatement, UnreadableStatementError
from lastro.parsing.inter_pdf import read_inter_pdf
from lastro.parsing.pdf_text import (
    PDF_INCOMPLETE,
    PDF_NO_TEXT,
    PDF_TOO_MANY_PAGES,
    PDF_UNKNOWN,
    extract_lines,
)
from lastro.parsing.santander_pdf import read_santander_pdf

__all__ = [
    "PDF_INCOMPLETE",
    "PDF_NO_TEXT",
    "PDF_TOO_MANY_PAGES",
    "PDF_UNKNOWN",
    "read_ofx",
    "read_statement",
]

# A bank is recognized only when all of its marks are in the text of the PDF.
_INTER_MARKS = ("Instituição: Banco Inter", "Saldo do dia:")
_SANTANDER_MARKS = ("EXTRATO CONSOLIDADO INTELIGENTE", "Extrato_PJ_A4_Inteligente")


def read_ofx(data: bytes) -> ParsedStatement:
    """Read an OFX 1.x bank statement of any bank, without a per-bank layout (RF-LEI-02).

    The format comes from the content, never from the file name (RF-LEI-01). Rules and
    messages are in `docs/modulos/parsing.md`.

    Args:
        data: bytes of the file, as received.

    Returns:
        The statement, with every transaction in the order of the file.

    Raises:
        UnreadableStatementError: the file is not an OFX statement we can read; the
            `message` says what to do.
    """
    return ofx.read(data)


def read_statement(data: bytes) -> ParsedStatement:
    """Read a statement in OFX, or in PDF of a known bank (RF-LEI-03).

    A PDF (by the content, BOM and leading spaces allowed) is sent to the reader of the bank
    whose marks are in its text; any other file goes to `read_ofx`, unchanged.

    Args:
        data: bytes of the file, as received.

    Returns:
        The statement, with every transaction in the order of the file.

    Raises:
        UnreadableStatementError: the file cannot be read; the `message` says what to do
            (`PDF_UNKNOWN`, `PDF_NO_TEXT`, `PDF_TOO_MANY_PAGES`, `PDF_INCOMPLETE` or a
            message of `read_ofx`).
    """
    if not ofx._is_pdf(data):
        return read_ofx(data)

    # The text is read here only to recognize the bank; each reader reads the PDF itself
    # (contract of the wave plan, §6: `read_inter_pdf(data)`, `read_santander_pdf(data)`).
    pages = extract_lines(data)
    text = "\n".join(line for page in pages for line in page)
    if all(mark in text for mark in _INTER_MARKS):
        return read_inter_pdf(data)
    if all(mark in text for mark in _SANTANDER_MARKS):
        return read_santander_pdf(data)
    raise UnreadableStatementError(PDF_UNKNOWN)
