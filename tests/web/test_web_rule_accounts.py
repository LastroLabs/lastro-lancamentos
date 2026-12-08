"""CAD-09 c6: the screen of the accounts of the rules and of the partners (Vitest, fake API)."""

FILE = "cad09_rule_accounts.test.tsx"


def _prove(vitest_run, prefix):
    run = vitest_run(FILE)
    entry = run.file(FILE)
    chosen = [r for r in entry["assertionResults"] if r["title"].startswith(prefix)]
    assert chosen, f"No Vitest test starts with '{prefix}':\n{run.output}"
    assert all(r["status"] == "passed" for r in chosen), run.output
    run.assert_no_unexplained_error()


def test_cad09_c6_tela(vitest_run):
    _prove(vitest_run, "c6 ")
