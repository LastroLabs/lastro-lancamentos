# Plan — INT-01 · Classificar o extrato logo depois do envio, completar o ambiente da demo e provar o fluxo de ponta a ponta

**Status:** pronto para revisão
**Branch:** feat/INT-01-classificar-o-extrato-logo-depois-do-env · **Data:** 03/12/2026 · **Responsável:** jvsauma
**Tasks:** planos/INT-01/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| — | (nenhuma em aberto: as perguntas 1 a 5 foram respondidas em 03/12/2026 e estão na §5) | — | — | — |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma obrigatória. Opcional: no c9, dizer que o teste usa o texto de `parsing/ofx.py::MSG_PDF` ("Ainda não lemos PDF. …").

## 2. Decisões tomadas pelo agente
### D1 · Autorizar as duas rotas com `AuthorizedClient`, `period` como `str | None` validado na rota
- **Alternativas:** A) `AuthorizedClient` + validação manual com `problem(...)` · B) `Query` tipada (422 padrão, em inglês) · C) `require_client_access` dentro da rota
- **Escolhida:** A — **motivo:** a costura §4 e §7.3 mandam; só A dá 401 → 404 → 403 antes de validar e mantém "Informe a competência no formato MM/AAAA." (RF-AVI-02).
- **Fontes:** `docs/contexto/costura-INT-01-REV-01.md` §4, §7 · `api/client_access.py`. **Impacto:** T4; c6.
- [x] confirmar
### D2 · `classify_statement` abre sessão própria, usa `use_firm` e nunca propaga erro
- **Alternativas:** A) sessão nova com `Database.sessionmaker()` (contexto §4.1) · B) reusar a sessão da requisição · C) fila (I-9)
- **Escolhida:** A — **motivo:** a sessão da requisição já fechou quando a tarefa roda; fila só depois da demo (D7). Erro: `rollback`, estado `falhou` em transação nova, log só do tipo do erro e das contagens (R9).
- **Fontes:** `core/db.py::use_firm` · `classification/service.py:34`. **Impacto:** T3; c1 a c5, c7.
- [x] confirmar
### D3 · O log de contagens é da INT-01; o do erro da IA já existe na CLA-01
- `classify_transactions` captura a falha da IA, loga `AI classification failed (TimeoutError)` e devolve `ai_failed`. Não tocar nele. `classify_statement` só acrescenta uma linha com as contagens por origem e `ai_failed`. **Impacto:** T3; c4. [x] confirmar
### D4 · O POST de classificar confere o extrato por `list_transactions(statement_id)` do próprio cliente
- Lista vazia → 404 com o mesmo corpo de "cliente inexistente" (levanta `ClientNotFoundError`, tratador já registrado). Mais simples que cruzar com `list_uploads` do mês. **Impacto:** T4; c6. [x] confirmar
### D5 · O smoke e o setup usam só a biblioteca padrão e o `Api` injetável da HAR-06
- Mesmo padrão da HAR-06 D2: `tools/demo.py` sem dependência nova, o `hx` injeta. O multipart do plano é montado à mão, com o campo `file` (confere em `api/routes.py:976`). **Impacto:** T5, T6; c8, c9. [x] confirmar

Sem biblioteca nova. Sem pesquisa externa necessária.

## 3. Resumo e abordagem
Liga o que ENV-01 e CLA-01 deixaram pronto: preenche o gancho `schedule_classification`, cria as duas rotas do extrato para o contador e completa o `hx demo setup` e o `hx demo smoke`.
Ordem: T1 testes (commit só de testes) → T2 `classify_statement` + gancho (c1 a c5, c7) → T3 rotas `GET statements` e `POST classify` (c5, c6) e `gerar:api` → T4 setup completo (c8) → T5 smoke (c9) → T6 docs e smoke real → T7 verificação. A função `reviewed_transaction_ids` já existe (costura): só importar.

