# Plan — ENV-06 · Situação do mês na carteira

**Status:** pronto para revisão
**Branch:** `feat/ENV-06-situacao-do-mes-na-carteira` · **Data:** 07/12/2026 · **Responsável:** marrathomaz
**Tasks:** `planos/ENV-06/tasks.md`

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | Confirmar R16 em `tests/api/test_api_final_stubs.py` (incluir `/portfolio/situation` em `IMPLEMENTED` e adaptar `test_nuc07_c3` para 200 com `get_session` e `list_clients` mockados) e em `web/tests/orq_onda1.test.tsx:196` (incluir coluna `Situação de MM/AAAA` no array de cabeçalhos)? | ATENÇÃO | Sim; sem isso `hx verify` falha nos dois testes ao implementar ENV-06 | marrathomaz / RaissaOliveira19 / integrador |
| 2 | Confirmar acréscimo de `text: str` e `classification_failed: bool` em `MonthSituationResponse` e de `start_date`/`end_date` opcionais (`None` padrão) em `uploads.contracts.UploadSummary`? | ATENÇÃO | Sim; c1 e c3 validam os textos na API e D-O proíbe migração nova | marrathomaz |
| 3 | Confirmar reconciliação de `aguardando_extrato`: texto `"Aguardando extrato (0 de N contas)"` (ou `"Aguardando extrato"` se `N=0`), seguindo o parágrafo Precedência ("só vale sem nenhum extrato")? | ATENÇÃO | Sim; `"· M de N contas"` entra em `em_revisao`/`classificando` quando `0 < M < N` | marrathomaz |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma obrigatória. Nota: c1/c3 validam o texto da etapa retornado pela API; na tabela do contexto §6 há conflito pontual com "Precedência" quanto a `aguardando_extrato` (resolvido em D2).

## 2. Decisões tomadas pelo agente

### D1 · Contrato HTTP `MonthSituationResponse` com `text`, `classification_failed` e `period` opcional
- **Alternativas:** A) manter só os 10 campos atuais e montar texto só no front · B) acrescentar `text: str` e `classification_failed: bool` em `MonthSituationResponse`, tornar `period: str | None = None` (padrão = mês anterior em `America/Sao_Paulo`, 422 com `INVALID_PERIOD_MESSAGE` se inválido) e regerar `openapi.json` e `schema.d.ts`.
- **Escolhida:** B — **motivo:** c1 ("as seis etapas e textos") e c3 ("· extrato parcial") são testes de API (`test_api_month_situation.py`); a API já formata mensagens de domínio (`notices`, `warnings`, `missing`), evitando duplicação Python/TS. `period` opcional cumpre "mês padrão = anterior ao atual" e NUC-07 c3.
- **Fontes:** `features/ENV-06.json`, `src/lastro/api/situation_routes.py:17-41`, `lastro_onda_final/docs/contexto/ENV-06.md` §6 (07/12/2026).
- **Impacto:** T1, T3, T4, c1–c4.
- [x] confirmar

### D2 · Precedência das 6 etapas, textos, fuso e `months_with_link`
- **Alternativas:** A) seguir a tabela literalmente (`aguardando_extrato` com 1 de 2 contas) · B) seguir o parágrafo Precedência: `exportado` → `pronto_para_exportar` → `classificando` (algum extrato `aguardando`) → `em_revisao` (demais casos com extrato) → `aguardando_extrato` (0 extratos + link não revogado do mês) → `sem_link`.
- **Escolhida:** B — **motivo:** a Precedência do contexto §6 explicita que `aguardando_extrato` só vale sem nenhum extrato e que `em_revisao`/`classificando` ganham `" · M de N contas"` quando `0 < M < N`. Textos: `"Exportado em DD/MM, HH:MM"` (Brasília); `"Pronto para exportar"`; `"Lendo o extrato…"` (+ `" · M de N contas"`); `"Em revisão: R de T"` (+ `" · Q pergunta(s) aberta(s)"`, `" · extrato parcial"`, `" · M de N contas"`, `" · classificação não terminou"`); `"Aguardando extrato (0 de N conta(s))"` (ou `"Aguardando extrato"` se `N=0`); `"Link do mês não gerado"`. `months_with_link` filtra `link_cliente.revogado_em IS NULL` (link revogado não mantém `aguardando_extrato`) sem exigir `now`.
- **Fontes:** `lastro_onda_final/docs/contexto/ENV-06.md` §6, `src/lastro/access/models.py:244-286` (07/12/2026).
- **Impacto:** T1, T2, T3, c1, c3.
- [x] confirmar

