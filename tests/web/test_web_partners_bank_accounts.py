"""CAD-10: partners and bank accounts on the client page (Vitest, fake API)."""

FILE = "cad10_partners_bank_accounts.test.tsx"


def _prove(vitest_run, prefix):
    run = vitest_run(FILE)
    entry = run.file(FILE)
    chosen = [r for r in entry["assertionResults"] if r["title"].startswith(prefix)]
    assert chosen, f"No Vitest test starts with '{prefix}':\n{run.output}"
    assert all(r["status"] == "passed" for r in chosen), run.output
    run.assert_no_unexplained_error()


def test_cad10_c1_socios(vitest_run):
    _prove(vitest_run, "c1 ")


def test_cad10_c2_contas(vitest_run):
    _prove(vitest_run, "c2 ")


def test_cad10_c3_erros(vitest_run):
    _prove(vitest_run, "c3 ")
