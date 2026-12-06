# ENV-05 · Aviso de período e avisos ao cliente

- Responsável: camposs04 · Branch: `feat/ENV-05-aviso-de-periodo-e-avisos-ao-cliente` · Início: 06/12/2026
- Ficha: `features/ENV-05.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Aceitar o OFX que cobre só parte do mês com um aviso dos dias que faltam, recusar o mês errado dizendo o período exato a exportar e devolver os avisos ao cliente na resposta do link.

## Próxima ação
Depois do ok: `git push` (sem force), acompanhar a CI do PR #178 e postar a resposta à revisão como comentário. PR: https://github.com/LastroLabs/lastro-lancamentos/pull/178

## Bloqueios e perguntas
- Follow-up a abrir: período declarado totalmente fora do mês (ver Decisões 06/12 e plan §5).
- Flake do web01 é o `web/tests/orq_onda2.test.tsx:693` (ORQ-TELAS, fora da ENV-05): o `waitFor` da linha 692 já passa com o foco no `<body>`, porque o texto do body contém `RETRY`. Avisar o dono.

## Feito
- 05/12 · S1 · T1: testes dos critérios c1 a c5, extras do plan §5 e R16 commitados (só `tests/`). **Âncora dos testes: `aad207a`** (commit da branch). Nota: `54730e4` tem a mesma árvore, com a mensagem de antes do amend.
- 05/12 · S2 · T2: recusa de mês errado termina com "Exporte de 01/MM/AAAA a DD/MM/AAAA." (`uploads/service.py`).
- 05/12 · S2 · T3: aviso de cobertura pelo período declarado, no máximo um por arquivo (regras do plan §5), entre banco ausente e FITIDs.
- 05/12 · S2 · T4: `StatementResponse.warnings: list[str]` obrigatório; gerados regerados.
- 05/12 · S2 · T5: `docs/modulos/uploads.md` descreve o aviso de cobertura, a recusa com período exato e o `warnings` na resposta.
- 06/12 · S3 · Rebase em `origin/developer`: a NUC-05 (#177) mergeou antes da ENV-05, ao contrário da ordem prevista. Único conflito: imports de `uploads/service.py` (`asyncio` da NUC-05 + `calendar` da ENV-05); os dois ficaram. A troca da NUC-05 (`asyncio.to_thread(read_statement, …)`) ficou intacta. Sem conflito em `tests/`.
- 06/12 · S3 · **Âncora nova dos testes: `5d5ddfe`** (era `aad207a`; mesmo patch, `git patch-id` igual).
- 06/12 · S3 · T1–T6 marcadas em `planos/ENV-05/tasks.md`; caso fora de escopo registrado no plan §5.
- 06/12 · S3 · Sugestões do plan §1 (ENV-05 c4, ENV-01 c6, `docs/contexto/ENV-01.md:95`) aplicadas na branch local `docs/ENV-05-fichas`, fora deste PR (sem push).
- 06/12 · S4 · Sugestão 1 da revisão (plan §1) aplicada **neste PR**, commit `1097d8c` (cherry-pick, sem conflito): c4 da ENV-05, c6 da ENV-01 e `docs/contexto/ENV-01.md:95`. Não há mais branch separada.

## Rodei
- 05/12 · S2 · `pytest tests/uploads -q` (container `dev`) → 12 falhas antes; 9 depois da T2; 2 depois da T3; 27 passed depois da T4
- 05/12 · S2 · `pnpm run gerar:api` (no container `dev`; no host falta `python`) → só `StatementResponse.warnings` muda; o `web/pnpm-lock.yaml` alterado pelo pnpm foi restaurado
- 05/12 · S2 · `pytest -q` → 826 passed, 1 failed (`test_web01…estavel`: gerados fora do índice; com eles no stage, passa)
- 05/12 · S2 · `ruff check .` → All checks passed; `ruff format` aplicado só em `uploads/service.py` (10 arquivos antigos de outros módulos ficam como estão)
- 05/12 · S2 · `git diff aad207a -- tests/` → vazio
- 05/12 · S2 · `tools/harness.py check-clean` com `LASTRO_NOMES_PROIBIDOS` → 0 achados, OK
- 06/12 · S3 · `gh run view 47600168052 --log-failed` (head `b27334a`) → 1 failed, 826 passed: `test_web01_front_instala_lint_testes_e_build_no_conteiner` (Vitest com código 1). O run anterior, `2851b91`, com o mesmo código, passou.
- 06/12 · S3 · `git diff 5d5ddfe -- tests/` → vazio
- 06/12 · S3 · `hx check-clean` (com `LASTRO_NOMES_PROIBIDOS`) → 0 achados, OK
- 06/12 · S3 · `docker compose build dev` → imagem com `pdfplumber`/`openpyxl` da NUC-05
- 06/12 · S3 · `hx verify` → ruff OK, pytest OK, RESULTADO: OK
- 06/12 · S3 · `hx feature verify ENV-05` → c1 a c5 OK, RESULTADO: OK (commit `45a1fd1`)
- 06/12 · S4 · `hx check-clean` → 0 achados, OK
- 06/12 · S4 · `hx feature verify ENV-05` → c1 a c5 OK, RESULTADO: OK (evidência commitada em `4b85cde`)
- 06/12 · S4 · `hx verify` → ruff OK; pytest 1 failed, 833 passed: `test_web01_front_instala_lint_testes_e_build_no_conteiner` (Vitest código 1)
- 06/12 · S4 · `pnpm run test` 4× no container (uid 1000) → 3 OK; 1 com `orq_onda2.test.tsx` "dead invitation" reprovado na linha 693
- 06/12 · S4 · `git diff 5d5ddfe -- tests/` → vazio

## Falhou
- 05/12 · S2 · `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` na suíte inteira: os gerados regerados não estavam commitados. Não é bug do código.
- 05/12 · S2 · `tools/hx verify` e `tools/hx feature verify ENV-05` não rodados (esperam o commit; o `feature verify` grava a ficha).
- 06/12 · S3 · Primeiro `hx verify`/`hx feature verify` depois do rebase: `ModuleNotFoundError: pdfplumber` (imagem `dev` anterior à NUC-05). Ambiente, não a ENV-05. Corrigido com `docker compose build dev`; a ficha marcada `regressed` por essa rodada foi restaurada com `git restore` e o `feature verify` rodou de novo.
- 06/12 · S4 · `hx verify`: flake do web01, que vem de `web/tests/orq_onda2.test.tsx:693` (corrida de foco; 1 em 4 rodadas). Não é a ENV-05: esse teste e a tela do convite não foram tocados.

## Decisões
- 05/12 · S1 · Âncora dos testes da ENV-05 = `aad207a`. Daqui em diante `tests/` não muda; conferir com `git diff aad207a -- tests/` (vazio). Nota: `54730e4` tem a mesma árvore, com a mensagem de antes do amend.
- 06/12 · S3 · Âncora dos testes = `5d5ddfe` (depois do rebase). Nota: `aad207a` era a âncora antes do rebase (e `54730e4`, a mesma árvore antes do amend).
- 06/12 · S3 · Fora de escopo (follow-up): período declarado totalmente fora do mês, com as linhas dentro do mês. Ex. da revisão: `DTSTART` 05/11/2026 num envio de 10/2026 → "O extrato vai de 05/11/2026 a 30/11/2026, mas o envio é para 10/2026. …". Código e testes não mudam.
- 06/12 · S3 · Melhoria não aplicada: dividir o c5 em dois testes. O nome do teste do c5 vem da ficha, e teste novo depois da âncora quebraria a prova do diff vazio de `tests/`. Fica para uma ficha futura.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações