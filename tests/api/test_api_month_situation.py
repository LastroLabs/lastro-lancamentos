"""ENV-06: monthly portfolio situation endpoint (criteria c1, c2, c3).

Tests follow the mandatory names in `features/ENV-06.json` and use only synthetic
data from `demo_world` and `synthetic_fixtures_dir` (`docs/SECURITY.md`).
"""

import asyncio
import json
from datetime import UTC, date, datetime
from uuid import UUID

import psycopg

from lastro.access.service import INVALID_PERIOD_MESSAGE
from lastro.ai.contracts import NameProtectionLevel
from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.classification.contracts import TransactionToClassify
from lastro.classification.service import classify_transactions
from lastro.core.db import Database, use_firm
from lastro.questions import service as questions_service
from lastro.registry.contracts import RuleKind
from lastro.registry.service import (
    get_rule_accounts,
    list_ledger_accounts,
    partner_names,
    set_rule_account,
)
from lastro.review import service as review_service
from lastro.uploads.contracts import UploadOrigin, UploadScope
from lastro.uploads.service import (
    list_transactions,
    receive_statement,
    set_classification_state,
)

# 2026-12-07 13:15 UTC == 07/12/2026, 10:15 in America/Sao_Paulo (previous month: 11/2026).
NOW = datetime(2026, 12, 7, 13, 15, tzinfo=UTC)
PERIOD = "10/2026"
DEFAULT_PERIOD = "11/2026"
MONTH = date(2026, 10, 1)
SUPERUSER = "postgres"
FIRM_1 = "ESC-1"
FIRM_2 = "ESC-2"
MAIN_ACCOUNT = "Conta movimento"
SECOND_ACCOUNT = "Conta reserva"
RULE_ACCOUNTS = {RuleKind.BANK_FEE: "4101", RuleKind.TAX: "2102"}

SITUATION_URL = "/api/v1/portfolio/situation"
PROBLEM_JSON = "application/problem+json"
SIGN_IN_REQUIRED = "Entre para continuar."


class _UnknownAI:
    """Fake AI that answers 'não sei' for every entry without touching the network."""

    def suggest(self, request):
        return [None] * len(request.entries)


def _app_at(world, now=NOW):
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: now
    return app


def _run_in_db(world, operation, firm=FIRM_1):
    """Run a service operation in a fresh app-role session with RLS set to `firm`."""

    async def run():
        database = Database(world.settings.database_url)
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, UUID(world.firm_id(firm)))
                return await operation(session)
        finally:
            await database.dispose()

    return asyncio.run(run())


def _assert_problem(response, status):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    body = response.json()
    assert body["status"] == status
    assert body["type"] == "about:blank"
    return body


def _with_ofx_tag(data: bytes, tag: bytes, old: bytes, new: bytes) -> bytes:
    """Replace one OFX header tag value in memory."""
    line = b"<" + tag + b">" + old + b"\r\n"
    assert data.count(line) == 1, line
    return data.replace(line, b"<" + tag + b">" + new + b"\r\n")


