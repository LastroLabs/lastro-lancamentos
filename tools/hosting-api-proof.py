"""Verify portfolio authorization against the disposable hosted Lastro database."""

import getpass
import os
import secrets
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from fixtures_sinteticas import cnpjs_dos_clientes
from sqlalchemy.engine import make_url

from lastro.access.service import hash_password
from lastro.api.app import create_app

CLIENTS = "/api/v1/clients"


def _seed(conn, firms, users, clients, passwords, run_id):
    documents = cnpjs_dos_clientes()
    with conn.transaction():
        for label, firm in zip(("A", "B"), firms, strict=True):
            conn.execute(
                "INSERT INTO public.escritorio (id, nome) VALUES (%s, %s)",
                (firm, f"ESC-197-API-{label}-{run_id}"),
            )
        portfolios = ((0, firms[0], "EMP-1"), (1, firms[0], "EMP-2"), (2, firms[1], "EMP-9"))
        for index, firm, key in portfolios:
            login = f"sintetico-197-{run_id}-{index}"
            conn.execute(
                "INSERT INTO public.usuario (id, identificador_login, nome, credencial_hash)"
                " VALUES (%s, %s, %s, %s)",
                (users[index], login, f"Contador sintetico {index}", hash_password(passwords[index])),
            )
            member_id = conn.execute(
                "INSERT INTO public.membro (escritorio_id, usuario_id, papel)"
                " VALUES (%s, %s, 'contador') RETURNING id",
                (firm, users[index]),
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO public.cliente (id, escritorio_id, nome, cnpj_normalizado)"
                " VALUES (%s, %s, %s, %s)",
                (clients[index], firm, key, documents[key]),
            )
            conn.execute(
                "INSERT INTO public.atribuicao"
                " (escritorio_id, cliente_id, membro_id, atribuido_por, inicio)"
                " VALUES (%s, %s, %s, %s, now())",
                (firm, clients[index], member_id, member_id),
            )


def _check_api(clients, password, run_id):
    with TestClient(create_app(), base_url="https://testserver") as api:
        login = api.post(
            "/api/v1/session",
            json={"username": f"sintetico-197-{run_id}-0", "password": password},
        )
        visible = api.get(CLIENTS)
        own, other_portfolio, other_firm, missing = [
            api.get(f"{CLIENTS}/{client_id}") for client_id in (*clients, uuid4())
        ]
        statuses = tuple(
            response.status_code for response in (login, visible, own, other_portfolio, other_firm, missing)
        )
        print("Login, lista, atribuido, outra carteira, outro escritorio, inexistente:", statuses)
        if statuses != (200, 200, 200, 404, 404, 404):
            raise RuntimeError("A matriz de status da API divergiu.")
        if [item["id"] for item in visible.json()] != [str(clients[0])]:
            raise RuntimeError("A lista nao corresponde a carteira do contador.")
        if other_portfolio.content != other_firm.content or other_firm.content != missing.content:
            raise RuntimeError("As recusas retornaram corpos diferentes.")


def main() -> None:
    """Prompt for both logins, run the checks and remove only the synthetic rows."""
    owner_url = make_url(os.environ["MIGRATIONS_DATABASE_URL"])
    api_url = make_url(os.environ["DATABASE_URL"])
    expected_usernames = ("lastro_owner", "lastro_app")
    urls = (owner_url, api_url)
    roles_match = all(
        (url.username or "").startswith(f"{role}.") and url.query.get("sslmode") == "verify-full"
        for url, role in zip(urls, expected_usernames, strict=True)
    )
    owner_project, api_project = [(url.username or "").partition(".")[2] for url in urls]
    owner_endpoint = (owner_url.host, owner_url.port, owner_url.database, owner_project)
    api_endpoint = (api_url.host, api_url.port, api_url.database, api_project)
    if not roles_match or not owner_project or owner_endpoint != api_endpoint:
        raise SystemExit("Use as URLs dos dois papeis no banco descartavel, com verify-full.")
    owner_password = getpass.getpass("Senha do lastro_owner: ")
    os.environ["PGPASSWORD"] = getpass.getpass("Senha do lastro_app: ")
    firms = [uuid4() for _ in range(2)]
    users = [uuid4() for _ in range(3)]
    clients = [uuid4() for _ in range(3)]
    demo_logins = [secrets.token_urlsafe(24) for _ in users]
    run_id = secrets.token_hex(6)
    with psycopg.connect(
        owner_url.set(drivername="postgresql").render_as_string(),
        password=owner_password,
        autocommit=True,
    ) as owner:
        _seed(owner, firms, users, clients, demo_logins, run_id)
        try:
            _check_api(clients, demo_logins[0], run_id)
        finally:
            with owner.transaction():
                owner.execute("DELETE FROM public.sessao WHERE escritorio_id = ANY(%s)", (firms,))
                owner.execute(
                    "DELETE FROM public.atribuicao WHERE escritorio_id = ANY(%s)", (firms,)
                )
                owner.execute("DELETE FROM public.cliente WHERE escritorio_id = ANY(%s)", (firms,))
                owner.execute("DELETE FROM public.membro WHERE escritorio_id = ANY(%s)", (firms,))
                owner.execute("DELETE FROM public.usuario WHERE id = ANY(%s)", (users,))
                owner.execute("DELETE FROM public.escritorio WHERE id = ANY(%s)", (firms,))
    print("OK: isolamento da carteira confirmado e dados da prova removidos.")


if __name__ == "__main__":
    main()
