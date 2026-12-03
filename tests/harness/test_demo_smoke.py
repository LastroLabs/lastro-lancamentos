"""INT-01 c8 and c9 (HAR-07): the complete demo setup and `hx demo smoke` (plan INT-01, T1).

Like `test_demo_tools.py`, both tests run the real API in process (`create_app` over a database
cloned from the `head` template) behind an `Api` made of a `TestClient` that keeps no cookie.
This `Api` also carries a raw body (`corpo`, `tipo_conteudo`): the plan upload and the statement
upload are multipart, built by hand in `tools/demo.py` (plan D5, no new dependency).

Interface the tests fix for `tools/demo.py` (plan INT-01, T4 and T5):
- `Api.request(method, path, *, json=None, cookie=None, corpo=None, tipo_conteudo=None)`;
- `setup(...)`, `comando_setup(...)` and `smoke(...)` take, after `criar_escritorio`, the keywords
  `gravar_conta_da_regra(firm_id, client_id, tipo, conta)` and `pasta_fixtures` (the folder with
  `planos/`, `ofx/` and `demo/`); both default to None and the plan is loaded only when
  `pasta_fixtures` is given, so the HAR-06 test keeps passing unedited (plan, question 1);
- `smoke(api, cadastro, cnpjs, senha, criar_escritorio, *, gravar_conta_da_regra, pasta_fixtures)`
  returns `(lines, exit_code)`.

CNPJs come from `cnpjs_dos_clientes`, only in memory. Only invented names (EMP-1, contador_a).
No real data (docs/SECURITY.md).
"""

import asyncio
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

RAIZ_REAL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ_REAL / "tools"))

import demo  # tools/demo.py, imported from tools/ like harness
import fixtures_sinteticas

API_PREFIX = "/api/v1"
ACCESS_VARIABLE = "LASTRO_DEMO_SENHA"
SUPERUSER = "postgres"
MSG_READY = "O ambiente já está pronto. Nada foi alterado."
FAILED_STEP_5 = "FALHOU no passo 5: envio do extrato (erro 500)"
NOW = datetime(2026, 12, 2, 17, 5, tzinfo=UTC)


class _FakeAI:
    def __init__(self):
        self.requests = []

    def suggest(self, request):
        self.requests.append(request)
        return [None for _ in request.entries]


class _InProcessApi:
    """`demo.Api` over a `TestClient`: no cookie jar, every call recorded.

    `fail_when(method, path, corpo)` answers 500 without reaching the API. Link codes seen in
    response bodies are kept in `secrets_seen`, to prove that the smoke never prints them.
    """

    def __init__(self, client, fail_when=None):
        self._client = client
        self._fail_when = fail_when
        self.calls = []
        self.secrets_seen = []

    def request(self, method, path, *, json=None, cookie=None, corpo=None, tipo_conteudo=None):
        self.calls.append((method, path))
        if self._fail_when is not None and self._fail_when(method, path, corpo):
            return 500, {}, {"detail": "falha simulada"}
        headers = {}
        if cookie:
            headers["Cookie"] = f"lastro_session={cookie}"
        if tipo_conteudo:
            headers["Content-Type"] = tipo_conteudo
        response = self._client.request(
            method, path, json=json, content=corpo, headers=headers
        )
        self._client.cookies.clear()
        body = response.json() if response.content else None
        if isinstance(body, dict) and isinstance(body.get("code"), str):
            self.secrets_seen.append(body["code"])
        return (
            response.status_code,
            {k.lower(): v for k, v in response.headers.items()},
            body,
        )


def _settings(database):
    from lastro.core.config import Settings

    return Settings(
        database_url=database.database_url,
        migrations_database_url=database.migrations_database_url,
    )


def _test_client(database, ai=None):
    from lastro.api.app import create_app

    app = create_app(settings=_settings(database))
    app.state.llm_client = ai
    return TestClient(app, base_url="https://testserver")


def _real_firm_command(database):
    """`criar_escritorio` that runs the real ADM-01 command, password only in the env."""

    def criar_escritorio(escritorio, usuario, nome, senha):
        argv = [sys.executable, "-m", "lastro.access.admin"]
        argv += demo.argumentos_criar_escritorio(escritorio, usuario, nome)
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


