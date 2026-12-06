# Plan — CAD-05 · Carregar o plano de contas do cliente por arquivo TXT

**Status:** rascunho (aguardando respostas)
**Branch:** `feat/CAD-05-carregar-o-plano-de-contas-do-cliente-po` · **Data:** 01/12/2026 · **Responsável:** marrathomaz
**Tasks:** `planos/CAD-05/tasks.md` · **Roteiro:** `docs/refatoracoes/CAD-05.md`

## 1. A decidir (humano)
Tudo que bloqueia ou depende de uma pessoa. Resolvida → mova para "5. Decisões".

| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | A ficha não define caminhos de rota, método de envio nem formato JSON das respostas ("envia o arquivo", "pede o plano", "contas antes/agora", "erros", "avisos"). Qual desenho adotar? | BLOQUEANTE | Inglês sob `/api/v1/clients/{client_id}/...` (`CODING_STANDARDS` §1/§7, `CAD-04`, `CAD-07`, `ACE-02/F5`): `POST /api/v1/clients/{client_id}/chart-of-accounts` (`multipart/form-data`, campo `file`) → `201` `{"previous_count", "current_count", "errors", "warnings"}`; `GET /api/v1/clients/{client_id}/chart-of-accounts` → `200` lista `[{"id", "reduced_code", "classification", "name", "kind", "parent_classification"}]` (`[]` sem plano). | marrathomaz |
| 2 | `python-multipart` não está em `pyproject.toml`/`uv.lock`. Autoriza adicionar a dependência (D1, FER-01) e reconstruir a imagem `dev`, ou prefere upload em corpo bruto sem biblioteca nova? | ATENÇÃO | Adicionar `python-multipart>=0.0.20` (Apache-2.0) via `uv lock` no contêiner e `docker compose build dev`; registrar em `DECISIONS.md` se já valer para `uploads/`. | marrathomaz |
| 3 | Na nova carga, se a classificação de uma conta de configuração (`conta_transitoria_id`, `conta_entrada_socio_id`, `conta_saida_socio_id` ou `conta_bancaria.conta_contabil_id`) reaparecer no plano novo como grupo (`S`), manter ou limpar (`NULL`)? | ATENÇÃO | Remapear apenas para conta analítica (`tipo = 'A'`) com a mesma classificação; se virar `'S'` ou sumir, gravar `NULL` (coerente com `CAD-06` c7). | marrathomaz |
| 4 | A ficha fica só no backend/API (mais regeneração de OpenAPI/`schema.d.ts`, sem tela no front) e com os 7 critérios numa única ficha? | ATENÇÃO | Sim: só API + `openapi.json`/`schema.d.ts` (como `CAD-04`/`CAD-07`) e ficha única (um módulo, duas rotas, cabe em 2 sessões). | marrathomaz |

Mudanças sugeridas na ficha (o humano aplica em PR): registrar as rotas e campos JSON confirmados na pergunta 1; opcionalmente citar `DB-02` e `NUC-03` como contexto (já entram via `DB-04`). Fora da ficha: atualizar `RF-CAD-03` em `gitpages/src/data/fonte/requisitos-v0.2.md` ("planilha" → "TXT", `DECISIONS.md` §11 T1).

## 2. Decisões tomadas pelo agente
Cada uma precisa de confirmação humana.

### D1 · Upload `multipart/form-data` com `python-multipart` (`UploadFile`), lendo até `MAX_CHART_BYTES + 1`
- **Alternativas:** A) `python-multipart` + `UploadFile` (FastAPI padrão) · B) corpo bruto `Request.body()` sem biblioteca · C) pacote `multipart` (incompatível com o FastAPI).
- **Escolhida:** A — **motivo:** Apache-2.0, mantida pela equipe Starlette/FastAPI, compatível com Python 3.12–3.14, gera esquema OpenAPI padrão para `FormData` no front React e será necessária em `uploads/`. Ler `await file.read(MAX_CHART_BYTES + 1)` evita estourar memória em uploads gigantes e delega a recusa >20 MiB ao `read_chart_of_accounts`. `uv lock` roda dentro do contêiner (`CAD-02` D4).
- **Fontes:** [FastAPI Request Files](https://fastapi.tiangolo.com/tutorial/request-files/) e [PyPI python-multipart](https://pypi.org/project/python-multipart/) (acesso em 01/12/2026).
- **Impacto:** T2, T5; c1–c5, c7.
- [x] confirmar

### D2 · Ordem de checagem na carga: 401 → 404/403 → presença/leitura do TXT (422) → gravação
- **Alternativas:** A) `file: Annotated[UploadFile | None, File()] = None` e `_own_client` antes de checar arquivo e chamar `read_chart_of_accounts` · B) `File(...)` obrigatório no FastAPI.
- **Escolhida:** A — **motivo:** garante P-09 (5) e c4/c7 (404/403 antes de validar o corpo), evita 422 em inglês do FastAPI (ausência de arquivo devolve 422 RFC 9457 `"Envie o plano de contas em arquivo .txt."`) e, quando `result.refusal` vier preenchido, devolve 422 sem abrir escrita no banco (`registry.md`, regra 1).
- **Impacto:** T4, T5; c2, c3, c4, c7.
- [x] confirmar

