"""NUC-07: final route contracts exist before their owning features implement them."""

import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from lastro.access import service as access
from lastro.access.contracts import InvalidClientLinkError, SignedInMember
from lastro.api.app import create_app
from lastro.api.client_access import ClientAccess, authorized_client
from lastro.api.routes import get_clock, require_signed_in_member
from lastro.core.config import Settings
from lastro.core.contracts import Role
from lastro.core.db import get_session
from lastro.registry import service as registry

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = Settings(
    database_url="postgresql+psycopg://teste:teste@localhost:5432/teste",
    link_attempts=20,
)
CLIENT = "11111111-1111-4111-8111-111111111111"
ACCOUNT = "22222222-2222-4222-8222-222222222222"
MONTH = "11/2026"
PUBLIC = "/api/v1/publico/codigo-inventado"
PRIVATE_CASES = [
    ("POST", f"/clients/{CLIENT}/questions/{ACCOUNT}/cancel", None),
    ("GET", f"/clients/{CLIENT}/rule-accounts", None),
    ("PUT", f"/clients/{CLIENT}/rule-accounts/income", {"account_code": "1101"}),
    ("PUT", f"/clients/{CLIENT}/partner-accounts/entrada", {"account_code": "1101"}),
    (
        "PUT",
        f"/clients/{CLIENT}/bank-accounts/{ACCOUNT}/ledger-account",
        {"account_code": "1101"},
    ),
    ("GET", f"/clients/{CLIENT}/exports/readiness?period={MONTH}", None),
    ("POST", f"/clients/{CLIENT}/exports", {"period": MONTH}),
    ("GET", f"/clients/{CLIENT}/exports?period={MONTH}", None),
    ("GET", f"/clients/{CLIENT}/exports/{ACCOUNT}/file", None),
    ("GET", f"/portfolio/situation?period={MONTH}", None),
    ("PATCH", f"/clients/{CLIENT}", {"name": "CLIENTE_TESTE"}),
    ("POST", f"/clients/{CLIENT}/deactivate", None),
]
# CAD-10, EXP-01 and ENV-06 implement these routes: they keep the 401 and OpenAPI checks,
# but no longer answer 501.
IMPLEMENTED = {
    ("POST", f"/clients/{CLIENT}/questions/{ACCOUNT}/cancel"),
    # CAD-09 (R16): the three account routes now answer for real.
    ("GET", f"/clients/{CLIENT}/rule-accounts"),
    ("PUT", f"/clients/{CLIENT}/rule-accounts/income"),
    ("PUT", f"/clients/{CLIENT}/partner-accounts/entrada"),
    ("PATCH", f"/clients/{CLIENT}"),
    ("POST", f"/clients/{CLIENT}/deactivate"),
    ("PUT", f"/clients/{CLIENT}/bank-accounts/{ACCOUNT}/ledger-account"),
    ("GET", f"/clients/{CLIENT}/exports/readiness?period={MONTH}"),
    ("POST", f"/clients/{CLIENT}/exports"),
    ("GET", f"/clients/{CLIENT}/exports?period={MONTH}"),
    ("GET", f"/clients/{CLIENT}/exports/{ACCOUNT}/file"),
    ("GET", f"/portfolio/situation?period={MONTH}"),
}


def _client():
    return TestClient(create_app(SETTINGS))


def _assert_problem(response, status):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["status"] == status
    assert response.json()["type"] == "about:blank"


