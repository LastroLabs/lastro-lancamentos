"""Text of a PDF statement, page by page (NUC-05), private to the parsing module.

`extract_lines` opens the PDF with `pdfplumber` and returns the lines of each page. Every error of
the library, while opening or while reading a page (corrupted file, password), becomes the
`PDF_UNKNOWN` refusal: nothing of the library escapes (plan NUC-05, D5). A PDF whose pages have no
text at all is an image (a scan) and gets `PDF_NO_TEXT`, because what the client must do is
different.

Nothing of the content goes to a log: only the type of the exception.
"""

import io
import logging

import pdfplumber

from lastro.parsing.contracts import UnreadableStatementError

# Messages of the PDF path (plan NUC-05, answer 1); public through `parsing.service`.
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

# More pages than this is refused before any text is read: the time grows with the pages
# (300 pages: about 20 s); a monthly statement is far below it (caio-nascime, 06/12).
MAX_PAGES = 50
PDF_TOO_MANY_PAGES = (
    f"Este PDF tem mais de {MAX_PAGES} páginas. Envie o extrato de um mês só, em OFX ou no PDF"
    " baixado do banco."
)

_UTF8_BOM = b"\xef\xbb\xbf"

logger = logging.getLogger(__name__)


def extract_lines(data: bytes) -> list[list[str]]:
    """Return the text lines of each page, in the order of the file.

    A UTF-8 BOM and leading spaces are removed first, as `ofx._is_pdf` allows them (plan D3):
    otherwise the offsets of the `xref` would be wrong for the PDF library.

    Args:
        data: bytes of the file, already known to be a PDF.

    Returns:
        One list of lines per page; a page without text gives an empty list.

    Raises:
        UnreadableStatementError: `PDF_UNKNOWN` when the PDF does not open or a page cannot be
            read; `PDF_TOO_MANY_PAGES` above `MAX_PAGES`; `PDF_NO_TEXT` when no page has text.
    """
    pdf_bytes = data.removeprefix(_UTF8_BOM).lstrip()
    page_count = 0
    pages: list[list[str]] = []
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            page_count = len(pdf.pages)
            # Above the limit nothing is read: the refusal comes after the `try`.
            for page in pdf.pages if page_count <= MAX_PAGES else ():
                pages.append((page.extract_text() or "").splitlines())
                # Frees the characters and positions of the page: without it they pile up
                # until the end, and memory grows with the page count (300 pages: ~1.2 GB;
                # with it: ~150 MB, measured on 06/12). Only the text above is kept.
                page.close()
    except Exception as error:  # noqa: BLE001 - plan D5: nothing of the library may escape
        logger.info("PDF não abriu: %s", type(error).__name__)
        raise UnreadableStatementError(PDF_UNKNOWN) from None

    # Outside the `try`: the broad `except` above would turn this refusal into PDF_UNKNOWN.
    if page_count > MAX_PAGES:
        raise UnreadableStatementError(PDF_TOO_MANY_PAGES)
    if not pages:
        raise UnreadableStatementError(PDF_UNKNOWN)
    if not any(line.strip() for page in pages for line in page):
        raise UnreadableStatementError(PDF_NO_TEXT)
    return pages