### D3 · Cobertura parcial via `UploadSummary.start_date`/`end_date` (sem migração) e curto-circuito de consultas
- **Alternativas:** A) nova consulta específica em `uploads` · B) adicionar `start_date: date | None = None` e `end_date: date | None = None` em `uploads/contracts.py::UploadSummary` (já selecionados em `uploads/repository.py:185`), calcular `coverage_partial = any((s.start_date and s.start_date > first) or (s.end_date and s.end_date < last))` e curto-circuitar `review_progress`/`count_open` (pular sem extrato) e `export.check_readiness` (só chamar se `total > 0 and reviewed == total`).
- **Escolhida:** B — **motivo:** respeita D-O (sem migração) e I-7 (API não lê `extrato`), zero quebra em chamadores existentes e reduz consultas com 20 clientes mistos de ~400+ para ~163 (~40–100 ms em Postgres local; pior caso com 20 prontos: ~480). `check_readiness` nunca é `ready=True` se `reviewed < total` (`export/service.py:128-137`).
- **Fontes:** `src/lastro/uploads/repository.py:184-199`, `src/lastro/export/service.py:106-138`, `DECISIONS.md` §17 D-O/D-S (07/12/2026).
- **Impacto:** T2, T3, c1, c3.
- [x] confirmar

### D4 · Coluna na carteira do contador e do chefe com `now` injetável e falha silenciosa auxiliar
- **Alternativas:** A) criar página separada ou exibir erro bloqueante se `/portfolio/situation` falhar · B) montar `SituationColumn` (`.state-chip` ponto 8 px + texto, tokens `--ok`/`--cl`/`--pe`/`--rv`/`--er`) em `PortfolioPage` (tabela `.data-table` no contador com colunas `Cliente` e `Situação de MM/AAAA`) e em `OfficeClients` (nova coluna antes de `Ação`); repassar `now?: Date` opcional de `router.tsx` até `PortfolioPage` (`previousPeriod(now)`); capturar falhas de `/portfolio/situation` silenciosamente (padrão `useSessionIdentity`, sem `role="status"` extra durante carga dos clientes).
- **Escolhida:** B — **motivo:** atende c4 nas duas carteiras, preserva testes legados (`web02_contador`, `web02_manager_clients`, `orq_onda1:186`) que não mockam `/portfolio/situation` e mantém a data determinística nos testes.
- **Fontes:** `web/src/api/session.ts:8-28`, `web/src/pages/PortfolioPage.tsx`, `web/src/components/OfficeClients.tsx`, `docs/design/base-visual/DESIGN.md` §2.3/§6, MIV p. 4–5 e 10–12 (07/12/2026).
- **Impacto:** T1, T4, c4.
- [x] confirmar

## 3. Resumo e abordagem
Implementar `GET /api/v1/portfolio/situation` para resumir a situação mensal de cada cliente visível na carteira (6 etapas, recorte de acesso e marca de extrato parcial sem migração) e exibir a coluna `"Situação de MM/AAAA"` nas carteiras do contador e do chefe.
Ordem: (1) T1 cria os testes de c1–c4 + ajustes R16 (commit só-de-testes); (2) T2 adiciona `access.months_with_link`, `review.review_progress` (`ReviewProgress`) e `start_date`/`end_date` em `uploads.UploadSummary`; (3) T3 implementa `api/situation_routes.py` e regera `openapi.json`/`schema.d.ts`; (4) T4 implementa `SituationColumn.tsx`, integra em `PortfolioPage.tsx` e `OfficeClients.tsx`, atualiza copy/`microcopy.md` e CSS; (5) T5 atualiza docs e abre issue `contrato:`; (6) T6 roda `hx check-clean`, `hx verify` e `hx feature verify ENV-06`.

## 4. Contexto encontrado
- **Onda 4 lida:** `lastro_onda_final/docs/contexto/ENV-06.md` e `README.md`; `plano_onda_final_v1_4.md` §2, §4–§8, §9.19 e §17; `docs/decisoes/onda_final_para_colar.md` (já coladas em `DECISIONS.md` §17 — confere).
- **DECISIONS lidas:** P-01/P-09/P-13 (recorte por escritório/carteira, 401/422); NUC-03/R1 (RLS em todas as tabelas com escritório); V2/V3 (`pytest-xdist`); §17 D-O (sem migração), D-S ("parcial" = cobertura incompleta), D-T, D20, D24 (`to_review` bloqueia exportação), F3 (ficha densa multimódulo não é achado).
- **Dependências e planos conferidos com o código:**
  - `NUC-06` (`passing`, `planos/NUC-06/plan.md` **aprovado**): `export.last_export`, `questions.count_open`, `uploads.month_period` — **confere**.
  - `NUC-07` (`passing`, `planos/NUC-07/plan.md` em status **pronto para revisão** → intenção; vale o código): `api/situation_routes.py` e `SituationColumn.tsx` existem — **divergente** em 3 pontos: `period: str` obrigatório, `MonthSituationResponse` sem `text`/`classification_failed`, e `test_api_final_stubs.py` exige 501 em c1 e c3 (R16).
  - `EXP-01` (`passing`, `planos/EXP-01/plan.md` **aprovado**): `export.check_readiness` e `export.last_export` — **confere**.
  - Dependências de merge: `PER-01` (`passing`) e `REV-02` (`passing`) já estão na `developer` — **confere**.
