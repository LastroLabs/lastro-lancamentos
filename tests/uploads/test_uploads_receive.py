"""ENV-01 c1–c8: receive a synthetic statement atomically and expose it for review."""

import hashlib
import re
from datetime import date
from uuid import UUID

import psycopg
import pytest
from env01_support import (
    NOW,
    SUPERUSER,
    counts,
    ofx_bytes,
    run_in_db,
    scope_for,
    without_transaction,
)

from lastro.uploads import service
from lastro.uploads.contracts import RefusalKind, StatementRefusedError, UploadOrigin


def receive(world, scope, account_id, data, filename="extrato.ofx"):
    return run_in_db(
        world,
        scope.firm_id,
        lambda db: service.receive_statement(
            db, scope, account_id, filename, data, NOW
        ),
    )


def test_env01_extrato_aceito_gravado_numa_transacao(
    demo_world, synthetic_fixtures_dir
):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)

    received = receive(world, scope, account, data)

    assert received.bank_account_nickname == "Conta movimento"
    assert received.month == date(2026, 10, 1)
    assert received.new_count == 30
    assert received.closing_balance_cents == -1000033
    assert (
        received.message
        == "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!"
    )
    assert received.warnings == ()
    assert counts(world) == (1, 1, 30)
    with psycopg.connect(**world.database.conninfo(SUPERUSER)) as conn:
        upload = conn.execute(
            "SELECT origem, link_id, sha256, tamanho_bytes, conteudo, nome_arquivo "
            "FROM envio WHERE id = %s",
            (received.upload_id,),
        ).fetchone()
        statement = conn.execute(
            "SELECT banco, inicio, fim, saldo_final_centavos, soma_centavos, classificacao "
            "FROM extrato WHERE id = %s",
            (received.statement_id,),
        ).fetchone()
        order = conn.execute(
            "SELECT ordem FROM movimentacao WHERE extrato_id = %s ORDER BY ordem",
            (received.statement_id,),
        ).fetchall()
    assert upload == (
        UploadOrigin.LINK.value,
        UUID(scope.link_id),
        hashlib.sha256(data).hexdigest(),
        len(data),
        data,
        "extrato.ofx",
    )
    assert statement == (
        "001",
        date(2026, 10, 1),
        date(2026, 10, 31),
        -1000033,
        -2021425,
        "aguardando",
    )
    assert [row[0] for row in order] == list(range(1, 31))


def test_env01_saldo_so_informativo_limitacao_da_demo_ate_val01(
    demo_world, synthetic_fixtures_dir, tmp_path
):
    world = demo_world
    source = ofx_bytes(synthetic_fixtures_dir)
    no_balance = re.sub(
        rb"<LEDGERBAL>.*?</LEDGERBAL>\r?\n", b"", source, count=1, flags=re.DOTALL
    )
    assert no_balance != source
    (tmp_path / "sem-saldo.ofx").write_bytes(no_balance)
    first = receive(
        world,
        scope_for(world),
        world.bank_account_id("EMP-1", "Conta movimento"),
        no_balance,
    )
    assert first.new_count == 30
    assert first.closing_balance_cents is None
    assert first.warnings == ()

    missing_line = without_transaction(source, "F220920002")
    (tmp_path / "sem-linha.ofx").write_bytes(missing_line)
    second = receive(
        world,
        scope_for(world, client="EMP-2"),
        world.bank_account_id("EMP-2", "Conta movimento"),
        missing_line,
    )
    assert second.new_count == 29
    assert counts(world, "EMP-2") == (1, 1, 29)


def test_env01_mesmo_arquivo_nao_duplica(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)
    receive(world, scope, account, data)

    with pytest.raises(StatementRefusedError) as caught:
        receive(world, scope, account, data)

    assert caught.value.kind is RefusalKind.DUPLICATE_FILE
    assert (
        caught.value.message
        == "Este arquivo já foi recebido em 02/12/2026 às 14:05. Nada foi duplicado."
    )
    assert counts(world) == (1, 1, 30)


