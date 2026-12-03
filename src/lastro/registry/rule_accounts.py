"""Configure the account used for one automatic rule."""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from lastro.core.config import get_settings
from lastro.core.db import Database, use_firm
from lastro.registry.contracts import (
    ClientNotFoundError,
    InvalidRuleAccountError,
    LedgerAccountSummary,
    RuleKind,
)
from lastro.registry.service import set_rule_account


async def _save(
    firm_id: UUID, client_id: UUID, kind: RuleKind, code: str
) -> LedgerAccountSummary:
    database = Database(get_settings().database_url)
    try:
        async with database.sessionmaker() as session:
            await use_firm(session, firm_id)
            return await set_rule_account(
                session, str(firm_id), str(client_id), kind, code, None, datetime.now(UTC)
            )
    finally:
        await database.dispose()


def main(argv: Sequence[str] | None = None) -> int:
    """Run the rule-account command and return its exit code."""
    parser = argparse.ArgumentParser(description="Grave uma conta automática do cliente.")
    parser.add_argument("--escritorio-id", required=True, type=UUID)
    parser.add_argument("--cliente-id", required=True, type=UUID)
    parser.add_argument("--tipo", required=True, choices=list(RuleKind), type=RuleKind)
    parser.add_argument("--conta", required=True)
    args = parser.parse_args(argv)

    try:
        account = asyncio.run(_save(args.escritorio_id, args.cliente_id, args.tipo, args.conta))
    except ClientNotFoundError:
        print("Cliente não encontrado neste escritório.", file=sys.stderr)
        return 1
    except InvalidRuleAccountError as error:
        print(error.message, file=sys.stderr)
        return 1
    except (SQLAlchemyError, ValidationError, OSError, TimeoutError):
        print(
            "Não foi possível gravar a conta das regras. Verifique a conexão com o banco.",
            file=sys.stderr,
        )
        return 1
    print(
        f"Conta das regras de {args.tipo} do cliente: {account.classification} {account.name}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
