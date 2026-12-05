"""WEB-05: the accountant review page, checked through synthetic browser tests."""

TEST_FILE = "web05_revisao.test.tsx"


def _vitest(vitest_run, prefix: str) -> None:
    run = vitest_run(TEST_FILE)
    assertions = [
        item
        for item in run.file(TEST_FILE)["assertionResults"]
        if item["fullName"].startswith(f"c{prefix} ")
    ]
    assert assertions, f"No c{prefix} test in {TEST_FILE}"
    failures = [item["fullName"] for item in assertions if item["status"] != "passed"]
    assert not failures, failures
    run.assert_no_unexplained_error()


def test_web05_quadro_com_grupos_progresso_e_avisos(vitest_run):
    _vitest(vitest_run, "1")


def test_web05_aceitar_selecionadas_em_lote(vitest_run):
    _vitest(vitest_run, "2")


def test_web05_trocar_so_analiticas_e_pendente(vitest_run):
    _vitest(vitest_run, "3")


def test_web05_classificar_de_novo(vitest_run):
    _vitest(vitest_run, "4")


def test_web05_erros_em_portugues(vitest_run):
    _vitest(vitest_run, "5")