def test_env01_um_extrato_por_conta_e_mes(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    data = ofx_bytes(synthetic_fixtures_dir)
    receive(world, scope, account, data)
    different = without_transaction(data, "F220920030")

    with pytest.raises(StatementRefusedError) as caught:
        receive(world, scope, account, different)

    assert caught.value.kind is RefusalKind.ALREADY_RECEIVED
    assert (
        caught.value.message
        == "Já recebemos o extrato de 10/2026 da Conta movimento. Se precisar trocar, fale com o seu contador."
    )
    assert counts(world) == (1, 1, 30)


def test_env01_banco_do_arquivo_igual_ao_da_conta(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    with pytest.raises(StatementRefusedError) as caught:
        receive(world, scope, account, ofx_bytes(synthetic_fixtures_dir, "EMP-1-02"))
    assert caught.value.kind is RefusalKind.WRONG_BANK
    assert (
        caught.value.message
        == "Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa."
    )
    assert counts(world) == (0, 0, 0)

    no_bank = ofx_bytes(synthetic_fixtures_dir).replace(b"<BANKID>001\r\n", b"")
    assert b"<BANKID>" not in no_bank
    received = receive(world, scope, account, no_bank)
    assert received.new_count == 30
    assert received.warnings == (
        "O arquivo não diz de que banco é. Conferimos só o mês e as movimentações.",
    )


def test_env01_movimentacoes_do_mes_da_competencia(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world, period="11/2026")
    with pytest.raises(StatementRefusedError) as caught:
        receive(
            world,
            scope,
            world.bank_account_id("EMP-1", "Conta movimento"),
            ofx_bytes(synthetic_fixtures_dir),
        )
    assert caught.value.kind is RefusalKind.WRONG_PERIOD
    assert (
        caught.value.message
        == "Este extrato tem movimentações de 10/2026, mas o envio é para 11/2026. Exporte de 01/11/2026 a 30/11/2026."
    )
    assert counts(world) == (0, 0, 0)


def test_env01_ilegivel_grande_ou_outra_conta_nao_grava(
    demo_world, synthetic_fixtures_dir
):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    attempts = (
        (
            account,
            b"%PDF-1.4\ntexto de teste",
            RefusalKind.UNREADABLE,
            (
                "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal"
                " do Inter ou do Santander."
            ),
        ),
        (
            account,
            b"0" * (21 * 1024 * 1024),
            RefusalKind.TOO_LARGE,
            "O arquivo passa de 20 MB. Exporte um período menor.",
        ),
        (
            world.bank_account_id("EMP-2", "Conta movimento"),
            ofx_bytes(synthetic_fixtures_dir),
            RefusalKind.WRONG_ACCOUNT,
            "Escolha uma das contas bancárias da lista.",
        ),
    )
    for account_id, data, kind, message in attempts:
        with pytest.raises(StatementRefusedError) as caught:
            receive(world, scope, account_id, data)
        assert (caught.value.kind, caught.value.message) == (kind, message)
        assert counts(world) == (0, 0, 0)


def test_env01_listagens_para_revisao_e_integracao(demo_world, synthetic_fixtures_dir):
    world = demo_world
    scope = scope_for(world)
    account = world.bank_account_id("EMP-1", "Conta movimento")
    received = receive(world, scope, account, ofx_bytes(synthetic_fixtures_dir))

    async def inspect(db):
        lines = await service.list_transactions(
            db, scope.firm_id, scope.client_id, statement_id=received.statement_id
        )
        uploads = await service.list_uploads(
            db, scope.firm_id, scope.client_id, scope.month
        )
        await service.set_classification_state(
            db, scope.firm_id, scope.client_id, received.statement_id, "concluida", True
        )
        updated = await service.list_uploads(
            db, scope.firm_id, scope.client_id, scope.month
        )
        return lines, uploads, updated

    lines, uploads, updated = run_in_db(world, scope.firm_id, inspect)
    assert len(lines) == 30
    assert lines[0].statement_id == received.statement_id
    assert lines[0].bank_account_id == account
    assert lines[0].external_id == "F220920001"
    assert len(uploads) == 1
    assert uploads[0].nickname == "Conta movimento"
    assert uploads[0].origin is UploadOrigin.LINK
    assert uploads[0].transaction_count == 30
    assert uploads[0].closing_balance_cents == -1000033
    assert uploads[0].classification == "aguardando"
    assert updated[0].classification == "concluida"
    assert updated[0].ai_enabled is True
    assert (
        run_in_db(
            world,
            world.firm_id("ESC-2"),
            lambda db: service.list_uploads(
                db, world.firm_id("ESC-2"), scope.client_id, scope.month
            ),
        )
        == []
    )
    with pytest.raises(ValueError):
        run_in_db(
            world,
            scope.firm_id,
            lambda db: service.set_classification_state(
                db,
                scope.firm_id,
                scope.client_id,
                received.statement_id,
                "inventada",
                None,
            ),
        )


def test_env01_fitid_ja_recebido_em_outro_mes_e_ignorado(
    demo_world, synthetic_fixtures_dir
):
    world = demo_world
    account = world.bank_account_id("EMP-1", "Conta movimento")
    original = ofx_bytes(synthetic_fixtures_dir)
    receive(world, scope_for(world), account, original)
    december = original.replace(b"202610", b"202612").replace(
        b"F220920001", b"NOVO-FITID-001"
    )
    partial = receive(world, scope_for(world, period="12/2026"), account, december)
    assert partial.new_count == 1
    assert partial.warnings == (
        "29 movimentações já tinham sido recebidas e foram ignoradas.",
    )
    assert counts(world) == (2, 2, 31)

    january = original.replace(b"202610", b"202701")
    with pytest.raises(StatementRefusedError) as caught:
        receive(world, scope_for(world, period="01/2027"), account, january)
    assert caught.value.kind is RefusalKind.DUPLICATE_FILE
    assert (
        caught.value.message
        == "As movimentações deste arquivo já foram recebidas. Nada foi duplicado."
    )
    assert counts(world) == (2, 2, 31)