def _create_synthetic_client(
    world,
    folder,
    *,
    firm: str = FIRM_1,
    name: str,
    suffix: int,
    responsible: str,
    accounts: tuple[tuple[str, str], ...],
    with_chart: bool = False,
) -> tuple[str, dict[str, str]]:
    """Insert an extra synthetic client in `firm`, returning `(client_id, accounts_by_nickname)`."""
    firm_id = world.firm_id(firm)
    responsible_id = world.member_id(responsible)
    manager_id = world.member_id("chefe_1" if firm == FIRM_1 else "chefe_2")
    synthetic_cnpj = f"SYNTHETIC{suffix:05d}"

    with psycopg.connect(**world.database.conninfo(SUPERUSER), autocommit=False) as conn:
        client_id = str(
            conn.execute(
                "INSERT INTO cliente (escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s) RETURNING id",
                (firm_id, name, synthetic_cnpj),
            ).fetchone()[0]
        )
        conn.execute(
            "INSERT INTO atribuicao (escritorio_id, cliente_id, membro_id, atribuido_por, inicio)"
            " VALUES (%s, %s, %s, %s, now())",
            (firm_id, client_id, responsible_id, manager_id),
        )
        bank_ids: dict[str, str] = {}
        for bank, nickname in accounts:
            bank_ids[nickname] = str(
                conn.execute(
                    "INSERT INTO conta_bancaria (escritorio_id, cliente_id, banco, apelido)"
                    " VALUES (%s, %s, %s, %s) RETURNING id",
                    (firm_id, client_id, bank, nickname),
                ).fetchone()[0]
            )
        if with_chart:
            registry = json.loads((folder / "cadastro.json").read_text(encoding="utf-8"))
            chart = registry["escritorios"][0]["clientes"][0]["plano"]
            chart_id = str(
                conn.execute(
                    "INSERT INTO plano_contas (escritorio_id, cliente_id, versao, importado_por,"
                    " importado_em, publicado_em, situacao)"
                    " VALUES (%s, %s, 1, %s, now(), now(), 'publicado') RETURNING id",
                    (firm_id, client_id, responsible_id),
                ).fetchone()[0]
            )
            present = {entry["classificacao"] for entry in chart}
            ids: dict[str, str] = {}
            for entry in sorted(
                chart, key=lambda item: (len(item["classificacao"]), item["classificacao"])
            ):
                code = entry["classificacao"]
                parent = next(
                    (code[:n] for n in range(len(code) - 1, 0, -1) if code[:n] in present),
                    None,
                )
                ids[code] = str(
                    conn.execute(
                        "INSERT INTO conta_contabil (escritorio_id, cliente_id, plano_id, codigo,"
                        " nome, pai_id, codigo_reduzido, tipo)"
                        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
                        (
                            firm_id,
                            client_id,
                            chart_id,
                            code,
                            entry["nome"],
                            ids[parent] if parent else None,
                            entry["reduzido"],
                            entry["tipo"],
                        ),
                    ).fetchone()[0]
                )
            conn.execute(
                "UPDATE cliente SET plano_atual_id = %s WHERE escritorio_id = %s AND id = %s",
                (chart_id, firm_id, client_id),
            )
    return client_id, bank_ids


def _issue_link(world, responsible: str, client_id: str, period: str = PERIOD) -> tuple[dict, str]:
    """Create a client link via the real API and return `(link_json, period_id)`."""
    with world.client_as(responsible, _app_at(world)) as member:
        res = member.post(f"/api/v1/clients/{client_id}/links", json={"period": period})
    assert res.status_code == 201, res.text
    link = res.json()
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        period_id = str(
            conn.execute(
                "SELECT competencia_id FROM link_cliente WHERE id = %s", (link["id"],)
            ).fetchone()[0]
        )
    return link, period_id


def _receive_statement(
    world,
    *,
    firm: str = FIRM_1,
    client_id: str,
    responsible: str,
    bank_account_id: str,
    ofx_bytes: bytes,
    filename: str,
) -> str:
    """Issue a link and store one statement for `PERIOD`, leaving classification `aguardando`."""
    link, period_id = _issue_link(world, responsible, client_id)
    scope = UploadScope(
        firm_id=world.firm_id(firm),
        client_id=client_id,
        period_id=period_id,
        month=MONTH,
        origin=UploadOrigin.LINK,
        link_id=link["id"],
        member_id=None,
    )
    received = _run_in_db(
        world,
        lambda db: receive_statement(db, scope, bank_account_id, filename, ofx_bytes, NOW),
        firm=firm,
    )
    return received.statement_id


