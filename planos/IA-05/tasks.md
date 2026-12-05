# Tasks — IA-05 · Chamar o provedor de IA gratuito pela porta LLMClient, com prompt v1, nova tentativa, cache e medição

**Plan:** planos/IA-05/plan.md · **Ficha:** features/IA-05.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)
**Prazo:** PR mergeado antes das 12h de 02/12 (medição D1 e início da INT-01).

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c12
- **Regra de negócio (em linguagem simples):** a IA é um serviço externo que pode faltar, demorar ou responder torto. O sistema nunca cai por causa dela, nunca manda dado identificável nem a chave para fora, e não paga duas vezes pela mesma pergunta.
- **Critérios de aceite:**
  - [ ] `tests/ai/test_ai_provider_adapter.py` com os 11 nomes da `verificacao` (c1 a c7 e c9 a c12) e `tests/ai/test_ai_medir.py::test_ia05_medicao_por_familia_com_transporte_falso` (c8)
  - [ ] Nenhum teste chama a rede: todo cliente usa `httpx.MockTransport`; o `sleep` é uma função falsa que grava os segundos
  - [ ] Chave numa constante `CHAVE_IA05 = "chave-de-teste-ia05"` e passada como `SecretStr(CHAVE_IA05)`; nunca `api_key="..."` nem `VAR=valor` com a chave (o `check-clean` acusa; plan §4)
  - [ ] c1: `monkeypatch.delenv` das 5 variáveis `LASTRO_LLM_*`; `Settings(database_url="postgresql+psycopg://x:y@localhost/z")`; `create_app` sem banco; `llm_timeout=0` → `ValidationError`
  - [ ] c2: pedido montado com `gateway.build_request` (3 entradas, 13 contas analíticas do cadastro); confere método, URL, `Authorization`, `model`, `temperature == 0`, as duas mensagens e a ausência de `firm_id`, `client_id`, CPF, CNPJ, agência e conta no corpo
  - [ ] c3: os 4 formatos pelo `parse_answers` e pelo transporte
  - [ ] c4: dois `httpx.ReadTimeout` → `[None]*3`, 2 chamadas, `sleep == [2]`, `caplog` com só `ia: falha TimeoutException em 3 entradas`; 500 e 200 → resposta do 200, 2 chamadas
  - [ ] c5: `"Não sei responder"` e 2 itens para 3 → `InvalidLLMResponseError`, sem descrição na mensagem
  - [ ] c6: `cache_dir=tmp_path`; contador de chamadas; arquivo com só `{"respostas": [...]}`; outro modelo e outro `PROMPT_VERSION` (`monkeypatch.setattr`) chamam de novo
  - [ ] c7: 401 e resposta malformada (plan §5); `caplog.text`, `str(exc)`, `repr(cliente)`, `repr(settings)` sem a chave
  - [ ] c8: importa `tools/medir_ia.py` por `importlib` (como o `conftest` faz com o gerador); transporte falso responde **por posição**: o código do gabarito sem pontos nas 13 acertáveis e `null` nas 4 da transitória; relógio falso
  - [ ] c9: contas `4101` e `9999 | Transitória`, transporte falso com `["9999","4101"]` → `[None, '4101']`; as duas contas no corpo e a frase da transitória no prompt de sistema
  - [ ] c10: `Retry-After: 7` → `sleep == [7]`; `600` → `[30]`; sem o cabeçalho → `[2]`; 2 chamadas em cada
  - [ ] c11: JSON com texto em volta é lido; `Linha [1]: não sei` → `InvalidLLMResponseError`
  - [ ] c12: a frase do null está na mensagem de sistema
  - [ ] Todos falham hoje por falta de `lastro.ai.provider`, `lastro.ai.prompt`, `build_llm_client`, campos do `Settings` ou `tools/medir_ia.py`
