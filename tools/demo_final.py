"""Deterministic synthetic PDFs and combined answer key for the final demo (HAR-07).

Only standard-library-compatible tools are used. The Inter model comes from LEI-02; the
Santander PJ model follows the synthetic structure documented in docs/bancos/santander.md.
All names, amounts and dates below are invented. Nothing is read from a real statement.
"""

from __future__ import annotations

import json
from datetime import date

from pdf_sintetico import write_text_pdf
from pdf_sintetico_inter import gerar_extrato_inter

INICIO = date(2026, 11, 1)
FIM = date(2026, 11, 30)
SALDO_INICIAL = 100_000

# Day, synthetic description, amount in cents, correct analytic code, target demo layer.
_SANTANDER = (
    (1, "TARIFA PACOTE SERVICOS", -2_000, "4.1.01", "regra"),
    (2, "PAGTO DARF IMPOSTOS", -10_000, "2.1.02", "regra"),
    (3, "CONTA ENERGIA", -5_000, "4.1.03", "historico"),
    (4, "CONTA ENERGIA NOVA", -6_000, "4.1.03", "parecidas"),
    (5, "SERVICO EXTRA ALFA", -7_000, "4.1.02", "ia"),
    (6, "PAGAMENTO FORNECEDOR NOVO", -8_000, "2.1.01", "cliente"),
    (7, "PIX RECEBIDO CLIENTE TESTE", 50_000, "3.1.01", None),
    (8, "APLICACAO CDB", -3_000, "1.1.02", "regra"),
)


def _dinheiro(centavos: int) -> str:
    inteiro = format(abs(centavos) // 100, ",").replace(",", ".")
    return f"{inteiro},{abs(centavos) % 100:02d}" + ("-" if centavos < 0 else "")


def _santander() -> tuple[bytes, list[dict[str, object]]]:
    saldo = SALDO_INICIAL
    creditos = sum(valor for _, _, valor, _, _ in _SANTANDER if valor > 0)
    debitos = -sum(valor for _, _, valor, _, _ in _SANTANDER if valor < 0)
    linhas: list[str] = []
    gabarito: list[dict[str, object]] = []
    for dia, descricao, valor, conta, origem in _SANTANDER:
        saldo += valor
        linhas.append(
            f"{dia:02d}/11 {descricao} - {_dinheiro(valor)} {_dinheiro(saldo)}"
        )
        item: dict[str, object] = {
            "banco": "033",
            "data": date(2026, 11, dia).isoformat(),
            "valor_centavos": valor,
            "descricao": descricao,
            "conta_correta": conta,
        }
        if origem is not None:
            item["origem_esperada"] = origem
        gabarito.append(item)

    textos = [
        "EXTRATO CONSOLIDADO INTELIGENTE",
        "novembro/2026",
        "Extrato_PJ_A4_Inteligente 1.0",
        "Resumo",
        f"(=) Saldo de Conta Corrente em 31/10 {_dinheiro(SALDO_INICIAL)}",
        f"(+) Total de Créditos {_dinheiro(creditos)}",
        f"(-) Total de Débitos {_dinheiro(debitos)}",
        f"(=) Saldo de Conta Corrente em 30/11 {_dinheiro(saldo)}",
        "Conta Corrente",
        "Movimentação",
        "Data Descrição Nº Documento Movimento (R$) Saldo (R$)",
        f"SALDO EM 31/10 {_dinheiro(SALDO_INICIAL)}",
        *linhas,
        f"SALDO EM 30/11 {_dinheiro(saldo)}",
    ]
    pagina = [(30.0, 800.0 - index * 20.0, texto) for index, texto in enumerate(textos)]
    return write_text_pdf([pagina]), gabarito


def _conta_inter(descricao: str) -> str:
    if descricao.startswith("Pix recebido"):
        return "3.1.01"
    if descricao.startswith("Pagamento efetuado"):
        return "2.1.01"
    if descricao.startswith("Compra no débito"):
        return "4.1.03"
    if descricao.startswith("Resgate"):
        return "1.1.02"
    return "9.9.99"


def gerar_arquivos() -> dict[str, bytes]:
    """Return both November PDFs and one answer key; same bytes on every invocation."""
    inter = gerar_extrato_inter(INICIO, FIM)
    santander_pdf, santander_lines = _santander()
    inter_lines = [
        {
            "banco": "077",
            "data": item["data"],
            "valor_centavos": item["valor_centavos"],
            "descricao": item["descricao"],
            "conta_correta": _conta_inter(item["descricao"]),
        }
        for item in inter.gabarito["movimentacoes"]
    ]
    key = {
        "cliente": "EMP-1",
        "competencia": "11/2026",
        "inicio": INICIO.isoformat(),
        "fim": FIM.isoformat(),
        "movimentacoes": [*inter_lines, *santander_lines],
    }
    return {
        "demo/EMP-1-11-inter.pdf": inter.pdf,
        "demo/EMP-1-11-santander.pdf": santander_pdf,
        "gabaritos/EMP-1-11.json": (
            json.dumps(key, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8"),
    }
