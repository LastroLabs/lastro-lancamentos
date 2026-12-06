"""REV-02 c6/c12: accountant's view and cancellation through synthetic browser tests."""

TEST_FILE = "rev02_review_client_answer.test.tsx"


def _vitest(vitest_run, criterion):
    run = vitest_run(TEST_FILE)
    tests = [
        item for item in run.file(TEST_FILE)["assertionResults"]
        if item["fullName"].startswith(f"c{criterion} ")
    ]
    assert tests, f"No c{criterion} test in {TEST_FILE}"
    assert all(item["status"] == "passed" for item in tests), tests
    run.assert_no_unexplained_error()


def test_rev02_c6_tela_revisao(vitest_run):
    _vitest(vitest_run, 6)


def test_rev02_c12_cancelar_pela_tela(vitest_run):
    _vitest(vitest_run, 12)
