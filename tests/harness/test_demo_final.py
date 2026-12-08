"""HAR-07: final synthetic demo without changing the HAR-03 and HAR-06 material."""

import asyncio
import hashlib
import json
import re
import secrets
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import UUID

from lastro.classification.contracts import SuggestionSource
from lastro.core.db import Database, use_firm
from lastro.parsing.service import read_statement
from lastro.registry.contracts import RuleKind
from lastro.registry.service import (
    bank_account_ledger_codes,
    get_partner_accounts,
    get_rule_accounts,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import demo
import demo_final
import fixtures_sinteticas
import harness
from test_demo_smoke import (
    ACCESS_VARIABLE,
    MSG_READY,
    _ids_by_client,
    _InProcessApi,
    _real_firm_command,
    _registry,
    _RuleAccountWriter,
    _sign_in,
    _test_client,
)

_BASELINE = {
    "cadastro.json": "112f6f7ba59d87ed5908e3f595830e658f6ac6c7b567ced19651420c82236073",
    "ofx/EMP-1-01.ofx": "1e0fab0081de9adf84b75e921c2ca27d2cbceb8bc9a91397a2d1c0b7479d1d5f",
    "ofx/EMP-2-01.ofx": "4286ee6efafc1055ec635caff81eefb72eb0bb9ce9a626ddbf5b9b5926c1e46e",
    "ofx/EMP-9-01.ofx": "ac25416aae44d73d2a3b7bbd6e1a3eddf45e8c1276bc6c71534d766d95b5e39d",
}
# sha256 of the refusal PDF from HAR-06 (tools/demo.py before HAR-07, commit 383dba9).
_REFUSAL_PDF_SHA256 = "a8825f13f17d9ebab50f962787c27c5c7fb68dcede9e4f6b1cdef8a2c3701e8d"


def _read_registry_state(database, firm_id, client_id):
    async def read():
        db = Database(database.database_url)
        try:
            async with db.sessionmaker() as session:
                await use_firm(session, UUID(firm_id))
                return (
                    await get_rule_accounts(session, firm_id, client_id),
                    await get_partner_accounts(session, firm_id, client_id),
                    await bank_account_ledger_codes(session, firm_id, client_id),
                )
        finally:
            await db.dispose()

    return asyncio.run(read())


class _PartnerAccountWriter:
    def __init__(self, database):
        self.database = database
        self.calls = []

    def __call__(self, firm_id, client_id, sentido, conta):
        from lastro.registry.service import set_partner_account

        async def save():
            db = Database(self.database.database_url)
            try:
                async with db.sessionmaker() as session:
                    await use_firm(session, UUID(firm_id))
                    await set_partner_account(
                        session, firm_id, client_id, sentido, conta, None,
                        datetime(2026, 12, 7, tzinfo=UTC),
                    )
            finally:
                await db.dispose()

        asyncio.run(save())
        self.calls.append((sentido, conta))


def test_har07_c1_ambiente_completo(database_templates, synthetic_fixtures_dir, capsys):
    cadastro = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    senha = secrets.token_urlsafe(16)
    ambiente = {ACCESS_VARIABLE: senha}

    with database_templates.cloned("head") as database, _test_client(database) as client:
        regras = _RuleAccountWriter(database)
        socios = _PartnerAccountWriter(database)

        kwargs = {
            "gravar_conta_da_regra": regras,
            "gravar_conta_do_socio": socios,
            "pasta_fixtures": synthetic_fixtures_dir,
            "modo_final": True,
        }
        primeiro = demo.comando_setup(
            ambiente, _InProcessApi(client), cadastro, cnpjs,
            _real_firm_command(database), **kwargs,
        )
        saida = capsys.readouterr()
        assert primeiro == 0, saida.err
        assert MSG_READY not in saida.out

        firm_id, client_id = _ids_by_client(database)["CLIENTE SINTETICO 1"]
        with _test_client(database) as member:
            _sign_in(member, "contador_a", senha)
            bank_rows = member.get(f"/api/v1/clients/{client_id}/bank-accounts")
            assert bank_rows.status_code == 200
            assert {item["bank"] for item in bank_rows.json()} == {"001", "077", "033"}
            assert len(bank_rows.json()) == 3
            transitory = member.get(f"/api/v1/clients/{client_id}/transitory-account")
            assert transitory.status_code == 200
            assert transitory.json()["account"]["classification"] == "9999"

        rules, partner_accounts, bank_ledger = _read_registry_state(
            database, firm_id, client_id
        )
        assert rules[RuleKind.INCOME] == "3101"
        assert rules[RuleKind.EXPENSE] == "2101"
        assert rules[RuleKind.BANK_FEE] == "4101"
        assert rules[RuleKind.TAX] == "2102"
        assert partner_accounts.inflow_code == "2101"
        assert partner_accounts.outflow_code == "4104"
        assert set(bank_ledger.values()) == {"1102"}
        assert len(bank_ledger) == 3
        before = (len(regras.calls), len(socios.calls))
        outra_api = _InProcessApi(client)
        segundo = demo.comando_setup(
            ambiente, outra_api, cadastro, cnpjs,
            _real_firm_command(database), **kwargs,
        )
        segunda_saida = capsys.readouterr()
        assert segundo == 0, segunda_saida.err
        assert segunda_saida.out.strip() == MSG_READY
        assert (len(regras.calls), len(socios.calls)) == before
        assert all(method == "GET" or path.endswith("/session") for method, path in outra_api.calls)


def test_har07_c2_fixtures_intactas(synthetic_fixtures_dir):
    generated = fixtures_sinteticas.gerar_arquivos(1)
    for path, digest in _BASELINE.items():
        assert hashlib.sha256(generated[path]).hexdigest() == digest
        assert (synthetic_fixtures_dir / path).read_bytes() == generated[path]


def test_har07_c3_pdfs_deterministicos_limpos(tmp_path):
    first = demo_final.gerar_arquivos()
    assert first == demo_final.gerar_arquivos()
    assert {"demo/EMP-1-11-inter.pdf", "demo/EMP-1-11-santander.pdf", "gabaritos/EMP-1-11.json"} <= set(first)
    key = json.loads(first["gabaritos/EMP-1-11.json"])
    all_lines = []
    for bank, filename in (
        ("077", "demo/EMP-1-11-inter.pdf"),
        ("033", "demo/EMP-1-11-santander.pdf"),
    ):
        statement = read_statement(first[filename])
        assert statement.bank_code == bank
        assert statement.start_date == date(2026, 11, 1)
        assert statement.end_date == date(2026, 11, 30)
        all_lines.extend(
            (line.posted_on.isoformat(), line.amount_cents, line.description)
            for line in statement.transactions
        )
    assert all_lines == [
        (line["data"], line["valor_centavos"], line["descricao"])
        for line in key["movimentacoes"]
    ]
    for path, data in first.items():
        target = tmp_path / "fixtures" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    assert harness.varrer(tmp_path, []) == []


def test_har07_c4_cada_camada_presente_aparece(
    database_templates, synthetic_fixtures_dir
):
    files = demo_final.gerar_arquivos()
    key = json.loads(files["gabaritos/EMP-1-11.json"])
    expected = {source.value for source in SuggestionSource if source != SuggestionSource.NONE}
    assert {"regra", "historico", "parecidas", "ia", "cliente"} <= expected

    class FakeAI:
        def suggest(self, request):
            answers = {
                line["valor_centavos"]: line["conta_correta"].replace(".", "")
                for line in key["movimentacoes"]
                if line.get("origem_esperada") == "ia"
            }
            return [answers.get(entry.amount_cents) for entry in request.entries]

    cadastro = _registry(synthetic_fixtures_dir)
    cnpjs = fixtures_sinteticas.cnpjs_dos_clientes(1)
    senha = secrets.token_urlsafe(16)
    with database_templates.cloned("head") as database, _test_client(database) as client:
        client.app.state.llm_client = FakeAI()
        code = demo.comando_setup(
            {ACCESS_VARIABLE: senha}, _InProcessApi(client), cadastro, cnpjs,
            _real_firm_command(database),
            gravar_conta_da_regra=_RuleAccountWriter(database),
            gravar_conta_do_socio=_PartnerAccountWriter(database),
            pasta_fixtures=synthetic_fixtures_dir,
            modo_final=True,
        )
        assert code == 0
        client_id = _ids_by_client(database)["CLIENTE SINTETICO 1"][1]
        _sign_in(client, "contador_a", senha)
        link = client.post(
            f"/api/v1/clients/{client_id}/links", json={"period": "11/2026"}
        )
        assert link.status_code == 201, link.text
        token = link.json()["code"]
        accounts = client.get(f"/api/v1/clients/{client_id}/bank-accounts").json()
        bank_ids = {item["bank"]: item["id"] for item in accounts}
        client.cookies.clear()

        for bank, path in (
            ("077", "demo/EMP-1-11-inter.pdf"),
            ("033", "demo/EMP-1-11-santander.pdf"),
        ):
            response = client.post(
                f"/api/v1/publico/{token}/statements",
                data={"bank_account_id": bank_ids[bank]},
                files={"file": (Path(path).name, files[path], "application/pdf")},
            )
            assert response.status_code == 201, response.text

        questions = client.get(f"/api/v1/publico/{token}/questions")
        assert questions.status_code == 200, questions.text
        client_line = next(
            line for line in key["movimentacoes"] if line.get("origem_esperada") == "cliente"
        )
        debit_question = next(
            question for question in questions.json()["questions"]
            if any(
                line["amount_cents"] == client_line["valor_centavos"]
                for line in question["lines"]
            )
        )
        answer = client.post(
            f"/api/v1/publico/{token}/questions/{debit_question['question_id']}/answer",
            json={"kind": "despesa"},
        )
        assert answer.status_code == 200, answer.text
        assert answer.json()["updated"] >= 1

        _sign_in(client, "contador_a", senha)
        board_response = client.get(
            f"/api/v1/clients/{client_id}/review", params={"period": "11/2026"}
        )
        assert board_response.status_code == 200, board_response.text
        board = board_response.json()
        actual = {
            item["source"]
            for group in board["groups"].values()
            for item in group["items"]
        }
        assert expected <= actual
        score = demo.placar(board, key)
        for source in expected:
            label = re.escape(dict(demo._ORIGENS)[source])
            found = re.search(rf"(?:^|· ){label} (\d+)/(\d+)", score)
            assert found, score
            assert int(found.group(2)) >= 1, score


def test_har07_c5_recusa_continua(tmp_path):
    destination = tmp_path / "fixtures" / "demo" / "EMP-1-01.pdf"
    demo.escrever_pdf(destination)
    written = destination.read_bytes()
    assert hashlib.sha256(written).hexdigest() == _REFUSAL_PDF_SHA256
    assert b"Extrato sint" in written
