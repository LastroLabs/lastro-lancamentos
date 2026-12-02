"""Tests of IA-05: the real adapter of the `LLMClient` port (OpenAI-compatible HTTP API).

Every client uses `httpx.MockTransport`: no test touches the network (SECURITY.md §5, R10).
The waiting function is a fake that records the seconds. Data is invented here or comes
from `synthetic_fixtures_dir` (HAR-03). CPF and CNPJ below have an invalid check digit.

The test key lives only in `TEST_KEY` and is passed as `SecretStr(TEST_KEY)`: an assignment
with the key in quotes is flagged by `hx check-clean` (plan IA-05, §4, divergence b).

Names fixed by `features/IA-05.json` and `planos/IA-05/plan.md` (D2 to D10). The production
modules are imported inside each test, so each test fails on its own while they do not exist.
"""

import importlib
import json
import logging

import httpx
import pytest

TEST_KEY = "chave-de-teste-ia05"
BASE_URL = "https://ia.exemplo.invalid/v1"
MODEL = "modelo-teste"
TEST_DATABASE_URL = "postgresql+psycopg://x:y@localhost/z"
LLM_VARIABLES = (
    "LASTRO_LLM_BASE_URL",
    "LASTRO_LLM_MODEL",
    "LASTRO_LLM_API_KEY",
    "LASTRO_LLM_TIMEOUT",
    "LASTRO_LLM_CACHE_DIR",
)
SYSTEM_START = "Você classifica movimentações bancárias de uma empresa brasileira"
TRANSITORY_SENTENCE = (
    "Nunca escolha a conta transitória; se nenhuma outra servir, responda null."
)
NULL_SENTENCE = "Responder null é normal e esperado: escolher a conta errada é pior que não responder."
SECRET_DESCRIPTION = "DESCRICAO INVENTADA DO TESTE"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _contracts():
    return importlib.import_module("lastro.ai.contracts")


def _prompt():
    return importlib.import_module("lastro.ai.prompt")


def _provider():
    return importlib.import_module("lastro.ai.provider")


def _secret(value):
    return importlib.import_module("pydantic").SecretStr(value)


def _request(entries, accounts):
    contracts = _contracts()
    return contracts.LLMRequest(
        entries=tuple(
            contracts.RequestEntry(description=description, amount_cents=amount)
            for description, amount in entries
        ),
        accounts=tuple(
            contracts.CandidateAccount(code=code, name=name) for code, name in accounts
        ),
    )


def _three_entries_request():
    return _request(
        [
            (f"{SECRET_DESCRIPTION} 1", -61163),
            (f"{SECRET_DESCRIPTION} 2", -48626),
            (f"{SECRET_DESCRIPTION} 3", 150000),
        ],
        [
            ("4103", "Energia e água"),
            ("2101", "Fornecedores a pagar"),
            ("4101", "Despesas bancárias"),
        ],
    )


def _completion(content, status_code=200, headers=None):
    return httpx.Response(
        status_code,
        headers=headers,
        json={
            "choices": [
                {"index": 0, "message": {"role": "assistant", "content": content}}
            ]
        },
    )