class _RuleAccountWriter:
    """`gravar_conta_da_regra` for the test: the registry service, as the real command does."""

    def __init__(self, database):
        self._database = database
        self.calls = []

    def __call__(self, firm_id, client_id, tipo, conta):
        from lastro.core.db import Database, use_firm
        from lastro.registry.contracts import RuleKind
        from lastro.registry.service import set_rule_account

        self.calls.append((tipo, conta))

        async def run():
            database = Database(self._database.database_url)
            try:
                async with database.sessionmaker() as session:
                    await use_firm(session, UUID(firm_id))
                    await set_rule_account(
                        session, firm_id, client_id, RuleKind(tipo), conta, None, NOW
                    )
            finally:
                await database.dispose()

        asyncio.run(run())


def _registry(folder):
    return json.loads((folder / "cadastro.json").read_text(encoding="utf-8"))


def _sign_in(client, login, password):
    response = client.post(
        f"{API_PREFIX}/session", json={"username": login, "password": password}
    )
    assert response.status_code == 200, f"sign-in of {login}: {response.text}"


def _ids_by_client(database):
    import psycopg

    with psycopg.connect(**database.conninfo(SUPERUSER)) as conn:
        rows = conn.execute("SELECT nome, id, escritorio_id FROM cliente").fetchall()
    return {name: (str(firm_id), str(client_id)) for name, client_id, firm_id in rows}


# ---------------------------------------------------------------------------
# c8: setup loads the chart of accounts and the rule accounts, and is idempotent
# ---------------------------------------------------------------------------


def test_har07_setup_completa_plano_e_contas_das_regras(
    database_templates, synthetic_fixtures_dir, capsys
):
    registry = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    password = secrets.token_urlsafe(16)
    environment = {ACCESS_VARIABLE: password}
    responsible = {
        "CLIENTE SINTETICO 1": "contador_a",
        "CLIENTE SINTETICO 2": "contador_b",
        "CLIENTE SINTETICO 9": "contador_x",
    }

    with database_templates.cloned("head") as database, _test_client(database) as client:
        writer = _RuleAccountWriter(database)
        criar = _real_firm_command(database)
        keywords = {"gravar_conta_da_regra": writer, "pasta_fixtures": synthetic_fixtures_dir}

        first = demo.comando_setup(
            environment, _InProcessApi(client), registry, cnpjs, criar, **keywords
        )
        first_output = capsys.readouterr()
        assert first == 0, first_output.err
        assert MSG_READY not in first_output.out

        ids = _ids_by_client(database)
        assert set(ids) == set(responsible)
        for name, handle in responsible.items():
            _, client_id = ids[name]
            with _test_client(database) as member:
                _sign_in(member, handle, password)
                chart = member.get(f"{API_PREFIX}/clients/{client_id}/chart-of-accounts")
            assert chart.status_code == 200, chart.text
            assert len(chart.json()) == 23, name
            assert sum(1 for account in chart.json() if account["kind"] == "A") == 13, name

        from lastro.core.db import Database, use_firm
        from lastro.registry.contracts import RuleKind
        from lastro.registry.service import get_rule_accounts

        async def rule_accounts(name):
            firm_id, client_id = ids[name]
            db = Database(database.database_url)
            try:
                async with db.sessionmaker() as session:
                    await use_firm(session, UUID(firm_id))
                    return await get_rule_accounts(session, firm_id, client_id)
            finally:
                await db.dispose()

        assert asyncio.run(rule_accounts("CLIENTE SINTETICO 1")) == {
            RuleKind.BANK_FEE: "4101",
            RuleKind.TAX: "2102",
        }
        assert asyncio.run(rule_accounts("CLIENTE SINTETICO 2")) == {}
        assert asyncio.run(rule_accounts("CLIENTE SINTETICO 9")) == {}
        assert sorted(writer.calls) == [("imposto", "2102"), ("tarifa_bancaria", "4101")]

        again_api = _InProcessApi(client)
        again = demo.comando_setup(environment, again_api, registry, cnpjs, criar, **keywords)
        again_output = capsys.readouterr()
        assert again == 0, again_output.err
        assert MSG_READY in again_output.out
        assert len(writer.calls) == 2  # nothing written the second time
        assert all(
            method == "GET" or path.endswith("/session") for method, path in again_api.calls
        )

    # The API answers 500 when the chart is uploaded: the step is named and the run stops.
    with database_templates.cloned("head") as database, _test_client(database) as client:
        failing = _InProcessApi(
            client,
            fail_when=lambda method, path, _body: method == "POST"
            and path.endswith("/chart-of-accounts"),
        )
        writer = _RuleAccountWriter(database)
        third = demo.comando_setup(
            environment, failing, registry, cnpjs, _real_firm_command(database),
            gravar_conta_da_regra=writer, pasta_fixtures=synthetic_fixtures_dir,
        )
        third_output = capsys.readouterr()
    assert third == 1
    assert re.fullmatch(
        r"Não consegui .+ \(erro 500\)\. Nada mais foi feito\.", third_output.err.strip()
    ), third_output.err
    assert writer.calls == []
    assert password not in third_output.out + third_output.err


