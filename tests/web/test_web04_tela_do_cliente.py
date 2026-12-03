"""WEB-04: the client page opened by the link, proven with a fake API and synthetic data.

Each criterion runs `web/tests/web04_cliente.test.tsx` through Vitest and requires that the
tests named after it ran and passed.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
TEST_FILE = "web04_cliente.test.tsx"


def _vitest(prefix: str, tmp_path: Path) -> None:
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
            f"tests/{TEST_FILE}",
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
    matching = [item for item in files if item["name"].endswith(f"tests/{TEST_FILE}")]
    assert len(matching) == 1, f"Vitest did not run {TEST_FILE}: {result.stderr[-1500:]}"
    ours = [
        item
        for item in matching[0]["assertionResults"]
        if item["title"].startswith(f"{prefix} ")
    ]
    assert ours, f"No test for {prefix} in {TEST_FILE}"
    failures = [item["fullName"] for item in ours if item["status"] != "passed"]
    assert not failures, failures


def test_web04_link_mostra_cliente_competencia_e_contas(tmp_path: Path):
    _vitest("c1", tmp_path)


def test_web04_link_invalido_sem_formulario(tmp_path: Path):
    _vitest("c2", tmp_path)


def test_web04_envio_mostra_resultado_e_tenta_de_novo(tmp_path: Path):
    _vitest("c3", tmp_path)


def test_web04_exige_conta_e_arquivo_e_mostra_recusa(tmp_path: Path):
    _vitest("c4", tmp_path)


def test_web04_sem_sessao_so_rotas_do_link(tmp_path: Path):
    _vitest("c5", tmp_path)
