"""WEB-02: browser-facing behavior proven with a fake API and synthetic data."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"


def _vitest(vitest_run, test_file: str, prefix: str) -> None:
    """Require every test of a Vitest file to pass and one of them to cover the criterion."""
    run = vitest_run(test_file)
    assertions = run.file(test_file)["assertionResults"]
    assert any(prefix in item["fullName"] for item in assertions), (
        f"No assertion for {prefix} in {test_file}"
    )
    failures = [item["fullName"] for item in assertions if item["status"] != "passed"]
    assert not failures, failures
    assert run.file(test_file)["status"] == "passed", run.output
    run.assert_no_unexplained_error()


def test_web02_mesma_origem_pelo_proxy():
    config = (WEB / "vite.config.ts").read_text(encoding="utf-8")
    assert "proxy" in config and '"/api"' in config
    assert "LASTRO_API_PROXY" in config and "http://localhost:8000" in config
    env = (WEB / ".env.example").read_text(encoding="utf-8")
    assert "VITE_API_URL=" in env.splitlines()


def test_web02_entrar_leva_a_carteira(vitest_run):
    _vitest(vitest_run, "web02_contador.test.tsx", "c2")


def test_web02_sair_e_sessao_vencida(vitest_run):
    _vitest(vitest_run, "web02_contador.test.tsx", "c3")


def test_web02_pagina_do_cliente_mostra_contas(vitest_run):
    _vitest(vitest_run, "web02_contador.test.tsx", "c4")


def test_web02_componentes_com_dados_de_exemplo(vitest_run):
    _vitest(vitest_run, "web02_componentes.test.tsx", "c5")


def test_web03_competencia_padrao_e_conferida(vitest_run):
    _vitest(vitest_run, "web03_link.test.tsx", "c6")


def test_web03_gerar_mostra_endereco_validade_e_copia(vitest_run):
    _vitest(vitest_run, "web03_link.test.tsx", "c7")


def test_web03_invalidar_link(vitest_run):
    _vitest(vitest_run, "web03_link.test.tsx", "c8")


def test_web03_erros_em_portugues(vitest_run):
    _vitest(vitest_run, "web03_link.test.tsx", "c9")
