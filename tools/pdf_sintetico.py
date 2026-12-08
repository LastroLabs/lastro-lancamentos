"""Synthetic text PDFs for the tests of the PDF readers (NUC-05; LEI-02 and LEI-03 build on it).

Standard library only, like `tools/demo.py`, which uses the same pieces for the refusal PDF of
`hx demo pdf`. The PDF is written by hand: version 1.4, Helvetica with `/WinAnsiEncoding` and
text in cp1252 (without the encoding, the accents disappear when the text is extracted). No date
and no random id inside: the same input always gives the same bytes.

Only invented text goes in these files; never a real statement (docs/SECURITY.md).

`tools/` is not on the path of the tests: a test that imports this file inserts the folder in
`sys.path` itself.
"""

from __future__ import annotations

from collections.abc import Sequence

TAMANHO_DA_FONTE = 10
_PAGINA_A4 = b"/MediaBox [0 0 595 842]"
_FONTE = (
    b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
)

Item = tuple[float, float, str]


def texto_pdf(texto: str) -> str:
    """WinAnsi bytes as octal escapes, so the whole file stays ASCII."""
    saida = []
    for byte in texto.encode("cp1252"):
        caractere = chr(byte)
        if caractere in "()\\":
            saida.append("\\" + caractere)
        elif 32 <= byte < 127:
            saida.append(caractere)
        else:
            saida.append(f"\\{byte:03o}")
    return "".join(saida)


def conteudo_de_texto(itens: Sequence[tuple[float, float, int, str]]) -> bytes:
    """Content stream: one `BT ... ET` per item `(x, y, tamanho, texto)`, in the given order."""
    linhas = [
        f"BT /F1 {tamanho} Tf {x} {y} Td ({texto_pdf(texto)}) Tj ET"
        for x, y, tamanho, texto in itens
    ]
    return "\n".join(linhas).encode("ascii")


def fluxo(conteudo: bytes) -> bytes:
    """A stream object with its length."""
    return b"<< /Length %d >>\nstream\n" % len(conteudo) + conteudo + b"\nendstream"


def montar_pdf(objetos: Sequence[bytes]) -> bytes:
    """A PDF 1.4 file with the objects numbered from 1, the `xref` table and the trailer.

    The first object must be the catalog.
    """
    arquivo = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for numero, objeto in enumerate(objetos, start=1):
        posicoes.append(len(arquivo))
        arquivo += b"%d 0 obj\n" % numero + objeto + b"\nendobj\n"
    inicio_xref = len(arquivo)
    arquivo += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for posicao in posicoes:
        arquivo += b"%010d 00000 n \n" % posicao
    arquivo += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objetos) + 1)
    arquivo += b"startxref\n%d\n%%%%EOF\n" % inicio_xref
    return bytes(arquivo)


def write_text_pdf(pages: Sequence[Sequence[Item]]) -> bytes:
    """A PDF with one A4 page per item of `pages`; each page is a list of `(x, y, texto)`.

    `x` and `y` are in points from the bottom left corner (A4 is 595 x 842); the font is
    Helvetica 10 pt. Lines must be **at least 8 pt apart** in `y`: closer than that,
    `pdfplumber` takes them as one line and interleaves the text (proved with 3 pt).

    Args:
        pages: the text of each page, in order.

    Returns:
        The bytes of the PDF; the same input always gives the same bytes.
    """
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",  # the page tree, filled below once the page numbers are known
        _FONTE,
    ]
    paginas = []
    for itens in pages:
        numero_da_pagina = len(objetos) + 1
        paginas.append(numero_da_pagina)
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R "
            + _PAGINA_A4
            + b" /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
            % (numero_da_pagina + 1)
        )
        conteudo = conteudo_de_texto(
            [(x, y, TAMANHO_DA_FONTE, texto) for x, y, texto in itens]
        )
        objetos.append(fluxo(conteudo))
    filhos = b" ".join(b"%d 0 R" % numero for numero in paginas)
    objetos[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (filhos, len(paginas))
    return montar_pdf(objetos)