- **Base visual lida:** `DESIGN.md`, MIV (15 p.), `Lastro_site.html` (tela C1 Carteira e tabelas `.tbl`), `Lastro_cliente.html` (tela mobile do cliente, fora desta ficha), `docs/design/microcopy.md`, `docs/modulos/web.md`. Carteira do contador e do chefe apoiam-se em `DESIGN.md` §2.3/§6 (`.state-chip` ponto 8 px + texto, tabela `.data-table` com `data-l` em `< 760px`) e `Lastro_site.html` C1.
- **Medição (20 clientes, §17):** 3 queries fixas (`list_clients` + `months_with_link`) + 3/cliente sem extrato + 7–9/cliente em revisão/classificando/exportado + +15 só se `reviewed == total` (`check_readiness`); carteira mista de 20 clientes ≈ 163 queries (~40–100 ms local), aceito no MVP.
- **Reaproveitar:** `registry.list_clients`, `registry.list_client_bank_accounts`; `uploads.list_uploads`, `uploads.list_transactions`; `review.reviewed_transaction_ids`; `questions.count_open`; `export.last_export`, `export.check_readiness`; `access.INVALID_PERIOD_MESSAGE`; `api.routes.{require_signed_in_member,_membership,get_clock}`; `web/src/format/formatDate.ts::previousPeriod`; `demo_world`, `synthetic_fixtures_dir`.
- **Não criar:** migração (D-O); consulta SQL direta na `api/` (I-7); novo endpoint; segunda tabela de textos fora de `web/src/copy/`.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 05/12 · D-O, D-S, D24 e F3 aprovadas em `docs/decisoes/DECISIONS.md` §17 (por caio-nascime).
- 07/12 . Sim; sem isso `hx verify` falha nos dois testes ao implementar ENV-06 (pergunta 1, Thomaz).
- 07/12 . Sim; c1 e c3 validam os textos na API e D-O proíbe migração nova (pergunta 2, Thomaz).
- 07/12 . Sim; `"· M de N contas"` entra em `em_revisao`/`classificando` quando `0 < M < N`(pergunta 3, Thomaz).
## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | `MonthSituationResponse` sem `text` nem `classification_failed`, mas c1 e c3 validam textos na API (D1) | ATENÇÃO | c1, c3 |
| 2 | `situation_routes.py` exige `period: str`, divergindo do mês padrão anterior ao atual (D1) | ATENÇÃO | c1, c4 |
| 3 | Conflito tabela × Precedência em `aguardando_extrato` (1 de 2 contas vs 0 extratos, D2) | ATENÇÃO | c1 |
| 4 | `UploadSummary` não expõe `inicio`/`fim` (`uploads/` fora da lista §5 do contexto, D3) | ATENÇÃO | c3 |
| 5 | R16 não listada no contexto §7: `test_api_final_stubs.py` (c1/c3) e `orq_onda1.test.tsx:196` quebram com ENV-06 | ATENÇÃO | c1, c4 |
| 6 | `router.tsx` não repassa `now` para `AccountantHome`/`ManagerHome` (D4) | ATENÇÃO | c4 |
| 7 | Ficha multimódulo (`api`, `review`, `access`, `web`, `uploads`): coberta por F3; dependências todas `passing` | — | — |

## 7. Riscos
- **Testes legados da carteira sem mock de `/portfolio/situation`** (`web02_contador`, `web02_manager_clients`, `orq_onda1`) → falha silenciosa na carga auxiliar (padrão `useSessionIdentity`) e nenhum `role="status"` novo durante carga dos clientes.
- **Arquivo sem período declarado gravando 1ª/última data como parcial** (risco 24 do plano) → c3 cobre os dois casos com datas explícitas; comportamento aceito nesta onda.
- **CNPJ sintético com DV válido no código de teste** → gerar em memória via `fixtures_sinteticas` ou usar DV inválido no banco; rodar `hx check-clean`.
- **OpenAPI/`schema.d.ts` ou `microcopy.md` fora de sincronia** → `pnpm run gerar:api` após T3 e rodar `pytest tests/web/test_web_foundation.py -q`.
- **Contratos v0 alterados/criados** (regra 11) → abrir issue `contrato:` antes do código (T5).

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Perguntas ATENÇÃO (1 a 3) e decisões do agente (D1–D4) confirmadas
- [x] Plan e tasks revisados por marrathomaz em 07/12
