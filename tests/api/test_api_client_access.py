"""Seam of INT-01 and REV-01: rule P-09 for the routes outside `routes.py`.

`api/client_access.py` gives the new route files (`statement_routes.py`, `review_routes.py`)
one way to authorize the signed-in member on the client of the path:

- `AuthorizedClient`, a FastAPI dependency: answers 401, 404 or 403 **before** the body is
  validated (P-09, item 5), and hands the route a `ClientAccess`;
- `require_client_access(db, member, client_id)`, the same check as a plain call.

The probe routes below are added to a test app only; they never reach the real API.
"""

from typing import Annotated, Literal

from fastapi import Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access.contracts import SignedInMember
from lastro.api.app import create_app
from lastro.api.routes import require_signed_in_member
from lastro.core.db import get_session

NOT_FOUND = "Você não tem acesso a este cliente."
NOT_ASSIGNED = "Atribua este cliente a você para fazer isso."
PROBE = "/api/v1/_probe"


class _ProbeBody(BaseModel):
    action: Literal["aceitar"]


def _probe_app(world):
    """The real app plus three probe routes that only authorize and echo the result."""
    from lastro.api.client_access import AuthorizedClient, require_client_access

    app = create_app(settings=world.settings)

    @app.get(PROBE + "/dependency/{client_id}")
    async def by_dependency(
        access: AuthorizedClient,
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> dict[str, str | None]:
        setting = await db.scalar(text("SELECT current_setting('app.firm_id', true)"))
        return {
            "firm_id": access.firm_id,
            "client_id": access.client_id,
            "member_id": access.member_id,
            "session_firm": setting,
        }

    @app.post(PROBE + "/dependency/{client_id}")
    async def by_dependency_with_body(
        access: AuthorizedClient, body: _ProbeBody
    ) -> dict[str, str]:
        return {"client_id": access.client_id, "action": body.action}

    @app.get(PROBE + "/function/{client_id}")
    async def by_function(
        client_id: str,
        member: Annotated[SignedInMember, Depends(require_signed_in_member)],
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> dict[str, str]:
        access = await require_client_access(db, member, client_id)
        return {
            "firm_id": access.firm_id,
            "client_id": access.client_id,
            "member_id": access.member_id,
        }

    return app


def _get(world, app, handle, url):
    if handle is None:
        with world.app_client(app) as anonymous:
            return anonymous.get(url)
    with world.client_as(handle, app=app) as client:
        return client.get(url)


def _post(world, app, handle, url, body):
    if handle is None:
        with world.app_client(app) as anonymous:
            return anonymous.post(url, json=body)
    with world.client_as(handle, app=app) as client:
        return client.post(url, json=body)


def _problem(response):
    assert response.headers["content-type"].startswith("application/problem+json")
    return response.status_code, response.json()["detail"]


# ---------------------------------------------------------------------------
# The dependency
# ---------------------------------------------------------------------------


def test_seam_responsible_gets_the_access_and_a_session_of_its_firm(demo_world):
    app = _probe_app(demo_world)
    emp1 = demo_world.client_id("EMP-1")

    response = _get(demo_world, app, "contador_a", f"{PROBE}/dependency/{emp1}")

    assert response.status_code == 200
    assert response.json() == {
        "firm_id": demo_world.firm_id("ESC-1"),
        "client_id": emp1,
        "member_id": demo_world.member_id("contador_a"),
        "session_firm": demo_world.firm_id("ESC-1"),
    }


def test_seam_dependency_follows_p09(demo_world):
    app = _probe_app(demo_world)
    url = f"{PROBE}/dependency/{demo_world.client_id('EMP-1')}"

    assert _get(demo_world, app, None, url).status_code == 401
    assert _problem(_get(demo_world, app, "contador_b", url)) == (404, NOT_FOUND)
    assert _problem(_get(demo_world, app, "chefe_1", url)) == (403, NOT_ASSIGNED)
    assert _problem(_get(demo_world, app, "contador_x", url)) == (404, NOT_FOUND)
    assert _problem(_get(demo_world, app, "chefe_2", url)) == (404, NOT_FOUND)


def test_seam_not_found_is_the_same_whatever_the_reason(demo_world):
    """P-01: "not yours", "other firm", "missing" and "malformed" are indistinguishable."""
    app = _probe_app(demo_world)
    emp1 = demo_world.client_id("EMP-1")
    cases = [
        ("contador_b", emp1),
        ("contador_x", emp1),
        ("contador_a", "00000000-0000-0000-0000-000000000000"),
        ("contador_a", "abc"),
        ("contador_a", demo_world.client_id("EMP-9")),
    ]

    bodies = []
    for handle, client_id in cases:
        response = _get(demo_world, app, handle, f"{PROBE}/dependency/{client_id}")
        assert response.status_code == 404, (handle, client_id)
        bodies.append(response.json())

    assert all(body == bodies[0] for body in bodies)
    assert bodies[0]["detail"] == NOT_FOUND


def test_seam_forbidden_says_nothing_about_the_client(demo_world):
    app = _probe_app(demo_world)
    response = _get(
        demo_world,
        app,
        "chefe_1",
        f"{PROBE}/dependency/{demo_world.client_id('EMP-1')}",
    )

    assert response.status_code == 403
    assert "EMPRESA" not in response.text.upper()
    assert demo_world.client_id("EMP-1") not in response.text


def test_seam_client_id_in_other_spelling_comes_back_canonical(demo_world):
    app = _probe_app(demo_world)
    emp1 = demo_world.client_id("EMP-1")

    response = _get(demo_world, app, "contador_a", f"{PROBE}/dependency/{emp1.upper()}")

    assert response.status_code == 200
    assert response.json()["client_id"] == emp1


def test_seam_access_errors_come_before_the_body_is_validated(demo_world):
    """P-09, item 5: 401 → 404/403 → only then 422 for the body."""
    app = _probe_app(demo_world)
    url = f"{PROBE}/dependency/{demo_world.client_id('EMP-1')}"
    bad = {"action": "apagar"}

    assert _post(demo_world, app, None, url, bad).status_code == 401
    assert _problem(_post(demo_world, app, "contador_b", url, bad)) == (404, NOT_FOUND)
    assert _problem(_post(demo_world, app, "chefe_1", url, bad)) == (403, NOT_ASSIGNED)
    assert _problem(_post(demo_world, app, "contador_x", url, bad)) == (404, NOT_FOUND)
    assert _post(demo_world, app, "contador_a", url, bad).status_code == 422
    assert _post(demo_world, app, "contador_a", url, {}).status_code == 422

    ok = _post(demo_world, app, "contador_a", url, {"action": "aceitar"})
    assert ok.status_code == 200
    assert ok.json() == {
        "client_id": demo_world.client_id("EMP-1"),
        "action": "aceitar",
    }


def test_seam_reassigning_revokes_at_once_and_a_manager_can_assign_himself(demo_world):
    """I-5: no cache of the portfolio; the next request already sees the new responsible."""
    app = _probe_app(demo_world)
    emp1 = demo_world.client_id("EMP-1")
    url = f"{PROBE}/dependency/{emp1}"
    assignment = f"/api/v1/clients/{emp1}/assignment"

    with (
        demo_world.client_as("contador_a", app=app) as old,
        demo_world.client_as("chefe_1", app=app) as manager,
    ):
        assert old.get(url).status_code == 200

        moved = manager.put(
            assignment, json={"member_id": demo_world.member_id("chefe_1")}
        )
        assert moved.status_code == 200, moved.text

        assert _problem(old.get(url)) == (404, NOT_FOUND)
        now_manager = manager.get(url)
        assert now_manager.status_code == 200
        assert now_manager.json()["member_id"] == demo_world.member_id("chefe_1")


# ---------------------------------------------------------------------------
# The plain function
# ---------------------------------------------------------------------------


def test_seam_function_gives_the_same_access_and_follows_p09(demo_world):
    app = _probe_app(demo_world)
    emp1 = demo_world.client_id("EMP-1")
    url = f"{PROBE}/function/{emp1}"

    granted = _get(demo_world, app, "contador_a", url)
    assert granted.status_code == 200
    assert granted.json() == {
        "firm_id": demo_world.firm_id("ESC-1"),
        "client_id": emp1,
        "member_id": demo_world.member_id("contador_a"),
    }
    assert _get(demo_world, app, None, url).status_code == 401
    assert _problem(_get(demo_world, app, "contador_b", url)) == (404, NOT_FOUND)
    assert _problem(_get(demo_world, app, "chefe_1", url)) == (403, NOT_ASSIGNED)
    assert _problem(_get(demo_world, app, "contador_x", url)) == (404, NOT_FOUND)
    assert _problem(_get(demo_world, app, "contador_a", f"{PROBE}/function/abc")) == (
        404,
        NOT_FOUND,
    )
