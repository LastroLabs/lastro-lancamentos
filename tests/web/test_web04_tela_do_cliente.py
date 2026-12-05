"""WEB-04: the client page opened by the link, proven with a fake API and synthetic data.

Each criterion runs `web/tests/web04_cliente.test.tsx` through Vitest and requires that the
tests named after it ran and passed.
"""

TEST_FILE = "web04_cliente.test.tsx"


def _vitest(vitest_run, prefix: str) -> None:
    run = vitest_run(TEST_FILE)
    ours = [
        item
        for item in run.file(TEST_FILE)["assertionResults"]
        if item["title"].startswith(f"{prefix} ")
    ]
    assert ours, f"No test for {prefix} in {TEST_FILE}"
    failures = [item["fullName"] for item in ours if item["status"] != "passed"]
    assert not failures, failures
    run.assert_no_unexplained_error()


def test_web04_link_mostra_cliente_competencia_e_contas(vitest_run):
    _vitest(vitest_run, "c1")


def test_web04_link_invalido_sem_formulario(vitest_run):
    _vitest(vitest_run, "c2")


def test_web04_envio_mostra_resultado_e_tenta_de_novo(vitest_run):
    _vitest(vitest_run, "c3")


def test_web04_exige_conta_e_arquivo_e_mostra_recusa(vitest_run):
    _vitest(vitest_run, "c4")


def test_web04_sem_sessao_so_rotas_do_link(vitest_run):
    _vitest(vitest_run, "c5")
