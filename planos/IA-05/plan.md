# Plan — IA-05 · Chamar o provedor de IA gratuito pela porta LLMClient, com prompt v1, nova tentativa, cache e medição

**Status:** aprovado
**Branch:** feat/IA-05-chamar-o-provedor-de-ia-gratuito-pela-po · **Data:** 02/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/IA-05/tasks.md

## 1. A decidir (humano)
Nada em aberto: as perguntas 1 a 5 foram respondidas (§5).

Mudanças na ficha: c7 ajustado e c9 a c12 acrescentados nesta branch (§5).

## 2. Decisões tomadas pelo agente
### D1 · Cliente HTTP com `httpx`, sem SDK de provedor
- **Alternativas:** A) `httpx` direto (já no projeto, grupo `dev`) · B) SDK `openai` apontado para a URL compatível · C) SDK `google-genai`
- **Escolhida:** A — **motivo:** os dois provedores aceitam `POST {base}/chat/completions` com `Bearer` (Gemini: `https://generativelanguage.googleapis.com/v1beta/openai/`; Groq: `https://api.groq.com/openai/v1`); `httpx.MockTransport` dá o transporte falso dos critérios sem rede (R10); D-A pede "sem SDK de provedor". B e C trazem dependência maior para usar um endpoint; C serve só ao Gemini. Licenças: `openai` Apache-2.0; `google-genai` Apache-2.0 só por fonte secundária (não confirmado na PyPI). `httpx` é síncrono e assíncrono; a porta é síncrona (`LLMClient.suggest`).
- **Fontes (acesso 02/12/2026):** [Gemini, compatibilidade OpenAI](https://ai.google.dev/gemini-api/docs/openai) · [Groq, compatibilidade OpenAI](https://console.groq.com/docs/openai) · [httpx, transportes](https://httpx2.pydantic.dev/advanced/transports/) · [openai na PyPI](https://pypi.org/project/openai/) · [google-genai na PyPI](https://pypi.org/project/google-genai/2.13.0/)
- **Impacto:** T2 (mover `httpx>=0.28` para `[project].dependencies`, `uv lock` sem `--upgrade`), T4. A Groq avisa que a compatibilidade não é completa; o corpo usa só `model`, `temperature` e `messages`.
- [x] confirmar (caio-nascime, 02/12)

### D2 · Valor no prompt formatado no próprio `prompt.py`
- Centavos → texto só com inteiros: sinal `-` na saída, vírgula decimal, **sem** separador de milhar e sem `R$` (`-61163` → `-611,63`; `800000` → `8000,00`). Não usa `core.money.format_brl` (vem da DB-05, ainda não mergeada, e põe `R$`). **Impacto:** T3, c2. - [x] confirmar (caio-nascime, 02/12)

### D3 · Normalização da resposta em `parse_answers`
- Tira a cerca de código; aceita `{"respostas": [...]}` ou lista pura. Se houver texto em volta, aceita o primeiro objeto JSON válido **com `respostas`** no meio dele (lista solta no meio de texto não vale: `[CPF]` ou `[1]` enganariam). Item `null`, `""`, "nao sei"/"não sei" (qualquer caixa) → `None`; número → texto; texto sem pontos e espaços só com dígitos → código (`"4.1.03"` → `"4103"`); **qualquer outro texto → `None`** (a validação contra a lista continua no `gateway.accept_answers`). JSON inválido, sem `respostas` ou que não é lista → `InvalidLLMResponseError(expected, 0)`; tamanho errado → `InvalidLLMResponseError(expected, len)`. Corpo HTTP 200 sem `choices[0].message.content` → também malformada. **Impacto:** T3, c3, c5. - [x] confirmar (caio-nascime, 02/12)

### D4 · Nova tentativa e falha
- Tenta de novo **uma vez**, depois de `sleep(2)`, em: timeout, outro erro de transporte (`httpx.TransportError`, ex.: sem rede), 429 e 5xx. No 429 com `Retry-After` em segundos, espera esse valor, com teto de 30 s; ausente ou em outro formato, 2 s. Outro 4xx: sem nova tentativa. Falha final → `[None] * n` e **um** `logger.warning("ia: falha %s em %d entradas", categoria, n)`, sem log na primeira falha. Categoria: `TimeoutException`, `HTTP <status>` ou o nome da classe (§5). Malformada não é capturada (sobe para a CLA-01). **Impacto:** T4, c4, c7. - [x] confirmar (caio-nascime, 02/12)

### D5 · Configuração: vazio é ausente
- `build_llm_client` devolve `None` se chave, `base_url` ou modelo faltar **ou estiver em branco** (`.env` copiado do `.env.example` tem `LASTRO_LLM_API_KEY=` vazio; pydantic-settings lê isso como texto vazio). `base_url` com `rstrip("/")`. `LASTRO_LLM_CACHE_DIR` em branco também é ausente (sem cache). **Impacto:** T2, T5, c1. - [x] confirmar (caio-nascime, 02/12)

### D6 · Cache tolerante e só com resposta aceita
- Grava só depois de `parse_answers` aceitar; falha (`[None]*n`) e malformada **não** vão ao cache. Grava em arquivo temporário e troca pelo nome final. Arquivo ilegível → ignora e chama a rede. Pasta sem permissão de escrita (a imagem `runtime` roda como `lastro`) → `logger.warning("ia: cache indisponível")` e devolve a resposta. Chave como no contexto §4.3 (modelo, `PROMPT_VERSION`, entradas, contas). **Impacto:** T4, c6. - [x] confirmar (caio-nascime, 02/12)

### D7 · `tools/medir_ia.py` lê o `.env` pelo `Settings`
- `main()` monta `Settings(_env_file=<--env-file, padrão .env>)` e chama `build_llm_client`: roda no contêiner `dev` (`tools/` não entra na imagem `runtime`) sem pôr a chave no compose do `dev`, onde os testes a veriam. Usa `python-dotenv`, que já vem com `pydantic-settings` no `uv.lock`: nenhuma dependência nova. Sem cliente → mensagem "IA desligada: configure …" e saída 2; malformada → saída 1. Filtro de palavra-chave por **palavra inteira** (`TARIFA`, `TAR`, `DARF`, `GPS`, `FGTS`, `IOF`). Contas: analíticas (`tipo = "A"`), código = `classificacao`. A medição **ignora o cache** (`llm_cache_dir=None`) e mostra os avisos `ia: falha` na tela: rodada com falha não vale para a D1. **Impacto:** T6, c8. - [x] confirmar (caio-nascime, 02/12)

### D8 · Resposta na conta transitória vira "não sei"
- **Alternativas:** A) frase no prompt e filtro em `ai/provider.py` · B) só o prompt (não garante) · C) filtro em `gateway.accept_answers` (mexe na IA-02) · D) CLA-01, pela `conta_transitoria_id` (depende da CAD-06; vazia na demo)
- **Escolhida:** A — **motivo:** aprovada por caio-nascime em 02/12. A conta continua na lista enviada (c2). O prompt ganha "Nunca escolha a conta transitória; se nenhuma outra servir, responda null." (continua v1, ainda não usado). O adaptador troca por `None` o código de conta cujo nome contém `TRANSITORI` depois de `fold()` (`ai/anonymization.py`), antes de gravar o cache.
- **Limite:** reconhece pelo nome; conta chamada de outro jeito ("A classificar") não é filtrada. Com a CAD-06, usar a conta indicada pelo contador.
- **Impacto:** T1, T3, T4, T7; c9. Na medição, `9999` conta como "não sei" (sem coluna "transitória sugerida").
- [x] confirmar (caio-nascime, 02/12)

