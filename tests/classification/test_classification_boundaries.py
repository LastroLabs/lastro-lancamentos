"""CLA-01 review: module boundaries and robustness asked for in the review of PR #137.

- `classification/models.py` resolves its foreign keys alone (`sugestao` → `movimentacao`);
  without it, the DB-01 model test fails or passes depending on which tests ran before.
- `classification` reaches `registry` only through `service.py` and `contracts.py`
  (ARCHITECTURE.md §3 and §4, I-7).
- `current_suggestions` ignores malformed ids, like the `registry` reads do.
"""

import ast
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from uuid import UUID, uuid4

from lastro.core.db import Database, use_firm

SRC = Path(__file__).resolve().parents[2] / "src"
CLASSIFICATION = SRC / "lastro" / "classification"
OTHER_MODULES = (
    "access",
    "ai",
    "api",
    "export",
    "observability",
    "parsing",
    "questions",
    "registry",
    "review",
    "uploads",
    "validation",
    "worker",
)


def test_cla01_models_resolve_foreign_keys_when_imported_alone():
    script = (
        "from lastro.classification.models import HistoryRule, SuggestionRow\n"
        "tables = {fk.column.table.name for model in (HistoryRule, SuggestionRow)"
        " for fk in model.__table__.foreign_keys}\n"
        "print(sorted(tables))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        env={**os.environ, "PYTHONPATH": str(SRC)},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr[-1500:]
    assert "movimentacao" in result.stdout


def _imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


def test_cla01_reaches_other_modules_only_by_service_and_contracts():
    offending = []
    for path in sorted(CLASSIFICATION.rglob("*.py")):
        for name in _imported_modules(path):
            parts = name.split(".")
            if len(parts) < 3 or parts[0] != "lastro" or parts[1] not in OTHER_MODULES:
                continue
            internal = parts[2]
            allowed = internal in {"service", "contracts"} or (
                # Decision F4: models load the models of the tables they point to.
                path.name == "models.py" and internal == "models"
            )
            if not allowed:
                offending.append(f"{path.name}: {name}")

    assert offending == []


def test_cla01_current_suggestions_ignores_malformed_ids(demo_world):
    from lastro.classification.service import current_suggestions

    async def run():
        database = Database(demo_world.settings.database_url)
        try:
            async with database.sessionmaker() as db:
                firm = demo_world.firm_id("ESC-1")
                await use_firm(db, UUID(firm))
                client = demo_world.client_id("EMP-1")
                return (
                    await current_suggestions(
                        db, firm, client, ["abc", "", str(uuid4())]
                    ),
                    await current_suggestions(db, firm, client, []),
                    await current_suggestions(db, firm, "abc", [str(uuid4())]),
                )
        finally:
            await database.dispose()

    assert asyncio.run(run()) == ({}, {}, {})