# ---------------------------------------------------------------------------
# c9: the smoke walks the demo flow and says where it stopped
# ---------------------------------------------------------------------------

OK_STEPS = (
    "API no ar",
    "Ambiente pronto",
    "Link gerado",
    "PDF recusado com a mensagem certa",
    "Extrato recebido: 30 movimentações",
    "Classificação concluída",
)


def _line_with(lines, text):
    found = [line for line in lines if text in line]
    assert found, f"no line with {text!r} in:\n" + "\n".join(lines)
    return found[0]


def _folder_with_pdf(tmp_path, synthetic_fixtures_dir):
    """A writable copy of the synthetic fixtures plus the demo PDF of `hx demo pdf`."""
    folder = tmp_path / "fixtures"
    shutil.copytree(synthetic_fixtures_dir, folder)
    demo.escrever_pdf(folder / "demo" / "EMP-1-01.pdf")
    return folder


def _assert_no_secret(lines, api, password, cnpjs, synthetic_fixtures_dir):
    text = "\n".join(lines)
    assert password not in text
    assert api.secrets_seen, "the link code never showed in a response: the test saw nothing"
    for code in api.secrets_seen:
        assert code not in text
    for cnpj in cnpjs.values():
        assert cnpj not in text
    key = json.loads(
        (synthetic_fixtures_dir / "gabaritos" / "EMP-1-01.json").read_text(encoding="utf-8")
    )
    for line in key["movimentacoes"]:
        assert line["descricao"] not in text


def test_int01_smoke_percorre_fluxo_e_diz_onde_parou(
    database_templates, synthetic_fixtures_dir, tmp_path
):
    registry = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    password = secrets.token_urlsafe(16)
    folder = _folder_with_pdf(tmp_path, synthetic_fixtures_dir)

    # Whole flow, with a fake AI that answers "não sei" and an API that behaves.
    ai = _FakeAI()
    with database_templates.cloned("head") as database, _test_client(database, ai) as client:
        api = _InProcessApi(client)
        lines, code = demo.smoke(
            api, registry, cnpjs, password, _real_firm_command(database),
            gravar_conta_da_regra=_RuleAccountWriter(database), pasta_fixtures=folder,
        )
        # Running again in the same database: the statement is "já recebido" and still counts OK.
        again_lines, again_code = demo.smoke(
            _InProcessApi(client), registry, cnpjs, password, _real_firm_command(database),
            gravar_conta_da_regra=_RuleAccountWriter(database), pasta_fixtures=folder,
        )

    assert code == 0, "\n".join(lines)
    for step in OK_STEPS:
        assert re.search(r"\bOK\b", _line_with(lines, step)), step
    assert "FALHOU" not in "\n".join(lines)
    board = _line_with(lines, "Quadro da revisão")
    assert re.search(r"\b(OK|PULADO)\b", board), board
    assert len(ai.requests) >= 1
    _assert_no_secret(lines, api, password, cnpjs, synthetic_fixtures_dir)
    assert again_code == 0, "\n".join(again_lines)
    assert "FALHOU" not in "\n".join(again_lines)

    # The API answers 500 to the statement upload: the smoke stops at step 5 and says so.
    def fail_statement(method, path, body):
        return (
            method == "POST"
            and path.endswith("/statements")
            and body is not None
            and b"%PDF" not in body
        )

    with database_templates.cloned("head") as database, _test_client(database, _FakeAI()) as client:
        failing = _InProcessApi(client, fail_when=fail_statement)
        failed_lines, failed_code = demo.smoke(
            failing, registry, cnpjs, password, _real_firm_command(database),
            gravar_conta_da_regra=_RuleAccountWriter(database), pasta_fixtures=folder,
        )

    assert failed_code == 1, "\n".join(failed_lines)
    assert any(FAILED_STEP_5 in line for line in failed_lines), "\n".join(failed_lines)
    for step in OK_STEPS[:4]:
        assert re.search(r"\bOK\b", _line_with(failed_lines, step)), step
    assert not any("Classificação concluída" in line for line in failed_lines)
    assert not any("Quadro da revisão" in line for line in failed_lines)
    _assert_no_secret(failed_lines, failing, password, cnpjs, synthetic_fixtures_dir)