- **Exemplos:** conteúdo ```` ```json\n{"respostas":["4103",null,"2101"]}\n``` ```` → `['4103', None, '2101']`; `RequestEntry("TARIFA PACOTE SERVICOS", -61163)` → linha `1 | -611,63 | TARIFA PACOTE SERVICOS`
- **Arquivos:** `tests/ai/test_ai_provider_adapter.py`, `tests/ai/test_ai_medir.py`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/ai/test_ai_provider_adapter.py tests/ai/test_ai_medir.py -q` mostra só falhas esperadas

## [ ] T2 · Configuração, dependência, ambiente e cache no contêiner
- **Critérios da ficha:** c1, c7
- **Regra de negócio (em linguagem simples):** a IA se liga só por variável de ambiente; sem chave, o sistema funciona com "não sei". Tempo de espera fora do limite impede a API de subir, para o erro aparecer na hora.
- **Critérios de aceite:**
  - [ ] `Settings` com `llm_base_url`, `llm_model`, `llm_api_key: SecretStr | None` (`repr=False`), `llm_timeout` (15, `ge=1`, `le=120`) e `llm_cache_dir`, pelas variáveis `LASTRO_LLM_*` do contexto §4.1; docstring atualizada
  - [ ] `.env.example` com as 5 variáveis vazias (o timeout com 15) e um comentário de uma linha cada; nenhuma linha `VAR=valor` com cara de chave
  - [ ] `.gitignore` com `.cache/`
  - [ ] `docker-compose.yml`, serviço `api`, `environment`: as 5 variáveis, com `${LASTRO_LLM_API_KEY:-}` (e igual para URL e modelo), `${LASTRO_LLM_TIMEOUT:-15}` e `${LASTRO_LLM_CACHE_DIR:-/app/.cache/llm}`; nenhuma chave escrita no arquivo; serviço `dev` sem mudança
  - [ ] `Dockerfile`, estágio `runtime`, antes de `USER lastro`: cria `/app/.cache/llm` com dono `lastro`
  - [ ] `docker-compose.yml`: volume nomeado `llm-cache` montado em `/app/.cache/llm` no `api` e declarado em `volumes` (D9)
  - [ ] `httpx>=0.28` sai do grupo `dev` e entra em `[project].dependencies`, com comentário `IA-05, plan D1`; `uv lock` **sem** `--upgrade`; `uv.lock` versionado
- **Exemplos:** `LASTRO_LLM_TIMEOUT=0` → `ValidationError`; `LASTRO_LLM_TIMEOUT=121` → `ValidationError`; sem variáveis → todos `None` e timeout 15
- **Arquivos:** `src/lastro/core/config.py`, `.env.example`, `.gitignore`, `docker-compose.yml`, `Dockerfile`, `pyproject.toml`, `uv.lock`
- **Reaproveitar:** padrão `validation_alias` e `repr=False` do `Settings` · **Não criar:** outro objeto de configuração
- **Fora do escopo:** outras variáveis do compose (INT-01)
- **Decisões relacionadas:** D1, D5, D9
- **Pronto quando:** `docker compose run --rm dev pytest tests/core/test_ambiente.py -q` passa ; `docker compose config` mostra as 5 variáveis no `api`; e, depois de `docker compose build api`, o comando `docker compose run --rm --no-deps api python -c "import pathlib; p = pathlib.Path('/app/.cache/llm/teste'); p.write_text('ok'); p.unlink()"` sai com 0 (o usuário `lastro` consegue gravar)

## [ ] T3 · Prompt v1 e leitura da resposta (`ai/prompt.py`)
- **Critérios da ficha:** c2, c3, c5, c9, c11, c12
- **Regra de negócio (em linguagem simples):** a IA recebe só a lista de contas do cliente e as movimentações numeradas, já anonimizadas, e devolve um código por linha ou "não sei". O texto do pedido tem versão: mudar o texto muda a versão e invalida o cache.
- **Critérios de aceite:**
  - [ ] `PROMPT_VERSION = "v1"` e o texto de sistema do contexto §4.2, com `N` trocado pelo número de entradas, mais a frase "Nunca escolha a conta transitória; se nenhuma outra servir, responda null." (D8) e "Responder null é normal e esperado: escolher a conta errada é pior que não responder." (D10); sem exemplos
  - [ ] `build_messages(request)` → `[sistema, usuário]`; usuário com `Contas:` (`4101 | Despesas bancárias`) e `Movimentações:` (`1 | -611,63 | …`), valor pelo D2
  - [ ] `parse_answers(text, expected)` pelo D3; a mensagem de erro nunca tem o texto recebido
- **Exemplos:** `800000` → `8000,00`; `-5` → `-0,05`; `[4103, "não sei", ""]` → `['4103', None, None]`; `"4.1.03"` → `'4103'`; `"Despesas"` → `None`; `"Não sei responder"` → `InvalidLLMResponseError(3, 0)`; `Segue: {"respostas":["4103",null,"2101"]} Fim.` → `['4103', None, '2101']`
- **Arquivos:** `src/lastro/ai/prompt.py`
- **Reaproveitar:** `InvalidLLMResponseError` · **Não criar:** outra validação contra a lista de contas (fica no `gateway.accept_answers`)
- **Fora do escopo:** escolher contas candidatas, filtrar analíticas (IA-04)
- **Decisões relacionadas:** D2, D3, D8, D10
- **Pronto quando:** `pytest tests/ai/test_ai_provider_adapter.py::test_ia05_le_resposta_em_varios_formatos -q` passa

## [ ] T4 · Adaptador HTTP com nova tentativa e cache (`ai/provider.py`)
- **Critérios da ficha:** c2, c4, c5, c6, c7, c9, c10
- **Regra de negócio (em linguagem simples):** uma falha passageira ganha uma segunda chance depois de 2 segundos; se falhar de novo, o lote inteiro vira "não sei" e o resto do sistema segue. Resposta torta é recusada (quem chama decide). A mesma pergunta ao mesmo modelo, com o mesmo prompt, é respondida do disco, que guarda só os códigos.
- **Critérios de aceite:**
  - [ ] `OpenAICompatibleClient(base_url, api_key, model, timeout_seconds, transport=None, cache_dir=None, sleep=time.sleep)`; implementa `LLMClient`
  - [ ] `POST {base_url sem / final}/chat/completions`, `Authorization: Bearer`, corpo `{model, temperature: 0, messages}`; lê `choices[0].message.content`
  - [ ] Depois do `parse_answers` e antes do cache, resposta com código de conta cujo `fold(nome)` contém `TRANSITORI` vira `None` (D8); a lista enviada não muda
  - [ ] Nova tentativa e log pelo D4, com `Retry-After` no 429 (teto de 30 s) e uma só tentativa extra; só um `warning` no fim; nada de descrição, nome de conta, corpo, URL ou chave em log
  - [ ] Cache pelo D6 (chave SHA-256 do contexto §4.3; `logger.info("ia: resposta do cache")` no acerto)
  - [ ] `__repr__` → `OpenAICompatibleClient(model=..., base_url=...)`, sem a chave
- **Exemplos:** 429 e depois 200 → resposta do 200, `sleep == [2]`; 401 → `[None]*n`, 1 chamada, sem `sleep`; `ConnectError` duas vezes → `[None]*n`; cache sem permissão de escrita → resposta devolvida e `ia: cache indisponível`
- **Arquivos:** `src/lastro/ai/provider.py`
- **Reaproveitar:** `prompt.build_messages`, `prompt.parse_answers`, `PROMPT_VERSION`, `anonymization.fold` · **Não criar:** SDK, cliente assíncrono, streaming
- **Fora do escopo:** tratar "não sei" e `ai_failed` na classificação (CLA-01)
- **Decisões relacionadas:** D1, D4, D6, D8
- **Pronto quando:** `pytest tests/ai/test_ai_provider_adapter.py -q -k "not sem_chave"` passa

## [ ] T5 · `build_llm_client` e `app.state.llm_client`
- **Critérios da ficha:** c1
- **Regra de negócio (em linguagem simples):** sem chave, endereço ou modelo, a IA fica desligada e a API sobe; quem classifica recebe `None` e responde "não sei".
- **Critérios de aceite:**
  - [ ] `build_llm_client(settings) -> LLMClient | None` em `ai/service.py`; ausente ou em branco → `None` e um `logger.info("ia: desligada, sem chave configurada")` (D5)
  - [ ] Senão `OpenAICompatibleClient` com o timeout e o `cache_dir` do `Settings`
  - [ ] `create_app` guarda `app.state.llm_client`: uma linha no `app.py`, e a docstring cita o atributo
- **Exemplos:** chave `"   "` → `None`; `base_url` com `/` final → normalizada no cliente
- **Arquivos:** `src/lastro/ai/service.py`, `src/lastro/api/app.py`
- **Reaproveitar:** `Settings` · **Não criar:** dependência FastAPI nova nem rota
- **Fora do escopo:** passar o cliente à classificação (INT-01)
- **Decisões relacionadas:** D5
- **Pronto quando:** `pytest tests/ai/test_ai_provider_adapter.py::test_ia05_sem_chave_ia_desligada_e_api_sobe -q` passa

## [ ] T6 · Script de medição (`tools/medir_ia.py`)
- **Critérios da ficha:** c8
- **Regra de negócio (em linguagem simples):** para escolher o modelo (D1), envia à IA só as linhas que a regra de palavra-chave não resolve e conta, por família de descrição, quantas a IA acertou e quantas respondeu "não sei" onde o certo é a transitória.
- **Critérios de aceite:**
  - [ ] `medir(gabarito, cadastro, llm_client, relogio) -> tuple[list[str], int]`; linha por família (descrição sem dígitos: enviadas, acertos, não sei) e o resumo `Enviadas 17 · Acertos 13/13 · Não sei nas linhas da transitória 4/4 · Tempo 3,2 s`
  - [ ] Contas analíticas do cliente do gabarito, código = `classificacao`; sócios do cadastro em `partners_by_client`; chama `suggest_accounts`
  - [ ] `main()` pelo D7 (`--gabarito`, `--cadastro`, `--env-file`); saída 2 sem cliente, 1 com resposta malformada; `--help` diz "só gabarito sintético"
  - [ ] `main()` desliga o cache (`settings.model_copy(update={"llm_cache_dir": None})`) e configura o log para os avisos `ia: falha` aparecerem na tela
  - [ ] Linha em `ARCHITECTURE.md` §2 (mapa de `tools/`)
- **Exemplos:** `PAGTO DARF IMPOSTOS 2` → fora (palavra-chave); `CARTAO` não casa com `TAR` (palavra inteira); `9999` numa linha de contraparte → o adaptador já devolve "não sei" (D8)
- **Arquivos:** `tools/medir_ia.py`, `ARCHITECTURE.md`
- **Reaproveitar:** `suggest_accounts`, `build_llm_client`, `CandidateAccount`, `ClientDescription` · **Não criar:** a função de palavra-chave da CLA-01
- **Fora do escopo:** rodar contra o provedor real no `hx verify`; registrar a D1 (feito à mão às 12h)
- **Decisões relacionadas:** D7, D8
- **Pronto quando:** `pytest tests/ai/test_ai_medir.py -q` passa

## [ ] T7 · Documentação do adaptador
- **Critérios da ficha:** — (contrato v0, R7)
- **Critérios de aceite:**
  - [ ] `docs/modulos/ai.md`, seção "Adaptador (IA-05)": variáveis, prompt v1 e regra de versão, nova tentativa, transitória vira "não sei" (e o limite de reconhecer pelo nome), cache (só códigos, onde fica, volume `llm-cache`, medição não usa), ensaio da demo pelo sistema (mesmo extrato, banco no mesmo estado), timeout de 30 s na demo, regra de escolha do modelo (D11), "sem chave, desligada", como rodar a medição
  - [ ] `ARCHITECTURE.md` §6: `ai → api (IA-05): build_llm_client`, `OpenAICompatibleClient`; consumidor INT-01
  - [ ] Nenhum exemplo com `VAR=valor` de chave nem prefixo `sk-`
- **Arquivos:** `docs/modulos/ai.md`, `ARCHITECTURE.md`
- **Fora do escopo:** `DECISIONS.md` (a D1 é registrada depois da medição)
- **Pronto quando:** `hx check-clean` sem achados nos dois arquivos

## [ ] T8 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` e `ruff format --check` nos arquivos alterados limpos
  - [ ] `hx check-clean` (com `LASTRO_NOMES_PROIBIDOS`) e `hx verify` em OK, pelo PowerShell (`. .\tools\hx.ps1`)
  - [ ] `hx feature verify IA-05` grava `passing`
  - [ ] PR para `developer` com o template, citando D-A, as decisões e perguntas do plan, o aviso de só dado sintético, o repasse no compose (para a INT-01) e o aviso de que a API precisa de `docker compose build` depois do merge (nova dependência no `runtime`)
