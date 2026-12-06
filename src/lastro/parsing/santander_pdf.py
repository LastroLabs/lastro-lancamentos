"""Reader of the Santander "Extrato Consolidado Inteligente" PJ in PDF (bank code "033").

Skeleton of the NUC-05: every PDF is refused with `PDF_UNKNOWN`. The LEI-03 reads the
transactions. Private to the parsing module; use `parsing.service.read_statement`.
"""

from lastro.parsing.contracts import ParsedStatement, UnreadableStatementError
from lastro.parsing.pdf_text import PDF_UNKNOWN


def read_santander_pdf(data: bytes) -> ParsedStatement:
    """Read a Santander statement in PDF; the text comes from `pdf_text.extract_lines(data)`.

    Args:
        data: bytes of the PDF, as received (BOM and leading spaces allowed).

    Raises:
        UnreadableStatementError: always, with `PDF_UNKNOWN`, until the LEI-03.
    """
    raise UnreadableStatementError(PDF_UNKNOWN)
