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
Commitar T2 a T5 (código, gerados `docs/api/openapi.json` e `web/src/api/schema.d.ts`, doc e progress) e rodar `tools/hx verify` e `tools/hx feature verify ENV-05`; depois abrir o PR para a `developer`.

## Bloqueios e perguntas
- O `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` só passa com os gerados commitados (compara com o índice do git).

## Feito
- 05/12 · S1 · T1: testes dos critérios c1 a c5, extras do plan §5 e R16 commitados (só `tests/`). **Âncora dos testes: `aad207a`** (commit da branch). Nota: `54730e4` tem a mesma árvore, com a mensagem de antes do amend.
- 05/12 · S2 · T2: recusa de mês errado termina com "Exporte de 01/MM/AAAA a DD/MM/AAAA." (`uploads/service.py`).
- 05/12 · S2 · T3: aviso de cobertura pelo período declarado, no máximo um por arquivo (regras do plan §5), entre banco ausente e FITIDs.
- 05/12 · S2 · T4: `StatementResponse.warnings: list[str]` obrigatório; gerados regerados.
- 05/12 · S2 · T5: `docs/modulos/uploads.md` descreve o aviso de cobertura, a recusa com período exato e o `warnings` na resposta.

## Rodei
- 05/12 · S2 · `pytest tests/uploads -q` (container `dev`) → 12 falhas antes; 9 depois da T2; 2 depois da T3; 27 passed depois da T4
- 05/12 · S2 · `pnpm run gerar:api` (no container `dev`; no host falta `python`) → só `StatementResponse.warnings` muda; o `web/pnpm-lock.yaml` alterado pelo pnpm foi restaurado
- 05/12 · S2 · `pytest -q` → 826 passed, 1 failed (`test_web01…estavel`: gerados fora do índice; com eles no stage, passa)
- 05/12 · S2 · `ruff check .` → All checks passed; `ruff format` aplicado só em `uploads/service.py` (10 arquivos antigos de outros módulos ficam como estão)
- 05/12 · S2 · `git diff aad207a -- tests/` → vazio
- 05/12 · S2 · `tools/harness.py check-clean` com `LASTRO_NOMES_PROIBIDOS` → 0 achados, OK

## Falhou
- 05/12 · S2 · `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` na suíte inteira: os gerados regerados não estavam commitados. Não é bug do código.
- 05/12 · S2 · `tools/hx verify` e `tools/hx feature verify ENV-05` não rodados (esperam o commit; o `feature verify` grava a ficha).

## Decisões
- 05/12 · S1 · Âncora dos testes da ENV-05 = `aad207a`. Daqui em diante `tests/` não muda; conferir com `git diff aad207a -- tests/` (vazio). Nota: `54730e4` tem a mesma árvore, com a mensagem de antes do amend.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações