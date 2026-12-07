"""WEB-08: export page behavior checked with a synthetic API in Vitest."""

TEST_FILE = "web08_export.test.tsx"


def _vitest(vitest_run, criterion: str) -> None:
    run = vitest_run(TEST_FILE)
    assertions = [
        item
        for item in run.file(TEST_FILE)["assertionResults"]
        if item["fullName"].startswith(f"{criterion} ")
    ]
    assert assertions, f"No {criterion} test in {TEST_FILE}"
    failures = [item["fullName"] for item in assertions if item["status"] != "passed"]
    assert not failures, failures
    run.assert_no_unexplained_error()


def test_web08_c1_faltas(vitest_run):
    _vitest(vitest_run, "c1")


def test_web08_c2_conta_banco(vitest_run):
    _vitest(vitest_run, "c2")


def test_web08_c3_gerar_baixar(vitest_run):
    _vitest(vitest_run, "c3")


def test_web08_c4_erros(vitest_run):
    _vitest(vitest_run, "c4")
