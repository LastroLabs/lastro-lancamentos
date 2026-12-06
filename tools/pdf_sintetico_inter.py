"""Synthetic monthly statement of Banco Inter: PDF, equivalent OFX and answer key (LEI-02, D1).

Standard library only, on top of `pdf_sintetico.write_text_pdf` (the `tools/` folder runs
without the `lastro` package). One fixed model covers every case the LEI-02 tests need:

- 3 pages; a day that starts on page 1 and goes on at the top of page 2 (no day line there);
- a balance that becomes negative in the middle of a day and comes back later that day;
- "Compra no débito" (accent) and a double space inside one description;
- the balance block as in the real statement (plan LEI-02, §4): a line with the labels
  "Saldo total", "Saldo disponível:" and "Saldo bloqueado:", a line with the three values
  (total, available, blocked) and the line "(bloqueado + disponível)";
- money as `R$ 1.234,56`, with `-R$` for a negative value or balance.

The OFX carries `MEMO` only, no `NAME` (D2), in cp1252, newest first, as the real one.

Only invented names and numbers (the CPF has an invalid check digit); never a real statement
(docs/SECURITY.md). The same input always gives the same bytes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from pdf_sintetico import Item, write_text_pdf

BANCO = "077"
TITULAR = "FULANA DE TESTE SINTETICA"
_CPF = "123.456.789-00"  # invalid check digits on purpose
_SALDO_INICIAL = 120000  # cents, before the first line
_SOLICITADO_EM = "Solicitado em: 01/11/2026 às 09:00"

_MESES = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)

# (day offset from the start, raw description, value in cents), grouped by page. The first
# movement of page 2 is on the same day as the last one of page 1 (c3). The day with offset
# 9 goes below zero in the middle (c5). Descriptions are unique and keep the raw spaces.
_MODELO: tuple[tuple[tuple[int, str, int], ...], ...] = (
    (
        (0, 'Pix recebido: "CLIENTE_TESTE_001"', 350000),
        (0, 'Pagamento efetuado: "BOLETO_TESTE_001"', -89990),
        (2, 'Compra no débito: "LOJA  TESTE"', -4590),
        (2, 'Pix enviado: "CONTRAPARTE_001"', -123456),
        (4, 'Pix recebido: "CLIENTE_TESTE_002"', 78000),
        (6, 'Pagamento efetuado: "BOLETO_TESTE_002"', -15000),
        (6, 'Pix enviado: "CONTRAPARTE_002"', -2500),
    ),
    (
        (6, 'Compra no débito: "MERCADO_TESTE"', -18733),
        (9, 'Pagamento efetuado: "BOLETO_TESTE_003"', -310000),
        (9, 'Resgate: "CDB_TESTE"', 250000),
        (9, 'Pix enviado: "CONTRAPARTE_003"', -7000),
        (13, 'Pix recebido: "CLIENTE_TESTE_003"', 41250),
        (16, 'Compra no débito: "FARMACIA_TESTE"', -3999),
    ),
    (
        (20, 'Pix enviado: "CONTRAPARTE_004"', -11000),
        (23, 'Pix recebido: "CLIENTE_TESTE_004"', 260000),
        (23, 'Pagamento efetuado: "BOLETO_TESTE_004"', -45678),
        (27, 'Compra no débito: "POSTO_TESTE"', -20000),
        (30, 'Pix enviado: "CONTRAPARTE_005"', -1),
    ),
)

# Layout, in points from the bottom left corner of an A4 page.
_X_TEXTO, _X_VALOR, _X_SALDO = 40, 380, 480
_X_DISPONIVEL, _X_BLOQUEADO = 220, 400
_TOPO, _PASSO = 800, 16


@dataclass(frozen=True, slots=True)
class ExtratoInter:
    """What the generator returns: the pages, the PDF, the OFX and the answer key."""

    paginas: list[list[Item]]
    pdf: bytes
    ofx: bytes
    gabarito: dict


def brl(centavos: int) -> str:
    """Money as the Inter prints it: `R$ 1.234,56`, `-R$ 15,00`."""
    reais = format(abs(centavos) // 100, ",").replace(",", ".")
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}R$ {reais},{abs(centavos) % 100:02d}"


def _dia_por_extenso(dia: date) -> str:
    return f"{dia.day} de {_MESES[dia.month - 1]} de {dia.year}"


def _colapsar(texto: str) -> str:
    return " ".join(texto.split())


def gerar_extrato_inter(inicio: date, fim: date) -> ExtratoInter:
    """Build the synthetic Inter statement of the period `inicio` to `fim`.

    The day of each movement is `inicio` plus the offset of the model, kept inside the period.

    Args:
        inicio: first day of the period (printed in "Período").
        fim: last day of the period.

    Returns:
        `paginas` (input of `write_text_pdf`), `pdf`, `ofx` and `gabarito`.
    """
    movimentacoes = []
    saldo = _SALDO_INICIAL
    for numero_da_pagina, pagina in enumerate(_MODELO, start=1):
        for deslocamento, descricao, valor in pagina:
            saldo += valor
            dia = min(inicio + timedelta(days=deslocamento), fim)
            movimentacoes.append(
                {
                    "data": dia.isoformat(),
                    "valor_centavos": valor,
                    "descricao": _colapsar(descricao),
                    "saldo_centavos": saldo,
                    "pagina": numero_da_pagina,
                    "_bruta": descricao,
                }
            )

    gabarito = {
        "banco": BANCO,
        "inicio": inicio.isoformat(),
        "fim": fim.isoformat(),
        "titular": TITULAR,
        "saldo_total_centavos": saldo,
        "movimentacoes": [
            {chave: valor for chave, valor in mov.items() if chave != "_bruta"}
            for mov in movimentacoes
        ],
    }
    paginas = _paginas(inicio, fim, movimentacoes, saldo)
    return ExtratoInter(
        paginas=paginas,
        pdf=write_text_pdf(paginas),
        ofx=_ofx(inicio, fim, movimentacoes, saldo),
        gabarito=gabarito,
    )


class _Pagina:
    """The items of one page, written top to bottom; one printed line per `y`."""

    def __init__(self) -> None:
        self.itens: list[Item] = []
        self._y = _TOPO

    def linha(self, *colunas: tuple[float, str]) -> None:
        self.itens.extend((x, self._y, texto) for x, texto in colunas)
        self._y -= _PASSO


def _paginas(
    inicio: date, fim: date, movimentacoes: list[dict], saldo_total: int
) -> list[list[Item]]:
    """The items of the 3 pages; lines 16 pt apart (`write_text_pdf` asks for 8 or more)."""
    saldo_do_dia = {mov["data"]: mov["saldo_centavos"] for mov in movimentacoes}
    paginas: list[list[Item]] = []
    dia_corrente = None
    for numero in range(1, len(_MODELO) + 1):
        pagina = _Pagina()
        if numero == 1:
            _cabecalho(pagina, inicio, fim, saldo_total)
        for mov in movimentacoes:
            if mov["pagina"] != numero:
                continue
            if mov["data"] != dia_corrente:
                dia_corrente = mov["data"]
                pagina.linha(
                    (_X_TEXTO, _dia_por_extenso(date.fromisoformat(dia_corrente))),
                    (_X_VALOR, f"Saldo do dia: {brl(saldo_do_dia[dia_corrente])}"),
                )
            pagina.linha(
                (_X_TEXTO, mov["_bruta"]),
                (_X_VALOR, brl(mov["valor_centavos"])),
                (_X_SALDO, brl(mov["saldo_centavos"])),
            )
        pagina.linha((_X_TEXTO, "Fale com a gente"))
        pagina.linha((_X_TEXTO, f"Página {numero} de {len(_MODELO)}"))
        paginas.append(pagina.itens)
    return paginas


def _cabecalho(pagina: _Pagina, inicio: date, fim: date, saldo_total: int) -> None:
    """Header of page 1, with the balance block as in the real statement (plan §4)."""
    pagina.linha((_X_TEXTO, _SOLICITADO_EM))
    pagina.linha((_X_TEXTO, TITULAR))
    pagina.linha((_X_TEXTO, f"CPF/CNPJ: {_CPF}"))
    pagina.linha(
        (_X_TEXTO, "Instituição: Banco Inter, Agência: 0001-9, Conta: 1234567-8")
    )
    pagina.linha((_X_TEXTO, f"Período: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}"))
    pagina.linha(
        (_X_TEXTO, "Saldo total"),
        (_X_DISPONIVEL, "Saldo disponível:"),
        (_X_BLOQUEADO, "Saldo bloqueado:"),
    )
    pagina.linha(
        (_X_TEXTO, brl(saldo_total)),
        (_X_DISPONIVEL, brl(saldo_total)),
        (_X_BLOQUEADO, brl(0)),
    )
    pagina.linha((_X_TEXTO, "(bloqueado + disponível)"))
    pagina.linha((_X_TEXTO, "Extrato da conta"))


def _decimal(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}{abs(centavos) // 100}.{abs(centavos) % 100:02d}"


def _ofx(inicio: date, fim: date, movimentacoes: list[dict], saldo_total: int) -> bytes:
    """OFX 1.0.2 SGML in cp1252, `MEMO` only (D2), newest first like the real one."""
    dtstart, dtend = f"{inicio:%Y%m%d}", f"{fim:%Y%m%d}"
    linhas = [
        "OFXHEADER:100",
        "DATA:OFXSGML",
        "VERSION:102",
        "SECURITY:NONE",
        "ENCODING:USASCII",
        "CHARSET:1252",
        "COMPRESSION:NONE",
        "OLDFILEUID:NONE",
        "NEWFILEUID:NONE",
        "",
        "<OFX>",
        "<SIGNONMSGSRSV1>",
        "<SONRS>",
        "<STATUS>",
        "<CODE>0",
        "<SEVERITY>INFO",
        "</STATUS>",
        f"<DTSERVER>{dtend}120000",
        "<LANGUAGE>POR",
        "</SONRS>",
        "</SIGNONMSGSRSV1>",
        "<BANKMSGSRSV1>",
        "<STMTTRNRS>",
        "<TRNUID>1",
        "<STATUS>",
        "<CODE>0",
        "<SEVERITY>INFO",
        "</STATUS>",
        "<STMTRS>",
        "<CURDEF>BRL",
        "<BANKACCTFROM>",
        f"<BANKID>{BANCO}",
        "<BRANCHID>0001",
        "<ACCTID>12345678",
        "<ACCTTYPE>CHECKING",
        "</BANKACCTFROM>",
        "<BANKTRANLIST>",
        f"<DTSTART>{dtstart}",
        f"<DTEND>{dtend}",
    ]
    numeradas = list(enumerate(movimentacoes, start=1))
    for numero, mov in reversed(numeradas):
        valor = mov["valor_centavos"]
        linhas += [
            "<STMTTRN>",
            f"<TRNTYPE>{'CREDIT' if valor > 0 else 'DEBIT'}",
            f"<DTPOSTED>{mov['data'].replace('-', '')}",
            f"<TRNAMT>{_decimal(valor)}",
            f"<FITID>INTER-TESTE-{numero:04d}",
            f"<MEMO>{mov['_bruta']}",
            "</STMTTRN>",
        ]
    linhas += [
        "</BANKTRANLIST>",
        "<LEDGERBAL>",
        f"<BALAMT>{_decimal(saldo_total)}",
        f"<DTASOF>{dtend}",
        "</LEDGERBAL>",
        "</STMTRS>",
        "</STMTTRNRS>",
        "</BANKMSGSRSV1>",
        "</OFX>",
    ]
    return ("\r\n".join(linhas) + "\r\n").encode("cp1252")
