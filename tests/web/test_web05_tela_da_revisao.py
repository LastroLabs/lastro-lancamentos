"""WEB-05: the accountant review page, checked through synthetic browser tests."""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
TEST_FILE = "web05_revisao.test.tsx"


@pytest.fixture(scope="module", autouse=True)
def _install_web_dependencies() -> None:
    """The web group is serial in xdist; install once before this module's Vitest runs."""
    install = subprocess.run(
        ["pnpm", "install", "--frozen-lockfile"],
        cwd=WEB,
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert install.returncode == 0, install.stderr[-1500:]


def _vitest(prefix: str, tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    result = subprocess.run(
        [
            "pnpm",
            "run",
            "test",
            f"tests/{TEST_FILE}",
            "--testNamePattern",
            f"^c{prefix} ",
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
    matching = [
        item
        for item in json.loads(report.read_text(encoding="utf-8"))["testResults"]
        if item["name"].endswith(f"tests/{TEST_FILE}")
    ]
    assert len(matching) == 1, f"Vitest did not run {TEST_FILE}"
    assertions = [
        item
        for item in matching[0]["assertionResults"]
        if item["fullName"].startswith(f"c{prefix} ")
    ]
    assert assertions, f"No c{prefix} test in {TEST_FILE}"
    failures = [item["fullName"] for item in assertions if item["status"] != "passed"]
    assert not failures, failures
    assert result.returncode == 0, result.stderr[-1500:]


def test_web05_quadro_com_grupos_progresso_e_avisos(tmp_path: Path):
    _vitest("1", tmp_path)


def test_web05_aceitar_selecionadas_em_lote(tmp_path: Path):
    _vitest("2", tmp_path)


def test_web05_trocar_so_analiticas_e_pendente(tmp_path: Path):
    _vitest("3", tmp_path)


def test_web05_classificar_de_novo(tmp_path: Path):
    _vitest("4", tmp_path)


def test_web05_erros_em_portugues(tmp_path: Path):
    _vitest("5", tmp_path)
