"""Synthetic world helpers shared by the ENV-01 proofs."""

import asyncio
from datetime import UTC, date, datetime
from uuid import UUID

import psycopg

from lastro.api.app import create_app
from lastro.api.routes import get_clock
from lastro.core.db import Database, use_firm
from lastro.uploads.contracts import UploadOrigin, UploadScope

NOW = datetime(2026, 12, 2, 17, 5, tzinfo=UTC)
PUBLIC = "/api/v1/publico"
SUPERUSER = "postgres"


def app_at(world, now=NOW):
    """App with a stable clock for link creation, expiry and upload dates."""
    app = create_app(settings=world.settings)
    app.dependency_overrides[get_clock] = lambda: now
    return app


def issue_link(world, client="EMP-1", period="10/2026", app=None):
    """Use the real protected route, as the responsible member of the client."""
    app = app or app_at(world)
    responsible = "contador_b" if client == "EMP-2" else "contador_a"
    with world.client_as(responsible, app) as member:
        response = member.post(
            f"/api/v1/clients/{world.client_id(client)}/links",
            json={"period": period},
        )
    assert response.status_code == 201, response.text
    return response.json()


def scope_for(world, client="EMP-1", period="10/2026"):
    """Link-origin scope with the period id found from the just-issued link."""
    link = issue_link(world, client, period)
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        period_id = conn.execute(
            "SELECT competencia_id FROM link_cliente WHERE id = %s", (link["id"],)
        ).fetchone()[0]
    month, year = (int(part) for part in period.split("/"))
    return UploadScope(
        firm_id=world.firm_id("ESC-1"),
        client_id=world.client_id(client),
        period_id=str(period_id),
        month=date(year, month, 1),
        origin=UploadOrigin.LINK,
        link_id=link["id"],
        member_id=None,
    )


def run_in_db(world, firm_id, operation):
    """Run a service operation in a fresh app-role session with RLS enabled."""

    async def run():
        database = Database(world.settings.database_url)
        try:
            async with database.sessionmaker() as session:
                await use_firm(session, UUID(firm_id))
                return await operation(session)
        finally:
            await database.dispose()

    return asyncio.run(run())


def counts(world, client="EMP-1"):
    """Counts of the three upload tables for one synthetic client."""
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        return tuple(
            conn.execute(
                f"SELECT count(*) FROM {table} WHERE cliente_id = %s",
                (world.client_id(client),),
            ).fetchone()[0]
            for table in ("envio", "extrato", "movimentacao")
        )


def ofx_bytes(folder, name="EMP-1-01"):
    return (folder / "ofx" / f"{name}.ofx").read_bytes()


def without_transaction(data, external_id):
    """Drop exactly one synthetic OFX movement and keep the framing intact."""
    prefix, *parts = data.split(b"<STMTTRN>")
    kept = [prefix]
    removed = 0
    for part in parts:
        block, tail = part.split(b"</STMTTRN>", 1)
        if b"<FITID>" + external_id.encode("ascii") in block:
            kept.append(tail)
            removed += 1
        else:
            kept.append(b"<STMTTRN>" + block + b"</STMTTRN>" + tail)
    assert removed == 1
    return b"".join(kept)