def _classify_statement(
    world,
    *,
    firm: str = FIRM_1,
    client_id: str,
    responsible: str,
    statement_id: str,
    configure_rules: bool = True,
) -> None:
    """Run real classification on `statement_id` and mark it `concluida`."""
    firm_id = world.firm_id(firm)
    member_id = world.member_id(responsible)

    async def run(db):
        if configure_rules:
            for kind, code in RULE_ACCOUNTS.items():
                await set_rule_account(db, firm_id, client_id, kind, code, member_id, NOW)
        lines = await list_transactions(db, firm_id, client_id, statement_id=statement_id)
        await classify_transactions(
            db,
            firm_id,
            client_id,
            [
                TransactionToClassify(line.transaction_id, line.description, line.amount_cents)
                for line in lines
            ],
            await list_ledger_accounts(db, firm_id, client_id),
            await get_rule_accounts(db, firm_id, client_id),
            await partner_names(db, firm_id, client_id),
            _UnknownAI(),
            NOW,
            level=NameProtectionLevel.STRICT,
        )
        await set_classification_state(db, firm_id, client_id, statement_id, "concluida", True)

    _run_in_db(world, run, firm=firm)


def _review_all_and_configure_export(
    world, *, client_id: str, responsible: str, bank_account_id: str
) -> int:
    """Review every line of `PERIOD` and configure bank/transitory accounts; returns line count."""
    with world.client_as(responsible, _app_at(world)) as member:
        board_res = member.get(f"/api/v1/clients/{client_id}/review?period={PERIOD}")
        assert board_res.status_code == 200, board_res.text
        board = board_res.json()

        ready_items = board["groups"]["ready"]["items"]
        pending_items = board["groups"]["pending"]["items"]
        total = len(ready_items) + len(pending_items)
        assert total > 0

        if ready_items:
            accept_res = member.post(
                f"/api/v1/clients/{client_id}/review/accept",
                json={"transaction_ids": [item["transaction_id"] for item in ready_items]},
            )
            assert accept_res.status_code == 200, accept_res.text

        for item in pending_items:
            res = member.post(
                f"/api/v1/clients/{client_id}/transactions/{item['transaction_id']}/review",
                json={"action": "pendente"},
            )
            assert res.status_code == 200, res.text

        trans_res = member.put(
            f"/api/v1/clients/{client_id}/transitory-account",
            json={"classification": "9999"},
        )
        assert trans_res.status_code == 200, trans_res.text

        bank_res = member.put(
            f"/api/v1/clients/{client_id}/bank-accounts/{bank_account_id}/ledger-account",
            json={"account_code": "1101"},
        )
        assert bank_res.status_code == 200, bank_res.text

    return total


