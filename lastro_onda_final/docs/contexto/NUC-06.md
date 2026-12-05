# NUC-06 · Fundação: camadas da classificação e contratos: contexto para implementação

**Dono:** Caio · **Janela:** Corte A → dom 12h (merge) · **Prioridade:** must · **Módulo da ficha:** `classification` · **Horas:** 7–9 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Dividir a classificação em camadas sem mudar comportamento e publicar os contratos e leituras que PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 usam no domingo.

## 1. Onde entra na demo

Não aparece como passo próprio no roteiro; sustenta os passos de outras fichas.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** PER-01 e REV-02 só mergeiam depois da NUC-06;
- **Sequência do dono (WIP=1):** NUC-05 → NUC-06 → PER-01.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `classify_transactions` tem palavra-chave, histórico e IA no corpo e faz `commit` dentro (`classification/service.py:134`) ✔. Dividir em camadas mantendo a assinatura passou nos 56 testes sem edição (rascunho A7 da primeira auditoria) ✔.
- `statement_flow.classify_statement` exclui só as linhas revisadas e marca `concluida` logo depois de classificar; o `except Exception` (`statement_flow.py:97`) marca `falhou` em qualquer erro; `set_classification_state` faz `commit` (`uploads/service.py:270`) ✔.
- `get_rule_accounts`/`set_rule_account` existem, com `commit` dentro, sem rota ✔. `conta_regra_cliente.conta_codigo` guarda o código e **não** é remapeado na carga de um plano novo ✔.
- O teste de fronteira (`test_classification_boundaries.py:69`) usa `glob("*.py")` e não entra em `layers/` ✔. `test_api_demo_flow.py:338` compara a resposta do "Classificar de novo" com as 4 origens ✔.
- `ARCHITECTURE.md` §4, regra 2: de outro módulo, só `service.py` e `contracts.py` são importáveis ✔.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `registry` | `RuleKind` | + `CARD_MACHINE`, `OWN_TRANSFER`, `INCOME`, `EXPENSE`, `LOAN` | NUC-06 |
| `registry` | `PartnerAccounts` | `inflow_code`, `outflow_code` (`str \| None`) | NUC-06 |
| `registry` | `ClassificationContext` | `accounts`, `rule_accounts` (só códigos analíticos do plano atual), `partners`, `partner_accounts`, `transitory_code`, `client_name`, `bank_accounts` | NUC-06 (real) |
| `registry` | `classification_context(db, firm_id, client_id)` |  | NUC-06 (real) |
| `registry` | `get_partner_accounts`, `set_partner_account(db, firm_id, client_id, direction, account_code, member_id, now)` | `direction` 'entrada'/'saida'; analítica do plano atual; `commit` dentro, como `set_rule_account` | NUC-06 (real) |
| `classification` | `SuggestionSource` | + `CLIENT`="cliente" | NUC-06 |
| `classification` | `PendingLine`, `LayerContext` | Seção 4.2 | NUC-06 |
| `classification` | `classify_transactions(...)` | **Assinatura atual** + opcionais `partner_accounts`, `transitory_code`, `client_name` | NUC-06 |
| `classification` | `TRANSFER_PREFIXES: tuple[str, ...]` e `normalize_pattern` reexportado em `service.py` | Seção 9.13; usados pela CLA-02 e pelo agrupamento das perguntas | NUC-06 |
| `questions` | `AnswerKind`, `QuestionState` | Seção 4.3 | NUC-06 |
| `questions` | `AnswerOption(kind, label)` |  | NUC-06 |
| `questions` | `PublicQuestionLine(posted_on, amount_cents, description, bank_account_nickname)` | `description` da própria linha (RF-PER-03) | NUC-06 |
| `questions` | `PublicQuestion(question_id, description, total_cents, lines: tuple[PublicQuestionLine, ...], options)` | `description` = a da linha mais recente do grupo | NUC-06 |
| `questions` | `QuestionsView(status, questions)` | `status` 'classificando' ou 'pronto'; só as abertas | NUC-06 |
| `questions` | `ClientAnswer(transaction_id, kind, label, answered_at)` |  | NUC-06 |
| `questions` | `create_questions(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | Também tira das perguntas abertas as linhas resolvidas (4.3, item 5) | PER-01 (NUC-06: devolve 0) |
| `questions` | `reapply_answers(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | 4.3, item 6; em `questions/reapply.py`, reexportada pelo `service.py` | CAD-09 (NUC-06: stub que devolve 0) |
| `questions` | `cancel_question(db, firm_id, client_id, question_id, member_id, now)` | Em `questions/cancel.py`, reexportada pelo `service.py` | REV-02 (NUC-06: stub que levanta `NotImplementedError`; a rota responde 501) |
| `questions` | `open_questions_for(db, firm_id, client_id, transaction_ids) -> dict[str, str]` | Linha → id da pergunta **aberta** viva; leitura | NUC-06 (real) |
| `questions` | `answers_for(db, firm_id, client_id, transaction_ids) -> dict[str, ClientAnswer]` | Leitura | NUC-06 (real) |
| `questions` | `count_open(db, firm_id, client_id, month) -> int` | Leitura | NUC-06 (real) |
| `export` | `ExportSummary` | `export_id`, `month`, `format`, `filename`, `lines`, `transitory_lines`, `inflow_cents`, `outflow_cents`, `sha256`, `generated_at`, `generated_by_name` | NUC-06 |
| `export` | `ExportReadiness(ready, to_review, missing, bank_accounts)` | `to_review: int`; `missing: tuple[str, ...]`; `bank_accounts`: id, apelido e código contábil atual (ou nulo) de cada conta bancária do cliente | NUC-06 |
| `export` | `last_export(db, firm_id, client_id, month)` | Leitura | NUC-06 (real) |
| `api` | `ClassifyResponse` | + `parecidas`, `cliente` (R16: `test_api_demo_flow.py:338`) | NUC-06 |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`classification/service.py`, `classification/layers/*.py`, `classification/contracts.py`; `registry/{contracts,service}.py` (`RuleKind`, contexto, contas de sócio: funções novas **no fim**); `registry/rule_accounts.py` (`--socio`); `questions/{contracts,service}.py` (leituras e `create_questions` neutra); `export/{contracts,service}.py` (leitura); `access/service.py::member_names` (fim); `uploads/service.py::{statement_period,month_period}` (fim); `api/statement_flow.py` (contexto, ordem, `_SOURCES`); `ARCHITECTURE.md` §6; `docs/modulos/{questions,export}.md`; `questions/{cancel,reapply}.py` (stubs, reexportados pelo `questions/service.py`); `classification/service.py` (`TRANSFER_PREFIXES`, reexporta `normalize_pattern`); `ClassifyResponse` `[planejar: arquivo]`; **R16:** `tests/classification/test_classification_boundaries.py` (`rglob`), `tests/api/test_api_demo_flow.py:338`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| FIX-01 × NUC-06 | `registry/service.py` | Sáb | FIX-01 até H_PR + 5 h; NUC-06 depois |
| NUC-06 × PER-01 | `api/statement_flow.py`, `classification/service.py` | Sáb → dom | NUC-06 → PER-01 |
| NUC-06 × HAR-07 | `statement_flow._SOURCES` × `tools/demo._ORIGENS` | Sáb / seg | Arquivos diferentes; a HAR-07 atualiza `_ORIGENS` |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### NUC-06 — Fundação: camadas da classificação e contratos

- **Módulo:** classification (exceção de fundação). **Depende de:** NUC-05. **Esforço:** 7–9 h. **Dono:** caio-nascime. **Janela:** Corte A → domingo 12h (revisado domingo de manhã por Júlia ou Thomaz).
- **Objetivo:** dividir a classificação em camadas sem mudar comportamento e publicar os contratos e leituras que PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 usam no domingo.

**Passo a passo:**
1. **Camadas** (seção 4.2; rascunho do apêndice A7 da auditoria): extrair `keyword`, `history`, `ai`; criar `partner`, `own_transfer`, `similar`, `operation` que devolvem `{}`; orquestração preenche `nenhuma`. **Assinatura pública de `classify_transactions` mantida**, com opcionais neutros.
2. `RuleKind` e `SuggestionSource` ampliados; `PartnerAccounts`; `classification_context` (real); `get_partner_accounts` e `set_partner_account` (reais, analítica do plano atual, `commit` dentro como `set_rule_account`). `classification_context` só devolve em `rule_accounts` os códigos que são analíticos no plano atual: `conta_regra_cliente.conta_codigo` não é remapeado na carga de um plano novo, e o código que sumiu vira "sem conta". `registry/rule_accounts.py` (comando) ganha `--socio entrada|saida`, que chama `set_partner_account`: é o caminho do `hx demo setup` e o plano B se a CAD-09 cair. Valores: `CARD_MACHINE`="maquininha", `OWN_TRANSFER`="transferencia", `INCOME`="receita", `EXPENSE`="despesa", `LOAN`="emprestimo". `get_rule_accounts` **já** filtra pelas analíticas do plano atual (`registry/repository.py::list_rule_accounts`); para a CAD-09 mostrar "a conta <código> saiu do plano", criar `get_configured_rule_codes` (sem filtro).
3. **`statement_flow.classify_statement`:** usa `classification_context` e passa os opcionais; nova ordem: `classify_transactions` → `questions.create_questions(…, reviewed_ids=review.reviewed_transaction_ids)` (neutra, devolve 0) → `questions.reapply_answers(…)` (stub que devolve 0; CAD-09) → `set_classification_state('concluida')`. As etapas são **transações separadas** (cada uma faz `commit`); não há atomicidade entre elas, e a classificação já está gravada quando as perguntas são criadas. Falha em `create_questions` ou `reapply_answers`: `try` próprio, **`await db.rollback()`** (senão a sessão fica "transaction aborted" depois de erro de banco), log só com o tipo do erro, e em seguida `set_classification_state('concluida')` na mesma sessão; o extrato **não** fica `falhou`. `_SOURCES` e a `ClassifyResponse` passam a contar `parecidas` e `cliente` (`counts["cliente"] = reapply_answers(...)`: nenhuma camada produz `cliente`) (R16: `test_api_demo_flow.py:338`).
4. Contratos de `questions` e `export` (seção 6) com as leituras reais (`answers_for`, `count_open`, `last_export`). Em `classification/service.py`: `TRANSFER_PREFIXES` (lista da 9.13) e a reexportação de `normalize_pattern`. Em `questions/`: `open_questions_for` (real) e os stubs `cancel.py::cancel_question` (levanta `NotImplementedError`) e `reapply.py::reapply_answers` (devolve 0), reexportados pelo `service.py`, para a REV-02 e a CAD-09 não editarem o arquivo da PER-01. `last_export` devolve `generated_by_name`: criar `access.service.member_names(db, firm_id, member_ids) -> dict[str, str]` (seta `export → access`). Criar também `uploads.service.statement_period(db, firm_id, client_id, statement_id) -> (competencia_id, mes)` e `month_period(db, firm_id, client_id, mes) -> competencia_id | None`: `create_questions` e `generate_export` precisam do `competencia_id` e nenhuma leitura pública o devolve (`UploadSummary` não o tem).
5. **R16:** `test_classification_boundaries.py` passa a usar `rglob`, para a regra de imports valer em `layers/`; `test_api_demo_flow.py:338` passa a esperar as 6 origens.
6. `ARCHITECTURE.md` §6 com as setas (R17) e `docs/modulos/{questions,export}.md`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Comportamento idêntico | `pytest tests/classification tests/api tests/review -q` verde; os únicos testes de outra ficha editados são o `rglob` do teste de fronteira e a `ClassifyResponse` de `test_api_demo_flow.py:338` (R16; conferido na revisão) |
| c2 | Camadas novas neutras | Com os opcionais no padrão, `partner`, `own_transfer`, `similar` e `operation` devolvem `{}` |
| c3 | A regra de imports vale nas camadas | Arquivo de teste em `layers/` importando `lastro.access` → o teste de fronteira acusa |
| c4 | Contexto | EMP-1 com transitória `9999`, sócios "SOCIO TESTE 01/02", contas de sócio vazias → `transitory_code` "9999", `partners` com os dois, `partner_accounts` (None, None), `client_name` "CLIENTE SINTETICO 1" |
| c5 | Contas de sócio | `set_partner_account(…, "saida", "4104", …)` → `get_partner_accounts` com `outflow_code` "4104"; `41` (grupo) → `InvalidRuleAccountError` com a mensagem de grupo; sem plano → mensagem de plano ausente |
| c6 | Ordem no `statement_flow` | Com um `create_questions` falso que registra o estado do extrato no momento da chamada → estado `aguardando` (ainda não `concluida`); depois → `concluida`. Com um `create_questions` que levanta `IntegrityError` → extrato `concluida`, sugestões gravadas |
| c7 | Leituras | Pergunta respondida semeada com duas linhas → `answers_for` devolve as duas; `count_open` só abertas do mês; `last_export` a mais recente ou `None`; `open_questions_for` devolve só linhas de pergunta aberta e viva |
| c8 | Regra que saiu do plano | Regra `tarifa` → `4101`; plano novo sem `4101` → `classification_context(...).rule_accounts` sem `tarifa`; a tarifa vira `nenhuma` com `missing_rule_kind` |
| c9 | Prefixos publicados | `from lastro.classification.service import TRANSFER_PREFIXES, normalize_pattern` funciona; a lista tem os prefixos da 9.13 |

**Prova:** `tests/classification/test_classification_layers_base.py`, `tests/registry/test_registry_partner_accounts.py`, `tests/api/test_api_flow_order.py`, `tests/questions/test_questions_reads.py`.

## 7. Testes de outras fichas a atualizar (R16)

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `tests/api/test_api_demo_flow.py:338` (`test_int01_classificar_de_novo_preserva_revisado`) | resposta exata do "Classificar de novo" com 4 origens | NUC-06 (a `ClassifyResponse` ganha `parecidas` e `cliente`) |
| `tests/classification/test_classification_boundaries.py:69` | `glob("*.py")` | NUC-06 (troca por `rglob`) |

Atualize-os **no seu commit de testes**, listados no `plan.md` com o motivo.

## 8. Critérios → testes

Comandos de `features/NUC-06.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/classification -q`
- **c1:** `pytest tests/api -q`
- **c1:** `pytest tests/review -q`
- **c2:** `pytest tests/classification/test_classification_layers_base.py::test_nuc06_c2_camadas_novas_neutras -q`
- **c3:** `pytest tests/classification/test_classification_layers_base.py::test_nuc06_c3_regra_imports_vale_camadas -q`
- **c4:** `pytest tests/registry/test_registry_partner_accounts.py::test_nuc06_c4_contexto -q`
- **c5:** `pytest tests/registry/test_registry_partner_accounts.py::test_nuc06_c5_contas_socio -q`
- **c6:** `pytest tests/api/test_api_flow_order.py::test_nuc06_c6_ordem_statement_flow -q`
- **c7:** `pytest tests/questions/test_questions_reads.py::test_nuc06_c7_leituras -q`
- **c8:** `pytest tests/registry/test_registry_partner_accounts.py::test_nuc06_c8_regra_saiu_plano -q`
- **c9:** `pytest tests/classification/test_classification_layers_base.py::test_nuc06_c9_prefixos_publicados -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- **Não mude a assinatura pública** de `classify_transactions`: os testes da CLA-01 e da REV-01 a chamam com `accounts, rule_accounts, partners`. Os dados novos entram como opcionais com padrão neutro.
- O logger da camada `ai.py` continua `lastro.classification.service`.
- Falha em `create_questions`/`reapply_answers`: `await db.rollback()` **antes** de `set_classification_state`, senão a sessão fica "transaction aborted".
- Crie `questions/cancel.py` e `questions/reapply.py` como stubs, reexportados pelo `service.py`: a REV-02 e a CAD-09 trabalham nesses arquivos e não no `service.py` da PER-01 (R11).
- `classification_context` descarta códigos de regra que não são analíticos no plano atual.
- R17: `questions` nunca importa `review`; `reviewed_ids` e `is_reviewed` vêm por parâmetro.
- Esta ficha é a mais apertada do caminho crítico: abra o PR domingo cedo; a revisão e o merge têm de sair até 12h.

## 10. Ponto de corte

Domingo 12h (Corte A2). Se não estiver `passing`, PER-01, CLA-02, CLA-03 e EXP-01 começam quando ela mergear.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='caio-nascime'; hx feature start NUC-06`.
2. `/planejar NUC-06` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