### D9 · Cache gravável e persistente na API
- A imagem `runtime` roda como `lastro` e `/app` não é dele (lido no `Dockerfile`, não testado): sem correção, o cache nunca grava. O `Dockerfile` cria `/app/.cache/llm` com dono `lastro`; o compose monta o volume nomeado `llm-cache` nessa pasta e passa `${LASTRO_LLM_CACHE_DIR:-/app/.cache/llm}`.
- O ensaio é feito **pelo sistema** (a medição não aquece o cache), com o mesmo extrato e o banco no mesmo estado da demo. **Impacto:** T2, T7, T8.
- [x] correção aprovada (caio-nascime, 02/12) · [x] pasta e valor padrão no compose confirmados (caio-nascime, 02/12)

### D10 · Prompt: "não sei" é esperado, sem exemplos por enquanto
- Acrescenta "Responder null é normal e esperado: escolher a conta errada é pior que não responder." Continua v1. Exemplos só se a medição mostrar chute; aí vira v2. **Impacto:** T1, T3.
- [x] confirmar (caio-nascime, 02/12)

### D11 · Demo e escolha do modelo (D1 do `DECISIONS.md`)
- No `.env` da máquina da demo, `LASTRO_LLM_TIMEOUT` com 30 (a chamada leva o lote todo); o padrão no código continua 15.
- Na medição, anotar também as respostas inválidas. Regra: o modelo principal acerta ao menos 11 das 13 e responde "não sei" nas 4 da transitória. **Impacto:** T7, T8.
- [x] confirmar (caio-nascime, 02/12)

