"""WEB-02: browser-facing behavior proven with a fake API and synthetic data."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"


def _vitest(test_file: str, prefix: str, tmp_path: Path) -> None:
    """Run a complete Vitest file and require an executed test for the criterion."""
    install = subprocess.run(
        ["pnpm", "install", "--frozen-lockfile"],
        cwd=WEB,
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert install.returncode == 0, install.stderr[-1500:]
    report = tmp_path / "report.json"
    result = subprocess.run(
        [
            "pnpm",
            "run",
            "test",
            f"tests/{test_file}",
            "--reporter=json",
            f"--outputFile={report}",
        ],
        cwd=WEB,
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    assert report.is_file(), result.stdout[-1500:] + result.stderr[-1500:]
    files = json.loads(report.read_text(encoding="utf-8"))["testResults"]
    matching = [item for item in files if item["name"].endswith(f"tests/{test_file}")]
    assert len(matching) == 1, f"Vitest did not run {test_file}"
    assertions = matching[0]["assertionResults"]
    assert any(prefix in item["fullName"] for item in assertions), (
        f"No assertion for {prefix} in {test_file}"
    )
    failures = [item["fullName"] for item in assertions if item["status"] != "passed"]
    assert not failures, failures
    assert result.returncode == 0, result.stderr[-1500:]


def test_web02_mesma_origem_pelo_proxy():
    config = (WEB / "vite.config.ts").read_text(encoding="utf-8")
    assert "proxy" in config and '"/api"' in config
    assert "LASTRO_API_PROXY" in config and "http://localhost:8000" in config
    env = (WEB / ".env.example").read_text(encoding="utf-8")
    assert "VITE_API_URL=" in env.splitlines()


def test_web02_entrar_leva_a_carteira(tmp_path: Path):
    _vitest("web02_contador.test.tsx", "c2", tmp_path)


def test_web02_sair_e_sessao_vencida(tmp_path: Path):
    _vitest("web02_contador.test.tsx", "c3", tmp_path)


def test_web02_pagina_do_cliente_mostra_contas(tmp_path: Path):
    _vitest("web02_contador.test.tsx", "c4", tmp_path)


def test_web02_componentes_com_dados_de_exemplo(tmp_path: Path):
    _vitest("web02_componentes.test.tsx", "c5", tmp_path)


def test_web03_competencia_padrao_e_conferida(tmp_path: Path):
    _vitest("web03_link.test.tsx", "c6", tmp_path)


def test_web03_gerar_mostra_endereco_validade_e_copia(tmp_path: Path):
    _vitest("web03_link.test.tsx", "c7", tmp_path)


def test_web03_invalidar_link(tmp_path: Path):
    _vitest("web03_link.test.tsx", "c8", tmp_path)


def test_web03_erros_em_portugues(tmp_path: Path):
    _vitest("web03_link.test.tsx", "c9", tmp_path)
