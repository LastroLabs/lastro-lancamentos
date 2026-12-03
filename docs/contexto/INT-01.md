# INT-01 · INTEGRAÇÃO, AMBIENTE E SMOKE: contexto para implementação

**Dono:** caio-nascime · **Janela:** Qua 19h → madrugada; smoke às 22h, Qui 06h e Qui 10h · **Módulo da ficha:** `api` (toca também `tools/demo.py`, `tools/harness.py` e `tests/harness/`) · **Junta:** INT-01, HAR-07 e o `hx demo smoke` · **Regras comuns:** `docs/contexto/README.md`.

**Atualizado em 02/12:** a função `reviewed_transaction_ids` e a regra de acesso das rotas novas saíram desta ficha e vieram na costura com a REV-01. Leia `docs/contexto/costura-INT-01-REV-01.md` antes de planejar.

## 0. Resumo

Liga as peças. Quando o extrato é gravado, a classificação roda em segundo plano, numa sessão própria. O contador pode classificar de novo sem perder o que revisou e consegue listar os extratos do mês. O `hx demo setup` passa a carregar o plano de contas e as contas das regras, e o `hx demo smoke` percorre o fluxo inteiro e diz em que passo parou.

## 1. Onde entra na demo

O cliente vê "Recebemos o extrato..." na hora. Segundos depois, a revisão do contador já tem 13 linhas por regra e o que a IA sugeriu. O smoke das 22h de quarta é o primeiro sinal de que a demo existe de ponta a ponta. Os das 06h e das 10h de quinta dizem se o ensaio pode começar.

## 2. Dependências

