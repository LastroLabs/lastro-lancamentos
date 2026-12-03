"""LEI-01 (IA-06 of plan v0.3): accounting words stay readable for the AI (RF-SEG-03, RF-CLA-05).

The three tests are the ones named in `features/LEI-01.json` for c8 to c10. c11 is proved by
the IA-01 and IA-02 test files, run unchanged.

The TED of c10 is read from the synthetic answer key of `EMP-1-01` (`synthetic_fixtures_dir`,
HAR-03), so no CPF or CNPJ is written here (docs/SECURITY.md §3). Every other description is
invented.
"""

import json
import re
from pathlib import Path

import yaml

from lastro.ai.contracts import NameProtectionLevel
from lastro.ai.service import anonymize

LISTS_FILE = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "lastro"
    / "ai"
    / "preservation_lists.yaml"
)
NEW_OPERATION_WORDS = {
    "IMPOSTOS",
    "FOLHA",
    "FORNECEDOR",
    "VENDA",
    "LOTE",
    "CLIENTE",
    "LABORE",
    "PRO",
    "CONTRAPARTE",
    "CPF",
    "CNPJ",
}
MOVED_TO_OPERATION = {"ALUGUEL", "ENERGIA"}
URL_SOURCE = re.compile(r"^https://\S+ \(acesso em \d{2}/\d{2}/\d{4}\)$")

DEMO_DESCRIPTIONS = (
    "CONTA ENERGIA",
    "PAGTO ALUGUEL",
    "PAGTO DARF IMPOSTOS",
    "FOLHA PAGAMENTO",
    "VENDA CARTAO LOTE 46",
    "BOLETO PAGO FORNECEDOR 22",
    "PIX RECEBIDO CLIENTE 50",
    "PIX RECEBIDO CONTRAPARTE 90",
)
PARTNERS = ("SOCIO TESTE 01", "SOCIO TESTE 02")


def _lists() -> dict:
    return yaml.safe_load(LISTS_FILE.read_text(encoding="utf-8"))


def _words(entries: list[dict]) -> set[str]:
    return {entry["palavra"] for entry in entries}


# ---------------------------------------------------------------------------
# c8: the list has the new accounting words, with source and reviewer, without repetition
# ---------------------------------------------------------------------------


def test_ia06_lista_tem_palavras_contabeis_com_fonte():
    lists = _lists()
    operation, activity, conflict = (
        lists["operacao"],
        lists["atividade"],
        lists["conflito"],
    )
    operation_words = _words(operation)

    assert NEW_OPERATION_WORDS <= operation_words
    assert MOVED_TO_OPERATION <= operation_words
    assert not MOVED_TO_OPERATION & _words(activity)
    assert "SOCIO" not in operation_words | _words(activity) | _words(conflict)

    for entry in operation:
        if entry["palavra"] in NEW_OPERATION_WORDS:
            assert URL_SOURCE.fullmatch(entry["fonte"]), entry
            assert str(entry["revisado"]).strip(), entry

    every_word = [entry["palavra"] for entry in [*operation, *activity, *conflict]]
    assert len(every_word) == len(set(every_word)), (
        "a word repeats inside or across lists"
    )


# ---------------------------------------------------------------------------
# c9: in the strict level, the accounting descriptions of the demo reach the AI readable
# ---------------------------------------------------------------------------


def test_ia06_descricoes_contabeis_legiveis_no_estrito():
    anonymized = anonymize(
        list(DEMO_DESCRIPTIONS), partners=PARTNERS, level=NameProtectionLevel.STRICT
    )

    assert anonymized == list(DEMO_DESCRIPTIONS)


# ---------------------------------------------------------------------------
# c10: names and documents stay protected after the lists grow
# ---------------------------------------------------------------------------


def test_ia06_nomes_e_documentos_continuam_protegidos(synthetic_fixtures_dir):
    key = json.loads(
        (synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json").read_text(
            encoding="utf-8"
        )
    )
    teds = [
        m["descricao"]
        for m in key["movimentacoes"]
        if m["descricao"].startswith("TED ")
    ]
    assert len(teds) == 1, teds
    ted = teds[0]

    person, company, partner, document = anonymize(
        [
            "PIX RECEBIDO MARIA DAS DORES TESTE",
            "PAGTO ALUGUEL ALFA COMERCIO LTDA",
            "PRO LABORE SOCIO TESTE 01",
            ted,
        ],
        partners=PARTNERS,
        level=NameProtectionLevel.STRICT,
    )

    assert re.fullmatch(r"PIX RECEBIDO PESSOA_\d{3}", person), person
    assert re.fullmatch(r"PAGTO ALUGUEL EMPRESA_\d{3}", company), company
    assert re.fullmatch(r"PRO LABORE PESSOA_\d{3} 01", partner), partner
    assert document == "TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]"
    for word in ("MARIA", "DORES", "ALFA", "COMERCIO", "SOCIO", "TESTE"):
        assert word not in f"{person} {company} {partner}", word