### D3 · Transação única com `lock_client`, pais antes dos filhos e troca+remapeamento num único `UPDATE`
- **Alternativas:** A) `repository.lock_client` (`FOR UPDATE`), `versao = max + 1`, `situacao = 'publicado'` (`importado_em = publicado_em = now()`), plano anterior `'substituido'`, `conta_contabil` inserida em ordem crescente de `len(classification)` com `uuid7()`, único `UPDATE cliente` trocando `plano_atual_id` e remapeando `conta_transitoria_id`/`conta_entrada_socio_id`/`conta_saida_socio_id`, e `UPDATE conta_bancaria` remapeando `conta_contabil_id` · B) sem trava e `UPDATE`s separados.
- **Escolhida:** A — **motivo:** previne corrida em `uq_plano_contas_versao`, respeita `fk_conta_contabil_pai` e `fk_cliente_conta_*` (não adiáveis), mantém o histórico de planos (`P-11`) e evita `conta_bancaria` apontando para plano substituído (`docs/modulos/registry.md` regras 2–5).
- **Impacto:** T3, T4; c1, c2, c5, c6.
- [x] confirmar

### D4 · Leitura (`GET`) ordenada por `conta_contabil.codigo`
- **Alternativas:** A) `ORDER BY conta_contabil.codigo` · B) `ORDER BY conta_contabil.id` (`uuid7`) · C) migração com coluna `ordem`.
- **Escolhida:** A — **motivo:** determinístico, usa o índice `uq_conta_contabil_plano_codigo`, dispensa migração e independe da resolução de tempo do `uuid7()`, preservando exatamente a ordem de `cadastro.json` (c1) e de c5 (`1, 11, 1101`). `parent_classification` é resolvida a partir de `pai_id` das contas do plano atual (`None` nas de topo).
- **Impacto:** T3, T4; c1, c5.
- [x] confirmar

### D5 · Contratos v0 novos no `registry`, 422 via `InvalidClientDataError` e sem migração nem import de `access`
- **Alternativas:** A) `ChartLoadSummary` e `LedgerAccountSummary` em `registry/contracts.py`; `load_chart_of_accounts` e `list_chart_of_accounts` em `registry/service.py` (recebendo `find_responsibles` da `api/`); reaproveitar `InvalidClientDataError` (422), `ClientNotFoundError` (404) e `ClientNotAssignedError` (403) · B) criar exceção e handler 422 duplicados.
- **Escolhida:** A — **motivo:** segue `CAD-07` D4 e `ARCHITECTURE.md` §3–§6 (sem ciclo com `access`, sem migração); corpos 403/404 ficam idênticos byte a byte aos das demais rotas de cliente. Registrar contratos em `ARCHITECTURE.md` §6 e `docs/modulos/registry.md` (avisar `CAD-06` no PR).
- **Impacto:** T3–T6; todos os critérios.
- [x] confirmar

