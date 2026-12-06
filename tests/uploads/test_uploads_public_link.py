"""ENV-01 c9–c13: public upload routes use only a live link and clear refusals."""

from datetime import timedelta
from uuid import UUID

import psycopg
from env01_support import NOW, PUBLIC, SUPERUSER, app_at, counts, issue_link, ofx_bytes

from lastro.api.routes import get_clock

DEAD_LINK = "Este link não vale mais. Peça um novo ao seu contador."


def send(client, code, account_id, data, filename="extrato.ofx"):
    return client.post(
        f"{PUBLIC}/{code}/statements",
        data={"bank_account_id": account_id},
        files={"file": (filename, data, "application/octet-stream")},
    )


def test_env02_contas_do_mes_sem_dado_sensivel(demo_world):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    with world.app_client(app) as client:
        response = client.get(f"{PUBLIC}/{link['code']}/bank-accounts")
    assert response.status_code == 200
    assert response.json() == [
        {
            "bank_account_id": world.bank_account_id("EMP-1", "Conta movimento"),
            "nickname": "Conta movimento",
            "bank_code": "001",
            "bank_name": "Banco do Brasil S.A.",
        },
        {
            "bank_account_id": world.bank_account_id("EMP-1", "Conta reserva"),
            "nickname": "Conta reserva",
            "bank_code": "077",
            "bank_name": "Banco Inter S.A.",
        },
    ]
    for account in response.json():
        assert not {"firm_id", "client_id", "cnpj"} & account.keys()

    with world.client_as("contador_a", app) as member:
        changed = member.patch(
            f"/api/v1/clients/{world.client_id('EMP-1')}/bank-accounts/{world.bank_account_id('EMP-1', 'Conta reserva')}",
            json={"last_month": "2026-09"},
        )
    assert changed.status_code == 200, changed.text
    with world.app_client(app) as client:
        filtered = client.get(f"{PUBLIC}/{link['code']}/bank-accounts")
    assert filtered.status_code == 200
    assert [account["nickname"] for account in filtered.json()] == ["Conta movimento"]


def test_env02_envio_pelo_link_recebido(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    with world.app_client(app) as client:
        response = send(
            client, link["code"], account, ofx_bytes(synthetic_fixtures_dir)
        )
    assert response.status_code == 201, response.text
    assert response.json() == {
        "result": "recebido",
        "message": "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!",
        "transaction_count": 30,
        "warnings": [],
    }
    assert counts(world) == (1, 1, 30)
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        saved = conn.execute(
            "SELECT origem, link_id FROM envio WHERE cliente_id = %s",
            (world.client_id("EMP-1"),),
        ).fetchone()
    assert saved == ("link", UUID(link["id"]))


def test_env02_arquivo_errado_e_nova_tentativa(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    with world.app_client(app) as client:
        refused = send(
            client, link["code"], account, b"%PDF-1.4\nexemplo", "extrato.pdf"
        )
        assert refused.status_code == 422
        assert refused.headers["content-type"].startswith("application/problem+json")
        assert refused.json()["title"] == "Arquivo não aceito"
        assert (
            refused.json()["detail"]
            == "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter"
            " ou do Santander."
        )
        assert counts(world) == (0, 0, 0)
        accepted = send(
            client, link["code"], account, ofx_bytes(synthetic_fixtures_dir)
        )
    assert accepted.status_code == 201, accepted.text
    assert counts(world) == (1, 1, 30)


def test_env02_link_invalido_mesma_recusa(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    expired = issue_link(world, app=app)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)
    bodies = []
    with world.app_client(app) as client:
        for code in ("codigo-inexistente-para-teste",):
            bodies.append(client.get(f"{PUBLIC}/{code}/bank-accounts"))
            bodies.append(send(client, code, account, data))
    app.dependency_overrides[get_clock] = lambda: NOW + timedelta(days=8)
    with world.app_client(app) as client:
        bodies.append(client.get(f"{PUBLIC}/{expired['code']}/bank-accounts"))
        bodies.append(send(client, expired["code"], account, data))
    app.dependency_overrides[get_clock] = lambda: NOW
    revoked = issue_link(world, period="11/2026", app=app)
    with world.client_as("contador_a", app) as member:
        response = member.delete(
            f"/api/v1/clients/{world.client_id('EMP-1')}/links/{revoked['id']}"
        )
    assert response.status_code == 204
    with world.app_client(app) as client:
        bodies.append(client.get(f"{PUBLIC}/{revoked['code']}/bank-accounts"))
        bodies.append(send(client, revoked["code"], account, data))
    assert [response.status_code for response in bodies] == [404] * 6
    assert all(
        response.headers["content-type"].startswith("application/problem+json")
        for response in bodies
    )
    assert len({response.content for response in bodies}) == 1
    assert bodies[0].json()["title"] == "Link inválido"
    assert bodies[0].json()["detail"] == DEAD_LINK
    assert counts(world) == (0, 0, 0)


def test_env02_recusas_com_status_certo(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)
    with world.app_client(app) as client:
        cases = (
            (
                send(
                    client,
                    link["code"],
                    account,
                    ofx_bytes(synthetic_fixtures_dir, "EMP-1-02"),
                ),
                422,
                "Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa.",
            ),
            (
                send(client, link["code"], account, b"0" * (21 * 1024 * 1024)),
                413,
                "O arquivo passa de 20 MB. Exporte um período menor.",
            ),
        )
        for response, status, detail in cases:
            assert response.status_code == status
            assert response.json()["detail"] == detail
        assert counts(world) == (0, 0, 0)
        accepted = send(client, link["code"], account, data)
        assert accepted.status_code == 201
        duplicate = send(client, link["code"], account, data)
        wrong_period = send(
            client,
            link["code"],
            account,
            data.replace(b"20261031", b"20261130").replace(b"202610", b"202611"),
        )
        wrong_account = send(
            client,
            link["code"],
            world.bank_account_id("EMP-2", "Conta movimento"),
            data,
        )
    assert duplicate.status_code == 409
    assert (
        duplicate.json()["detail"]
        == "Este arquivo já foi recebido em 02/12/2026 às 14:05. Nada foi duplicado."
    )
    assert wrong_period.status_code == 422
    assert (
        wrong_period.json()["detail"]
        == "Este extrato tem movimentações de 11/2026, mas o envio é para 10/2026. Exporte de 01/10/2026 a 31/10/2026."
    )
    assert wrong_account.status_code == 422
    assert (
        wrong_account.json()["detail"] == "Escolha uma das contas bancárias da lista."
    )
    assert counts(world) == (1, 1, 30)


def test_env02_post_incompleto_diz_o_que_fazer(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    path = f"{PUBLIC}/{link['code']}/statements"
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)
    with world.app_client(app) as client:
        responses = (
            client.post(path, files={"file": ("extrato.ofx", data)}),
            client.post(
                path,
                data={"bank_account_id": "id-malformado"},
                files={"file": ("extrato.ofx", data)},
            ),
            client.post(path, data={"bank_account_id": account}),
            client.post(
                path,
                content=b"--quebrado",
                headers={"content-type": "multipart/form-data; boundary=quebrado"},
            ),
        )
    assert [response.status_code for response in responses] == [422] * 4
    assert [response.json()["detail"] for response in responses] == [
        "Escolha uma das contas bancárias da lista.",
        "Escolha uma das contas bancárias da lista.",
        "Escolha o arquivo do extrato e envie de novo.",
        "Escolha o arquivo do extrato e envie de novo.",
    ]
    assert all(
        response.json()["title"] == "Arquivo não aceito" for response in responses
    )
    assert counts(world) == (0, 0, 0)