## 4. Contexto encontrado
- **Planos lidos:** `planos/IA-05/plan.md` (aprovado), `planos/HAR-06/plan.md` (aprovado), `planos/DB-05/plan.md` (pronto para revisão, só intenção), `planos/CAD-05/plan.md` (rascunho no arquivo, mas a ficha está `passing` e a rota existe: vale o código). ENV-01 e CLA-01 (aprovado/mergeados, #136 e #137) lidos por serem dependências empilhadas; contexto em `docs/contexto/INT-01.md`, `README.md` e `costura-INT-01-REV-01.md`.
- **DECISIONS.md lidas:** D-A e D1 (IA gratuita, `gemini-3.5-flash-lite`: só afeta o ambiente real), D-E (contas das regras em `conta_regra_cliente`), D7 (proposta, ver pergunta 3), F1 (ficha grande: não é achado), F3 (HAR-07 dentro da INT-01), F4 (modelos importam modelos).
- **Conferência com o código:** confere: `api/statement_flow.py::schedule_classification` (vazio, chamado em `public_routes.py:237` só depois de `receive_statement`, então recusa não agenda: c2); `statement_routes.py` (vazio, `router` e `ERROR_HANDLERS` já incluídos em `app.py`); `app.state.llm_client` e `name_protection_level`; `client_access.AuthorizedClient`; `review.service.reviewed_transaction_ids`; `uploads.service.list_transactions/list_uploads/set_classification_state` (`UploadSummary` já traz `classification` e `ai_enabled`); `registry.service.list_ledger_accounts/get_rule_accounts/partner_names/set_rule_account`; `registry/rule_accounts.py` (comando); `SuggestionSource` com valores `regra/historico/ia/nenhuma`; rota `POST/GET /clients/{id}/chart-of-accounts` (campo `file`). **Divergente:** `setup` hoje devolve `MSG_PRONTO` assim que os clientes existem (`_ja_pronto`), sem olhar plano (P1, resolvida). **Não verificável sem rodar:** `fixtures/` está vazio na árvore (gerado por `hx fixtures build` e `hx demo pdf`).
- **Reaproveitar:** `tools/demo.py` (`Api`, `_Montagem`, `DemoErro`, `UrllibApi`), `demo_world`, `world.app_client(app=...)`, `problem(...)`, `ClientNotFoundError`.
- **Não criar:** outra checagem P-09, outro `reviewed_transaction_ids`, outro cliente HTTP. Não editar `review/`, `api/client_access.py` nem os testes da costura.

## 5. Decisões (já resolvidas)
Todas aceitas com a sugestão de padrão, por jvsauma, em 03/12/2026:
- 03/12 · P1: parâmetros novos do setup opcionais (`gravar_conta_da_regra=None`; plano só quando injetado); o teste da HAR-06 segue sem edição. O `hx demo setup` real sempre injeta.
- 03/12 · P2: `ia_ligada = outcome.ai_enabled`; falha da IA não muda o estado `concluida`.
- 03/12 · P3: seguir a D7 (`BackgroundTasks`); o líder a aprova no PR.
- 03/12 · P4: aceitar a limitação do `TestClient`; T1 acrescenta a asserção de que o gancho só agenda, e o smoke real mede o envio.
- 03/12 · P5: provar o caminho real do `rule_accounts` à mão no smoke das 22h, sem critério novo.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Setup novo conflita com o teste da HAR-06 | ATENÇÃO | c8 (P1, resolvida) |
| 2 | Estado/`ia_ligada` com falha da IA não dito | ATENÇÃO | c4 (P2, resolvida) |
| 3 | "Sem esperar a IA" não é provável com `TestClient` | ATENÇÃO | c1 (P4, resolvida) |
| 4 | Caminho real do `rule_accounts` não é provado pelo teste | ATENÇÃO | c8 (P5, resolvida) |
| 5 | c5 usa "dublê" que responde 9999; a IA real devolve "não sei" (a CLA-01/IA-05 D8 já trata): coerente | ok | c5 |
| 6 | Ficha grande (9 critérios, `api`, `tools/`, `tests/harness/`) | aceito (F1) | — |

## 7. Riscos
- RLS esconde tudo se faltar `use_firm` na tarefa → c1 e c5 pegam; T2 abre com ele.
- Teste do c4 pode vazar descrição no log → `caplog` confere ausência de descrição, nome de arquivo e código.
- `openapi.json` e `schema.d.ts` em conflito de merge → regenerar com `pnpm run gerar:api`, nunca à mão.
- Dado real: só fixtures sintéticas; o smoke nunca imprime código do link, senha, CNPJ nem descrição.

## 8. Aprovação
- [x] Perguntas 1 a 5 respondidas (03/12, jvsauma)
- [x] Decisões do agente D1 a D5 confirmadas
- [x] Plan e tasks revisados por <João> em 03/12