def test_env06_c1_etapas(demo_world, synthetic_fixtures_dir):
    """c1: six clients in ESC-1 cover all six stages, texts, failed classification and default month."""
    emp1_id = demo_world.client_id("EMP-1")
    emp2_id = demo_world.client_id("EMP-2")
    emp3_id, emp3_banks = _create_synthetic_client(
        demo_world,
        synthetic_fixtures_dir,
        name="CLIENTE SINTETICO 3",
        suffix=3,
        responsible="contador_a",
        accounts=(("001", MAIN_ACCOUNT),),
        with_chart=True,
    )
    emp4_id, emp4_banks = _create_synthetic_client(
        demo_world,
        synthetic_fixtures_dir,
        name="CLIENTE SINTETICO 4",
        suffix=4,
        responsible="contador_a",
        accounts=(("001", MAIN_ACCOUNT),),
    )
    emp5_id, _ = _create_synthetic_client(
        demo_world,
        synthetic_fixtures_dir,
        name="CLIENTE SINTETICO 5",
        suffix=5,
        responsible="contador_a",
        accounts=(("001", MAIN_ACCOUNT), ("077", SECOND_ACCOUNT)),
    )
    emp6_id, _ = _create_synthetic_client(
        demo_world,
        synthetic_fixtures_dir,
        name="CLIENTE SINTETICO 6",
        suffix=6,
        responsible="contador_b",
        accounts=(("001", MAIN_ACCOUNT),),
    )

    ofx_emp1 = (synthetic_fixtures_dir / "ofx" / "EMP-1-01.ofx").read_bytes()
    ofx_emp2 = (synthetic_fixtures_dir / "ofx" / "EMP-2-01.ofx").read_bytes()

    # 1. EMP-2 -> exportado (1/1 account, all reviewed, exported at NOW = 07/12, 10:15 Brasília).
    emp2_stmt = _receive_statement(
        demo_world,
        client_id=emp2_id,
        responsible="contador_b",
        bank_account_id=demo_world.bank_account_id("EMP-2", MAIN_ACCOUNT),
        ofx_bytes=ofx_emp2,
        filename="EMP-2-01.ofx",
    )
    _classify_statement(
        demo_world, client_id=emp2_id, responsible="contador_b", statement_id=emp2_stmt
    )
    emp2_total = _review_all_and_configure_export(
        demo_world,
        client_id=emp2_id,
        responsible="contador_b",
        bank_account_id=demo_world.bank_account_id("EMP-2", MAIN_ACCOUNT),
    )
    with demo_world.client_as("contador_b", _app_at(demo_world)) as member:
        exp_res = member.post(
            f"/api/v1/clients/{emp2_id}/exports", json={"period": PERIOD}
        )
    assert exp_res.status_code == 201, exp_res.text

    # 2. EMP-3 -> pronto_para_exportar (1/1 account, all reviewed & configured, not exported).
    emp3_stmt = _receive_statement(
        demo_world,
        client_id=emp3_id,
        responsible="contador_a",
        bank_account_id=emp3_banks[MAIN_ACCOUNT],
        ofx_bytes=ofx_emp1,
        filename="EMP-3-01.ofx",
    )
    _classify_statement(
        demo_world, client_id=emp3_id, responsible="contador_a", statement_id=emp3_stmt
    )
    emp3_total = _review_all_and_configure_export(
        demo_world,
        client_id=emp3_id,
        responsible="contador_a",
        bank_account_id=emp3_banks[MAIN_ACCOUNT],
    )

    # 3. EMP-1 -> em_revisao (1 of 2 accounts, ready items accepted, open questions present).
    emp1_stmt = _receive_statement(
        demo_world,
        client_id=emp1_id,
        responsible="contador_a",
        bank_account_id=demo_world.bank_account_id("EMP-1", MAIN_ACCOUNT),
        ofx_bytes=ofx_emp1,
        filename="EMP-1-01.ofx",
    )
    _classify_statement(
        demo_world, client_id=emp1_id, responsible="contador_a", statement_id=emp1_stmt
    )
    open_q = _run_in_db(
        demo_world,
        lambda db: questions_service.create_questions(
            db,
            demo_world.firm_id(FIRM_1),
            emp1_id,
            emp1_stmt,
            NOW,
            review_service.reviewed_transaction_ids,
        ),
    )
    assert open_q > 0
    with demo_world.client_as("contador_a", _app_at(demo_world)) as member:
        board = member.get(f"/api/v1/clients/{emp1_id}/review?period={PERIOD}").json()
        ready_ids = [item["transaction_id"] for item in board["groups"]["ready"]["items"]]
        assert 0 < len(ready_ids) < 30
        accept_res = member.post(
            f"/api/v1/clients/{emp1_id}/review/accept",
            json={"transaction_ids": ready_ids},
        )
        assert accept_res.status_code == 200, accept_res.text

    # 4. EMP-4 -> classificando (statement received, classification still `aguardando`).
    emp4_stmt = _receive_statement(
        demo_world,
        client_id=emp4_id,
        responsible="contador_a",
        bank_account_id=emp4_banks[MAIN_ACCOUNT],
        ofx_bytes=ofx_emp1,
        filename="EMP-4-01.ofx",
    )

    # 5. EMP-5 -> aguardando_extrato (active link for 10/2026, 0 of 2 accounts sent).
    _issue_link(demo_world, "contador_a", emp5_id)

    # 6. EMP-6 -> sem_link (link was created and revoked, so it must not stay aguardando_extrato).
    revoked_link, _ = _issue_link(demo_world, "contador_b", emp6_id)
    with demo_world.client_as("contador_b", _app_at(demo_world)) as member:
        revoke_res = member.delete(
            f"/api/v1/clients/{emp6_id}/links/{revoked_link['id']}"
        )
    assert revoke_res.status_code == 204, revoke_res.text

    with demo_world.client_as("chefe_1", _app_at(demo_world)) as manager:
        res = manager.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res.status_code == 200, res.text
        items = res.json()

        by_client = {item["client_id"]: item for item in items}
        assert set(by_client) == {emp1_id, emp2_id, emp3_id, emp4_id, emp5_id, emp6_id}

        exported = by_client[emp2_id]
        assert exported["month"] == PERIOD
        assert exported["stage"] == "exportado"
        assert exported["statements_received"] == 1
        assert exported["bank_accounts"] == 1
        assert exported["coverage_partial"] is False
        assert exported["open_questions"] == 0
        assert exported["reviewed"] == emp2_total
        assert exported["total"] == emp2_total
        assert exported["exported_at"] is not None
        assert datetime.fromisoformat(exported["exported_at"]) == NOW
        assert exported["classification_failed"] is False
        assert exported["text"] == "Exportado em 07/12, 10:15"

        ready = by_client[emp3_id]
        assert ready["month"] == PERIOD
        assert ready["stage"] == "pronto_para_exportar"
        assert ready["statements_received"] == 1
        assert ready["bank_accounts"] == 1
        assert ready["coverage_partial"] is False
        assert ready["open_questions"] == 0
        assert ready["reviewed"] == emp3_total
        assert ready["total"] == emp3_total
        assert ready["exported_at"] is None
        assert ready["classification_failed"] is False
        assert ready["text"] == "Pronto para exportar"

        in_review = by_client[emp1_id]
        q_label = "1 pergunta aberta" if open_q == 1 else f"{open_q} perguntas abertas"
        assert in_review["month"] == PERIOD
        assert in_review["stage"] == "em_revisao"
        assert in_review["statements_received"] == 1
        assert in_review["bank_accounts"] == 2
        assert in_review["coverage_partial"] is False
        assert in_review["open_questions"] == open_q
        assert in_review["reviewed"] == len(ready_ids)
        assert in_review["total"] == 30
        assert in_review["exported_at"] is None
        assert in_review["classification_failed"] is False
        assert (
            in_review["text"]
            == f"Em revisão: {len(ready_ids)} de 30 · {q_label} · 1 de 2 contas"
        )

        classifying = by_client[emp4_id]
        assert classifying["month"] == PERIOD
        assert classifying["stage"] == "classificando"
        assert classifying["statements_received"] == 1
        assert classifying["bank_accounts"] == 1
        assert classifying["coverage_partial"] is False
        assert classifying["open_questions"] == 0
        assert classifying["reviewed"] == 0
        assert classifying["total"] == 30
        assert classifying["exported_at"] is None
        assert classifying["classification_failed"] is False
        assert classifying["text"] == "Lendo o extrato…"

        waiting = by_client[emp5_id]
        assert waiting["month"] == PERIOD
        assert waiting["stage"] == "aguardando_extrato"
        assert waiting["statements_received"] == 0
        assert waiting["bank_accounts"] == 2
        assert waiting["coverage_partial"] is False
        assert waiting["open_questions"] == 0
        assert waiting["reviewed"] == 0
        assert waiting["total"] == 0
        assert waiting["exported_at"] is None
        assert waiting["classification_failed"] is False
        assert waiting["text"] == "Aguardando extrato (0 de 2 contas)"

        no_link = by_client[emp6_id]
        assert no_link["month"] == PERIOD
        assert no_link["stage"] == "sem_link"
        assert no_link["statements_received"] == 0
        assert no_link["bank_accounts"] == 1
        assert no_link["coverage_partial"] is False
        assert no_link["open_questions"] == 0
        assert no_link["reviewed"] == 0
        assert no_link["total"] == 0
        assert no_link["exported_at"] is None
        assert no_link["classification_failed"] is False
        assert no_link["text"] == "Link do mês não gerado"

        # Classification `falhou` falls into `em_revisao` with failure flag and suffix.
        _run_in_db(
            demo_world,
            lambda db: set_classification_state(
                db, demo_world.firm_id(FIRM_1), emp4_id, emp4_stmt, "falhou", None
            ),
        )
        failed_res = manager.get(f"{SITUATION_URL}?period={PERIOD}")
        assert failed_res.status_code == 200, failed_res.text
        failed_item = next(
            item for item in failed_res.json() if item["client_id"] == emp4_id
        )
        assert failed_item["stage"] == "em_revisao"
        assert failed_item["classification_failed"] is True
        assert failed_item["text"] == "Em revisão: 0 de 30 · classificação não terminou"

        # Omitted `period` defaults to the previous month in Brasília (11/2026 at NOW).
        default_res = manager.get(SITUATION_URL)
        assert default_res.status_code == 200, default_res.text
        default_items = default_res.json()
        assert len(default_items) == 6
        for item in default_items:
            assert item["month"] == DEFAULT_PERIOD
            assert item["stage"] == "sem_link"
            assert item["text"] == "Link do mês não gerado"

        # Invalid period format returns 422 RFC 9457 with the standard message.
        bad_res = manager.get(f"{SITUATION_URL}?period=13/2026")
        bad_problem = _assert_problem(bad_res, 422)
        assert bad_problem["detail"] == INVALID_PERIOD_MESSAGE


