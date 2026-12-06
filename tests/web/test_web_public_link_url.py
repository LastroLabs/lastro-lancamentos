"""WEB-06 c5 to c7: public URL prefix (VITE_PUBLIC_APP_URL) for client link and invitation.

c5 and c6 run `web/tests/web06_public_link_url.test.tsx` through the shared `vitest_run` fixture
(DECISIONS §17); c7 verifies `web/.env.example`. Function names follow `features/WEB-06.json`.
Synthetic data only.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_SRC = REPO_ROOT / "web" / "src"
TEST_FILE = "web06_public_link_url.test.tsx"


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


def test_web06_c5_link_sem_configuracao_nada_muda(vitest_run):
    """c5: without VITE_PUBLIC_APP_URL, buildPublicUrl keeps the current origin."""
    _prove(vitest_run, "c5 ")
    helper = WEB_SRC / "format" / "publicUrl.ts"
    assert helper.is_file(), "web/src/format/publicUrl.ts must define buildPublicUrl"
    for relative in (
        "pages/accountant/ClientDetails.tsx",
        "components/InvitationPanel.tsx",
    ):
        source = (WEB_SRC / relative).read_text(encoding="utf-8")
        assert "buildPublicUrl" in source, f"{relative} must use buildPublicUrl"


def test_web06_c6_link_configuracao(vitest_run):
    """c6: configured VITE_PUBLIC_APP_URL applies to client link and invitation."""
    _prove(vitest_run, "c6 ")


def test_web06_c7_variavel_documentada():
    """c7: web/.env.example documents VITE_PUBLIC_APP_URL= with an empty value."""
    env_example = REPO_ROOT / "web" / ".env.example"
    assert env_example.is_file(), "web/.env.example does not exist"
    lines = [
        line.strip()
        for line in env_example.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    matches = [line for line in lines if line.startswith("VITE_PUBLIC_APP_URL=")]
    assert matches, "web/.env.example must document VITE_PUBLIC_APP_URL="
    assert len(matches) == 1, f"Duplicate VITE_PUBLIC_APP_URL entries: {matches}"
    _, value = matches[0].split("=", 1)
    assert value.strip() == "", (
        f"VITE_PUBLIC_APP_URL in web/.env.example must be empty, got {value!r}"
    )