- **`depende_de` (`passing` às 19h):** DB-05, IA-05 (sua, mergeada ao meio-dia), HAR-06 (`demo_world`, `tools/demo.py`) e CAD-05.
- **Empilhada sobre:**
  - ENV-01: `receive_statement`, `list_transactions`, `list_uploads`, `set_classification_state` e o gancho `api/statement_flow.py::schedule_classification`, cujo corpo esta ficha preenche;
  - CLA-01: `classify_transactions`, `TransactionToClassify`, `current_suggestions`, `list_ledger_accounts`, `get_rule_accounts`, `partner_names`, `set_rule_account` e o comando `rule_accounts`;
  - Da CAD-05 (PR #105, `passing`, **no `depende_de`**, não é empilhada): a rota `POST /clients/{id}/chart-of-accounts`, usada no c8. Tem de estar mergeada antes do `start` (19h). Sem ela, o c8 não passa e o `hx feature verify INT-01` falha; o smoke das 22h ainda roda com o `demo_world` nos testes, mas o `hx demo setup` real fica sem plano.
- **Já pronto na `developer` (costura):** `review.service.reviewed_transaction_ids` e `api/client_access.py` (`docs/contexto/costura-INT-01-REV-01.md`).
- **Desbloqueia:** a rota de listar extratos e WEB-05 (o botão "Classificar de novo"). Ensaio de quinta.

## 3. O que já existe

| Onde | O que importa |
|---|---|
| `src/lastro/api/app.py` | `app.state.database`, `settings`, `name_protection_level`; IA-05 acrescenta `app.state.llm_client` |
| `src/lastro/core/db.py` | `Database.sessionmaker()`; `use_firm`. A sessão da requisição já fechou quando o `BackgroundTasks` roda: abra outra |
| `src/lastro/registry/service.py::get_client(db, membership, client_id, find_responsibles)` | Levanta `ClientNotFoundError` (404) ou `ClientNotAssignedError` (403) pela P-09. É a forma pública de autorizar o acesso ao cliente nas rotas novas |
| `src/lastro/api/routes.py` | `require_signed_in_member`, `_membership(member)`, `access.responsible_member_ids`, tratadores de 404/403 já registrados no app |
| ENV-01 | `api/statement_flow.py::schedule_classification(request, background_tasks, firm_id, client_id, statement_id)` (vazio); `uploads.service.*` |
| CLA-01 | Assinaturas em `docs/contexto/CLA-01.md` §4 |
| HAR-06 | `tools/demo.py` (`Api`, `UrllibApi`, `setup`, `DemoErro`), `hx demo ...` no `tools/harness.py`, `demo_world` |
| `fastapi.testclient.TestClient` | Roda as `BackgroundTasks` **depois** de devolver a resposta, na mesma chamada. No teste, quando o `post(...)` volta, a classificação já terminou |

## 4. O que criar

### 4.1 `api/statement_flow.py`

```python
async def classify_statement(database: Database, llm_client: LLMClient | None,
        level: NameProtectionLevel, firm_id: str, client_id: str, statement_id: str
        ) -> dict[str, int]: ...   # {"regra": n, "historico": n, "ia": n, "nenhuma": n}

def schedule_classification(request, background_tasks, firm_id, client_id, statement_id) -> None:
    background_tasks.add_task(classify_statement, request.app.state.database,
        request.app.state.llm_client, request.app.state.name_protection_level,
        firm_id, client_id, statement_id)
```

`classify_statement`:
1. `async with database.sessionmaker() as db:` e `use_firm(db, UUID(firm_id))`.
2. `uploads.list_transactions(db, firm_id, client_id, statement_id=statement_id)`.
3. Tira os ids de `review.service.reviewed_transaction_ids(...)` (4.2).
4. Lê `registry.list_ledger_accounts`, `get_rule_accounts` e `partner_names`.
5. Monta `TransactionToClassify` e chama `classification.classify_transactions(..., now=datetime.now(UTC), level=level)`.
6. `uploads.set_classification_state(..., "concluida", ai_enabled=outcome.ai_enabled)` e devolve as contagens por origem.

Qualquer exceção: rollback, `set_classification_state(..., "falhou", None)` numa transação nova e `logger.warning("classificação: falha %s no extrato", type(e).__name__)`. Nunca propaga no `BackgroundTasks`. A API **não toca tabela** (I-7): tudo pelos serviços.

**Exceção à I-9 só até a demo (D7, `DECISIONS.md` §16):** sem fila. Se o processo cair entre gravar e classificar, o extrato fica `aguardando`, e o contador usa "Classificar de novo".

### 4.2 `review`: já pronto, só usar

`review.service.reviewed_transaction_ids(db, firm_id, client_id, transaction_ids) -> set[str]` já está implementada e testada. **Não reescreva e não edite** `review/` nem os testes da costura. "Revisada" é ter qualquer linha em `revisao`, inclusive `pendente`. Detalhes e exemplo para o `classify_statement` em `docs/contexto/costura-INT-01-REV-01.md`, seção 3.

As rotas de `statement_routes.py` autorizam com `AuthorizedClient` (`api/client_access.py`), seção 4 do mesmo guia.

### 4.3 Rotas (`api/statement_routes.py`)

| Rota | Quem | O que faz | Resposta |
|---|---|---|---|
| `GET /clients/{client_id}/statements?period=MM/AAAA` | responsável (P-09) | `registry.get_client(...)` para autorizar → `uploads.list_uploads(month)` | 200 `[{statement_id, bank_account_id, nickname, origin, received_at, transaction_count, closing_balance_cents, classification, ai_enabled}]`; período inválido → 422 "Informe a competência no formato MM/AAAA." |
| `POST /clients/{client_id}/statements/{statement_id}/classify` | responsável | autoriza → confere que o extrato é do cliente (está no `list_uploads` do mês dele ou `list_transactions` não vazio) → `await classify_statement(...)` na requisição | 200 `{regra, historico, ia, nenhuma}`; extrato de outro cliente → 404 com o mesmo corpo do cliente |

Os tratadores de 404/403 já estão no app (`routes.EXCEPTION_HANDLERS`). Depois: `cd web && pnpm run gerar:api` e versione.

### 4.4 HAR-07 no `tools/demo.py`

O `setup` ganha dois passos, idempotentes, depois dos da HAR-06:
1. **Plano:** para cada cliente, entra como o responsável; se `GET /clients/{id}/chart-of-accounts` vier vazio, faz `POST` multipart com `fixtures/planos/EMP-n.txt` (caminho do `plano_txt` do cadastro). O multipart vai montado à mão (biblioteca padrão: fronteira aleatória, `Content-Disposition: form-data; name="file"; filename="EMP-1.txt"`). Confira o nome do campo na rota da CAD-05.
2. **Contas das regras do EMP-1:** `firm_id` de `GET /session` e `client_id` de `GET /clients`. Uma função injetada `gravar_conta_da_regra(firm_id, client_id, tipo, conta)`. A real roda `docker compose exec -T api python -m lastro.registry.rule_accounts ...` para `tarifa_bancaria 4101` e `imposto 2102`; no teste, chama `set_rule_account`. O comando sobrescreve com o mesmo valor, então rodar de novo não muda nada.

"O ambiente já está pronto. Nada foi alterado." só quando a HAR-06 já estava pronta **e** os 3 planos já existiam.

### 4.5 `hx demo smoke`

`tools/demo.py::smoke(api, ...) -> tuple[list[str], int]`, ligado a `hx demo smoke` no `tools/harness.py`. Passos, cada um com `OK`, `FALHOU` ou `PULADO`, parando no primeiro `FALHOU`:

1. API no ar (`GET /health`).
2. Ambiente pronto (`setup` completo).
3. Link gerado (`POST /clients/{id}/links {period: "10/2026"}` como `contador_a`).
4. PDF recusado com a mensagem certa (`POST /publico/{code}/statements` com `fixtures/demo/EMP-1-01.pdf` → 422 e o texto da LEI-01). Sem o PDF gerado: rode `hx demo pdf` antes.
5. Extrato recebido (`EMP-1-01.ofx` → 201 com 30). 409 "já recebido" conta como OK ("já recebido antes"), para o smoke rodar de novo no mesmo banco.
6. Classificação concluída: `GET /clients/{id}/statements?period=10/2026` até `classification == "concluida"`, no máximo 30 s.
7. Quadro da revisão (`GET /clients/{id}/review?period=10/2026`). `404`/`405` da rota inexistente → `PULADO (a revisão ainda não está na API)`. Com a rota: "Prontas N · Pendentes M".

Saída 0 se nenhum `FALHOU`. Nunca imprime código do link, senha, CNPJ nem descrição.

## 5. Critérios → testes

| Critério | Teste | Como montar |
|---|---|---|
| c1 a c7 | `tests/api/test_api_demo_flow.py::test_int01_*` | `demo_world` + `set_rule_account` (tarifa e imposto) direto pelo serviço; `app = create_app(world.settings)`; `app.state.llm_client = IAFalsa(...)` (ou `None` no c3); link por `POST /clients/{id}/links` como `contador_a`; envio por `world.app_client(app=app)`; asserções por `current_suggestions` e `list_uploads` em sessão própria |
| c4 | `::test_int01_falha_da_ia_nao_afeta_envio` | IA falsa com `suggest` levantando `TimeoutError`; `caplog` sem descrição, nome do arquivo e código |
| c5 | `::test_int01_classificar_de_novo_preserva_revisado` | `INSERT INTO revisao` como superusuário para 14 movimentações (13 regra `aceitar` + 1 `trocar` para 4102); segunda IA falsa respondendo pelo gabarito |
| c7 | `::test_int01_pedido_a_ia_anonimizado_ponta_a_ponta` | Procure nos pedidos gravados: dígitos do CPF/CNPJ da TED (lidos do gabarito), `world.firm_id(...)`, `world.client_id(...)`, "SOCIO TESTE" |
| c8, c9 | `tests/harness/test_demo_smoke.py` | `Api` sobre `TestClient` (como no teste da HAR-06), com `criar_escritorio` e `gravar_conta_da_regra` injetados; no c9, uma `Api` que devolve 500 no POST do extrato |

## 6. Passo a passo

1. Às 19h: `hx feature start INT-01`; empilhe ENV-01 e CLA-01 (a CAD-05 já tem de estar na `developer`); `/planejar INT-01`.
2. **T1:** testes c1 a c9 (commit só de testes).
3. **T2:** nada a criar em `review/`: a função veio na costura (4.2).
4. **T3:** `classify_statement` e `schedule_classification` (c1 a c4, c7).
5. **T4:** rotas `GET statements` e `POST classify` (c5, c6); `gerar:api`.
6. **T5:** HAR-07 no `setup` (c8).
7. **T6:** `hx demo smoke` (c9). **22h:** rode o smoke de verdade (`docker compose up -d --build --wait`, `hx fixtures build`, `hx demo pdf`, `hx demo setup`, `hx demo smoke`) e poste o resultado no canal.
8. **T7:** docs (`docs/modulos/harness.md`, seção Demo; a linha `review → api` já está no `ARCHITECTURE.md` §6), `hx verify`, `hx feature verify INT-01`, PR.

## 7. Armadilhas

- **Sessão em segundo plano:** nunca reuse a `AsyncSession` da requisição na tarefa. Passe o `Database` e abra uma nova.
- **`use_firm` na tarefa:** sem ele, a RLS esconde tudo e a classificação "funciona" sem achar nenhuma linha. O c1 pega isso.
- **Relógio:** a classificação usa `datetime.now(UTC)`, não o `get_clock` da requisição (a tarefa roda depois). Só data de gravação depende disso.
- **IA lenta trava a API?** Não, porque a CLA-01 chama a IA em thread. Se o smoke mostrar a API presa, confira o `anyio.to_thread`.
- **Smoke no Windows:** o `hx` roda no PowerShell (`. .\tools\hx.ps1`); o `docker compose exec` precisa do Docker Desktop no ar.

## 8. Fora do escopo

Fila e worker (I-9), eventos versionados (I-13), INT-02 (o segundo extrato usa o revisado; na demo, mostre ao vivo com o `EMP-1-02` da Conta reserva), ENV-03, quadro da revisão (REV-01).

## 9. Pronto quando

- [ ] 9 critérios verdes; `hx verify` verde; OpenAPI regenerado.
- [ ] Smoke das 22h rodado e o resultado postado no canal (mesmo que algum passo esteja `PULADO`).
- [ ] `GET statements` na `developer`. A REV-01 não espera esta ficha.
