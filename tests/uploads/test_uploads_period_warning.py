"""ENV-05 c1–c5: aviso de período incompleto, recusa com o período certo e avisos ao cliente.

Só o OFX sintético EMP-1-01 (declara 01/10/2026 a 31/10/2026), alterado em memória.
Os testes `test_env05_extra_*` provam as regras do plan §5 e ficam fora da `verificacao`.
"""

import pytest
from env01_support import (
    NOW,
    PUBLIC,
    app_at,
    counts,
    issue_link,
    ofx_bytes,
    run_in_db,
    scope_for,
)

from lastro.uploads import service
from lastro.uploads.contracts import RefusalKind, StatementRefusedError

MISSING_BANK = (
    "O arquivo não diz de que banco é. Conferimos só o mês e as movimentações."
)
START_GAP = (
    "O extrato vai de 05/10/2026 a 31/10/2026. "
    "Se houve movimentação de 01/10 a 04/10, envie também esse período."
)
END_GAP = (
    "O extrato vai de 01/10/2026 a 20/10/2026. "
    "Se houve movimentação de 21/10 a 31/10, envie também esse período."
)


def receive(world, scope, account_id, data, filename="extrato.ofx"):
    return run_in_db(
        world,
        scope.firm_id,
        lambda db: service.receive_statement(
            db, scope, account_id, filename, data, NOW
        ),
    )


def send(client, code, account_id, data, filename="extrato.ofx"):
    return client.post(
        f"{PUBLIC}/{code}/statements",
        data={"bank_account_id": account_id},
        files={"file": (filename, data, "application/octet-stream")},
    )


def with_tag(data, tag, old, new):
    """Swap (or drop, when `new` is None) one header line of the synthetic OFX."""
    line = b"<" + tag + b">" + old + b"\r\n"
    assert data.count(line) == 1, line
    replacement = b"" if new is None else b"<" + tag + b">" + new + b"\r\n"
    return data.replace(line, replacement)


def ofx(folder, start=b"20261001", end=b"20261031", bank=b"001"):
    """EMP-1-01 with DTSTART, DTEND and BANKID changed in memory (None drops the tag)."""
    data = ofx_bytes(folder)
    data = with_tag(data, b"DTSTART", b"20261001", start)
    data = with_tag(data, b"DTEND", b"20261031", end)
    return with_tag(data, b"BANKID", b"001", bank)


def received_warnings(world, data):
    scope = scope_for(world)
    received = receive(
        world, scope, world.bank_account_id("EMP-1", "Conta movimento"), data
    )
    assert received.new_count == 30
    assert counts(world) == (1, 1, 30)
    return received.warnings


# ---------------------------------------------------------------------------
# Critérios da ficha (verificacao)
# ---------------------------------------------------------------------------


def test_env05_c1_mes_inteiro_sem_aviso_novo(demo_world, synthetic_fixtures_dir):
    assert received_warnings(demo_world, ofx_bytes(synthetic_fixtures_dir)) == ()


def test_env05_c2_inicio_depois_dia_1(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=b"20261005")
    assert received_warnings(demo_world, data) == (START_GAP,)


def test_env05_c3_fim_antes_ultimo_dia(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, end=b"20261020")
    assert received_warnings(demo_world, data) == (END_GAP,)


def test_env05_c4_fora_mes_recusa_periodo_certo(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world)
    data = ofx_bytes(synthetic_fixtures_dir)
    line = b"<DTPOSTED>20261001\r\n"
    assert data.count(line) == 3
    data = data.replace(line, b"<DTPOSTED>20261101\r\n", 1)
    with pytest.raises(StatementRefusedError) as caught:
        receive(world, scope, world.bank_account_id("EMP-1", "Conta movimento"), data)
    assert caught.value.kind is RefusalKind.WRONG_PERIOD
    assert caught.value.message == (
        "Este extrato tem movimentações de 11/2026, mas o envio é para 10/2026. "
        "Exporte de 01/10/2026 a 31/10/2026."
    )
    assert counts(world) == (0, 0, 0)


def test_env05_c5_cliente_recebe_avisos(demo_world, synthetic_fixtures_dir):
    world = demo_world
    app = app_at(world)
    link = issue_link(world, app=app)
    with world.app_client(app) as client:
        partial = send(
            client,
            link["code"],
            world.bank_account_id("EMP-1", "Conta movimento"),
            ofx(synthetic_fixtures_dir, start=b"20261005"),
        )
        # Outra conta do mesmo cliente: o banco ausente não é conferido e não há repetição.
        no_bank = send(
            client,
            link["code"],
            world.bank_account_id("EMP-1", "Conta reserva"),
            ofx(synthetic_fixtures_dir, bank=None),
        )
    assert partial.status_code == 201, partial.text
    assert partial.json()["warnings"] == [START_GAP]
    assert no_bank.status_code == 201, no_bank.text
    assert no_bank.json()["warnings"] == [MISSING_BANK]
    assert counts(world) == (2, 2, 60)


# ---------------------------------------------------------------------------
# Regras do plan §5 (fora da verificacao)
# ---------------------------------------------------------------------------


def test_env05_extra_lacuna_dupla_um_aviso(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=b"20261005", end=b"20261020")
    assert received_warnings(demo_world, data) == (
        (
            "O extrato vai de 05/10/2026 a 20/10/2026. "
            "Se houve movimentação de 01/10 a 04/10 e de 21/10 a 31/10, "
            "envie também esses períodos."
        ),
    )


def test_env05_extra_so_inicio_declarado(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=b"20261005", end=None)
    assert received_warnings(demo_world, data) == (START_GAP,)


def test_env05_extra_so_fim_declarado_sem_aviso(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=None, end=b"20261031")
    assert received_warnings(demo_world, data) == ()


def test_env05_extra_passa_do_mes_avisa_sem_recusar(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=b"20260925", end=b"20261031")
    assert received_warnings(demo_world, data) == (
        (
            "O extrato vai de 25/09/2026 a 31/10/2026, mas o envio é para 10/2026. "
            "Confira se exportou o período certo: de 01/10/2026 a 31/10/2026."
        ),
    )


def test_env05_extra_passa_do_mes_com_lacuna(demo_world, synthetic_fixtures_dir):
    data = ofx(synthetic_fixtures_dir, start=b"20260925", end=b"20261020")
    assert received_warnings(demo_world, data) == (
        (
            "O extrato vai de 25/09/2026 a 20/10/2026, mas o envio é para 10/2026. "
            "Se houve movimentação de 21/10 a 31/10, envie também esse período."
        ),
    )


def test_env05_extra_ordem_banco_ausente_antes_do_periodo(
    demo_world, synthetic_fixtures_dir
):
    data = ofx(synthetic_fixtures_dir, start=b"20261005", bank=None)
    assert received_warnings(demo_world, data) == (MISSING_BANK, START_GAP)


def test_env05_extra_sem_periodo_declarado_sem_aviso(
    demo_world, synthetic_fixtures_dir
):
    data = ofx(synthetic_fixtures_dir, start=None, end=None)
    assert received_warnings(demo_world, data) == ()
