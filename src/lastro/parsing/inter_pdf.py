"""Reader of the monthly PDF statement of Banco Inter (bank code "077").

Skeleton of the NUC-05: every PDF is refused with `PDF_UNKNOWN`. The LEI-02 reads the
transactions. Private to the parsing module; use `parsing.service.read_statement`.
"""

from lastro.parsing.contracts import ParsedStatement, UnreadableStatementError
from lastro.parsing.pdf_text import PDF_UNKNOWN


def read_inter_pdf(data: bytes) -> ParsedStatement:
    """Read an Inter statement in PDF; the text comes from `pdf_text.extract_lines(data)`.

    Args:
        data: bytes of the PDF, as received (BOM and leading spaces allowed).

    Raises:
        UnreadableStatementError: always, with `PDF_UNKNOWN`, until the LEI-02.
    """
    raise UnreadableStatementError(PDF_UNKNOWN)