class FakeProvider:
    """Plays the given outcomes in order (a response or an exception) and records requests."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        outcome = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(outcome, type) and issubclass(outcome, Exception):
            raise outcome("falha inventada do teste", request=request)
        return outcome

    def bodies(self):
        return [json.loads(request.content) for request in self.requests]


class FakeSleep:
    def __init__(self):
        self.seconds = []

    def __call__(self, seconds):
        self.seconds.append(seconds)


def _client(fake, *, sleep=None, cache_dir=None, model=MODEL):
    return _provider().OpenAICompatibleClient(
        base_url=BASE_URL,
        api_key=_secret(TEST_KEY),
        model=model,
        timeout_seconds=15,
        transport=httpx.MockTransport(fake),
        cache_dir=cache_dir,
        sleep=sleep or FakeSleep(),
    )


def _lastro_messages(caplog):
    return [
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("lastro")
    ]


# ---------------------------------------------------------------------------
# c1
# ---------------------------------------------------------------------------


def test_ia05_sem_chave_ia_desligada_e_api_sobe(monkeypatch):
    for variable in (*LLM_VARIABLES, "NAME_PROTECTION_LEVEL"):
        monkeypatch.delenv(variable, raising=False)
    config = importlib.import_module("lastro.core.config")
    service = importlib.import_module("lastro.ai.service")
    app_module = importlib.import_module("lastro.api.app")

    settings = config.Settings(database_url=TEST_DATABASE_URL)
    assert service.build_llm_client(settings) is None

    app = app_module.create_app(settings)
    assert app.state.llm_client is None

    monkeypatch.setenv("LASTRO_LLM_TIMEOUT", "0")
    with pytest.raises(importlib.import_module("pydantic").ValidationError):
        config.Settings(database_url=TEST_DATABASE_URL)


# ---------------------------------------------------------------------------
# c2
# ---------------------------------------------------------------------------


def _analytic_accounts(synthetic_fixtures_dir, client_id):
    cadastro = json.loads(
        (synthetic_fixtures_dir / "cadastro.json").read_text(encoding="utf-8")
    )
    client = next(
        item
        for firm in cadastro["escritorios"]
        for item in firm["clientes"]
        if item["id"] == client_id
    )
    return [
        (account["classificacao"], account["nome"])
        for account in client["plano"]
        if account["tipo"] == "A"
    ]


def test_ia05_corpo_so_com_pedido_anonimizado_no_prompt_v1(
    synthetic_fixtures_dir, monkeypatch
):
    monkeypatch.delenv("NAME_PROTECTION_LEVEL", raising=False)
    contracts = _contracts()
    service = importlib.import_module("lastro.ai.service")
    accounts = _analytic_accounts(synthetic_fixtures_dir, "EMP-1")
    assert len(accounts) == 13

    firm_id, client_id = "ESC-INVENTADO-77", "CLI-INVENTADO-88"
    descriptions = [
        ("TARIFA PACOTE SERVICOS", -61163),
        ("PIX RECEBIDO CPF 123.456.789-00", 25000),
        ("TED ENVIADA CNPJ 12.345.678/0001-00 AG 4321 CC 87654-3", -90000),
    ]
    items = [
        contracts.ClientDescription(
            firm_id=firm_id, client_id=client_id, description=text, amount_cents=amount
        )
        for text, amount in descriptions
    ]
    fake = FakeProvider(_completion('{"respostas": ["4101", null, null]}'))

    answers = service.suggest_accounts(
        items,
        llm_client=_client(fake),
        accounts_by_client={
            (firm_id, client_id): [
                contracts.CandidateAccount(code=c, name=n) for c, n in accounts
            ]
        },
    )

    assert answers == ["4101", None, None]
    assert len(fake.requests) == 1
    request = fake.requests[0]
    assert request.method == "POST"
    assert str(request.url) == f"{BASE_URL}/chat/completions"
    assert request.headers["Authorization"] == f"Bearer {TEST_KEY}"

    body = json.loads(request.content)
    assert body["model"] == MODEL
    assert body["temperature"] == 0
    system, user = body["messages"]
    assert system["role"] == "system"
    assert system["content"].startswith(SYSTEM_START)
    assert "exatamente 3 itens" in system["content"]
    assert user["role"] == "user"
    assert "Contas:" in user["content"] and "Movimentações:" in user["content"]
    for code, name in accounts:
        assert f"{code} | {name}" in user["content"]
    assert "1 | -611,63 | TARIFA PACOTE SERVICOS" in user["content"]
    assert "2 | 250,00 | " in user["content"]
    assert "3 | -900,00 | " in user["content"]

    raw = request.content.decode("utf-8")
    for forbidden in (
        "firm_id",
        "client_id",
        firm_id,
        client_id,
        "123.456.789-00",
        "12345678900",
        "12.345.678/0001-00",
        "12345678000100",
        "4321",
        "87654",
    ):
        assert forbidden not in raw, f"{forbidden!r} reached the provider"


# ---------------------------------------------------------------------------
# c3
# ---------------------------------------------------------------------------


def test_ia05_le_resposta_em_varios_formatos():
    contents = [
        '{"respostas":["4103",null,"2101"]}',
        '["4103",null,"2101"]',
        '```json\n{"respostas":["4103",null,"2101"]}\n```',
        '{"respostas":["4103","nao sei","2101"]}',
    ]
    for content in contents:
        assert _prompt().parse_answers(content, 3) == ["4103", None, "2101"], content
        fake = FakeProvider(_completion(content))
        assert _client(fake).suggest(_three_entries_request()) == [
            "4103",
            None,
            "2101",
        ], content


# ---------------------------------------------------------------------------
# c4
# ---------------------------------------------------------------------------


def test_ia05_falha_vira_nao_sei_depois_de_nova_tentativa(caplog):
    caplog.set_level(logging.DEBUG)
    sleep = FakeSleep()
    fake = FakeProvider(httpx.ReadTimeout, httpx.ReadTimeout)

    assert _client(fake, sleep=sleep).suggest(_three_entries_request()) == [
        None,
        None,
        None,
    ]
    assert len(fake.requests) == 2
    assert sleep.seconds == [2]
    assert _lastro_messages(caplog) == ["ia: falha TimeoutException em 3 entradas"]

    sleep = FakeSleep()
    fake = FakeProvider(
        httpx.Response(500, json={"error": "falha inventada"}),
        _completion('{"respostas":["4103",null,"2101"]}'),
    )
    assert _client(fake, sleep=sleep).suggest(_three_entries_request()) == [
        "4103",
        None,
        "2101",
    ]
    assert len(fake.requests) == 2
    assert sleep.seconds == [2]


# ---------------------------------------------------------------------------
# c5
# ---------------------------------------------------------------------------


def test_ia05_resposta_malformada_recusada():
    error = _contracts().InvalidLLMResponseError
    for content in ("Não sei responder", '{"respostas":["4103","2101"]}'):
        fake = FakeProvider(_completion(content))
        with pytest.raises(error) as raised:
            _client(fake).suggest(_three_entries_request())
        assert SECRET_DESCRIPTION not in str(raised.value), content


# ---------------------------------------------------------------------------
# c6
# ---------------------------------------------------------------------------


def test_ia05_cache_guarda_so_codigos(tmp_path, monkeypatch):
    request = _three_entries_request()
    fake = FakeProvider(_completion('{"respostas":["4103",null,"2101"]}'))

    first = _client(fake, cache_dir=tmp_path).suggest(request)
    second = _client(fake, cache_dir=tmp_path).suggest(request)
    assert first == second == ["4103", None, "2101"]
    assert len(fake.requests) == 1

    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert json.loads(text) == {"respostas": ["4103", None, "2101"]}
    for name in (SECRET_DESCRIPTION, "Energia", "Fornecedores", "Despesas"):
        assert name not in text

    _client(fake, cache_dir=tmp_path, model="outro-modelo").suggest(request)
    assert len(fake.requests) == 2

    monkeypatch.setattr(_prompt(), "PROMPT_VERSION", "v-teste")
    monkeypatch.setattr(_provider(), "PROMPT_VERSION", "v-teste", raising=False)
    _client(fake, cache_dir=tmp_path).suggest(request)
    assert len(fake.requests) == 3


# ---------------------------------------------------------------------------
# c7
# ---------------------------------------------------------------------------


def test_ia05_chave_nunca_aparece(caplog):
    caplog.set_level(logging.DEBUG)

    fake = FakeProvider(
        httpx.Response(401, json={"error": {"message": "chave recusada"}})
    )
    client = _client(fake)
    assert client.suggest(_three_entries_request()) == [None, None, None]
    assert len(fake.requests) == 1

    fake = FakeProvider(_completion("Não sei responder"))
    with pytest.raises(_contracts().InvalidLLMResponseError) as raised:
        _client(fake).suggest(_three_entries_request())

    settings = importlib.import_module("lastro.core.config").Settings(
        database_url=TEST_DATABASE_URL, llm_api_key=_secret(TEST_KEY)
    )
    for place, text in (
        ("log", caplog.text),
        ("exception", str(raised.value)),
        ("repr(client)", repr(client)),
        ("repr(settings)", repr(settings)),
    ):
        assert TEST_KEY not in text, f"the key shows up in {place}"


# ---------------------------------------------------------------------------
# c9
# ---------------------------------------------------------------------------


def test_ia05_resposta_na_transitoria_vira_nao_sei():
    request = _request(
        [(f"{SECRET_DESCRIPTION} 1", 25000), (f"{SECRET_DESCRIPTION} 2", -4590)],
        [("4101", "Despesas bancárias"), ("9999", "Transitória")],
    )
    fake = FakeProvider(_completion('{"respostas":["9999","4101"]}'))

    assert _client(fake).suggest(request) == [None, "4101"]
    system, user = fake.bodies()[0]["messages"]
    assert "4101 | Despesas bancárias" in user["content"]
    assert "9999 | Transitória" in user["content"]
    assert TRANSITORY_SENTENCE in system["content"]


# ---------------------------------------------------------------------------
# c10
# ---------------------------------------------------------------------------


def test_ia05_429_respeita_retry_after():
    cases = [({"Retry-After": "7"}, [7]), ({"Retry-After": "600"}, [30]), ({}, [2])]
    for headers, expected_wait in cases:
        sleep = FakeSleep()
        fake = FakeProvider(
            httpx.Response(429, headers=headers, json={"error": "limite inventado"}),
            _completion('{"respostas":["4103",null,"2101"]}'),
        )
        answers = _client(fake, sleep=sleep).suggest(_three_entries_request())
        assert answers == ["4103", None, "2101"], headers
        assert len(fake.requests) == 2, headers
        assert sleep.seconds == expected_wait, headers


# ---------------------------------------------------------------------------
# c11
# ---------------------------------------------------------------------------


def test_ia05_json_no_meio_do_texto():
    error = _contracts().InvalidLLMResponseError
    surrounded = 'Segue: {"respostas":["4103",null,"2101"]} Fim.'
    loose_list = "Linha [1]: não sei"

    assert _prompt().parse_answers(surrounded, 3) == ["4103", None, "2101"]
    fake = FakeProvider(_completion(surrounded))
    assert _client(fake).suggest(_three_entries_request()) == ["4103", None, "2101"]

    with pytest.raises(error):
        _prompt().parse_answers(loose_list, 3)
    fake = FakeProvider(_completion(loose_list))
    with pytest.raises(error):
        _client(fake).suggest(_three_entries_request())


# ---------------------------------------------------------------------------
# c12
# ---------------------------------------------------------------------------


def test_ia05_prompt_diz_que_null_e_esperado():
    system, user = _prompt().build_messages(_three_entries_request())
    assert system["role"] == "system"
    assert NULL_SENTENCE in system["content"]
    assert user["role"] == "user"


# ---------------------------------------------------------------------------
# c13
# ---------------------------------------------------------------------------


def test_ia05_prompt_v2_diz_quando_responder():
    unidentified = (
        "Quando ela só mostrar que o dinheiro saiu ou entrou e com quem, "
        "sem essa indicação, responda null."
    )
    client_receipt = (
        "Recebimento que a descrição identifica como de cliente vai para a conta de clientes "
        "a receber, se ela estiver na lista."
    )
    system, _user = _prompt().build_messages(_three_entries_request())
    assert _prompt().PROMPT_VERSION == "v2"
    assert unidentified in system["content"]
    assert client_receipt in system["content"]