### D6 · Testes integrados em `tests/registry/test_plano_de_contas.py` com `migrated_database` e `synthetic_fixtures_dir`
- **Alternativas:** A) helpers locais no arquivo novo usando `migrated_database` e `synthetic_fixtures_dir` (`tests/conftest.py`), sem alterar testes `passing` · B) extrair helpers de `test_socios.py` ou ler `fixtures/` da raiz.
- **Escolhida:** A — **motivo:** respeita a regra 3 (não mexer em testes antigos) e `DECISIONS.md` §12 V3 (paralelismo seguro sem depender de `fixtures/` na raiz). Setup de c6 grava `conta_transitoria_id`/`conta_entrada_socio_id` direto no banco descartável; CNPJs sintéticos calculados em tempo de execução (`SECURITY.md` §3).
- **Impacto:** T1; c1–c7.
- [x] confirmar

### D7 · Corpo lido pela rota só depois do acesso, com limite no recebimento (rubrica do PR #105, 02/12)
- **Problema:** com `File()`, o FastAPI faz `request.form()` antes de resolver `require_signed_in_member` e de entrar na rota. Pedido sem sessão e com multipart sem boundary recebia 400 em inglês em vez de 401, e o upload ia para arquivo temporário antes do 404/403. O limite `MAX_CHART_BYTES + 1` valia só para o `file.read()` posterior, não para o corpo recebido. Isso contraria a D2 e a P-09 (5), e substitui o mecanismo da D1 (`UploadFile` como parâmetro).
- **Alternativas:** A) rota recebe `Request`, sem `File()`; o serviço chama `read_data()` só depois de `_own_client`, e `read_data` faz o parsing com `MultiPartParser` da Starlette sobre um stream que para ao passar de `MAX_CHART_BYTES` + 64 KiB. O corpo fica declarado no OpenAPI por `openapi_extra` · B) `max_body_size` por rota do FastAPI: limita o corpo, mas não corrige a ordem · C) middleware de autenticação antes do parsing: muda todas as rotas.
- **Escolhida:** A — **motivo:** é a única que corrige ordem e limite sem mexer nas outras rotas. Os 64 KiB são margem técnica para o enquadramento multipart de uma parte (boundary e cabeçalhos), não regra de negócio. Corpo acima do limite (declarado no `Content-Length` ou recebido) recebe 422 com a mesma mensagem que o leitor dá a arquivo acima de `MAX_CHART_BYTES` (`CHART_TOO_LARGE_MESSAGE`). Multipart malformado ou sem a parte `file` recebe 422 "Envie o plano de contas em arquivo .txt.". No OpenAPI, o corpo é o mesmo (`file` binário opcional); só some o componente `Body_load_chart_of_accounts_...`, de nome gerado e sem uso no `web/`.
- **Teste:** `tests/registry/test_plano_de_contas_ordem.py`, arquivo à parte, fora da `verificacao` da ficha, commitado antes do ajuste (`b70bf19`) e falhando nele (400 em vez de 401). **Exceção à regra 3** pedida na rubrica, como o teste de corrida da `CAD-04`; precisa da confirmação do responsável.
- **Impacto:** `api/routes.py`, `registry/service.py`, `openapi.json`, `schema.d.ts`, `registry.md`, `ARCHITECTURE.md` §6.
- [x] confirmar (D7 e exceção à regra 3 aprovadas por caio-nascime em 02/12)

## 3. Resumo e abordagem
O responsável ativo pelo cliente (contador ou chefe atribuído) envia o plano de contas em TXT de 78 colunas e consulta o plano atual; cada nova carga valida com o leitor da `CAD-02`, cria uma nova versão publicada sem apagar a anterior e remapeia (ou limpa) as contas configuradas no cliente e nas contas bancárias numa única transação.
Ordem: (1) testes dos 7 critérios em `tests/registry/test_plano_de_contas.py` (commit só de testes); (2) `python-multipart` em `pyproject.toml`/`uv.lock` + rebuild da imagem `dev`; (3) contratos em `registry/contracts.py` e persistência/remapeamento em `registry/repository.py`; (4) regras de acesso, leitura e carga em `registry/service.py`; (5) rotas finas `POST`/`GET` em `api/routes.py`; (6) `openapi.json`, `web/src/api/schema.d.ts`, `ARCHITECTURE.md` §6 e `docs/modulos/registry.md`; (7) verificação final (`ruff`, `hx check-clean`, `hx verify`, `hx feature verify CAD-05`). Sem migração de banco e sem telas no front.

