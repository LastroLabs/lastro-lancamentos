"""REV-02 c7-c10: client questions proven by synthetic browser tests."""

TEST_FILE = "rev02_client_questions.test.tsx"


def _vitest(vitest_run, criterion):
    run = vitest_run(TEST_FILE)
    tests = [
        item for item in run.file(TEST_FILE)["assertionResults"]
        if item["fullName"].startswith(f"c{criterion} ")
    ]
    assert tests, f"No c{criterion} test in {TEST_FILE}"
    assert all(item["status"] == "passed" for item in tests), tests
    run.assert_no_unexplained_error()


def test_rev02_c7_cliente_ve_grupo_opcoes(vitest_run):
    _vitest(vitest_run, 7)


def test_rev02_c8_cliente_responde(vitest_run):
    _vitest(vitest_run, 8)


def test_rev02_c9_consulta_enquanto_classifica(vitest_run):
    _vitest(vitest_run, 9)


def test_rev02_c10_erros_vazio_pagina_cliente(vitest_run):
    _vitest(vitest_run, 10)
