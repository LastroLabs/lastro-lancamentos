"""CAD-10: client header: CNPJ mask, edit the name and deactivate (Vitest, fake API)."""

FILE = "cad10_client_header.test.tsx"


def _prove(vitest_run, prefix):
    run = vitest_run(FILE)
    entry = run.file(FILE)
    chosen = [r for r in entry["assertionResults"] if r["title"].startswith(prefix)]
    assert chosen, f"No Vitest test starts with '{prefix}':\n{run.output}"
    assert all(r["status"] == "passed" for r in chosen), run.output
    run.assert_no_unexplained_error()


def test_cad10_c6_mascara_cnpj(vitest_run):
    _prove(vitest_run, "c6 ")


def test_cad10_extra_editar_nome_na_tela(vitest_run):
    _prove(vitest_run, "extra nome")


def test_cad10_extra_inativar_na_tela(vitest_run):
    _prove(vitest_run, "extra inativar")
