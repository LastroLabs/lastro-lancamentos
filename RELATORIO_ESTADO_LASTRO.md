# Relatório de estado do Lastro — diagnóstico de 30/11/2026

Base analisada: `origin/developer` em **424bb38** (30/11/2026 23:01 -03, PR #95, perf-93). A análise começou em **60d3f36** (22:22 -03, PR #92, DB-04); o #95 entrou durante a análise e só mexe em harness, testes e Docker (nenhum arquivo de `src/` ou `migrations/`). Tudo o que diz respeito a `src/`, migrations e API vale para os dois commits.

Legenda: **[VERIFICADO]** = vi no código ou rodei; **[NÃO VERIFICADO]** = li em ficha, plano ou documento, ou deduzi.

---

## 1. Resumo executivo

- **Estado real em uma frase:** o backend tem a fundação pronta e funcionando de verdade (acesso, escritório, cliente, conta bancária, convite, atribuição, isolamento por RLS), mas **nenhuma parte do fluxo da demo existe**: envio de extrato, leitura de OFX, conferência de saldo, regras, chamada real à IA, revisão e front.
- **O que funciona:** subi PostgreSQL 18 e a API pelo `docker compose`, rodei as migrations do zero (com `downgrade`/`upgrade`) e executei **35 chamadas HTTP** com dados sintéticos: criar escritório por comando, login, cliente, conta bancária, convite, aceite, atribuição, isolamento entre escritórios e saída. **Nenhuma divergência em relação aos testes.** [VERIFICADO]
- **Testes verdes:** `hx verify` num clone limpo da 424bb38 → **OK, 560 testes passando** em ~4 min; CI verde; `hx check-clean` sem achados; `ruff check` limpo. Os merges de teste de ACE-03 e de CAD-07 sobre a `developer` também passam (§9.2). [VERIFICADO]
- **Quebrado ou ausente:** o front não conversa com a API (sem proxy no Vite, sem CORS); 9 dos 14 módulos de `src/lastro/` estão vazios; não há adaptador de provedor de IA nem provedor decidido; não há tabelas de extrato nem de movimentação.
- **Maior risco para quinta:** o fluxo da demo depende de **4 a 6 peças novas sem ficha** (envio, leitura OFX, conferência, regras/semelhança, revisão, adaptador de IA) e de **duas decisões humanas** (provedor de LLM e saldo inicial do OFX). Pela estimativa da §10, são **~60 a 110 horas** de trabalho para cumprir as regras do `AGENTS.md` (testes antes, plano aprovado, ficha antes do código).
- **Recomendação:** congelar hoje um **roteiro de demo mínimo** (OFX sintético → conferência → regra por palavra-chave → IA → aceitar), decidir o provedor de LLM ainda hoje, mergear ACE-03 e CAD-07 primeiro (ordem na §5), dividir `routes.py` antes de abrir trabalho novo e apresentar a revisão por uma tela simples ou pelo `/docs` do FastAPI se o front não ficar pronto.

---

## 2. Metodologia

| Item | Valor |
|---|---|
| Sistema | Windows 11 Pro |
| Shell | **Git Bash** (POSIX) pela ferramenta do Claude Code; `docker`, `git`, `gh` e `python` chamados dali. Nenhum comando em PowerShell. |
| Git | 2.53.0.windows.1 |
| Python no host | 3.13.5 (o projeto exige 3.14; código do projeto rodou nos containers, com Python 3.14.10) |
| Docker | 29.3.1 (Docker Desktop) |
| Node no host | 24.13.0 (o projeto fixa 24.22.3 dentro da imagem `dev`) |
| `gh` | autenticado (conta do dev) |
| `uv` | não instalado no host (usado só dentro da imagem) |
| `hx` | não está no PATH; chamado como `python tools/harness.py ...` (equivalente ao `tools/hx.ps1`) |

**Como isolei a análise:** worktrees e clones temporários fora do repositório (pasta de rascunho da sessão), com projetos do Compose próprios (`lastrodiag*` para o `hx verify`, `lastrosmoke` para banco e API). Senhas do `.env` de fumaça inventadas na hora. Nada foi escrito no repositório além deste arquivo. Ao final, removi containers, volumes, imagens, worktrees e clones que criei.

**O que rodei:** `git fetch`, `git log`, `git diff`, `git merge-tree`, merges de teste em worktree descartável, `hx state`, `hx check-clean`, `hx verify` (na 60d3f36 e na 424bb38), `hx fixtures build`, `ruff check`, `ruff format --check`, `alembic` (heads, current, downgrade -1, upgrade head, downgrade base, upgrade head), `docker compose up` da API, comando do ADM-01, roteiro HTTP (35 chamadas), consultas `psql` como `lastro_app`, exportação do OpenAPI, leitor da CAD-02 contra os planos da HAR-05, `gh pr list`, `gh run list`.

**O que não rodei e por quê:**

| Item | Motivo |
|---|---|
| `npm ci` / build do front no host | O projeto usa **pnpm** (não npm) e instalar pacotes exige rede. O `hx verify` já roda `pnpm install --frozen-lockfile`, lint, Vitest, build e `gerar:api` dentro do container (`tests/web/test_web_foundation.py:177`, `:268`); uso o resultado dele. |
| Chamada a provedor de IA | Proibido pela tarefa (sem chave, sem rede) e não existe adaptador. |
| `hx verify` na branch isolada de ACE-03 e CAD-07 | Rodei no **merge de teste** de cada uma sobre a `developer` atual (mais útil: mostra se o merge quebra). A CI de cada PR está verde (§5). |
| `hx feature verify` | Grava `estado` e evidência na ficha; a tarefa proíbe. |
| Fluxo de cookie atrás de proxy reverso | Não existe proxy reverso no `docker-compose.yml` (o único "proxy" é o `docker-socket-proxy` dos testes). |

---

## 3. Inventário da `developer`

### 3.1 Fichas (`features/*.json`) [VERIFICADO]

Resumo do `hx state`: **24 passing · 0 in_progress · 6 not_started · 0 blocked · 0 regressed**.

| ID | Título (resumido) | Estado | Responsável | Onda | Depende de | plano | progress |
|---|---|---|---|---|---|---|---|
| ACE-01 | Login individual e saída | passing | arthurlleite | 2 | NUC-01, DB-01 | sim | sim |
| ACE-02 | Contador por convite e atribuição | passing | jvsauma | 2 | ACE-01, CAD-03, DB-01, NUC-03 | sim | sim |
| ACE-03 | Contador vê só a sua carteira | not_started (PR #98 aberto) | arthurlleite | 2 | ACE-02, NUC-02 | não* | não* |
| ACE-04 | Revogar acesso ao reatribuir | not_started | marrathomaz | 2 | ACE-02, ACE-03 | não | não |
| ACE-05 | Link do cliente com validade | not_started | camposs04 | 2 | ACE-02, NUC-02, NUC-03 | não | não |
| ADM-01 | Escritório e chefe por comando | passing | jvsauma | 2 | DB-01, ACE-01 | sim | sim |
| CAD-01 | Validar CNPJ | passing | marrathomaz | 1 | — | sim | sim |
| CAD-02 | Ler plano de contas TXT | passing | marrathomaz | 1 | — | sim | sim |
| CAD-03 | Cadastrar cliente | passing | caio-nascime | 2 | CAD-01, ACE-01, NUC-02 | sim | sim |
| CAD-04 | Contas bancárias do cliente | passing | jvsauma | 2 | ACE-02, NUC-02, DB-02 | sim | sim |
| CAD-05 | Carregar plano TXT no cliente | not_started | marrathomaz | 2 | CAD-02, HAR-05, DB-04, ACE-02, NUC-02 | não | não |
| CAD-06 | Conta transitória | not_started | RaissaOliveira19 | 2 | CAD-05 | não | não |
| CAD-07 | Sócios do cliente | not_started (PR #96 aberto) | marrathomaz | 2 | ACE-02, NUC-02 | não* | não* |
| DB-01 | Tabelas de identidade e carteira | passing | guin409 | 1 | NUC-01 | sim | sim |
| DB-02 | Tabelas de cadastro e plano | passing | RaissaOliveira19 | 1 | DB-01 | sim | sim |
| DB-03 | Tabelas de competência e link | passing | camposs04 | 1 | DB-01 | sim | sim |
| DB-04 | Código reduzido e tipo na conta | passing | caio-nascime | 2 | DB-02, NUC-03, ACE-02 | sim | sim |
| HAR-02 | Filtro do `hx state` | passing | caio-nascime | 1 | — | sim | sim |
| HAR-03 | Fixtures e gabarito sintéticos | passing | camposs04 | 2 | HAR-04 | sim | sim |
| HAR-04 | Validação de fichas e check-clean | passing | caio-nascime | 1 | — | sim | sim |
| HAR-05 | Plano sintético em TXT | passing | RaissaOliveira19 | 2 | HAR-03 | sim | sim |
| HX-10 | verify e check-clean na CI | passing | caio-nascime | 1 | — | sim | sim |
| HX-11 | Espelhar fichas no Project | passing | caio-nascime | 1 | — | sim | **não** |
| HX-12 | Workflow do sync sem expor chave | passing | caio-nascime | 1 | HX-11 | sim | **não** |
| IA-01 | Anonimizar descrições | passing | arthurlleite | 1 | — | sim | sim |
| IA-02 | Enviar à IA só texto anonimizado | passing | caio-nascime | 2 | IA-01, HAR-03 | sim | sim |
| NUC-01 | Ambiente da API e do banco | passing | camposs04 | 1 | — | sim | sim |
| NUC-02 | Regra de acesso | passing | caio-nascime | 1 | — | sim | sim |
| NUC-03 | Isolamento no banco (RLS) | passing | jvsauma | 2 | NUC-01, CAD-03, DB-01, ACE-01, DB-02, DB-03, ADM-01 | sim | sim |
| WEB-01 | Ambiente do front-end | passing | jvsauma | 1 | NUC-01 | sim | sim |

\* Existem nas branches dos PRs, não na `developer`.

**Fichas `passing` sem teste ou com teste fraco [VERIFICADO]:** todas as 24 fichas `passing` apontam em `verificacao` para um arquivo de teste que existe. Procurei por AST funções `test_*` sem `assert`, `pytest.raises` nem `pytest.fail`: só 2 (`tests/ci/test_pr_workflow.py:276` e `tests/ci/test_project_sync_workflow.py:528`), e as duas provam por exceção (cada regra levanta erro se o workflow for inválido). **Nenhuma ficha `passing` com prova vazia.** Não avaliei critério a critério se cada teste prova exatamente o exemplo da ficha [NÃO VERIFICADO].

### 3.2 Módulos de `src/lastro/` [VERIFICADO]

| Módulo | Arquivos | Linhas .py | O que faz |
|---|---|---|---|
| `access` | 7 | 1.737 | Login, sessão (Argon2, token com hash), escritório+chefe por comando (`admin.py`), equipe, convite, aceite, atribuição, responsável. |
| `ai` | 6 (+ YAML) | 751 | Anonimização (CPF, CNPJ, agência, conta, nomes por nível), gateway que agrupa por cliente, monta o pedido e valida a resposta contra a lista de contas. **Só a porta `LLMClient`; nenhum adaptador real.** |
| `api` | 4 | 954 | App FastAPI, 16 rotas em um único `routes.py`, tratadores de erro RFC 9457, exportador do OpenAPI. |
| `core` | 6 | 328 | Configuração, banco (engine preguiçosa, `use_firm` para RLS), regra de acesso (NUC-02). |
| `registry` | 10 (+ CSV de bancos) | 1.669 | CNPJ, cliente, conta bancária, leitor do plano TXT (CAD-02). **Não grava plano no banco.** |
| `classification` | 1 | 0 | **vazio** |
| `export` | 1 | 0 | **vazio** |
| `observability` | 1 | 0 | **vazio** |
| `parsing` | 1 | 0 | **vazio** |
| `questions` | 1 | 0 | **vazio** |
| `review` | 1 | 0 | **vazio** |
| `uploads` | 1 | 0 | **vazio** |
| `validation` | 1 | 0 | **vazio** |
| `worker` | 1 | 0 | **vazio** |

Front (`web/src/pages/`): `Home.tsx` (40 linhas, só mostra a saúde da API); `SignIn`, `Invitation`, `NotFound`, `ManagerHome`, `AccountantHome`, `ClientUpload` têm **5 linhas cada** (só um título). [VERIFICADO]

**Testes por pasta** (funções `test_*`, contagem estática na 60d3f36; total 355): `harness` 149 · `access` 58 · `registry` 46 · `ci` 40 · `core` 30 · `ai` 27 · `web` 5 · `api`, `classification`, `export`, `observability`, `parsing`, `questions`, `review`, `uploads`, `validation`, `worker`: **0**. [VERIFICADO] (os testes de rota ficam em `tests/access` e `tests/registry`; a 424bb38 acrescenta `tests/harness/test_xdist_conftest.py`.)

### 3.3 Migrations (`migrations/versions/`) [VERIFICADO]

| Revisão | down_revision | O que cria |
|---|---|---|
| 0001 | — | Privilégios base do papel `lastro_app`. |
| 0002 | 0001 | `escritorio`, `usuario`, `membro`, `cliente`, `sessao`, `convite`, `atribuicao` (DB-01). |
| 0003 | 0002 | `plano_contas`, `conta_contabil`, `conta_bancaria`, `socio`; colunas de configuração no `cliente` (DB-02). |
| 0004 | 0003 | `competencia`, `link_cliente` (DB-03). |
| 0005 | 0004 | RLS **forçada** nas 12 tabelas com escritório; 4 funções `SECURITY DEFINER` (sessão, vínculos, convite, login); tira do `lastro_app` a leitura de `usuario.credencial_hash` (NUC-03). |
| 0006 | 0005 | Função `buscar_link_por_hash` (NUC-03 c8). **Ainda não é usada por nenhum código.** |
| 0007 | 0006 | Função "a pessoa já criou a senha?" (ACE-02). |
| 0008 | 0007 | `conta_contabil.codigo_reduzido` e `conta_contabil.tipo` (S/A) (DB-04). |

`alembic heads` → **`0008 (head)`, uma só cabeça.** Nenhuma branch aberta cria migration.

---

## 4. Rotas

### 4.1 Tabela completa (`src/lastro/api/routes.py`, prefixo `/api/v1`) [VERIFICADO no código e, onde marcado, em execução]

Autenticação "sessão" = cookie `lastro_session` (`HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/api`, `Max-Age` 12 h). Erros em `application/problem+json`. "Responsável" = só o responsável ativo pelo cliente (chefe ou contador, P-09).

| Método | Caminho | Ficha | Auth | Papéis | Corpo | Respostas | Fumaça |
|---|---|---|---|---|---|---|---|
| GET | `/health` | NUC-01 | nenhuma | — | — | 200 `{api, database}`; 503 "O banco de dados não está respondendo…" | 200 ✔ |
| POST | `/session` | ACE-01 | nenhuma | — | `{username, password}` | 200 identidade + cookie; 401 "Usuário ou senha incorretos."; 409 "Este usuário está em mais de um escritório…" | 200/401 ✔ |
| GET | `/session` | ACE-01 | sessão | chefe, contador | — | 200; 401 "Entre para continuar." / "Sua sessão terminou. Entre de novo." | 200/401 ✔ |
| DELETE | `/session` | ACE-01 | sessão | chefe, contador | — | 204 (apaga cookie); 401 | 204 ✔ |
| POST | `/clients` | CAD-03 | sessão | chefe | `{name, cnpj}` | 201; 403 "Só o chefe do escritório pode fazer isso."; 409 "Este CNPJ já está cadastrado…"; 422 mensagem do CNPJ/nome | 201/409/422 ✔ |
| GET | `/clients` | CAD-03 | sessão | chefe (todos do escritório), contador (só carteira) | — | 200 lista | ✔ |
| GET | `/clients/{client_id}` | CAD-03 | sessão | responsável | — | 200; 403 "Atribua este cliente a você…" (chefe não responsável); 404 "Você não tem acesso a este cliente." | 404 ✔ |
| POST | `/clients/{id}/bank-accounts` | CAD-04 | sessão | responsável | `{bank, nickname, first_month?, last_month?}` | 201; 403; 404; 409 "Já existe uma conta com este apelido…"; 422 (banco, mês) | 201/403/409/422 ✔ |
| GET | `/clients/{id}/bank-accounts` | CAD-04 | sessão | responsável | — | 200; 403; 404 | 403/404 ✔ |
| PATCH | `/clients/{id}/bank-accounts/{account_id}` | CAD-04 | sessão | responsável | campos parciais | 200; 403; 404; 409; 422 | 200 ✔ |
| POST | `/accountants` | ACE-02 | sessão | chefe | `{name, username}` | 201 + código do convite (uma vez); 403; 409 "Este usuário já existe…"; 422 | 201 ✔ |
| GET | `/accountants` | ACE-02 | sessão | chefe | — | 200 equipe (inclui o chefe) | 200 ✔ |
| POST | `/accountants/{member_id}/invitation` | ACE-02 | sessão | chefe | — | 201 novo código; 403; 404; 409 "Este contador já criou a senha." | não testei |
| DELETE | `/accountants/{member_id}/invitation` | ACE-02 | sessão | chefe | — | 204; 403; 404 | não testei |
| POST | `/invitations/accept` | ACE-02 | **nenhuma** | — | `{invitation_code, username, password}` | 200 "Senha criada. Agora é só entrar."; 404 "Este convite não vale mais…"; 422 | 200/404/422 ✔ |
| POST | `/clients/{id}/assignment` | ACE-02 | sessão | chefe | `{member_id}` | 201; 403; 404; 409 "Este cliente já tem um responsável…" | 201/403/404 ✔ |
| GET | `/clients/{id}/assignment` | ACE-02 | sessão | chefe e contador do escritório | — | 200 `{responsible}` ou `null`; 404 | 200 ✔ |

Não há outro roteador no projeto (`app.py:53` inclui só `routes.router`).

### 4.2 OpenAPI e schema do front [VERIFICADO]

- Gerei o OpenAPI com `render_openapi()` dentro do container da API: **idêntico byte a byte** ao `docs/api/openapi.json` versionado (43.211 bytes). **Não está desatualizado.**
- `web/src/api/schema.d.ts` tem as mesmas 10 rotas. O teste `tests/web/test_web_foundation.py:268` regenera os dois e falha se diferirem do versionado; **passou** no `hx verify` da 424bb38, então o schema do front está em dia e o front compila (`pnpm install`, lint, Vitest e build rodam no mesmo arquivo de teste, `:177`).

### 4.3 Rotas faltando para a demo [VERIFICADO: não existem]

| Necessidade da demo | Existe? | Observação |
|---|---|---|
| Gerar, abrir e invalidar link do cliente | não | ACE-05 `not_started`; tabelas (0004) e busca pelo hash (0006) prontas. |
| Envio de extrato pelo contador | não | Sem ficha. Exige `python-multipart` (ausente no `pyproject.toml`). |
| Envio de extrato pelo cliente (sem login, pelo link) | não | Sem ficha (RF-ENV-02). |
| Leitura de OFX | não | Sem ficha (RF-LEI-01/02); `parsing/` vazio. |
| Conferência de saldo | não | Sem ficha (RF-VAL-01); `validation/` vazio. |
| Listar sugestões / movimentações | não | Sem ficha (RF-REV-01); sem tabela. |
| Aceitar ou trocar conta | não | Sem ficha (RF-REV-02). |
| Regras (criar, listar, aplicar) | não | Sem ficha (RF-CLA-02a/03, RF-APR-01). |
| Carga do plano de contas | não | CAD-05 `not_started`; o leitor (CAD-02) existe, a gravação não. |

### 4.4 Rotas sem teste de ponta a ponta

Todas as 16 rotas têm testes de API nas pastas `tests/access` e `tests/registry` (ASGI em processo) [VERIFICADO por grep dos caminhos]. **Nenhuma** tinha sido testada com servidor real, banco real e cliente HTTP real até este diagnóstico; o roteiro da §9.5 cobriu 14 das 16. Não exercitei `POST` e `DELETE /accountants/{id}/invitation`.

---

## 5. Branches e PRs não mergeados [VERIFICADO]

| Branch / PR | Ficha | Commits à frente / atrás da dev | Último commit | Testes | CI do PR | Revisão | Conflito com `developer` (424bb38) | `hx verify` no merge de teste |
|---|---|---|---|---|---|---|---|---|
| `feat/ACE-03-…` / **#98** | ACE-03 | 6 / 3 | 30/11 16:32, arthurlleite | `tests/access/test_carteira.py` (368 linhas) | verify ✔, check-clean ✔ | **mudanças pedidas** (RaissaOliveira19: escopo) | **nenhum** | **OK** (5 min 35 s) |
| `feat/CAD-07-…` / **#96** | CAD-07 | 10 / 3 | 30/11 19:43, marrathomaz | `tests/registry/test_socios.py` (582 linhas) | verify ✔, check-clean ✔ | **mudanças pedidas** (descrição do PR sobre `tests/`) | **nenhum** | **OK** (4 min 58 s) |
| `chore/IA-03-…` / **#97** | IA-03 (ficha nova) | 2 / 3 | 30/11 21:09, arthurlleite | só ficha e docs | verify ✔, check-clean ✔ | **mudanças pedidas** (exemplos de telefone) | nenhum | não se aplica (sem código) |
| `feat/DB-03-…` (sem PR) | DB-03 | 5 / 18 | 25/11 | — | — | — | 7 arquivos (docs, plano, progress, teste) | **não mergear**: já entrou por squash no #72; branch órfã, pode ser apagada. |
| `main` | — | 1 / 35 | 22/11 | — | — | — | — | `main` está 35 commits atrás da `developer`. |

**Conflitos entre os PRs abertos** (`git merge-tree`): ACE-03 × CAD-07 conflitam em **`docs/api/openapi.json`, `web/src/api/schema.d.ts` e `docs/modulos/registry.md`**. O `routes.py` mescla sozinho. Os dois primeiros são gerados: resolve-se rodando `pnpm run gerar:api` depois do merge, não à mão.

**Migrations:** nenhuma branch aberta cria migration; sem risco de duas cabeças hoje. O próximo número livre é **0009**, e o trabalho da demo vai precisar dele (tabelas de extrato/movimentação/regra): combine um dono.

**Fichas `in_progress` sem branch:** nenhuma (não há `in_progress` na `developer`). **Branches com trabalho e ficha `not_started` na `developer`:** ACE-03 e CAD-07 (normal: o `passing` está na branch e chega com o merge).

**Ordem de merge sugerida:**
1. **#98 ACE-03** (menor; muda `GET /clients` para incluir o responsável).
2. **#96 CAD-07**: atualizar com a `developer`, rodar `pnpm run gerar:api`, conferir `registry.md`.
3. **#97 IA-03** (só documentação; não bloqueia nada).
4. Apagar `feat/DB-03-…` remota e atualizar a `main` se ela for usada na apresentação.

---

## 6. Fichas `not_started` e caminho crítico

| Ficha | Dono | Depende de (estado) | Pode iniciar agora? | O que bloqueia |
|---|---|---|---|---|
| ACE-03 | arthurlleite | ACE-02 ✔, NUC-02 ✔ | já iniciada (PR #98) | revisão do PR |
| ACE-04 | marrathomaz | ACE-02 ✔, **ACE-03 ✗** | **não** (`hx feature start` recusa por dependência) | merge da ACE-03 |
| ACE-05 | camposs04 | ACE-02 ✔, NUC-02 ✔, NUC-03 ✔ | **sim** | perguntas abertas ACE-05/Q1 (quem cria a competência) e Q2 (onde configurar a validade), `DECISIONS.md:163-164` |
| CAD-05 | marrathomaz | CAD-02 ✔, HAR-05 ✔, DB-04 ✔, ACE-02 ✔, NUC-02 ✔ | **sim** | dependência `python-multipart` para receber arquivo; dona também está na CAD-07 (WIP=1) |
| CAD-06 | RaissaOliveira19 | **CAD-05 ✗** | não | CAD-05 |
| CAD-07 | marrathomaz | ACE-02 ✔, NUC-02 ✔ | já iniciada (PR #96) | revisão do PR |

(Conferi a regra de dependência em `tools/harness.py`, função `cmd_feature_start` → `_exigir_dependencias_prontas`. Não rodei o `start`, que cria branch e muda a ficha.)

**Cadeia de bloqueio:** ACE-03 → ACE-04 · CAD-05 → CAD-06 · ACE-05 → (envio do cliente, sem ficha) → (leitura OFX, sem ficha) → (conferência, sem ficha) → (classificação, sem ficha) → (revisão, sem ficha) → (exportação, sem ficha).

**Caminho crítico até classificar de ponta a ponta:**
`CAD-05 (plano no banco)` ∥ `tabelas de extrato+movimentação (0009)` → `leitura OFX` → `conferência de saldo` → `regras por palavra-chave` → `IA (adaptador + provedor)` → `revisão (listar/aceitar/trocar)`. O envio pelo link (ACE-05 + upload) é necessário para a demo "cliente envia", mas não para classificar: o contador pode enviar.

**Requisitos Must sem ficha nenhuma** [VERIFICADO cruzando `requisitos_lastro.json` com `features/*.json`]: RF-ENV-02, 03, 04 · RF-LEI-01 a 05 · RF-VAL-01 a 05 · RF-AVI-01 · RF-CLA-01, 02a, 02b, 02c, 03, 04, 05, 06, 07, 09, 10 · RF-MAQ-01 · RF-PER-01 a 05 · RF-APR-01 a 03 · RF-REV-01 a 04 · RF-EXP-01 a 04. São **42 dos 56 Must**: todo o núcleo do produto (extrato, leitura, conferência, classificação, perguntas, revisão, exportação).

---

## 7. Processos completos no backend

### 7.1 Primeiro acesso: escritório e chefe por comando (ADM-01) — **completo** [VERIFICADO]
- Comando `python -m lastro.access.admin criar-escritorio --escritorio … --usuario … --nome …`, senha só por `LASTRO_SENHA_CHEFE` ou digitada (`src/lastro/access/admin.py:1-8`).
- Execução real: sem senha → saída 2 com "Defina a senha do chefe na variável LASTRO_SENHA_CHEFE."; com senha → saída 0; login repetido (maiúsculas) → saída 1 "O usuário … já existe. Nada foi alterado.".
- Teste: `tests/access/test_office_admin.py`. Falta: nada para a demo.

### 7.2 Login, sessão e saída (ACE-01) — **completo** [VERIFICADO]
- `POST/GET/DELETE /session`. Real: 401 com senha errada, 200 com cookie, 401 depois da saída com o mesmo cookie.
- Teste: `tests/access/test_login.py`. Pendência: **sem limite de tentativas** de login (nenhum código de rate limit em `src/`).

### 7.3 Contador por convite, aceite e atribuição (ACE-02) — **completo** [VERIFICADO]
- `POST /accountants` → código uma vez; `POST /invitations/accept` (sem sessão); `POST /clients/{id}/assignment`. Real: senha curta 422, aceite 200, reuso 404, contador atribuindo 403, chefe de outro escritório 404.
- Teste: `tests/access/test_cadastro_contador.py`. Falta para a demo: tela de convite no front (página de 5 linhas).

### 7.4 Cliente (CAD-03) e contas bancárias (CAD-04) — **completo** [VERIFICADO]
- Real: CNPJ inválido 422, criação 201, CNPJ repetido 409, conta 201, apelido repetido 409, banco inexistente 422, mês inválido 422, PATCH 200.
- **Atenção para a demo:** o chefe **não** cadastra nem lista contas bancárias de cliente que não está atribuído a ele (403 "Atribua este cliente a você para fazer isso."). É a regra P-09, mas o roteiro precisa atribuir o cliente antes.
- Testes: `tests/registry/test_cliente.py`, `tests/registry/test_contas_bancarias.py`.

### 7.5 Plano de contas: leitura TXT (CAD-02) — **completo**; carga no banco (CAD-05) — **ausente** [VERIFICADO]
- `registry.service.read_chart_of_accounts(bytes|Path)` lê os 3 planos sintéticos da HAR-05: **23 contas cada, 0 erros, 0 avisos, sem recusa.**
- Não há rota, serviço nem repositório que grave `plano_contas`/`conta_contabil`. Teste da leitura: `tests/registry/test_plano_txt.py`.

### 7.6 Isolamento por escritório e carteira (NUC-02, NUC-03) — **completo** [VERIFICADO]
- A API conecta como **`lastro_app`** (vi em `pg_stat_activity`); `lastro_app` e `lastro_owner` não são superusuário nem têm `BYPASSRLS`.
- Como `lastro_app` **sem escritório**: `cliente`, `conta_bancaria`, `escritorio`, `membro` → **0 linhas**; ler `usuario.credencial_hash` → "permission denied"; inserir cliente → "new row violates row-level security policy".
- Pela API: chefe B lista `[]`, abrir/listar contas/atribuir cliente de A → 404 com o mesmo corpo de inexistente.
- Testes: `tests/core/test_regra_acesso.py`, `tests/core/test_isolamento_banco.py`.
- Ressalva: a tabela `usuario` não tem RLS (é global por desenho; a proteção é por coluna).

### 7.7 Link do cliente — tabelas e busca (DB-03, NUC-03) **completo**; geração e uso (ACE-05) **ausente** [VERIFICADO]
- Tabelas `competencia` e `link_cliente` (0004), função `buscar_link_por_hash` (0006). Nenhum código chama a função; nenhuma rota; nada grava `competencia`.

### 7.8 Anonimização e envio à IA (IA-01, IA-02) — **parcial** [VERIFICADO]
- Feito: anonimização (CPF, CNPJ, agência, conta, pseudônimo de nomes por nível; `NAME_PROTECTION_LEVEL` inválido impede a API de subir), gateway por cliente, pedido sem id de escritório/cliente, resposta validada contra as contas do cliente (código desconhecido vira "não sei").
- **Falta para uma chamada real:** (1) **decisão do provedor** (em aberto no `AGENTS.md` §1); (2) um adaptador que implemente `LLMClient.suggest` (`src/lastro/ai/contracts.py:123-127`), com chave por variável de ambiente, timeout e prompt; (3) a porta é **síncrona**: chamada HTTP dentro de rota `async` bloqueia o servidor; usar thread ou trocar a porta (mudança de contrato, regra 11); (4) dependência do SDK ou de `httpx` no grupo principal (hoje `httpx` está só no grupo `dev`); (5) quem chama `suggest_accounts`: não existe classificação nem movimentação.
- Testes: `tests/ai/test_anonimizar.py`, `tests/ai/test_gateway_vazamento.py` (com cliente falso; nenhum chama rede).

### 7.9 Fixtures sintéticas (HAR-03, HAR-05) — **completo** [VERIFICADO]
- `hx fixtures build` gravou 12 arquivos (semente 1): `cadastro.json`, 4 OFX (1.02 SGML), 4 gabaritos (com `conta_correta` por movimentação) e 3 planos TXT. `fixtures/` está no `.gitignore`.
- **Achado para a demo:** os OFX trazem só o **saldo final** (`LEDGERBAL`), não o inicial. O gabarito tem `saldo_inicial_centavos`, mas o arquivo que o cliente envia não. Ver §11.

---

## 8. Riscos e problemas encontrados

| # | Gravidade | Descrição | Evidência | Impacto na demo | Correção sugerida |
|---|---|---|---|---|---|
| 1 | **crítica** | Fluxo da demo inexistente no backend: envio, leitura OFX, conferência, regras, revisão. 9 de 14 módulos vazios; 42 de 56 Must sem ficha. | §3.2; `src/lastro/{parsing,validation,classification,review,uploads}/__init__.py` com 0 linhas | Sem isso não há demo do produto. | Cortar o escopo hoje (§10) e criar as fichas mínimas antes do código (regra 9). |
| 2 | **crítica** | Provedor de LLM não decidido e sem adaptador. | `AGENTS.md` §1 ("Em aberto: … provedor de LLM"); `src/lastro/ai/contracts.py:123` só a porta | Passo 5 da demo impossível sem decisão. | Decisão humana hoje; adaptador pequeno atrás da porta existente. |
| 3 | **alta** | Front não alcança a API: Vite sem `proxy`, `VITE_API_URL` vazio (caminho relativo cai no próprio Vite) e API sem CORS (preflight `OPTIONS /session` → **405**, sem `Access-Control-Allow-Origin`). | `web/vite.config.ts` (sem `server.proxy`); `web/.env.example`; `src/lastro/api/app.py:47-53`; fumaça `[cors]` | Nenhuma tela consegue logar ou listar. | `server.proxy: {'/api': 'http://localhost:8000'}` no Vite (mesma origem, cookie funciona) em vez de CORS. |
| 4 | **alta** | Telas são esboços de 5 linhas; só a Home chama a API. | `web/src/pages/**` (§3.2) | Revisão e envio do cliente precisam de tela. | Uma tela de revisão e uma de envio, sem polimento; ou demo pelo `/docs`. |
| 5 | **alta** | OFX não traz saldo inicial; a conferência "inicial + movimentos = final" (RF-VAL-01, regra 4) fica tautológica no primeiro mês. | `fixtures/ofx/EMP-1-01.ofx` (só `LEDGERBAL`); `requisitos` RF-VAL-01/03 | A regra 4 exige conferir antes de classificar. | Decisão humana (§11): usar saldo do mês anterior, saldo informado pelo contador, ou só conferir linha a linha. |
| 6 | **alta** | Todas as rotas vivem em um `routes.py` (852 linhas). ACE-03, CAD-07 e o trabalho da demo vão editar o mesmo arquivo; ACE-03×CAD-07 já conflitam nos gerados. | `git merge-tree` (§5); `src/lastro/api/routes.py` | Conflitos em série nos próximos 3 dias. | Mergear ACE-03 e CAD-07 hoje e, em seguida, separar um roteiro por módulo (issue `contrato:`, regra 11). |
| 7 | **média** | Falta `python-multipart` (FastAPI exige para `UploadFile`/`Form`); também não há leitor OFX nem gerador de Excel. | `pyproject.toml:7-19`; `uv.lock` sem `python-multipart` | CAD-05 e envio de extrato não sobem sem ele. | Adicionar ao `pyproject.toml` + `uv.lock` no primeiro PR que receber arquivo. |
| 8 | **média** | Cookie com `Secure` fixo: um cliente HTTP comum (Python `http.cookiejar`) **não reenvia** o cookie por `http://` → 401. Navegadores aceitam em `localhost`, mas em host HTTP de rede (ex.: IP da sala) o login "não pega". | `src/lastro/api/routes.py:469-477`; fumaça `[jar] … -> 401` | Demo fora de `localhost` sem HTTPS quebra o login. | Apresentar em `localhost` ou com HTTPS; não desligar `Secure` às pressas. |
| 9 | **média** | O container da API recebe `MIGRATIONS_DATABASE_URL` (senha do dono das tabelas) e roda as migrations ao subir. | `docker-compose.yml:17,20`; `env` no container | Nenhum para a demo; risco se for para hospedagem. | Separar o passo de migração antes de hospedar (já anotado como "dev only" no compose). |
| 10 | **média** | `.env.example` traz senhas `exemplo-troque-*`; copiadas sem troca, viram senha real. | `.env.example:7,10,11,14,16` | Baixo em máquina local. | Gerar senhas no `cp` ou recusar subir com o valor de exemplo. |
| 11 | **média** | Sem limite de tentativas de login. | grep sem resultado em `src/` | Nenhum na demo. | Ficha futura. |
| 12 | **média** | PRs #96, #97, #98 com mudanças pedidas; ACE-04 e CAD-06 dependem deles na cadeia. | `gh pr list` (§5) | Atrasa ACE-04/CAD-06 (não essenciais à demo). | Fechar as revisões hoje. |
| 13a | **baixa** | `hx verify` dentro de um `git worktree` no Windows falha em 2 testes do WEB-01 (`git ls-files` não acha o `.git` com caminho do Windows dentro do container). | §9.2; `tests/web/test_web_foundation.py:91` | Só para quem usa worktree. | Documentar no `docs/modulos/harness.md` ou usar clone. |
| 13 | **baixa** | `ruff format --check` acusaria 36 arquivos; não é cobrado na CI nem no `hx verify`. | `ruff format --check .` | Nenhum. | Decidir se formatação entra na CI; se sim, um PR só de formatação depois da demo. |
| 14 | **baixa** | `hx check-clean` pulou a verificação de nomes ("variável não definida"). | saída do `check-clean` | Lista de nomes proibidos não é conferida localmente. | Conferir se a CI define a variável [NÃO VERIFICADO]. |
| 15 | **baixa** | Branch remota `feat/DB-03-…` órfã (já mergeada por squash) e `main` 35 commits atrás. | `git rev-list` (§5) | Confusão sobre o que está "pronto". | Apagar a branch; atualizar `main` se for usada. |
| 16 | **baixa** | `layouts/` vazio, embora a D-05 cite `layouts/dominio.yaml`. | `ls layouts` | Exportação não está na demo. | Nada antes da demo. |
| 17 | **baixa** | HX-11 e HX-12 `passing` sem `progress/<ID>.md`. | §3.1 | Nenhum. | Criar os dois arquivos. |
| 18 | **baixa** | `AGENTS.md` regra 12 ainda manda comparar bibliotecas com "Python 3.12"; o projeto é 3.14. | `AGENTS.md:40`; `DECISIONS.md` §1 | Escolha de biblioteca pode usar o critério errado. | Corrigir o texto (já previsto como PR separado). |

---

## 9. Resultado da execução

### 9.1 `hx check-clean` (developer) [VERIFICADO]
```
AVISO: verificação de nomes pulada (variável não definida)
check-clean: 0 achado(s)
RESULTADO: OK
```

### 9.2 `hx verify` [VERIFICADO]
| Onde | Commit | Resultado | Tempo |
|---|---|---|---|
| Worktree da `developer` | 60d3f36 (antes do #95) | `ruff check` OK · pytest **553 passed, 2 failed** | 36 min 13 s |
| **Clone limpo da `developer`** | **424bb38** (atual) | `ruff check` OK · pytest OK · **RESULTADO: OK**; pytest direto: **560 passed, 9 warnings** | 4 min 52 s (com build) · pytest 3 min 42 s |
| Merge de teste `developer` + ACE-03 | 424bb38 + 43aa50b | **RESULTADO: OK** | 5 min 35 s |
| Merge de teste `developer` + CAD-07 | 424bb38 + 92a677e | **RESULTADO: OK** | 4 min 58 s |

Não testei os dois PRs mergeados juntos: conflitam nos arquivos gerados (§5) e resolver exige rodar `gerar:api`, que é trabalho do autor do segundo merge.

**As 2 falhas da 60d3f36 são de ambiente, causadas pela minha forma de rodar**, não de teste nem de código: `tests/web/test_web_foundation.py::test_web01_front_instala_lint_testes_e_build_no_conteiner` e `::test_web01_cliente_da_api_gerado_do_openapi_e_estavel` rodam `git ls-files` dentro do container, e o `.git` de um `git worktree` aponta para um caminho do Windows que o container não enxerga (`fatal: not a git repository: /app/C:/Users/caio1/LASTRO/.git/worktrees/wt-dev`). Num clone normal os dois passam (linha 2 da tabela). **Consequência prática:** `hx verify` dentro de `git worktree` no Windows falha nesses 2 testes; quem usar worktree precisa saber disso.

O ganho do #95 (perf-93) se confirmou: 36 min → ~4 min na mesma máquina.

Avisos do pytest (não falham): `starlette.testclient` com `httpx` obsoleto; `testcontainers.postgres` obsoleto; `SAWarning` de ciclo de FKs entre `cliente`, `conta_contabil` e `plano_contas` (`tests/access/test_identity_schema.py:911`).

### 9.3 `ruff` [VERIFICADO] (na 424bb38, imagem `dev`, ruff 0.17.6)
- `ruff check .` → `All checks passed!`
- `ruff format --check .` → `36 files would be reformatted, 183 files already formatted` (não cobrado pela CI).

### 9.4 Alembic, banco do zero [VERIFICADO] (PostgreSQL 18 descartável do `docker-compose.yml`)
- `docker compose up -d --build --wait` → `db` e `api` saudáveis em 1 min 19 s; o comando da API rodou `0001 → 0008` sem erro.
- `alembic heads` → `0008 (head)` · `downgrade -1` → `0007` · `upgrade head` → `0008` · `downgrade base` → sem erro · `upgrade head` → `0008`.
- `GET /api/v1/health` → `200 {"api":"up","database":"connected"}`.
- Variáveis: **obrigatórias** `DATABASE_URL` (a API não sobe sem ela), `MIGRATIONS_DATABASE_URL` (o Alembic recusa sem ela), `POSTGRES_PASSWORD`, `OWNER_DB_PASSWORD`, `APP_DB_PASSWORD` (sem padrão no compose). **Com padrão:** `NAME_PROTECTION_LEVEL=estrito` (valor inválido impede a API de subir), `LASTRO_CONVITE_HORAS=48`, `POSTGRES_USER=postgres`, `POSTGRES_DB=lastro`. Padrão inseguro: só os valores de exemplo do `.env.example` (#10).

### 9.5 Roteiro de fumaça HTTP (dados sintéticos; script em Python com `urllib`) [VERIFICADO]
Preparação: `criar-escritorio` para "Escritorio Ficticio Alfa" (`chefe.alfa`) e "Escritorio Ficticio Beta" (`chefe.beta`). CNPJ sintético com dígitos calculados.

| # | Passo | Resultado |
|---|---|---|
| 01 | login com senha errada | 401 "Usuário ou senha incorretos." |
| 02-03 | login chefe A; `GET /session` | 200, `role=manager`; cookie `HttpOnly; Max-Age=43200; Path=/api; SameSite=lax; Secure` |
| 04 | `GET /clients` sem cookie | 401 "Entre para continuar." |
| 05-07 | CNPJ inválido; criar cliente; CNPJ repetido | 422 · 201 · 409 |
| 08 | chefe cadastra conta bancária sem estar atribuído | **403** "Atribua este cliente a você para fazer isso." (P-09) |
| 09-10 | cadastrar contador; listar equipe | 201 (`convite_pendente`) · 200 |
| 11-13 | aceite com senha curta; aceite; reuso do convite | 422 · 200 · 404 |
| 14-16 | login contador; lista antes da atribuição; abrir cliente | 200 · `[]` · 404 |
| 17-19 | contador tenta atribuir; chefe atribui; consulta | 403 · 201 · 200 |
| 20 | contador lista clientes | 200, vê o cliente |
| 21-25 | conta bancária; apelido repetido (maiúsc./minúsc.); banco 999; mês 2026-13; PATCH | 201 · 409 · 422 · 422 · 200 |
| 26 | chefe lista contas (não é o responsável) | 403 |
| 27 | chefe lista clientes | 200 (vê todos do escritório) |
| 28-32 | chefe B: lista; abre, lista contas e atribui cliente de A | `[]` · 404 · 404 · 404 |
| 33 | `GET /clients/nao-e-uuid` | 404 (sem 500) |
| 34-35 | contador sai; reusa o cookie | 204 · 401 "Sua sessão terminou. Entre de novo." |
| jar | cliente com cookie jar padrão por `http://` | 401 (cookie `Secure` não reenviado) |
| cors | `OPTIONS /session` com `Origin: http://localhost:5173` | **405**, sem cabeçalho CORS |

**Divergência do fluxo real em relação aos testes:** nenhuma nas rotas. As únicas diferenças aparecem fora do que os testes cobrem: cookie `Secure` em cliente HTTP comum e ausência de CORS/proxy para o front.

### 9.6 CI [VERIFICADO]
`gh run list --branch developer`: **PR ✔ e Project sync ✔** em 424bb38 (01/12 02:01 UTC), em 60d3f36 e em 97dfc0d.

### 9.7 Interações entre mudanças recentes [VERIFICADO salvo indicação]
- Migrations 0005 a 0008 com testes antigos: os testes de schema da DB-01 fixam a revisão `0002` (`tests/access/conftest.py`), os demais usam `head`; **passam** no `hx verify` da 424bb38 (§9.2).
- Fixtures da HAR-05 × leitor da CAD-02: os 3 planos lidos sem erro (§7.5).
- Coluna `tipo` da DB-04 × testes da DB-02/DB-03: a DB-04 já está na `developer` e os testes de DB-02/DB-03 **passam** (§9.2).
- `perf-93` × branches abertas: as fixtures novas (`database_templates`) não quebram os testes de ACE-03 e CAD-07; os dois merges de teste passam (§9.2).

---

## 10. Aderência à demo de quinta

Estimativas para **uma pessoa que já conhece o código**, incluindo testes antes do código e o que as regras do `AGENTS.md` pedem (ficha, plano aprovado). Sem essas etapas, tire ~30 %.

| # | Passo | O que existe | O que falta | Esforço | Confiança | Fichas / módulos | Conflitos previstos |
|---|---|---|---|---|---|---|---|
| 1 | Contador gera o link (ACE-05) | Tabelas `competencia`/`link_cliente`, função `buscar_link_por_hash`, regra de acesso, ficha com 8 critérios | Serviço, rotas gerar/invalidar, criação da competência (Q1), validade configurável (Q2) | 6–10 h | média | ACE-05; `access`, `api` | `routes.py` com ACE-03/CAD-07 |
| 2 | Cliente abre o link e envia o OFX | Nada além do item 1 | Ficha nova (RF-ENV-02), rota sem login com o código, `python-multipart`, limite de 20 MiB (D-06), onde guardar o arquivo | 6–10 h | baixa | nova; `uploads`, `api` | `routes.py`, `pyproject.toml`/`uv.lock` |
| 3 | Leitura do OFX e gravação dos movimentos | Fixtures OFX sintéticas com gabarito | Ficha nova (RF-LEI-01/02), leitor OFX (biblioteca ou próprio), migration **0009** com tabelas de extrato e movimentação **com RLS forçada** como na 0005, conferência de saldo (regra 4) | 12–18 h | baixa | nova(s); `parsing`, `validation`, migrations | Número da migration (0009) com qualquer outra ficha que crie tabela |
| 4 | Regra exata e semelhança, sem IA | Nada | Ficha nova (RF-CLA-02a, 03, 04), tabela de regras/lançamentos aceitos, precedência (RF-CLA-09), origem e confiança (RF-CLA-06; limite D-08 pendente) | 10–14 h | baixa | nova(s); `classification` | migration 0009/0010 |
| 5 | IA real com descrição anonimizada | Anonimização, gateway, validação da resposta | **Decisão do provedor**, adaptador `LLMClient`, chave, timeout, porta síncrona em rota `async`, dependência | 4–8 h (depois da decisão) | média | IA-02 (extensão) ou ficha nova; `ai` | contrato da porta (regra 11) |
| 6 | Revisão: listar, aceitar, trocar conta, criar regra ao aceitar | Nada (backend e front) | Ficha(s) nova(s) (RF-REV-01/02, RF-APR-01), rotas, tela | back 8–12 h + front 12–20 h | baixa | nova(s); `review`, `api`, `web` | `routes.py`, `schema.d.ts`, `openapi.json` |
| 7 | Plano de contas no banco (semente, sem CAD-05 completa) | Leitor TXT (CAD-02), colunas da DB-04, planos sintéticos | Script de semente que lê o TXT e grava `plano_contas`/`conta_contabil` sob `use_firm` | 2–4 h (semente) · 8–12 h (CAD-05 inteira) | média | CAD-05; `registry` | CAD-07 mexe em `registry/service.py` e `repository.py` |
| — | Front mínimo ligado à API | Rotas dos 3 papéis, cliente gerado | Proxy do Vite, login, telas de envio e revisão | incluso em 6 + 2–3 h de ligação | média | WEB-01 (extensão) | — |

**Total aproximado: 60 a 110 h.** Com 7 pessoas e ~3 dias, cabe **se** o escopo for cortado e as decisões da §11 saírem hoje. O maior gargalo não é volume, é a **ordem**: 3 → 4 → 5 → 6 dependem uns dos outros e da migration 0009.

---

## 11. Perguntas que precisam de resposta humana

1. **Qual provedor de LLM** usar na demo (e quem guarda a chave)? Sem isso o passo 5 não sai. (`AGENTS.md` §1: "em aberto".)
2. **Saldo inicial do OFX:** o OFX sintético só traz o saldo final. Na demo, a conferência (regra 4) usa: (a) o saldo final do mês anterior já no sistema, (b) um saldo inicial digitado pelo contador, ou (c) só confere linha a linha? E a fixture deve passar a incluir saldo inicial?
3. **Escopo da demo:** o envio pelo cliente (link, passos 1–2) é obrigatório ou o contador pode enviar o OFX? Cortar os passos 1–2 economiza ~12–20 h.
4. **Exceção de processo para a demo:** as peças novas (envio, leitura, conferência, regras, revisão) precisam de ficha, plano aprovado e testes antes (regras 3 e 9). Vão criar as fichas hoje ou abrir uma branch de demo com regras próprias?
5. **Front ou `/docs`:** apresentar a revisão em tela React ou pela documentação interativa da API?
6. **ACE-05/Q1 e Q2** (`DECISIONS.md:163-164`): quem cria a competência e onde se configura a validade do link?
7. **D-08 (limite de confiança):** que valor usar na demo para separar "aplica" de "pergunta"?
8. **Onde a demo roda:** em `localhost` (cookie funciona) ou em outro host/IP sem HTTPS (cookie `Secure` não volta; risco #8)?
9. **Quem é o dono da migration 0009** e da divisão do `routes.py`?

---

## 12. Apêndice: comandos para repetir

Shell: Git Bash no Windows. `SP` = pasta temporária fora do repositório.

```bash
# Estado do Git
git fetch --all --prune
git log -1 --format='%H %ci %an %s' origin/developer
git branch -r --no-merged origin/developer
for b in $(git branch -r --no-merged origin/developer | grep -v HEAD); do
  git rev-list --count origin/developer..$b; git log -1 --format='%ci %an' $b
  git diff --stat origin/developer...$b
  git merge-tree --write-tree --name-only origin/developer $b
done
git merge-tree --write-tree --name-only origin/feat/ACE-03-mostrar-a-cada-contador-so-os-clientes-d origin/feat/CAD-07-cadastrar-os-socios-do-cliente-e-mostra
gh pr list --state open --json number,title,author,headRefName,reviewDecision,statusCheckRollup,mergeable
gh run list --branch developer --limit 6

# Worktree descartável
git worktree add --detach "$SP/wt-new" origin/developer
cd "$SP/wt-new"
python tools/harness.py state
python tools/harness.py check-clean
COMPOSE_PROJECT_NAME=lastrodiag python tools/harness.py verify
python tools/harness.py fixtures build

# Ruff (imagem dev já construída)
MSYS_NO_PATHCONV=1 docker run --rm -v "$SP/wt-new:/app" -w /app lastrodiag-dev sh -c 'ruff check .; ruff format --check .'

# Banco e API descartáveis (.env sintético em $SP/smoke.env, senhas inventadas)
DC="docker compose -p lastrosmoke --env-file $SP/smoke.env"
$DC up -d --build --wait
curl -s http://localhost:8000/api/v1/health
$DC exec -T api alembic heads
$DC exec -T api alembic downgrade -1 && $DC exec -T api alembic upgrade head
$DC exec -T api alembic downgrade base && $DC exec -T api alembic upgrade head
$DC exec -T -e LASTRO_SENHA_CHEFE='<senha sintética>' api python -m lastro.access.admin criar-escritorio --escritorio "Escritorio Ficticio Alfa" --usuario chefe.alfa --nome "Chefe Ficticio Alfa"
python "$SP/smoke.py"          # roteiro HTTP (urllib)
$DC exec -T db psql -U postgres -d lastro -Atc "select usename, count(*) from pg_stat_activity where datname='lastro' group by 1;"
$DC exec -T -e PGPASSWORD=<app> db psql -h 127.0.0.1 -U lastro_app -d lastro -Atc "select count(*) from cliente;"
$DC exec -T api python -c "from lastro.api.export_openapi import render_openapi; import sys; sys.stdout.write(render_openapi())" > "$SP/openapi-gerado.json"
diff <(tr -d '\r' < docs/api/openapi.json) "$SP/openapi-gerado.json"

# Leitor da CAD-02 contra os planos da HAR-05
PYTHONPATH=src python -I -c "import sys; sys.path.insert(0,'src'); from pathlib import Path; from lastro.registry.chart_txt import _read_chart_of_accounts as r; [print(p, len(r(p).accounts), r(p).refusal) for p in Path('fixtures/planos').glob('*.txt')]"

# hx verify confiável: CLONE (não worktree; ver risco 13a)
git clone -q --no-checkout . "$SP/cl-new"
git -C "$SP/cl-new" fetch -q "$PWD" refs/remotes/origin/developer && git -C "$SP/cl-new" checkout -q --detach FETCH_HEAD
(cd "$SP/cl-new" && COMPOSE_PROJECT_NAME=lastrodiagnew python tools/harness.py verify)
(cd "$SP/cl-new" && COMPOSE_PROJECT_NAME=lastrodiagnew docker compose run --rm -T dev pytest -q)

# Merge de teste (clone descartável, HEAD destacado; nenhuma ref do repositório alterada)
git clone -q --no-checkout . "$SP/cl-ace" && cd "$SP/cl-ace"
git fetch -q <repo> refs/remotes/origin/developer && git checkout -q --detach FETCH_HEAD
git fetch -q <repo> refs/remotes/origin/feat/ACE-03-mostrar-a-cada-contador-so-os-clientes-d
git -c user.name=diag -c user.email=diag@example.invalid merge -q --no-edit --no-ff FETCH_HEAD
COMPOSE_PROJECT_NAME=lastrodiagace python tools/harness.py verify     # idem CAD-07 em cl-cad

# Limpeza
$DC down -v
docker compose -p lastrodiag down -v
for p in lastrodiagnew lastrodiagace lastrodiagcad; do docker compose -p $p down -v; done
git worktree remove --force "$SP/wt-dev"   # idem wt-new, wt-ace, wt-cad
git worktree prune
rm -rf "$SP"/cl-*
```
