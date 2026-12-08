"""ENV-06 c4: monthly situation column on the accountant and manager portfolios (Vitest)."""

TEST_FILE = "env06_situation_column.test.tsx"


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


def test_env06_c4_tela(vitest_run):
    _vitest(vitest_run, "c4")