def test_env06_c2_recorte(demo_world):
    """c2: firm and portfolio isolation (401 without session; accountant sees only own clients)."""
    emp1_id = demo_world.client_id("EMP-1")
    emp2_id = demo_world.client_id("EMP-2")
    emp9_id = demo_world.client_id("EMP-9")

    # Give EMP-1 an active link so each portfolio returns real stage data.
    _issue_link(demo_world, "contador_a", emp1_id)

    with demo_world.app_client(_app_at(demo_world)) as anonymous:
        unauth = anonymous.get(f"{SITUATION_URL}?period={PERIOD}")
        body = _assert_problem(unauth, 401)
        assert body["detail"] == SIGN_IN_REQUIRED

    with demo_world.client_as("contador_a", _app_at(demo_world)) as contador_a:
        res_a = contador_a.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res_a.status_code == 200, res_a.text
        items_a = res_a.json()
        assert [item["client_id"] for item in items_a] == [emp1_id]
        assert items_a[0]["stage"] == "aguardando_extrato"

    with demo_world.client_as("contador_b", _app_at(demo_world)) as contador_b:
        res_b = contador_b.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res_b.status_code == 200, res_b.text
        items_b = res_b.json()
        assert [item["client_id"] for item in items_b] == [emp2_id]
        assert items_b[0]["stage"] == "sem_link"

    with demo_world.client_as("chefe_1", _app_at(demo_world)) as manager_1:
        res_m1 = manager_1.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res_m1.status_code == 200, res_m1.text
        ids_m1 = {item["client_id"] for item in res_m1.json()}
        assert ids_m1 == {emp1_id, emp2_id}
        assert emp9_id not in ids_m1

    with demo_world.client_as("contador_x", _app_at(demo_world)) as contador_x:
        res_x = contador_x.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res_x.status_code == 200, res_x.text
        ids_x = {item["client_id"] for item in res_x.json()}
        assert ids_x == {emp9_id}
        assert ids_x.isdisjoint({emp1_id, emp2_id})


