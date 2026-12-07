# ENV-06 · Situação do mês na carteira

- Responsável: marrathomaz · Branch: `feat/ENV-06-situacao-do-mes-na-carteira` · Início: 07/12/2026
- Ficha: `features/ENV-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Exibir na carteira do contador (`/contador`) e do chefe (`/chefe`) a coluna `"Situação de MM/AAAA"` para o mês anterior ao atual, alimentada por `GET /api/v1/portfolio/situation` com as seis etapas, textos, recorte por escritório/carteira e indicação de extrato parcial sem nova migração.

## Próxima ação
PR #214 e issue `contrato:` #213 abertos; branch atualizada com `origin/developer` (`45566bb`), ajustes da revisão aplicados e verificados localmente (`hx verify` e `hx feature verify ENV-06` verdes). Falta rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida, fazer push na branch, atualizar o corpo do PR #214 (`Issue contrato: nº 213`, detalhe de `web/tests/` no item de `git diff` e nova saída do `feature verify`) e pedir nova revisão.

## Bloqueios e perguntas
- `hx check-clean` rodou nesta sessão sem `LASTRO_NOMES_PROIBIDOS` definida no ambiente; rodar novamente com a variável definida antes do push/merge (a CI do PR também executa com o segredo configurado).

## Feito
- 07/12 · S1 · Plano (`planos/ENV-06/plan.md`) e tasks (`planos/ENV-06/tasks.md`) revisados e aprovados (`dccd489`).
- 07/12 · S1 · Testes dos critérios c1–c4 (`tests/api/test_api_month_situation.py`, `tests/web/test_web_situation_column.py`, ajuste R16 em `tests/api/test_api_final_stubs.py`) em `dd635f6` e teste Vitest `web/tests/env06_situation_column.test.tsx` em `4d8a9a7`.
- 07/12 · S1 · Implementação (`6ecaa9f`): `access.months_with_link`, `review.review_progress` (`ReviewProgress`), `start_date`/`end_date` opcionais em `uploads.UploadSummary`, rota `GET /api/v1/portfolio/situation` (`src/lastro/api/situation_routes.py`), OpenAPI e `web/src/api/schema.d.ts` regerados, `SituationColumn.tsx` integrado em `PortfolioPage.tsx` e `OfficeClients.tsx` (com `now?: Date` via `router.tsx`), ajuste R16 em `web/tests/orq_onda1.test.tsx`, copy/CSS e docs (`ARCHITECTURE.md`, `docs/design/microcopy.md`, `docs/modulos/{access,review,uploads,web}.md`).
- 07/12 · S1 · Evidência gravada em `features/ENV-06.json` via `hx feature verify ENV-06` (`aa224de`).
- 07/12 · S2 · Ajustes da revisão do PR #214: branch atualizada com `origin/developer` (`942e649`, trazendo `a32eeec` e `45566bb` e resolvendo conflito em `docs/modulos/access.md`); `access.parse_period` exposta como função pública e reutilizada em `src/lastro/api/situation_routes.py`, removido o import privado `_membership` (construindo `Membership` como em `client_access.py`), documentada em `docs/modulos/access.md` e CNPJ sintético de `C2` em `web/tests/env06_situation_column.test.tsx:44` trocado de `00000000000000` para `22333444000100` (DV inválido) (`57cca42`); evidência atualizada em `features/ENV-06.json` via `hx feature verify ENV-06` (`2b31481`).

## Rodei
- 07/12 · S1 · `hx feature verify ENV-06` (commit `4d8a9a76e085`) → c1, c2, c3 e c4 OK.
- 07/12 · S1 · `./tools/hx check-clean` → 0 achados (`RESULTADO: OK`; verificação de nomes pulada por `LASTRO_NOMES_PROIBIDOS` não estar definida).
- 07/12 · S2 · `./tools/hx verify` (commit `57cca42`) → `[1/2] ruff check . OK`, `[2/2] pytest -q OK`, `RESULTADO: OK`.
- 07/12 · S2 · `./tools/hx feature verify ENV-06` (commit `57cca42`) → c1, c2, c3 e c4 OK (`RESULTADO: OK`).
- 07/12 · S2 · `./tools/hx check-clean` → 0 achados (`RESULTADO: OK`; verificação de nomes pulada por `LASTRO_NOMES_PROIBIDOS` não estar definida no ambiente desta sessão).

## Falhou
- 07/12 · S1 · Primeira execução de `hx feature verify ENV-06` barrou por árvore suja: `web/tests/env06_situation_column.test.tsx` ficou não rastreado no commit de testes (`dd635f6`). Resolvido commitando o arquivo em `4d8a9a7`.
- 07/12 · S2 · Registro da revisão do PR #214: como `web/tests/env06_situation_column.test.tsx` entrou em `4d8a9a7` (depois do código em `6ecaa9f`), no commit "só testes" (`dd635f6`) o wrapper `tests/web/test_web_situation_column.py::test_env06_c4_tela` falhou por arquivo ausente e não por teste vermelho.
- 07/12 · S2 · Primeira execução de `./tools/hx verify` na S2 falhou no `[1/2] ruff check .` por permissão negada em `.ruff_cache/0.17.6` (cache anterior criado por container como root/`nobody`); resolvido removendo `.ruff_cache` e reexecutando `./tools/hx verify` (verde).

## Decisões
- 07/12 · S1 · D1–D4 e perguntas 1–3 aprovadas em `planos/ENV-06/plan.md` (campos `text` e `classification_failed` em `MonthSituationResponse` com `period` opcional; precedência das 6 etapas com `aguardando_extrato` só sem nenhum extrato; `start_date`/`end_date` opcionais em `UploadSummary` sem migração seguindo D-O; falha silenciosa auxiliar na carteira; R16 em `test_api_final_stubs.py` e `orq_onda1.test.tsx`).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações