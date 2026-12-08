"""Configure the account used for one automatic rule, or for the partners' money (NUC-06).

`--tipo <rule> --conta <code>` saves the account of a rule; `--socio entrada|saida --conta
<code>` saves the account for money a partner put in or took out (the path of `hx demo setup`
and plan B of CAD-09).
"""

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
from lastro.registry.service import set_partner_account, set_rule_account

_PARTNER_LABELS = {
    "entrada": "Conta do dinheiro que o sócio colocou na empresa",
    "saida": "Conta do dinheiro que o sócio retirou",
}


async def _save(
    firm_id: UUID, client_id: UUID, target: RuleKind | str, code: str
) -> LedgerAccountSummary:
    """Save the rule account (`target` is a `RuleKind`) or the partner account (`entrada`/`saida`)."""
    database = Database(get_settings().database_url)
    try:
        async with database.sessionmaker() as session:
            await use_firm(session, firm_id)
            now = datetime.now(UTC)
            if isinstance(target, RuleKind):
                return await set_rule_account(
                    session, str(firm_id), str(client_id), target, code, None, now
                )
            return await set_partner_account(
                session, str(firm_id), str(client_id), target, code, None, now
            )
    finally:
        await database.dispose()


def main(argv: Sequence[str] | None = None) -> int:
    """Run the rule-account command and return its exit code."""
    parser = argparse.ArgumentParser(description="Grave uma conta automática do cliente.")
    parser.add_argument("--escritorio-id", required=True, type=UUID)
    parser.add_argument("--cliente-id", required=True, type=UUID)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--tipo", choices=list(RuleKind), type=RuleKind)
    target.add_argument("--socio", choices=("entrada", "saida"))
    parser.add_argument("--conta", required=True)
    args = parser.parse_args(argv)

    try:
        account = asyncio.run(
            _save(args.escritorio_id, args.cliente_id, args.tipo or args.socio, args.conta)
        )
    except ClientNotFoundError:
        print("Cliente não encontrado neste escritório.", file=sys.stderr)
        return 1
    except InvalidRuleAccountError as error:
        print(error.message, file=sys.stderr)
        return 1
    except (SQLAlchemyError, ValidationError, OSError, TimeoutError):
        what = "dos sócios" if args.socio is not None else "das regras"
        print(
            f"Não foi possível gravar a conta {what}. Verifique a conexão com o banco.",
            file=sys.stderr,
        )
        return 1
    if args.socio is not None:
        print(f"{_PARTNER_LABELS[args.socio]}: {account.classification} {account.name}.")
    else:
        print(
            f"Conta das regras de {args.tipo} do cliente: {account.classification} {account.name}."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
