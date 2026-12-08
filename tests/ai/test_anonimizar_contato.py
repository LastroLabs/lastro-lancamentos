"""IA-03: anonymization of phone numbers, e-mails and Pix keys before calling the AI.

Each test covers a criterion in `features/IA-03.json` (c1 to c6) plus the edge-case guards
agreed in `planos/IA-03/plan.md` (D1 to D5) and `RF-SEG-03/A2` (specific marker wins over
`[CHAVE_PIX]`, which is reserved for random EVP/UUID keys).

No real data: CPF, CNPJ and UUIDs are generated at run time; phone numbers and e-mails use
explicitly synthetic values (`90000-0000`, `3000-0000`, `@exemplo.com`; SECURITY.md §3).
"""

import dataclasses
import json
import random
import re
import string
import uuid

import pytest

from lastro.ai.contracts import CandidateAccount, ClientDescription
from lastro.ai.service import anonymize, suggest_accounts

LEVEL_VARIABLE = "NAME_PROTECTION_LEVEL"

PERSON = r"PESSOA_\d{3}"
COMPANY = r"EMPRESA_\d{3}"
ALL_MARKERS = (
    "[CPF]",
    "[CNPJ]",
    "[AGENCIA]",
    "[CONTA]",
    "[TELEFONE]",
    "[EMAIL]",
    "[CHAVE_PIX]",
)
PIX_KEY_MARKERS = re.compile(r"\[(?:CPF|CNPJ|TELEFONE|EMAIL|CHAVE_PIX)\]")

_CNPJ_WEIGHTS_1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_CNPJ_WEIGHTS_2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


# ---------------------------------------------------------------------------
# Helpers (synthetic data generated at run time and fake LLM client)
# ---------------------------------------------------------------------------


def _mod11_digit(values, weights):
    remainder = sum(v * w for v, w in zip(values, weights, strict=True)) % 11
    return 0 if remainder < 2 else 11 - remainder


def _cpf(rng, *, valid_check_digits=True):
    """Generate a synthetic 11-digit CPF at run time."""
    base = [rng.randrange(10) for _ in range(9)]
    first = _mod11_digit(base, range(10, 1, -1))
    second = _mod11_digit([*base, first], range(11, 1, -1))
    if not valid_check_digits:
        second = (second + 1) % 10
    return "".join(map(str, [*base, first, second]))


def _cnpj(rng, *, valid_check_digits=True):
    """Generate a synthetic 14-digit CNPJ at run time."""
    base = [rng.choice(string.digits) for _ in range(12)]
    values = [ord(c) - 48 for c in base]
    first = _mod11_digit(values, _CNPJ_WEIGHTS_1)
    second = _mod11_digit([*values, first], _CNPJ_WEIGHTS_2)
    if not valid_check_digits:
        second = (second + 1) % 10
    return "".join(base) + f"{first}{second}"