### D12 · Prompt v2, depois da medição
- Medição de 02/12 com `gemini-3.5-flash-lite` e o v1: no EMP-1-01, 13/13 acertos, mas só 1/4 "não sei" na transitória. O `gemini-3.8-flash` fez 4/4, com cota de 20 pedidos por dia.
- Duas regras no prompt: (a) escolher a conta só quando a descrição indicar a que se refere (o que foi pago ou recebido, ou o papel da outra parte), senão `null`, **sem** mandar PIX ou TED para `null` por padrão; (b) recebimento identificado como de cliente vai para clientes a receber, se estiver na lista. `PROMPT_VERSION` passa a `v2`, o que descarta o cache do v1.
- Ficha: c2 deixa de citar "v1" e entra o c13. A regra (b) é contábil e foi pedida por caio-nascime; confirmar com o contador dos pilotos.
- **Impacto:** T9; c2, c13. - [x] pedido por caio-nascime em 02/12 (chat; marcado pelo agente)

## 3. Resumo e abordagem
Cria o adaptador real da porta `LLMClient` para APIs no formato da OpenAI (Gemini ou Groq), com prompt v1 versionado, uma nova tentativa, cache em disco só de códigos, `build_llm_client` ligado ao `create_app` e o script que mede o acerto dos provedores.
1. T1: os 12 testes da ficha, com `httpx.MockTransport`, `sleep` falso e `caplog`; commit só de testes.
2. T2: `Settings` (5 campos), `.env.example`, `.gitignore` (`.cache/`), `Dockerfile` e volume do cache no compose, `httpx` no grupo principal e `uv.lock`.
3. T3: `ai/prompt.py` (`PROMPT_VERSION`, `build_messages`, `parse_answers`).
4. T4: `ai/provider.py` (`OpenAICompatibleClient`: chamada, nova tentativa, cache, `__repr__`).
5. T5: `build_llm_client` em `ai/service.py` e `app.state.llm_client` (uma linha no `app.py`).
6. T6: `tools/medir_ia.py` com `medir(...)` testável. T7: docs. T8: verificação.

## 4. Contexto encontrado
- **Planos lidos:** `planos/IA-02/plan.md` (**aprovado**, caio-nascime, 25/11) e `progress/IA-02.md`. Fora de `depende_de`: nenhum. Contexto do líder: `docs/contexto/IA-05.md` e `docs/contexto/README.md`.
- **Conferência com o código:** **confere** — `LLMClient.suggest(request) -> list[str | None]` síncrono, `LLMRequest(entries, accounts)`, `RequestEntry(description, amount_cents)`, `CandidateAccount(code, name)`, `InvalidLLMResponseError(expected, received)` com mensagem sem texto (`ai/contracts.py`); `build_request`, `accept_answers`, `anonymize_accounts`, `group_by_client` (`ai/gateway.py`); `suggest_accounts` agrupa, anonimiza e valida (`ai/service.py`); `Settings` frozen, `populate_by_name`, `validation_alias`, `repr=False` (`core/config.py`); `create_app` guarda `settings`, `database`, `name_protection_level`, `link_limiter` (`api/app.py`); `synthetic_fixtures_dir` põe `tools/` no `sys.path` (`tests/conftest.py`); `httpx 0.28.1` só no grupo `dev` (`pyproject.toml`, `uv.lock`).
- **Números do c8 conferidos** (gerador da semente padrão): `EMP-1-01` tem 30 linhas; 6 `TARIFA` + 7 `DARF` = 13 por palavra-chave; 17 enviadas, das quais 4 com `9.9.99` (`transitoria: true` no cadastro) e 13 acertáveis. Gabarito usa `conta_correta` com pontos (`4.1.03`); o cadastro traz `classificacao` (`4103`), `tipo` e `transitoria` em `escritorios[].clientes[].plano`.
- **Divergente com o contexto (vale o código):** (a) o compose não repassa `LASTRO_LLM_*` à API (resolvido em §5: entra nesta feature); (b) o `check-clean` acusa não só `sk-`, mas também a chave de teste escrita direto numa atribuição, seja no argumento `api_key` entre aspas, seja na linha da variável da chave (testado com `_SEGREDO`/`_eh_segredo` de `tools/harness.py`); passa com a chave numa constante (`CHAVE_IA05`) e `SecretStr(CHAVE_IA05)`; (c) nome da classe do timeout (resolvido em §5); (d) `ARCHITECTURE.md` §2 lista os arquivos de `tools/`: `medir_ia.py` entra lá também.
- **DECISIONS.md lidas:** D-A (aprovada: adaptador OpenAI, sem SDK) e D1 (`[definir]`, escolha às 12h pela medição; não bloqueia o plano) da IA-05; §16 F1/F2 (ficha grande e `depende_de` sem empilhamento: sem achado de tamanho); D-03 (pseudônimos) e ARQ-01..08 (gateway único) da IA-02; T8/T9 (cadastro com `tipo`; IA recebe o plano inteiro até a IA-04) e T12, H1–H5, BD-07 da HAR-03/IA-01: sem efeito aqui além de a medição usar só analíticas. D-C (lista de preservação, LEI-01) afeta a qualidade da medição real, não os testes.
- **Reaproveitar:** `suggest_accounts`, `gateway.build_request`, `InvalidLLMResponseError`, `Settings`, `synthetic_fixtures_dir`, padrão de IA falsa de `tests/ai/test_gateway_vazamento.py`.
- **Não criar:** outro anonimizador, outra validação de código contra o plano, outro `Settings`, SDK de provedor, chamada de rede em teste.
- **Pesquisa externa:** D1 (fontes lá).

