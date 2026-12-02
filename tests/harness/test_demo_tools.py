"""HAR-06 c3 to c7: the demo tools of `tools/demo.py` and the `hx demo` commands.

c3 and c4 run `setup` against the real API in process (`create_app` over a database cloned
from the `head` template, without `demo_world`): the `Api` here is a thin wrapper of
`TestClient` that keeps no cookie, so the session travels in the `Cookie` header exactly as
`UrllibApi` sends it. The firm and its manager are created by the real ADM-01 command
(`python -m lastro.access.admin`), with the password only in the child's environment.

CNPJs come from `cnpjs_dos_clientes` of the generator, only in memory; descriptions come from
the synthetic answer key. No real data (docs/SECURITY.md).
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ_REAL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ_REAL / "tools"))

import demo  # tools/demo.py, imported from tools/ like harness
import fixtures_sinteticas
import harness

PASSWORD_VARIABLE = "LASTRO_DEMO_SENHA"
API_PREFIX = "/api/v1"
MSG_NO_PASSWORD = "Defina a senha da demo na variável LASTRO_DEMO_SENHA."
MSG_READY = "O ambiente já está pronto. Nada foi alterado."
MSG_CLIENT_FAILED = (
    "Não consegui criar o cliente EMP-1 (erro 500). Nada mais foi feito."
)
MSG_NO_ACCESS = "Você não tem acesso a este cliente."
EXPECTED_TED = "TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]"
EXPECTED_SCORE = (
    "Regra 13/13 · Histórico 0/0 · IA 11/13 · Transitória sem chute 4/4 · Total 28/30"
)
PDF_PATH = Path("fixtures") / "demo" / "EMP-1-01.pdf"


# ---------------------------------------------------------------------------
# Real API in process, seen through the `demo.Api` protocol
# ---------------------------------------------------------------------------


class _InProcessApi:
    """`demo.Api` over a `TestClient`: no cookie jar, every call recorded."""

    def __init__(
        self, client: TestClient, fail_on: tuple[str, str] | None = None
    ) -> None:
        self._client = client
        self._fail_on = fail_on
        self.calls: list[tuple[str, str]] = []

    def request(self, method, path, *, json=None, cookie=None):
        self.calls.append((method, path))
        if self._fail_on == (method, path):
            return 500, {}, {"detail": "falha simulada"}
        headers = {"Cookie": f"lastro_session={cookie}"} if cookie else {}
        response = self._client.request(method, path, json=json, headers=headers)
        self._client.cookies.clear()
        body = response.json() if response.content else None
        return (
            response.status_code,
            {k.lower(): v for k, v in response.headers.items()},
            body,
        )


class _NoApi:
    """Fails the test if anything reaches the API."""

    def request(self, method, path, *, json=None, cookie=None):
        raise AssertionError(f"the API was called: {method} {path}")


@pytest.fixture
def empty_database(database_templates):
    with database_templates.cloned("head") as database:
        yield database


def _settings(database):
    from lastro.core.config import Settings

    return Settings(
        database_url=database.database_url,
        migrations_database_url=database.migrations_database_url,
    )


def _test_client(database) -> TestClient:
    from lastro.api.app import create_app

    return TestClient(
        create_app(settings=_settings(database)), base_url="https://testserver"
    )


def _real_firm_command(database, recorded: list[list[str]]):
    """`criar_escritorio` that runs the real ADM-01 command, password only in the env."""

    def criar_escritorio(escritorio, usuario, nome, senha):
        argv = [sys.executable, "-m", "lastro.access.admin"]
        argv += demo.argumentos_criar_escritorio(escritorio, usuario, nome)
        recorded.append(argv)
        result = subprocess.run(
            argv,
            env={
                **os.environ,
                "DATABASE_URL": database.database_url,
                "LASTRO_SENHA_CHEFE": senha,
            },
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    return criar_escritorio


def _registry(synthetic_fixtures_dir) -> dict:
    return json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )


def _answer_key(synthetic_fixtures_dir) -> dict:
    path = synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _sign_in(client: TestClient, login: str, password: str) -> None:
    response = client.post(
        f"{API_PREFIX}/session", json={"username": login, "password": password}
    )
    assert response.status_code == 200, f"sign-in of {login}: {response.text}"


def _assert_registry_built(database, password: str) -> None:
    """The same firms, people, clients, assignments, accounts and partners as c1."""
    with _test_client(database) as chefe_1:
        _sign_in(chefe_1, "chefe_1", password)
        people = {
            (p["username"], p["role"], p["status"])
            for p in chefe_1.get(f"{API_PREFIX}/accountants").json()
        }
        firm_1 = {
            item["name"]: item for item in chefe_1.get(f"{API_PREFIX}/clients").json()
        }
    assert people == {
        ("chefe_1", "manager", "ativo"),
        ("contador_a", "accountant", "ativo"),
        ("contador_b", "accountant", "ativo"),
    }
    assert set(firm_1) == {"CLIENTE SINTETICO 1", "CLIENTE SINTETICO 2"}
    assert firm_1["CLIENTE SINTETICO 1"]["responsible"]["username"] == "contador_a"
    assert firm_1["CLIENTE SINTETICO 2"]["responsible"]["username"] == "contador_b"
    emp_1 = firm_1["CLIENTE SINTETICO 1"]["id"]

    with _test_client(database) as contador_a:
        _sign_in(contador_a, "contador_a", password)
        listed = [
            item["name"] for item in contador_a.get(f"{API_PREFIX}/clients").json()
        ]
        accounts = contador_a.get(f"{API_PREFIX}/clients/{emp_1}/bank-accounts").json()
        partners = contador_a.get(f"{API_PREFIX}/clients/{emp_1}").json()["partners"]
    assert listed == ["CLIENTE SINTETICO 1"]
    assert {(a["bank"], a["nickname"]) for a in accounts} == {
        ("001", "Conta movimento"),
        ("077", "Conta reserva"),
    }
    assert sorted(p["name"] for p in partners) == ["SOCIO TESTE 01", "SOCIO TESTE 02"]

    with _test_client(database) as contador_b:
        _sign_in(contador_b, "contador_b", password)
        refused = contador_b.get(f"{API_PREFIX}/clients/{emp_1}")
    assert refused.status_code == 404
    assert refused.json()["detail"] == MSG_NO_ACCESS

    with _test_client(database) as chefe_2:
        _sign_in(chefe_2, "chefe_2", password)
        firm_2_people = {
            p["username"] for p in chefe_2.get(f"{API_PREFIX}/accountants").json()
        }
        firm_2_clients = [
            item["name"] for item in chefe_2.get(f"{API_PREFIX}/clients").json()
        ]
    assert firm_2_people == {"chefe_2", "contador_x"}
    assert firm_2_clients == ["CLIENTE SINTETICO 9"]


# ---------------------------------------------------------------------------
# c3: setup builds the demo registry only through the API and stops at the first error
# ---------------------------------------------------------------------------


def test_har06_setup_monta_cadastro_pela_api_e_para_no_erro(
    database_templates, synthetic_fixtures_dir, capsys
):
    registry = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    password = secrets.token_urlsafe(16)
    environment = {PASSWORD_VARIABLE: password}

    with (
        database_templates.cloned("head") as database,
        _test_client(database) as client,
    ):
        commands: list[list[str]] = []
        criar = _real_firm_command(database, commands)

        first = demo.comando_setup(
            environment, _InProcessApi(client), registry, cnpjs, criar
        )
        first_output = capsys.readouterr()
        assert first == 0, first_output.err
        assert len(commands) == 2  # ESC-1 and ESC-2
        _assert_registry_built(database, password)

        again_api = _InProcessApi(client)
        second = demo.comando_setup(environment, again_api, registry, cnpjs, criar)
        second_output = capsys.readouterr()
        assert second == 0, second_output.err
        assert MSG_READY in second_output.out
        assert len(commands) == 2  # nothing created the second time
        assert all(
            method == "GET" or path.endswith("/session")
            for method, path in again_api.calls
        )

    with (
        database_templates.cloned("head") as database,
        _test_client(database) as client,
    ):
        failing = _InProcessApi(client, fail_on=("POST", f"{API_PREFIX}/clients"))
        third = demo.comando_setup(
            environment, failing, registry, cnpjs, _real_firm_command(database, [])
        )
        third_output = capsys.readouterr()

    assert third == 1
    assert third_output.err.strip() == MSG_CLIENT_FAILED
    assert failing.calls[-1] == ("POST", f"{API_PREFIX}/clients")


# ---------------------------------------------------------------------------
# c4: the demo password comes only from the environment and is never printed
# ---------------------------------------------------------------------------


def test_har06_senha_so_por_variavel_e_nunca_impressa(
    empty_database, synthetic_fixtures_dir, capsys, monkeypatch
):
    registry = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    monkeypatch.delenv(PASSWORD_VARIABLE, raising=False)
    unused: list[list[str]] = []

    missing = demo.comando_setup(
        dict(os.environ),
        _NoApi(),
        registry,
        cnpjs,
        _real_firm_command(empty_database, unused),
    )
    missing_output = capsys.readouterr()
    assert missing == 2
    assert missing_output.err.strip() == MSG_NO_PASSWORD
    assert unused == []

    password = secrets.token_urlsafe(16)
    monkeypatch.setenv(PASSWORD_VARIABLE, password)
    commands: list[list[str]] = []
    with _test_client(empty_database) as client:
        code = demo.comando_setup(
            dict(os.environ),
            _InProcessApi(client),
            registry,
            cnpjs,
            _real_firm_command(empty_database, commands),
        )
    output = capsys.readouterr()

    assert code == 0, output.err
    assert password not in output.out
    assert password not in output.err
    assert commands, "the firm command never ran"
    for argv in commands:
        assert password not in " ".join(argv)
        assert not any(arg.startswith("--senha") for arg in argv)
    for cnpj in cnpjs.values():
        assert cnpj not in output.out
        assert cnpj not in output.err


# ---------------------------------------------------------------------------
# c5: the demo PDF is deterministic and has no personal data
# ---------------------------------------------------------------------------


def test_har06_pdf_deterministico_sem_dado_pessoal(tmp_path, synthetic_fixtures_dir):
    from lastro.parsing.contracts import UnreadableStatementError
    from lastro.parsing.service import read_ofx

    assert harness.main(["demo", "pdf"], raiz=tmp_path) == 0
    first = (tmp_path / PDF_PATH).read_bytes()
    assert harness.main(["demo", "pdf"], raiz=tmp_path) == 0
    second = (tmp_path / PDF_PATH).read_bytes()

    assert first == second
    assert first.startswith(b"%PDF-1.4")
    assert first.rstrip().endswith(b"%%EOF")

    registry = _registry(synthetic_fixtures_dir)
    names = [
        name
        for firm in registry["escritorios"]
        for client in firm["clientes"]
        for name in (client["nome"], *(partner["nome"] for partner in client["socios"]))
    ]
    assert harness.varrer(tmp_path, names) == []

    # It is the file of the step "the client sends the wrong file": the reader refuses it.
    with pytest.raises(UnreadableStatementError) as refused:
        read_ofx(first)
    assert refused.value.message.startswith("Ainda não lemos PDF.")


# ---------------------------------------------------------------------------
# c6: the preview shows each description as the AI receives it, without sensitive data
# ---------------------------------------------------------------------------


def test_har06_previa_mostra_texto_anonimizado(tmp_path, synthetic_fixtures_dir):
    from lastro.ai.contracts import NameProtectionLevel
    from lastro.ai.service import anonymize

    descriptions = [
        line["descricao"]
        for line in _answer_key(synthetic_fixtures_dir)["movimentacoes"]
    ]
    partners = [
        partner["nome"]
        for firm in _registry(synthetic_fixtures_dir)["escritorios"]
        for client in firm["clientes"]
        if client["id"] == "EMP-1"
        for partner in client["socios"]
    ]

    lines = demo.linhas_da_previa(
        descriptions,
        lambda batch: anonymize(
            batch, partners=partners, level=NameProtectionLevel.STRICT
        ),
    )

    assert len(lines) == 30
    for number, line in enumerate(lines, start=1):
        assert line.startswith(f"{number:>2} | "), line
    ted = next(i for i, text in enumerate(descriptions) if text.startswith("TED "))
    assert lines[ted] == f"{ted + 1:>2} | {EXPECTED_TED}"

    preview = tmp_path / "fixtures" / "previa.txt"
    preview.parent.mkdir()
    preview.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert harness.varrer(tmp_path, []) == []


# ---------------------------------------------------------------------------
# c7: the score compares the review board with the answer key, by source
# ---------------------------------------------------------------------------


def _board_item(line: dict, account_code: str | None, source: str | None) -> dict:
    return {
        "posted_on": line["data"],
        "amount_cents": line["valor_centavos"],
        "description": line["descricao"],
        "account_code": account_code,
        "source": source,
    }


def test_har06_placar_por_origem(synthetic_fixtures_dir):
    key = _answer_key(synthetic_fixtures_dir)
    lines = key["movimentacoes"]
    transitory = [
        line
        for line in lines
        if line["conta_correta"] == fixtures_sinteticas.TRANSITORIA
    ]
    others = [
        line
        for line in lines
        if line["conta_correta"] != fixtures_sinteticas.TRANSITORIA
    ]
    assert (len(lines), len(transitory), len(others)) == (30, 4, 26)

    def right(line: dict) -> str:
        return line["conta_correta"].replace(".", "")

    def wrong(line: dict) -> str:
        return "1101" if right(line) != "1101" else "1102"

    rule = [_board_item(line, right(line), "regra") for line in others[:13]]
    ai_right = [_board_item(line, right(line), "ia") for line in others[13:24]]
    ai_wrong = [_board_item(line, wrong(line), "ia") for line in others[24:]]
    unassigned = [_board_item(line, None, None) for line in transitory]
    board = {
        "groups": {
            "ready": {"items": list(reversed(rule + ai_right))},
            "pending": {"items": ai_wrong + unassigned},
        }
    }

    assert demo.placar(board, key) == EXPECTED_SCORE