def _mask_cpf(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def _mask_cnpj(cnpj):
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def _assert_no_digit_sequences(output, raw_value):
    """No original digit block (2+ digits) or full digits of `raw_value` remain in `output`."""
    digits_only = re.sub(r"\D", "", raw_value)
    assert digits_only not in output
    for block in re.findall(r"\d{2,}", raw_value):
        assert block not in output


def _assert_uuid_gone(output, key):
    """Neither the UUID nor any of its 5 hyphen-separated segments remains in `output`."""
    lowered = output.lower()
    assert key.lower() not in lowered
    for segment in key.lower().split("-"):
        assert segment not in lowered


class FakeLLMClient:
    """Records every request sent by `suggest_accounts`; no network, no provider SDK."""

    def __init__(self):
        self.requests = []

    def suggest(self, request):
        self.requests.append(request)
        return [None] * len(request.entries)


def _serialized(request):
    return json.dumps(dataclasses.asdict(request), ensure_ascii=False)


@pytest.fixture
def rng():
    return random.Random(20261203)


@pytest.fixture(autouse=True)
def default_configuration(monkeypatch):
    """Every test starts without `NAME_PROTECTION_LEVEL`, so the default (`estrito`) applies."""
    monkeypatch.delenv(LEVEL_VARIABLE, raising=False)


# ---------------------------------------------------------------------------
# c1: phone numbers (fixed or mobile, with phone shape) become [TELEFONE]
# ---------------------------------------------------------------------------


def test_telefone_vira_marcador():
    cases = [
        ("PIX ENVIADO (11) 90000-0000", "PIX ENVIADO [TELEFONE]", "(11) 90000-0000"),
        (
            "RECARGA CELULAR +55 11 90000-0000",
            "RECARGA CELULAR [TELEFONE]",
            "+55 11 90000-0000",
        ),
        ("PAGTO +55 (11) 3000-0000", "PAGTO [TELEFONE]", "+55 (11) 3000-0000"),
        ("TED (11) 3000-0000", "TED [TELEFONE]", "(11) 3000-0000"),
        ("PIX ENVIADO 90000-0000", "PIX ENVIADO [TELEFONE]", "90000-0000"),
        ("PAGTO 3000-0000", "PAGTO [TELEFONE]", "3000-0000"),
    ]

    outputs = anonymize([description for description, _, _ in cases])

    for output, (_, expected, phone) in zip(outputs, cases, strict=True):
        assert output == expected
        _assert_no_digit_sequences(output, phone)


# ---------------------------------------------------------------------------
# c2: e-mails become [EMAIL] without passing through name pseudonymization
# ---------------------------------------------------------------------------


def test_email_vira_marcador_sem_pseudonimo():
    cases = [
        (
            "PIX ENVIADO exemplo.teste@exemplo.com",
            "PIX ENVIADO [EMAIL]",
            ("exemplo", "teste", "com", "@"),
        ),
        (
            "PIX RECEBIDO Fulano_Teste+loja@exemplo.com.br",
            "PIX RECEBIDO [EMAIL]",
            ("fulano", "teste", "loja", "exemplo", "com", "br", "@"),
        ),
    ]

    outputs = anonymize([description for description, _, _ in cases])

    for output, (_, expected, forbidden_parts) in zip(outputs, cases, strict=True):
        assert output == expected
        assert "PESSOA_" not in output
        assert "EMPRESA_" not in output
        for part in forbidden_parts:
            assert part not in output.lower()


# ---------------------------------------------------------------------------
# c3: random Pix keys (EVP / UUID, lowercase or uppercase) become [CHAVE_PIX]
# ---------------------------------------------------------------------------


def test_chave_pix_aleatoria_vira_marcador():
    key = str(uuid.uuid4())
    descriptions = [
        f"PIX ENVIADO CHAVE {key.lower()}",
        f"PIX ENVIADO CHAVE {key.upper()}",
    ]

    outputs = anonymize(descriptions)

    assert outputs == [
        "PIX ENVIADO CHAVE [CHAVE_PIX]",
        "PIX ENVIADO CHAVE [CHAVE_PIX]",
    ]
    for output in outputs:
        _assert_uuid_gone(output, key)
        assert "PESSOA_" not in output
        assert "EMPRESA_" not in output


# ---------------------------------------------------------------------------
# c4: Pix keys that are CPF, CNPJ, phone or e-mail never leak (RF-SEG-03/A2)
# ---------------------------------------------------------------------------


def test_chave_pix_documento_ou_contato_nunca_sai_em_claro(rng):
    """RF-SEG-03/A2 (plan §5): specific markers win; `[CHAVE_PIX]` is only for EVP/UUID."""
    cpf = _cpf(rng)
    cpf_masked = _mask_cpf(_cpf(rng))
    cnpj = _cnpj(rng)
    cnpj_masked = _mask_cnpj(_cnpj(rng))
    phone = "(11) 90000-0000"
    email = "exemplo@exemplo.com"

    cases = [
        (f"PIX CHAVE {cpf}", "PIX CHAVE [CPF]", cpf),
        (f"PIX CHAVE {cpf_masked}", "PIX CHAVE [CPF]", cpf_masked),
        (f"PIX CHAVE {cnpj}", "PIX CHAVE [CNPJ]", cnpj),
        (f"PIX CHAVE {cnpj_masked}", "PIX CHAVE [CNPJ]", cnpj_masked),
        (f"PIX CHAVE {phone}", "PIX CHAVE [TELEFONE]", phone),
        (f"PIX CHAVE {email}", "PIX CHAVE [EMAIL]", email),
    ]

    outputs = anonymize([description for description, _, _ in cases])

    for output, (_, expected, secret) in zip(outputs, cases, strict=True):
        assert output == expected
        assert output.startswith("PIX CHAVE ")
        assert len(PIX_KEY_MARKERS.findall(output)) == 1
        assert "[CHAVE_PIX]" not in output
        assert secret not in output
        bare = re.sub(r"[^0-9A-Za-z]", "", secret)
        assert bare.lower() not in output.lower()


# ---------------------------------------------------------------------------
# c5: amounts, dates, times and transaction codes stay intact
# ---------------------------------------------------------------------------


def test_valores_datas_e_codigos_preservados():
    """c5: amounts, dates, times and codes stay intact, alone or next to a phone number."""
    descriptions = [
        "COMPRA CARTAO R$ 1.234,56",
        "IOF 15/10/2026 14:30",
        "DOC 123456",
        "DOC 900000000",
        "BOLETO 05/11",
        "TARIFA 19,50",
    ]

    outputs = anonymize(descriptions)

    assert outputs == descriptions
    for output in outputs:
        for marker in ALL_MARKERS:
            assert marker not in output

    # Non-vacuity guard: when a phone appears alongside amounts, dates, times or codes,
    # only the phone becomes `[TELEFONE]` while the non-personal data stays intact.
    mixed_cases = [
        (
            "PIX ENVIADO 15/10/2026 14:30 R$ 1.234,56 (11) 90000-0000",
            "PIX ENVIADO 15/10/2026 14:30 R$ 1.234,56 [TELEFONE]",
        ),
        (
            "DOC 900000000 05/11 TARIFA 19,50 90000-0000",
            "DOC 900000000 05/11 TARIFA 19,50 [TELEFONE]",
        ),
    ]
    mixed_outputs = anonymize([description for description, _ in mixed_cases])
    for output, (_, expected) in zip(mixed_outputs, mixed_cases, strict=True):
        assert output == expected


# ---------------------------------------------------------------------------
# c6: request sent to the AI service carries no phone, e-mail or Pix key
# ---------------------------------------------------------------------------


def test_requisicao_a_ia_sem_contato_nem_chave():
    phone = "(11) 90000-0000"
    email = "exemplo.teste@exemplo.com"
    pix_key = str(uuid.uuid4())
    items = [
        ClientDescription(
            firm_id="ESC-1",
            client_id="EMP-1",
            description=f"PIX ENVIADO {phone}",
            amount_cents=-15000,
        ),
        ClientDescription(
            firm_id="ESC-1",
            client_id="EMP-1",
            description=f"PIX ENVIADO {email}",
            amount_cents=-25000,
        ),
        ClientDescription(
            firm_id="ESC-1",
            client_id="EMP-1",
            description=f"PIX ENVIADO CHAVE {pix_key}",
            amount_cents=-35000,
        ),
    ]
    accounts = (CandidateAccount(code="4.1.01", name="Despesas bancarias"),)

    fake = FakeLLMClient()
    suggest_accounts(
        items,
        llm_client=fake,
        accounts_by_client={("ESC-1", "EMP-1"): accounts},
    )

    assert len(fake.requests) == 1
    (request,) = fake.requests
    payload = _serialized(request)

    assert [entry.description for entry in request.entries] == [
        "PIX ENVIADO [TELEFONE]",
        "PIX ENVIADO [EMAIL]",
        "PIX ENVIADO CHAVE [CHAVE_PIX]",
    ]
    assert "[TELEFONE]" in payload
    assert "[EMAIL]" in payload
    assert "[CHAVE_PIX]" in payload

    assert phone not in payload
    assert "90000" not in payload
    assert "0000" not in payload
    assert email not in payload
    assert "exemplo.teste" not in payload.lower()
    assert "exemplo.com" not in payload.lower()
    assert "@" not in payload
    _assert_uuid_gone(payload, pix_key)


# ---------------------------------------------------------------------------
# Extras from planos/IA-03/plan.md (D1 to D5)
# ---------------------------------------------------------------------------


def test_contato_e_chave_removidos_em_todos_os_niveis(monkeypatch):
    """D1: phone, e-mail and EVP are removed in `pessoas_protegidas` and `desligado` too."""
    pix_key = str(uuid.uuid4())

    monkeypatch.setenv(LEVEL_VARIABLE, "pessoas_protegidas")
    protected = anonymize(
        [
            "PIX ENVIADO FARMACIA TESTE (11) 90000-0000",
            "PIX RECEBIDO PADARIA TESTE exemplo.teste@exemplo.com",
            f"PIX ENVIADO CHAVE {pix_key} MARIA TESTE SOUZA",
        ]
    )
    assert re.fullmatch(
        rf"PIX ENVIADO FARMACIA {COMPANY} \[TELEFONE\]", protected[0]
    ), protected[0]
    assert re.fullmatch(rf"PIX RECEBIDO PADARIA {COMPANY} \[EMAIL\]", protected[1]), (
        protected[1]
    )
    assert re.fullmatch(rf"PIX ENVIADO CHAVE \[CHAVE_PIX\] {PERSON}", protected[2]), (
        protected[2]
    )

    monkeypatch.setenv(LEVEL_VARIABLE, "desligado")
    off = anonymize(
        [
            "PIX MARIA TESTE SOUZA (11) 90000-0000",
            "PIX MARIA TESTE SOUZA exemplo.teste@exemplo.com",
            f"PIX MARIA TESTE SOUZA {pix_key}",
        ]
    )
    assert off == [
        "PIX MARIA TESTE SOUZA [TELEFONE]",
        "PIX MARIA TESTE SOUZA [EMAIL]",
        "PIX MARIA TESTE SOUZA [CHAVE_PIX]",
    ]


def test_telefone_formatos_e164_e_ddd_com_parenteses():
    """D2 and D3: E.164 `+55`, `+55` followed by 11 digits, and parenthesized DDD variants."""
    cases = [
        ("PIX CHAVE +5511900000000", "PIX CHAVE [TELEFONE]", "+5511900000000"),
        ("PAGTO +551130000000", "PAGTO [TELEFONE]", "+551130000000"),
        ("PIX ENVIADO +55 11900000000", "PIX ENVIADO [TELEFONE]", "+55 11900000000"),
        ("PIX ENVIADO (011) 90000-0000", "PIX ENVIADO [TELEFONE]", "(011) 90000-0000"),
        ("TED (11) 900000000", "TED [TELEFONE]", "(11) 900000000"),
        ("TED (11) 30000000", "TED [TELEFONE]", "(11) 30000000"),
    ]

    outputs = anonymize([description for description, _, _ in cases])

    for output, (_, expected, phone) in zip(outputs, cases, strict=True):
        assert output == expected
        _assert_no_digit_sequences(output, phone)


def test_colisoes_uuid_e_email_com_cpf_e_telefone(rng):
    """D2 and D4: replacement order prevents UUID/e-mail from being cut by phone or CPF."""
    # Blocks `4372-1234` and `1234-5678` mimic `0000-0000`; last blocks have 11 digits (invalid CPF).
    uuid_with_phone_and_cpf = "12345678-1234-4372-1234-a12345678901"
    uuid_with_zeros = "00000000-1234-5678-9012-f00000000000"
    cpf = _cpf(rng)
    pix_key = str(uuid.uuid4())

    cases = [
        (
            f"PIX ENVIADO CHAVE {uuid_with_phone_and_cpf}",
            "PIX ENVIADO CHAVE [CHAVE_PIX]",
        ),
        (f"PIX ENVIADO CHAVE {uuid_with_zeros}", "PIX ENVIADO CHAVE [CHAVE_PIX]"),
        (f"PIX ENVIADO {cpf}@exemplo.com", "PIX ENVIADO [EMAIL]"),
        (f"PIX ENVIADO {pix_key}@exemplo.com", "PIX ENVIADO [EMAIL]"),
        ("PIX ENVIADO exemplo.teste@exemplo.com.", "PIX ENVIADO [EMAIL]."),
        ("PIX ENVIADO exemplo.teste@exemplo.com, PAGTO", "PIX ENVIADO [EMAIL], PAGTO"),
    ]

    outputs = anonymize([description for description, _ in cases])

    for output, (_, expected) in zip(outputs, cases, strict=True):
        assert output == expected


def test_onze_digitos_soltos_e_fronteiras_de_hifen(rng):
    """D2 and D3: bare 11 digits stay `[CPF]`, hyphenated boundaries stay intact, phones match."""
    cpf = _cpf(rng)
    descriptions = [
        "PIX ENVIADO 11900000000",
        "PIX ENVIADO +55 11900000000",
        f"PIX ENVIADO {cpf}",
        "BOLETO 12345-678",
        "DOC 12-90000-0000",
        "DOC 90000-0000-1",
        "DOC 90000-0000",
    ]

    outputs = anonymize(descriptions)

    assert outputs == [
        "PIX ENVIADO [CPF]",
        "PIX ENVIADO [TELEFONE]",
        "PIX ENVIADO [CPF]",
        "BOLETO 12345-678",
        "DOC 12-90000-0000",
        "DOC 90000-0000-1",
        "DOC [TELEFONE]",
    ]


def test_nome_de_conta_no_gateway_sem_contato_nem_chave():
    """D1 and D5: `gateway.anonymize_accounts()` removes phone, e-mail and EVP from account names."""
    phone = "(11) 90000-0000"
    email = "financeiro@exemplo.com"
    pix_key = str(uuid.uuid4())
    accounts = (
        CandidateAccount(code="4.1.01", name="Despesas bancarias"),
        CandidateAccount(code="4.1.02", name=f"Reembolso telefone {phone}"),
        CandidateAccount(code="4.1.03", name=f"Fornecedor {email}"),
        CandidateAccount(code="4.1.04", name=f"Chave Pix {pix_key}"),
    )

    fake = FakeLLMClient()
    suggest_accounts(
        [
            ClientDescription(
                firm_id="ESC-1",
                client_id="EMP-1",
                description="TARIFA PACOTE SERVICOS",
                amount_cents=-4590,
            )
        ],
        llm_client=fake,
        accounts_by_client={("ESC-1", "EMP-1"): accounts},
    )

    assert len(fake.requests) == 1
    (request,) = fake.requests
    sent = {account.code: account.name for account in request.accounts}
    assert list(sent) == ["4.1.01", "4.1.02", "4.1.03", "4.1.04"]
    assert sent["4.1.01"] == "Despesas bancarias"
    assert sent["4.1.02"] == "Reembolso telefone [TELEFONE]"
    assert sent["4.1.03"] == "Fornecedor [EMAIL]"
    assert sent["4.1.04"] == "Chave Pix [CHAVE_PIX]"

    payload = _serialized(request)
    assert phone not in payload
    assert "90000" not in payload
    assert email not in payload
    assert "@" not in payload
    _assert_uuid_gone(payload, pix_key)
