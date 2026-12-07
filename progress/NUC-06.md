# NUC-06 · Fundação: camadas da classificação e contratos

- Responsável: caio-nascime · Branch: `feat/NUC-06-fundacao-camadas-da-classificacao-e-cont` · Início: 06/12/2026
- Ficha: `features/NUC-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Dividir a classificação em camadas sem mudar o comportamento e publicar os contratos, as leituras reais e os stubs que PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 usam. Estado: código das T2 a T6 feito e commitado; `hx feature verify` gravou `passing`; PR #180 aberto para a `developer`; plan aprovado por caio-nascime em 06/12.

## Próxima ação
1. Esperar o CI do PR #180 (roda o `hx verify`) e a revisão; se falhar, corrigir sem editar `tests/`.
2. Depois do merge: avisar guin409 (CLA-02) dos 18 prefixos e a CLA-04 do `_RULE_LABELS` de `review/service.py`, que ignora os tipos novos de `RuleKind`.
3. Conferir na revisão: `git diff 5d4f8e4 -- tests/` vazio.

## Bloqueios e perguntas
- Nenhum. O plan foi aprovado em 06/12 (a pedido de caio-nascime).
- Corte do contexto: mergear até domingo 12h (Corte A2); PER-01, CLA-02, CLA-03 e EXP-01 esperam por ela.
- Dependabot do GitHub avisa 71 vulnerabilidades na branch padrão; não vem desta feature.

## Feito
- 06/12 · S1 · `/planejar NUC-06`: `planos/NUC-06/plan.md` e `tasks.md`; 3 perguntas e D1 a D6 aceitas por caio-nascime.
- 06/12 · S1 · Ficha: critério c10 (`test_nuc06_c10_contratos_publicados`) acrescentado com autorização do dono; `estado` intocado. Commit `00dffe3`, com push da branch.
- 06/12 · S2 · T1: testes dos critérios c1 a c10, só testes. Commit só de testes **`5d4f8e4`** (`5d4f8e477ba3e05389467bce2fa67459aaa22548`), sem push.
  - novos: `tests/classification/test_classification_layers_base.py` (c2, c3, c9, c10), `tests/registry/test_registry_partner_accounts.py` (c4, c5, c8), `tests/api/test_api_flow_order.py` (c6), `tests/questions/test_questions_reads.py` (c7) e o apoio `tests/nuc06_support.py`.
  - R16, testes de outra ficha: `test_classification_boundaries.py` (`glob` → `rglob`, c3) e `test_api_demo_flow.py:338` (6 origens, c1).
- 06/12 · S2 · D7 registrada no plan: interface que os testes fixam.
- 06/12 · S3 · T2: `classification/layers/` (keyword, history, ai extraídas; partner, own_transfer, similar, operation neutras), orquestração em `service.py`, `SuggestionSource.CLIENT`, `TRANSFER_PREFIXES` (18) e `normalize_pattern`.
- 06/12 · S3 · T3: `RuleKind` ampliado, `PartnerAccounts`, `ClassificationContext`, `classification_context`, `get/set_partner_account`, `get_configured_rule_codes`, `--socio`; validação de analítica extraída para `_current_analytic_account`.
- 06/12 · S3 · T4: contratos e leituras de `questions` e `export`, stubs `cancel.py` e `reapply.py`, `access.member_names`, `uploads.statement_period` e `month_period`.
- 06/12 · S3 · T5: `statement_flow` com contexto, nova ordem e `try` próprio com `rollback`; `ClassifyResponse` com 6 origens; `pnpm run gerar:api`.
- 06/12 · S3 · T6: issue `contrato:` #179; `docs/modulos/{classification,registry,questions,export}.md` e `ARCHITECTURE.md` §6.
- 06/12 · S3 · Commit `cf6551f`; `hx feature verify NUC-06` → `passing`; PR #180 aberto.
- 06/12 · S3 · Plan marcado `aprovado` (seção 8) a pedido de caio-nascime; sessão encerrada.
## Rodei
- 06/12 · S2 · `docker compose run --rm dev ruff check tests/` → limpo (um `--fix` de ordem de imports em `test_questions_reads.py`).
- 06/12 · S2 · `pytest -n 0` nos 4 arquivos novos → 9 falham, todos pelo motivo esperado (módulo ou contrato ausente: `lastro.classification.layers`, `ClassificationContext`, `PartnerAccounts`, `classification_context`, `lastro.questions.service`, `lastro.export.service`, `TRANSFER_PREFIXES`). O c10 também falha por `lastro.classification.layers`.
- 06/12 · S2 · `pytest tests/classification tests/api tests/review -q` → 6 falhas (4 do arquivo novo de classificação, `test_api_flow_order.py` e o R16 de `test_api_demo_flow.py:338`), 58 passam; o teste de fronteira com `rglob` continua verde.
- 06/12 · S2 · Script descartável (fora do repositório): a cópia temporária de `classification/` com `layers/ruim.py` importando `lastro.access.repository` faz a regra de fronteira acusar; sem o arquivo, passa.
- 06/12 · S3 · `ruff check .` → limpo.
- 06/12 · S3 · `pytest tests/classification tests/api tests/review tests/registry tests/questions` → 150 passaram.
- 06/12 · S3 · `hx verify` (antes do commit) → 829 passaram, 2 falharam (ver Falhou).
- 06/12 · S3 · `hx check-clean` → 0 achados.
- 06/12 · S3 · `hx feature verify NUC-06` → c1 a c10 OK, `passing`.
## Falhou
- 06/12 · S2 · `docker compose run` falhou no início porque o Docker Desktop estava parado; iniciado, o daemon subiu e os comandos rodaram.
- 06/12 · S3 · `hx verify` antes do commit: 2 falhas em `tests/web/test_web_foundation.py` (gerados `openapi.json` e `schema.d.ts` regerados e ainda não commitados). Com eles no índice, `pytest tests/web` → 28 passaram. Não rodei o `hx verify` de novo; o CI roda.

## Decisões
- 06/12 · S1 · `TRANSFER_PREFIXES` = 14 da 9.13 + `PAGAMENTO DE BOLETO OUTROS BANCOS`, `PAGAMENTO DE BOLETO`, `TRANSFERENCIA ENTRE CONTAS`, `TRANSF VALOR P CONTA DIF TITULAR` (caio-nascime).
- 06/12 · S1 · Itens sem critério provados pelo teste extra do c10; mensagem de "sem plano" do sócio: "Carregue o plano de contas do cliente antes de indicar as contas dos sócios." (caio-nascime).
- 06/12 · S1 · D1 a D6 do plan confirmadas (caio-nascime).
- 06/12 · S2 · D7 (interface dos testes: `suggest(context, pending)`, campos do `LayerContext`, `ANSWER_OPTIONS` por sinal, `set_partner_account` devolve a conta, `statement_period` devolve `(competencia_id em texto, mês)`, `--socio` com `--tipo` → código 2) confirmada por caio-nascime. Se a implementação precisar de outra forma, parar e avisar.
- 06/12 · S3 · `statement_flow`: falha em `create_questions` ou `reapply_answers` → `rollback`, log só com o tipo do erro, `counts["cliente"]` = 0 e o extrato fica `concluida`.
- 06/12 · S3 · `set_partner_account` recebe `member_id` e `now` só pela assinatura; a linha do cliente não guarda autor (sem migração, D-O).
- 06/12 · S3 · `uploads.month_period` lê `extrato`, tabela do próprio módulo.
## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou" (o CI do PR roda de novo)
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