def test_nuc07_c1_rotas_existem_respondem_501(monkeypatch):
    async def reject_link(*_args):
        raise InvalidClientLinkError

    monkeypatch.setattr(access, "resolve_client_link", reject_link)
    with _client() as client:
        current = client.get("/openapi.json").json()
        for method, path, body in PRIVATE_CASES:
            request = client.request(method, f"/api/v1{path}", json=body)
            _assert_problem(request, 401)
        for method, path, body in [
            ("GET", f"{PUBLIC}/questions", None),
            ("POST", f"{PUBLIC}/questions/{ACCOUNT}/answer", {"kind": "nao_sei"}),
        ]:
            _assert_problem(client.request(method, path, json=body), 404)

    # Once authorization succeeds, every unfinished route has one explicit RFC 9457 answer.
    member = SignedInMember(
        user_id="u1",
        member_id="m1",
        firm_id="f1",
        username="chefe_teste",
        name="CHEFE_TESTE",
        role=Role.MANAGER,
        firm_name="ESCRITORIO_TESTE",
    )
    authorized = create_app(SETTINGS)
    authorized.dependency_overrides[require_signed_in_member] = lambda: member
    authorized.dependency_overrides[authorized_client] = lambda: ClientAccess(
        "f1", CLIENT, "m1"
    )
    with TestClient(authorized) as client:
        for method, path, body in PRIVATE_CASES:
            if (method, path) in IMPLEMENTED:
                continue
            _assert_problem(client.request(method, f"/api/v1{path}", json=body), 501)

    versioned = json.loads((ROOT / "docs/api/openapi.json").read_text(encoding="utf-8"))
    assert set(current["paths"]) == set(versioned["paths"])
    for method, path, _body in PRIVATE_CASES:
        route = (
            path.split("?")[0]
            .replace(CLIENT, "{client_id}")
            .replace(ACCOUNT, "{account_id}")
        )
        if "/questions/" in route:
            route = route.replace("{account_id}", "{question_id}")
        if "/exports/{account_id}/file" in route:
            route = route.replace("{account_id}", "{export_id}")
        if "/rule-accounts/income" in route:
            route = route.replace("/rule-accounts/income", "/rule-accounts/{kind}")
        if "/partner-accounts/entrada" in route:
            route = route.replace("/partner-accounts/entrada", "/partner-accounts/{direction}")
        assert method.lower() in current["paths"][f"/api/v1{route}"]
    for path, method in [
        ("/api/v1/publico/{code}/questions", "get"),
        ("/api/v1/publico/{code}/questions/{question_id}/answer", "post"),
    ]:
        assert method in current["paths"][path]
    rule_schema = current["paths"]["/api/v1/clients/{client_id}/rule-accounts"]["get"]
    assert "200" in rule_schema["responses"]
    readiness = current["paths"]["/api/v1/clients/{client_id}/exports/readiness"]["get"]
    assert "200" in readiness["responses"]

    def response_fields(operation):
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        if "$ref" in schema:
            schema = current["components"]["schemas"][schema["$ref"].split("/")[-1]]
        return set(schema["properties"])

    assert {"rules", "partner_accounts"} <= response_fields(rule_schema)
    assert {"ready", "to_review", "missing", "bank_accounts"} <= response_fields(
        readiness
    )
    client_get = current["paths"]["/api/v1/clients/{client_id}"]["get"]
    client_patch = current["paths"]["/api/v1/clients/{client_id}"]["patch"]
    assert response_fields(client_patch) == response_fields(client_get)


def test_nuc07_c2_rotas_publicas_novas_passam_pelo_limitador(monkeypatch):
    calls = []

    async def reject_link(*_args):
        calls.append(1)
        raise InvalidClientLinkError

    monkeypatch.setattr(access, "resolve_client_link", reject_link)
    app = create_app(SETTINGS)
    app.dependency_overrides[get_clock] = lambda: datetime(2026, 12, 5, tzinfo=UTC)
    with TestClient(app) as client:
        for _ in range(20):
            _assert_problem(client.get(f"{PUBLIC}/questions"), 404)
        paused = client.get(f"{PUBLIC}/questions")
        _assert_problem(paused, 429)
        assert "Retry-After" in paused.headers
    assert len(calls) == 20

    # An expired link gets the same generic answer as an unknown one.
    with _client() as client:
        expired = client.post(
            f"{PUBLIC}/questions/{ACCOUNT}/answer", json={"kind": "nao_sei"}
        )
        _assert_problem(expired, 404)
        assert "Este link não vale mais" in expired.json()["detail"]


def test_nuc07_c3_portfolio_situation_alcancavel(monkeypatch):
    async def no_clients(*_args, **_kwargs):
        return []

    async def fake_session():
        yield object()

    monkeypatch.setattr(registry, "list_clients", no_clients)
    member = SignedInMember(
        user_id="u1",
        member_id="m1",
        firm_id="f1",
        username="contador_teste",
        name="CONTADOR_TESTE",
        role=Role.ACCOUNTANT,
        firm_name="ESCRITORIO_TESTE",
    )
    app = create_app(SETTINGS)
    app.dependency_overrides[require_signed_in_member] = lambda: member
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[get_clock] = lambda: datetime(2026, 12, 7, 13, 15, tzinfo=UTC)
    with TestClient(app) as client:
        with_period = client.get(f"/api/v1/portfolio/situation?period={MONTH}")
        default_period = client.get("/api/v1/portfolio/situation")
    assert with_period.status_code == 200, with_period.text
    assert with_period.json() == []
    assert default_period.status_code == 200, default_period.text
    assert default_period.json() == []
