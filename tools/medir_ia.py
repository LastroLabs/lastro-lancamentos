"""Measure the AI provider on a synthetic gabarito, by family of description (IA-05, plan D7).

Only synthetic gabarito: the free plans may use what is sent for training, and the output
prints descriptions. Run it by hand, in the `dev` container, with the key in the `.env`:

    python tools/medir_ia.py --gabarito fixtures/gabaritos/EMP-1-01.json \\
        --cadastro fixtures/cadastro.json

Never part of `hx verify`. The cache is off, so every run calls the provider; a run with an
`ia: falha` warning does not count for the choice of the model (D1 in DECISIONS.md).
"""

import argparse
import json
import logging
import os
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

from dotenv import dotenv_values
from pydantic import ValidationError

from lastro.ai.anonymization import fold
from lastro.ai.contracts import (
    CandidateAccount,
    ClientDescription,
    InvalidLLMResponseError,
    LLMClient,
    NameProtectionLevel,
)
from lastro.ai.service import (
    NAME_PROTECTION_VARIABLE,
    build_llm_client,
    load_name_protection_level,
    suggest_accounts,
)
from lastro.core.config import Settings

# Local stand-in for the keyword rule of CLA-01, which does not exist yet; whole words only.
KEYWORDS = frozenset({"TARIFA", "TAR", "DARF", "GPS", "FGTS", "IOF"})
EXIT_OK, EXIT_INVALID_ANSWER, EXIT_AI_OFF = 0, 1, 2
# Settings require a database URL; the measurement never opens a connection.
_UNUSED_DATABASE_URL = "postgresql+psycopg://medicao:sem-banco@localhost/sem-banco"


def _solved_by_keyword(description: str) -> bool:
    return bool(KEYWORDS & set(re.findall(r"[A-Z]+", fold(description))))


def _family(description: str) -> str:
    """Description without the words that have digits: 'PIX RECEBIDO CLIENTE 07' → '... CLIENTE'."""
    return " ".join(word for word in description.split() if not re.search(r"\d", word))


def _client_of(cadastro: dict, client_id: str) -> tuple[str, dict]:
    """(firm id, client) of the gabarito's client in the cadastro."""
    for firm in cadastro["escritorios"]:
        for client in firm["clientes"]:
            if client["id"] == client_id:
                return firm["id"], client
    raise KeyError(f"cliente {client_id} não está no cadastro")


def _decimal_seconds(seconds: float) -> str:
    return f"{seconds:.1f}".replace(".", ",")


