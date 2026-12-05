"""Reader of the monthly PDF statement of Banco Inter (bank code "077").

Skeleton of the NUC-05: every PDF is refused with `PDF_UNKNOWN`. The LEI-02 reads the
transactions. Private to the parsing module; use `parsing.service.read_statement`.
"""

from lastro.parsing.contracts import ParsedStatement, UnreadableStatementError
from lastro.parsing.pdf_text import PDF_UNKNOWN


def read_inter_pdf(lines: list[list[str]]) -> ParsedStatement:
    """Read the lines of an Inter statement (one list per page, from `extract_lines`).

    Raises:
        UnreadableStatementError: always, with `PDF_UNKNOWN`, until the LEI-02.
    """
    raise UnreadableStatementError(PDF_UNKNOWN)
