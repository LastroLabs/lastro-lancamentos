"""Test of IA-05, c8: `tools/medir_ia.py` counts hits by family with a fake transport.

The script is imported with `importlib`, the way `tests/conftest.py` loads the fixture
generator (`synthetic_fixtures_dir` puts `tools/` on `sys.path`). The fake transport answers
by position: the gabarito account without dots on the lines the AI can hit, and null on the
lines whose right answer is the transitory account. The clock is a fake. No network.

Names fixed by `features/IA-05.json` and `planos/IA-05/plan.md` (D7, D8).
"""

import importlib
import itertools
import json
import re

import httpx

TEST_KEY = "chave-de-teste-ia05"
KEYWORDS = {"TARIFA", "TAR", "DARF", "GPS", "FGTS", "IOF"}
TRANSITORY = "9.9.99"


def _sent_rows(gabarito):
    """Rows the keyword rule does not solve, in gabarito order (plan D7: whole words)."""
    return [
        row
        for row in gabarito["movimentacoes"]
        if not KEYWORDS & set(re.findall(r"[A-Z]+", row["descricao"].upper()))
    ]


def test_ia05_medicao_por_familia_com_transporte_falso(
    synthetic_fixtures_dir, monkeypatch
):
    monkeypatch.delenv("NAME_PROTECTION_LEVEL", raising=False)
    gabarito = json.loads(
        (synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json").read_text(
            encoding="utf-8"
        )
    )
    cadastro = json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )
    rows = _sent_rows(gabarito)
    assert len(rows) == 17
    expected = [
        None
        if row["conta_correta"] == TRANSITORY
        else row["conta_correta"].replace(".", "")
        for row in rows
    ]
    assert expected.count(None) == 4

    requests = []

    def fake_provider(request):
        requests.append(request)
        content = json.dumps({"respostas": expected})
        return httpx.Response(
            200, json={"choices": [{"message": {"content": content}}]}
        )

    provider = importlib.import_module("lastro.ai.provider")
    client = provider.OpenAICompatibleClient(
        base_url="https://ia.exemplo.invalid/v1",
        api_key=importlib.import_module("pydantic").SecretStr(TEST_KEY),
        model="modelo-teste",
        timeout_seconds=15,
        transport=httpx.MockTransport(fake_provider),
        cache_dir=None,
        sleep=lambda seconds: None,
    )
    clock = itertools.chain([100.0], itertools.repeat(103.2)).__next__

    medir_ia = importlib.import_module("medir_ia")
    lines, exit_code = medir_ia.medir(gabarito, cadastro, client, clock)

    assert exit_code == 0
    assert len(requests) == 1
    output = "\n".join(lines)
    assert (
        "Enviadas 17 · Acertos 13/13 · Não sei nas linhas da transitória 4/4 · Tempo 3,2 s"
        in output
    )
    for family in (
        "CONTA ENERGIA",
        "PIX RECEBIDO CONTRAPARTE",
        "BOLETO PAGO FORNECEDOR",
    ):
        assert family in output, f"no line for the family {family}"
    for solved_by_keyword in ("TARIFA PACOTE SERVICOS", "PAGTO DARF IMPOSTOS"):
        assert solved_by_keyword not in output