## 4. Contexto encontrado
- **Planos lidos (`depende_de`):** `planos/CAD-02/plan.md` (**aprovado**, 27/11; D2 `OSError`, D4 `uv lock` no contêiner); `planos/DB-04/plan.md` (**aprovado**, 27/11; `0008` com `codigo_reduzido`/`tipo`, sem check de formato); `planos/NUC-02/plan.md` (**aprovado**, 22/11; `decide_access` e `Action.ACCESS`); `planos/HAR-05/plan.md` (**status desatualizado**: "pronto para revisão", ficha `passing` — intenções conferidas via código e §11 T8); `planos/ACE-02/plan.md` (**status desatualizado**: "pronto para revisão", §8 revisada e ficha `passing` — decisões oficiais em `DECISIONS.md` ACE-02/F5).
- **Planos lidos (fora de `depende_de`, mesmo módulo/arquivos):** [`planos/CAD-04/plan.md`](../CAD-04/plan.md) (**aprovado**, 27/11 — `lock_client`, `_own_client`, `conta_bancaria`) e [`planos/CAD-07/plan.md`](../CAD-07/plan.md) (status no cabeçalho ainda `rascunho`, PR #96 mergeado — `_require_client_access`, handlers RFC 9457, `openapi.json`).
- **`DECISIONS.md` lido:** `P-01` (401/403/404 idêntico), `P-03`, `P-09` (só responsável acessa; 403/404 antes da validação), `P-11` (substitui plano e mantém/limpa configuração), `P-13` (422 RFC 9457), `D-07`/`D-09`, `FER-01` (`uv.lock` + rebuild), `DB-01/B1` e `DB-02/B2` (nomes físicos em português), `NUC-03/R1` (RLS forçada via `use_firm` nas tabelas do módulo), `ACE-02/F5` (rotas/campos em inglês), `§11 T1/T3/T5/T6/T7/T8/T13` (TXT 78 col., contrato v1, `codigo` = classificação, `0008`, remapeamento no mesmo `UPDATE`), `§12 V2/V3` (testes seguros em paralelo).
- **Conferência com o código:** **confere** — `read_chart_of_accounts` (`registry/service.py:75`), `ChartAccountEntry`/`ChartOfAccountsResult` (`registry/contracts.py:150`), `MAX_CHART_BYTES` (`chart_txt.py:16`), modelos `Client`/`ChartOfAccounts`/`LedgerAccount`/`BankAccount` (`registry/models.py`), migrações `0003`/`0005`/`0008` (`head`), `lock_client` (`registry/repository.py:137`), `_own_client` (`registry/service.py:328`), `require_signed_in_member`/`_membership`/`EXCEPTION_HANDLERS` (`api/routes.py`), `synthetic_fixtures_dir` (`tests/conftest.py`), checagem de OpenAPI (`tests/web/test_web_foundation.py`). **Divergente (ATENÇÃO):** `python-multipart` ausente em `pyproject.toml`/`uv.lock`; cabeçalhos de status em `HAR-05`/`ACE-02`/`CAD-07`; `RF-CAD-03` em `requisitos_lastro.json` ainda fala em "planilha". **Não verificável:** `referencia_simulacao/CAD-05_carga_simulada.py` citada em `docs/refatoracoes/CAD-05.md` não está no repositório.
- **Dependências:** `CAD-02`, `HAR-05`, `DB-04`, `ACE-02`, `NUC-02` — todas `passing` (e transitivas `DB-02`, `NUC-03`, `CAD-03`, `ACE-01`, `HAR-03` também `passing`).
- **Reaproveitar:** `read_chart_of_accounts`, `MAX_CHART_BYTES`, `_own_client`, `repository.lock_client`, `Client`/`ChartOfAccounts`/`LedgerAccount`/`BankAccount`, `ClientNotFoundError`, `ClientNotAssignedError`, `InvalidClientDataError`, `require_signed_in_member`, `_membership`, `access.responsible_member_ids`, `migrated_database`, `synthetic_fixtures_dir`.
- **Não criar:** leitor TXT paralelo, nova migração, consulta a `usuario` ou `atribuicao` no `registry`, telas de front, `utils.py`.
- **Pesquisa externa:** feita só para upload no FastAPI (`python-multipart`, D1).

## 5. Decisões (já resolvidas)
- 18/11 · `P-01`, `P-03`, `P-11`, `D-07`, `D-09` (`DECISIONS.md`).
- 22/11 · `P-09` (só responsável acessa; chefe não atribuído recebe 403 antes da validação) e 25/11 · `P-13` (422 RFC 9457).
- 26–27/11 · `NUC-03/R1` (RLS forçada via `use_firm`), `ACE-02/F5` (rotas em inglês) e `§11 T1/T3/T5/T6/T7/T8/T13` (TXT de 78 colunas, contrato v1, `codigo` = classificação sem pontos, substituição com histórico e remapeamento no mesmo `UPDATE`).
- 01/12 . Inglês sob `/api/v1/clients/{client_id}/...` (`CODING_STANDARDS` §1/§7, `CAD-04`, `CAD-07`, `ACE-02/F5`): `POST /api/v1/clients/{client_id}/chart-of-accounts` (`multipart/form-data`, campo `file`) → `201` `{"previous_count", "current_count", "errors", "warnings"}`; `GET /api/v1/clients/{client_id}/chart-of-accounts` → `200` lista `[{"id", "reduced_code", "classification", "name", "kind", "parent_classification"}]` (`[]` sem plano) (pergunta 1, Thomaz).
- 01/12 .  Adicionar `python-multipart>=0.0.20` (Apache-2.0) via `uv lock` no contêiner e `docker compose build dev`; registrar em `DECISIONS.md` se já valer para `uploads/` (pergunta 2, Thomaz).
- 01/12 .  Remapear apenas para conta analítica (`tipo = 'A'`) com a mesma classificação; se virar `'S'` ou sumir, gravar `NULL` (coerente com `CAD-06` c7) (pergunta 3, Thomaz).
- 01/12 . Sim: só API + `openapi.json`/`schema.d.ts` (como `CAD-04`/`CAD-07`) e ficha única (um módulo, duas rotas, cabe em 2 sessões) (pergunta 4, Thomaz). 

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Ficha não define caminhos das rotas HTTP, modo de envio nem formato JSON das respostas (pergunta 1) | BLOQUEANTE | c1–c7 |
| 2 | `python-multipart` não está em `pyproject.toml`/`uv.lock` (pergunta 2, D1) | ATENÇÃO | c1–c5, c7 |
| 3 | Remapeamento quando uma conta configurada muda de analítica (`A`) para grupo (`S`) não especificado (pergunta 3) | ATENÇÃO | c6 |
| 4 | 7 critérios (> 4), mas um módulo e um par de rotas; cabe em 2 sessões (pergunta 4) | ATENÇÃO | todos |
| 5 | Sem critério explícito para 401 (sem sessão), `client_id` malformado e remapeamento de `conta_bancaria.conta_contabil_id`; cobrir em testes extras fora da `verificacao` | ATENÇÃO | c4, c6 |
| 6 | `RF-CAD-03` em `requisitos_lastro.json` ainda cita "planilha" (superado por §11 T1); `planos/HAR-05`, `ACE-02` e `CAD-07` têm cabeçalho de status desatualizado | ATENÇÃO | — |
| 7 | Todas as 5 dependências estão `passing`; os 7 critérios têm exemplos claros, sintéticos e 1 comando em `verificacao` cada | OK | c1–c7 |

## 7. Riscos
- **Filha inserida antes da pai** (`fk_conta_contabil_pai` não adiável) → ordenar inserção por `len(classification)` crescente (D3).
- **`UPDATE` separado de `plano_atual_id` e contas de configuração** (`fk_cliente_conta_*`) → atualizar todas em um único `UPDATE` (D3).
- **Corrida entre duas cargas simultâneas no mesmo cliente** (`uq_plano_contas_versao`) → `repository.lock_client` no início da transação (D3).
- **Validação de `UploadFile` antes de 403/404** → `file: UploadFile | None = None` e `_own_client` primeiro (D2).
- **`tests/web` falhar por OpenAPI/`schema.d.ts` desatualizados** → rodar `pnpm run gerar:api` na T6.
- **Imagem `dev` sem `python-multipart` após `uv lock`** → reconstruir com `docker compose build dev` na T2.
- **`api/routes.py` já tem 935 linhas** → adicionar apenas as duas rotas finas; divisão do arquivo fica para PR próprio.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas
- [x] Decisões do agente confirmadas (D1–D6)
- [x] Plan e tasks revisados por marrathomaz em 01/12
