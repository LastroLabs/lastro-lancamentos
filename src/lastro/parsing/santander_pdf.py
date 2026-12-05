"""Reader of the Santander "Extrato Consolidado Inteligente" PJ in PDF (bank code "033").

Skeleton of the NUC-05: every PDF is refused with `PDF_UNKNOWN`. The LEI-03 reads the
transactions. Private to the parsing module; use `parsing.service.read_statement`.
"""

from lastro.parsing.contracts import ParsedStatement, UnreadableStatementError
from lastro.parsing.pdf_text import PDF_UNKNOWN


def read_santander_pdf(lines: list[list[str]]) -> ParsedStatement:
    """Read the lines of a Santander statement (one list per page, from `extract_lines`).

    Raises:
        UnreadableStatementError: always, with `PDF_UNKNOWN`, until the LEI-03.
    """
    raise UnreadableStatementError(PDF_UNKNOWN)
