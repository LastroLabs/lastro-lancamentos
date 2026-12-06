"""DB-05 c9 to c11: dependencies, error format and the three new routers.

The tests are named `test_nuc04_...` as in `features/DB-05.json`. The login test (c10) runs
`create_app()` against the Testcontainers PostgreSQL migrated to `head`, with a person written
straight to the database and a password generated at run time. The other tests never connect
(creating the app does not open connections). Only invented names (ESC-1, contador_a). No real data.
"""

import importlib
import json
import secrets
import tomllib
from pathlib import Path

import psycopg
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from lastro.access.service import hash_password
from lastro.api.app import create_app
from lastro.core.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[2]
SUPERUSER = "postgres"
BASE_URL = "https://testserver"
SESSION_PATH = "/api/v1/session"
PROBLEM_JSON = "application/problem+json"
WRONG_CREDENTIALS = "Usuário ou senha incorretos."
PLACEHOLDER_DATABASE_URL = "postgresql+psycopg://teste:teste@localhost:5432/teste"
OPENAPI_PATH = REPO_ROOT / "docs" / "api" / "openapi.json"
TEST_ROUTE = "/teste-db05"


def _requirement_names(requirements):
    names = set()
    for requirement in requirements:
        name = requirement
        for separator in ("[", ">", "<", "=", "~", "!", ";", " "):
            name = name.split(separator)[0]
        names.add(name.strip().lower().replace("_", "-"))
    return names


# ---------------------------------------------------------------------------
# c9: python-multipart and httpx in the main group
# ---------------------------------------------------------------------------


def test_nuc04_multipart_e_httpx_no_grupo_principal():
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    main_group = pyproject["project"]["dependencies"]
    names = [next(iter(_requirement_names([item]))) for item in main_group]
    for package in ("python-multipart", "httpx"):
        assert names.count(package) == 1, f"{package} must appear once in [project].dependencies"

    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text(encoding="utf-8"))
    project = next(item for item in lock["package"] if item["name"] == "lastro")
    locked = {dependency["name"] for dependency in project["dependencies"]}
    assert {"python-multipart", "httpx"} <= locked, "uv.lock: both must be dependencies of lastro"

    importlib.import_module("multipart")
    importlib.import_module("httpx")


# ---------------------------------------------------------------------------
# c10: the error body does not change when `problem` moves to api/problems.py
# ---------------------------------------------------------------------------


def test_nuc04_formato_do_erro_nao_muda(migrated_database):
    from lastro.api.problems import problem

    response = problem(422, "Dados inválidos", "Informe o nome.")
    assert response.status_code == 422
    assert response.media_type == PROBLEM_JSON
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    assert json.loads(response.body) == {
        "type": "about:blank",
        "title": "Dados inválidos",
        "status": 422,
        "detail": "Informe o nome.",
    }

    with psycopg.connect(**migrated_database.conninfo(SUPERUSER), autocommit=True) as conn:
        firm_id = conn.execute(
            "INSERT INTO escritorio (nome) VALUES ('ESC-1') RETURNING id"
        ).fetchone()[0]
        user_id = conn.execute(
            "INSERT INTO usuario (identificador_login, nome, credencial_hash)"
            " VALUES ('contador_a', 'Contador Teste A', %s) RETURNING id",
            (hash_password(secrets.token_urlsafe(12)),),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO membro (escritorio_id, usuario_id, papel) VALUES (%s, %s, 'contador')",
            (firm_id, user_id),
        )
    settings = Settings(
        database_url=migrated_database.database_url,
        migrations_database_url=migrated_database.migrations_database_url,
    )
    with TestClient(create_app(settings=settings), base_url=BASE_URL) as client:
        wrong = client.post(
            SESSION_PATH,
            json={"username": "contador_a", "password": secrets.token_urlsafe(12)},
        )
    assert wrong.status_code == 401
    assert wrong.headers["content-type"].startswith(PROBLEM_JSON)
    assert wrong.json()["detail"] == WRONG_CREDENTIALS
    assert wrong.json()["type"] == "about:blank"


# ---------------------------------------------------------------------------
# c11: the three new routers enter the app with their handlers, no new OpenAPI path
# ---------------------------------------------------------------------------


class _DemoTestError(Exception):
    """Error invented by the test; the handler maps it to 418."""


async def _handle_demo_test_error(_request, _error):
    return JSONResponse(
        status_code=418,
        content={"type": "about:blank", "title": "Teste", "status": 418, "detail": "Erro de teste."},
        media_type=PROBLEM_JSON,
    )


def test_nuc04_roteadores_novos_com_tratadores_sem_rota_nova(monkeypatch):
    from lastro.api import public_routes, review_routes, statement_routes
    from lastro.review.contracts import ReviewRefusedError, TransactionNotFoundError
    from lastro.uploads.contracts import StatementRefusedError

    assert isinstance(statement_routes.router, APIRouter)
    assert statement_routes.ERROR_HANDLERS == {}
    assert isinstance(review_routes.router, APIRouter)
    assert ReviewRefusedError in review_routes.ERROR_HANDLERS
    assert TransactionNotFoundError in review_routes.ERROR_HANDLERS
    assert isinstance(public_routes.router, APIRouter)
    assert StatementRefusedError in public_routes.ERROR_HANDLERS

    # The app reads `router` and `ERROR_HANDLERS` of each module when `create_app()` runs (plan D4).
    test_router = APIRouter()

    @test_router.get(TEST_ROUTE)
    async def raise_test_error():
        raise _DemoTestError

    monkeypatch.setattr(statement_routes, "router", test_router)
    monkeypatch.setattr(
        statement_routes, "ERROR_HANDLERS", {_DemoTestError: _handle_demo_test_error}
    )
    app = create_app(Settings(database_url=PLACEHOLDER_DATABASE_URL))
    with TestClient(app, base_url=BASE_URL) as client:
        response = client.get(f"/api/v1{TEST_ROUTE}")
    assert response.status_code == 418
    assert response.headers["content-type"].startswith(PROBLEM_JSON)
    assert response.json()["detail"] == "Erro de teste."

    monkeypatch.undo()
    from lastro.api.export_openapi import render_openapi

    current = set(json.loads(render_openapi())["paths"])
    versioned = set(json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))["paths"])
    assert current == versioned, f"paths changed: {sorted(current ^ versioned)}"
