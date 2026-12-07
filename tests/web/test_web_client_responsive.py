"""WEB-06 c1 to c4: responsive client page without PhoneShell, OFX/PDF, warnings and questions.

Each criterion runs `web/tests/web06_client_responsive.test.tsx` through the shared `vitest_run`
fixture (DECISIONS §17) and checks that every Vitest test prefixed with the criterion id ran and
passed. Function names follow `features/WEB-06.json`. Synthetic data only.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_SRC = REPO_ROOT / "web" / "src"
TEST_FILE = "web06_client_responsive.test.tsx"


def _prove(vitest_run, prefix: str) -> None:
    run = vitest_run(TEST_FILE)
    entry = run.file(TEST_FILE)
    chosen = [
        item for item in entry["assertionResults"] if item["title"].startswith(prefix)
    ]
    assert chosen, f"No Vitest test starts with {prefix!r} in {TEST_FILE}:\n{run.output}"
    failures = [
        f"{item['fullName']}: {'; '.join(item.get('failureMessages', []))}"
        for item in chosen
        if item["status"] != "passed"
    ]
    assert not failures, "\n".join(failures)
    run.assert_no_unexplained_error()


def test_web06_c1_sem_moldura(vitest_run):
    """c1: client page has no PhoneShell frame, import or .phone* styles."""
    _prove(vitest_run, "c1 ")
    phone_shell = WEB_SRC / "components" / "PhoneShell.tsx"
    assert not phone_shell.exists(), "web/src/components/PhoneShell.tsx must be removed"
    client_upload = (WEB_SRC / "pages" / "client" / "ClientUpload.tsx").read_text(
        encoding="utf-8"
    )
    assert "PhoneShell" not in client_upload, (
        "ClientUpload.tsx must not reference PhoneShell"
    )
    base_css = (WEB_SRC / "styles" / "base.css").read_text(encoding="utf-8")
    phone_selectors = re.findall(r"\.phone(?:-[\w-]+)?\b", base_css)
    assert not phone_selectors, (
        f"base.css still defines .phone* selectors: {sorted(set(phone_selectors))}"
    )


def test_web06_c2_aceita_ofx_pdf(vitest_run):
    """c2: upload input accepts .ofx and .pdf with visible help text."""
    _prove(vitest_run, "c2 ")


def test_web06_c3_mostra_avisos(vitest_run):
    """c3: 201 response with warnings displays success followed by each warning in order."""
    _prove(vitest_run, "c3 ")


def test_web06_c4_monta_perguntas(vitest_run):
    """c4: ClientQuestions stays mounted on link open and after upload."""
    _prove(vitest_run, "c4 ")