## 5. Decisões (já resolvidas)
- 02/12 · Riscos de modelos pequenos: aceitos os 7 acréscimos (cache na API, medição sem cache, `Retry-After`, parser tolerante, frase do null, timeout de 30 s na demo, regra da D1), por caio-nascime. Detalhe em D3, D4, D7, D9, D10 e D11. Os testes de `Retry-After`, JSON no meio de texto e frase do null viram os critérios c10, c11 e c12, nesta branch.
- 02/12 · Não entram: uma chamada por linha, limitador de intervalo, 3 tentativas, troca automática de provedor, campo de confiança, `response_format`.
- 02/12 · Pergunta 4: tratar a transitória nesta feature, no prompt e no adaptador (D8); ficha ganha o c9, nesta branch, com permissão de caio-nascime.
- 02/12 · Pergunta 2: o c7 passa a conferir `str()` da `InvalidLLMResponseError` de uma resposta malformada; texto da ficha alterado nesta branch, sem PR separado, com permissão de caio-nascime.
- 02/12 · Pergunta 1: o `docker-compose.yml` passa a repassar as 5 variáveis `LASTRO_LLM_*` ao serviço `api` **nesta feature**, para o ambiente já nascer pronto (caio-nascime).
- 02/12 · Pergunta 3: o log registra a categoria da falha (`TimeoutException` para todo timeout), como na D4 (caio-nascime).
- 02/12 · Pergunta 5: chave só na máquina da demo e só dado sintético até a decisão de provedor; o PR diz isso (caio-nascime).
- 01/12 · D-A: IA gratuita e real pela porta `LLMClient`, adaptador no formato OpenAI, sem SDK (`DECISIONS.md` §16).
- 02/12 · `httpx` passa ao grupo principal neste PR, para a API não cair antes da DB-05 (`docs/contexto/IA-05.md` §2).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | c7 sem exceção a conferir no caso 401 (resolvido em §5) | ATENÇÃO | c7 |
| 2 | Nome `TimeoutException` não é o da classe levantada (resolvido em §5) | ATENÇÃO | c4 |
| 3 | "transporte falso que responde a conta do gabarito": a descrição chega anonimizada; o falso responde **pela posição** da movimentação (o teste monta a lista esperada a partir do gabarito) | ATENÇÃO | c8 |
| 4 | Nenhum critério prova a IA ligada no ambiente; o repasse no compose (§5) é conferido por `docker compose config` | ATENÇÃO | c1 |
| 5 | Chave de teste em atribuição faz o `check-clean` acusar (§4, divergência b) | ATENÇÃO | c7 |
| 6 | 12 critérios e 4 pastas: coberto pela F1 | — | todos |
| 7 | Comandos só `pytest`; dados inventados ou da semente; sem dado real | — | todos |

## 7. Riscos
- DB-05 também muda `create_app` e o `pyproject.toml` → conflito de uma linha; quem mergear por último resolve e roda `uv lock` sem `--upgrade`.
- `.env` da máquina da demo com a chave e testes rodando no `dev` → o `dev` não recebe `LASTRO_LLM_*` (D7); o c1 apaga as variáveis com `monkeypatch`. Testes da INT-01 que criam o app devem injetar IA falsa.
- Cache sem permissão de escrita ou perdido ao recriar o contêiner → `Dockerfile` e volume (D9), conferidos na T2; se falhar, a D6 não derruba nada.
- Uma resposta com quantidade errada perde o lote inteiro (todas as linhas viram "não sei") → observar na medição (D11).
- INT-01 também mexe no ambiente → avisar no PR que o repasse `LASTRO_LLM_*` e o volume do cache no compose já estão feitos.
- Medição às 12h antes do merge da LEI-01 (D-C) → acerto real menor no nível `estrito`; registrar o nível e o commit junto do resultado na D1.
- `temperature: 0` não garante a mesma resposta → o cache garante; na demo, dizer quando é resposta do ensaio.
- `medir_ia.py` imprime famílias de descrição → só com gabarito sintético; dizer isso no `--help`.

## 8. Aprovação
- [x] Perguntas ATENÇÃO respondidas ou padrão aceito
- [x] Decisões do agente confirmadas (D1 a D11, incluindo o teto de 30 s da D4 e a pasta da D9)
- [x] Plan e tasks aprovados por caio-nascime em 02/12/2026 (pedido no chat; marcado pelo agente)
