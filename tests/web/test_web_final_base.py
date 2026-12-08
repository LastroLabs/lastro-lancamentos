"""NUC-07: existing screens stay intact and new pages can open."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web" / "src"


def _vitest(vitest_run, filename):
    run = vitest_run(filename)
    entry = run.file(filename)
    assert entry["status"] == "passed", run.output
    assert all(item["status"] == "passed" for item in entry["assertionResults"])
    run.assert_no_unexplained_error()


def test_nuc07_c4_telas_atuais_inalteradas(vitest_run):
    for filename in (
        "web02_contador.test.tsx",
        "web03_link.test.tsx",
        "web04_cliente.test.tsx",
    ):
        _vitest(vitest_run, filename)
    for filename in (
        "ClientHeader.tsx",
        "LinkSection.tsx",
        "RuleAccountsSection.tsx",
        "PartnersSection.tsx",
        "BankAccountsSection.tsx",
    ):
        assert (WEB / "pages/accountant/client" / filename).is_file(), filename


def test_nuc07_c5_paginas_novas_abrem(vitest_run):
    _vitest(vitest_run, "nuc07_foundation.test.tsx")
    for path in (
        "pages/client/ClientQuestions.tsx",
        "pages/accountant/ExportPage.tsx",
        "pages/accountant/SituationColumn.tsx",
        "pages/accountant/review/ClientAnswerNote.tsx",
    ):
        assert (WEB / path).is_file(), path