def medir(
    gabarito: dict,
    cadastro: dict,
    llm_client: LLMClient,
    relogio: Callable[[], float],
    *,
    level: NameProtectionLevel | None = None,
) -> tuple[list[str], int]:
    """Send the lines the keyword rule does not solve and count the hits by family.

    Args:
        gabarito: synthetic gabarito of one bank account (`hx fixtures build`).
        cadastro: synthetic cadastro with the client's chart of accounts and partners.
        llm_client: AI adapter.
        relogio: clock in seconds, read before and after the call.
        level: name protection level; when None, read from the environment.

    Returns:
        The lines to print (one per family, then the summary) and the exit code: 0, or 1 when
        the AI answer is malformed.
    """
    firm_id, client = _client_of(cadastro, gabarito["cliente"])
    key = (firm_id, client["id"])
    accounts = [
        CandidateAccount(code=account["classificacao"], name=account["nome"])
        for account in client["plano"]
        if account["tipo"] == "A"
    ]
    transitory = {
        account["classificacao"]
        for account in client["plano"]
        if account.get("transitoria")
    }
    rows = [
        row
        for row in gabarito["movimentacoes"]
        if not _solved_by_keyword(row["descricao"])
    ]
    items = [
        ClientDescription(
            firm_id=firm_id,
            client_id=client["id"],
            description=row["descricao"],
            amount_cents=row["valor_centavos"],
        )
        for row in rows
    ]

    start = relogio()
    try:
        answers = suggest_accounts(
            items,
            llm_client=llm_client,
            accounts_by_client={key: accounts},
            partners_by_client={key: [partner["nome"] for partner in client["socios"]]},
            level=level,
        )
    except InvalidLLMResponseError as error:
        return [f"Resposta inválida da IA: {error}"], EXIT_INVALID_ANSWER
    elapsed = relogio() - start

    families: dict[str, list[int]] = {}  # family → [sent, hits, "não sei"]
    hits = dont_know_on_transitory = 0
    for row, answer in zip(rows, answers, strict=True):
        right = row["conta_correta"].replace(".", "")
        on_transitory = right in transitory
        # Plan D8: an answer on the transitory account counts as "não sei".
        dont_know = answer is None or answer in transitory
        hit = not on_transitory and answer == right
        counts = families.setdefault(_family(row["descricao"]), [0, 0, 0])
        counts[0] += 1
        counts[1] += hit
        counts[2] += dont_know
        hits += hit
        dont_know_on_transitory += on_transitory and dont_know

    lines = [
        f"{family}: enviadas {sent} · acertos {hit_count} · não sei {dont_know_count}"
        for family, (sent, hit_count, dont_know_count) in families.items()
    ]
    on_transitory_total = sum(
        row["conta_correta"].replace(".", "") in transitory for row in rows
    )
    lines.append(
        f"Enviadas {len(rows)} · Acertos {hits}/{len(rows) - on_transitory_total} · "
        f"Não sei nas linhas da transitória {dont_know_on_transitory}/{on_transitory_total} · "
        f"Tempo {_decimal_seconds(elapsed)} s"
    )
    return lines, EXIT_OK


def _level_from(env_file: Path) -> NameProtectionLevel:
    """Name protection level of the process environment or, when absent there, of the .env."""
    environ = {
        NAME_PROTECTION_VARIABLE: os.environ.get(NAME_PROTECTION_VARIABLE)
        or dotenv_values(env_file).get(NAME_PROTECTION_VARIABLE)
        or ""
    }
    return load_name_protection_level(environ)


def main(argv: list[str] | None = None) -> int:
    """Command line: read the files and the `.env`, measure and print. Returns the exit code."""
    parser = argparse.ArgumentParser(
        description=(
            "Mede o acerto da IA por família de descrição. Use só gabarito sintético "
            "(hx fixtures build): o texto vai ao provedor e aparece na tela."
        )
    )
    parser.add_argument(
        "--gabarito", type=Path, required=True, help="gabarito sintético"
    )
    parser.add_argument(
        "--cadastro", type=Path, required=True, help="cadastro sintético"
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(".env"),
        help="arquivo com LASTRO_LLM_* (.env)",
    )
    args = parser.parse_args(argv)
    # The `ia: falha` warnings must show on screen: such a run does not count (plan D7).
    logging.basicConfig(level=logging.WARNING, format="%(message)s")

    try:
        settings = Settings(_env_file=args.env_file, database_url=_UNUSED_DATABASE_URL)
    except ValidationError:
        print(
            f"Configuração da IA inválida: confira as variáveis LASTRO_LLM_* em {args.env_file}."
        )
        return EXIT_AI_OFF
    llm_client = build_llm_client(settings.model_copy(update={"llm_cache_dir": None}))
    if llm_client is None:
        print(
            "IA desligada: configure LASTRO_LLM_BASE_URL, LASTRO_LLM_MODEL e "
            f"LASTRO_LLM_API_KEY em {args.env_file} e rode de novo."
        )
        return EXIT_AI_OFF

    level = _level_from(args.env_file)
    gabarito = json.loads(args.gabarito.read_text(encoding="utf-8"))
    cadastro = json.loads(args.cadastro.read_text(encoding="utf-8"))
    lines, exit_code = medir(
        gabarito, cadastro, llm_client, time.perf_counter, level=level
    )
    print(f"Modelo {settings.llm_model} · proteção de nomes {level.value}")
    print("\n".join(lines))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