- **Pronto quando:** os três comandos do `hx` terminam com código 0
- **Depois do merge, à mão (não prova critério):**
  - [ ] `.env` da máquina da demo com a chave e `LASTRO_LLM_TIMEOUT` em 30
  - [ ] Medir os modelos; registrar na D1 do `DECISIONS.md`: modelo, acertos, "não sei", respostas inválidas, tempo, nível de proteção e commit; principal só com ≥ 11/13 e 4/4; rodada com `ia: falha` não vale
  - [ ] Ensaio completo pelo sistema para encher o cache, com o mesmo extrato e o banco no estado da demo

---

## [ ] T9 · Prompt v2
- **Critérios da ficha:** c2, c13
- **Regra de negócio (em linguagem simples):** se a descrição só diz que o dinheiro saiu ou entrou e com quem, a IA responde "não sei"; recebimento identificado como de cliente vai para clientes a receber.
- **Critérios de aceite:**
  - [ ] Teste `test_ia05_prompt_v2_diz_quando_responder` commitado antes do código
  - [ ] `PROMPT_VERSION = "v2"` e as duas frases no prompt de sistema; sem tratar PIX ou TED como `null` por padrão
  - [ ] `docs/modulos/ai.md` atualizado; `hx verify` e `hx feature verify IA-05` verdes
- **Arquivos:** `src/lastro/ai/prompt.py`, `tests/ai/test_ai_provider_adapter.py`, `docs/modulos/ai.md`
- **Decisões relacionadas:** D12
