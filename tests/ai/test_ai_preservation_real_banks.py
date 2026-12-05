"""IA-07: preserve operation vocabulary while masking synthetic counterparties."""

from lastro.ai.anonymization import anonymize_batch, load_preservation_lists
from lastro.ai.contracts import NameProtectionLevel


def test_ia07_c1_descricoes_bancarias_legiveis():
    descriptions = (
        "TARIFA MENSALIDADE PACOTE SERVICOS",
        "APLICACAO CONTAMAX",
        "PAGAMENTO DARF EM CANAIS",
        'Compra no débito: "LOJA EXEMPLO SP"',
        "TARIFA AVULSA ENVIO PIX",
        "RESGATE CONTAMAX AUTOMATICO",
        "DEP DINHEIRO ATM",
        "TRANSF VALOR P/ CONTA DIF TITULAR",
    )

    assert anonymize_batch(descriptions, (), NameProtectionLevel.STRICT) == [
        *descriptions[:3],
        "Compra no débito: EMPRESA_001",
        *descriptions[4:7],
        "TRANSF PESSOA_001 P/ CONTA DIF PESSOA_002",
    ]


def test_ia07_c2_nomes_inteiros():
    descriptions = (
        "TED RECEBIDA MARCOS NO TESTE",
        "PIX RECEBIDO JOAO CAIXA FICTICIO",
        "TED RECEBIDA MARCOS NA DEMONSTRACAO",
        "TED RECEBIDA MARCOS EM DEMONSTRACAO",
    )

    assert anonymize_batch(descriptions, (), NameProtectionLevel.STRICT) == [
        "TED RECEBIDA PESSOA_001",
        "PIX RECEBIDO PESSOA_002",
        "TED RECEBIDA PESSOA_003",
        "TED RECEBIDA PESSOA_004",
    ]


def test_ia07_c3_protegidos_continuam():
    synthetic_number = "0" * 8
    descriptions = (
        "PIX RECEBIDO MARIA EXEMPLO DA SILVA",
        f'Pix enviado: "Cp :{synthetic_number}-JOAO EXEMPLO"',
        "DEP DINHEIRO ATM AG 0000 CONTA 00000-0",
    )

    person, transfer, deposit = anonymize_batch(descriptions, (), NameProtectionLevel.STRICT)

    assert person == "PIX RECEBIDO PESSOA_001"
    assert transfer.startswith("Pix enviado:")
    assert "PESSOA_" in transfer
    assert "JOAO" not in transfer
    assert "EXEMPLO" not in transfer
    assert synthetic_number not in transfer
    assert "[AGENCIA]" in deposit
    assert "[CONTA]" in deposit
    assert "0000" not in deposit


def test_ia07_c5_yaml_le_conectores_certos():
    connectors = load_preservation_lists().connectors

    assert {"NO", "NA", "EM"} <= connectors
    assert "FALSE" not in connectors