def test_env06_c3_parcial(demo_world, synthetic_fixtures_dir):
    """c3: partial declared period adds '· extrato parcial'; full month (01/10-31/10) omits it."""
    emp1_id = demo_world.client_id("EMP-1")
    emp2_id = demo_world.client_id("EMP-2")
    emp9_id = demo_world.client_id("EMP-9")

    # EMP-1: start 05/10/2026 in 10/2026 -> partial coverage.
    partial_start_ofx = _with_ofx_tag(
        (synthetic_fixtures_dir / "ofx" / "EMP-1-01.ofx").read_bytes(),
        b"DTSTART",
        b"20261001",
        b"20261005",
    )
    emp1_stmt = _receive_statement(
        demo_world,
        client_id=emp1_id,
        responsible="contador_a",
        bank_account_id=demo_world.bank_account_id("EMP-1", MAIN_ACCOUNT),
        ofx_bytes=partial_start_ofx,
        filename="EMP-1-parcial-inicio.ofx",
    )
    _classify_statement(
        demo_world, client_id=emp1_id, responsible="contador_a", statement_id=emp1_stmt
    )

    # EMP-2: full month 01/10/2026 to 31/10/2026 -> complete coverage.
    full_month_ofx = (synthetic_fixtures_dir / "ofx" / "EMP-2-01.ofx").read_bytes()
    emp2_stmt = _receive_statement(
        demo_world,
        client_id=emp2_id,
        responsible="contador_b",
        bank_account_id=demo_world.bank_account_id("EMP-2", MAIN_ACCOUNT),
        ofx_bytes=full_month_ofx,
        filename="EMP-2-mes-inteiro.ofx",
    )
    _classify_statement(
        demo_world, client_id=emp2_id, responsible="contador_b", statement_id=emp2_stmt
    )

    # EMP-9 (ESC-2): end 20/10/2026 before last day of 10/2026 -> partial coverage too.
    partial_end_ofx = _with_ofx_tag(
        (synthetic_fixtures_dir / "ofx" / "EMP-9-01.ofx").read_bytes(),
        b"DTEND",
        b"20261031",
        b"20261020",
    )
    emp9_stmt = _receive_statement(
        demo_world,
        firm=FIRM_2,
        client_id=emp9_id,
        responsible="contador_x",
        bank_account_id=demo_world.bank_account_id("EMP-9", MAIN_ACCOUNT),
        ofx_bytes=partial_end_ofx,
        filename="EMP-9-parcial-fim.ofx",
    )
    _classify_statement(
        demo_world,
        firm=FIRM_2,
        client_id=emp9_id,
        responsible="contador_x",
        statement_id=emp9_stmt,
    )

    with demo_world.client_as("chefe_1", _app_at(demo_world)) as manager:
        res = manager.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res.status_code == 200, res.text
        by_client = {item["client_id"]: item for item in res.json()}

        partial = by_client[emp1_id]
        assert partial["stage"] == "em_revisao"
        assert partial["coverage_partial"] is True
        assert "· extrato parcial" in partial["text"]

        complete = by_client[emp2_id]
        assert complete["stage"] == "em_revisao"
        assert complete["coverage_partial"] is False
        assert "· extrato parcial" not in complete["text"]

    with demo_world.client_as("contador_x", _app_at(demo_world)) as contador_x:
        res_x = contador_x.get(f"{SITUATION_URL}?period={PERIOD}")
        assert res_x.status_code == 200, res_x.text
        emp9_item = res_x.json()[0]
        assert emp9_item["client_id"] == emp9_id
        assert emp9_item["stage"] == "em_revisao"
        assert emp9_item["coverage_partial"] is True
        assert "· extrato parcial" in emp9_item["text"]
