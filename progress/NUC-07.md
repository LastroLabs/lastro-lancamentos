# NUC-07 · Fundação: rotas 501, páginas e copy

- Responsável: RaissaOliveira19 · Branch: `feat/NUC-07-fundacao-rotas-501-paginas-e-copy` · Início: 05/12/2026
- Ficha: `features/NUC-07.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Publicar as rotas e os modelos finais da onda 4 com autorização, limitador e recusa de link, respondendo 501 até cada ficha dona assumir. Preparar as seções e páginas do front sem mudar os fluxos atuais.

## Próxima ação
Revisar e integrar o PR da NUC-07 em `developer`; depois os donos das fichas dependentes podem iniciar suas implementações.

## Bloqueios e perguntas
- Nenhum bloqueio técnico conhecido. A revisão do PR é a próxima etapa.

## Feito
- 05/12 · S1 · `hx feature start NUC-07` criou a branch, o progress e a ficha em andamento.
- 05/12 · S1 · Plano e decisões D1–D3 aprovados pela responsável no chat.
- 05/12 · S1 · Testes c1–c5 escritos e revisados por delegação da responsável antes do código; commits só de testes `97a044a` e `e51c370` (correção do caminho parametrizado no OpenAPI).
- 05/12 · S1 · Seis roteadores 501 com contratos e autorização, OpenAPI e tipos gerados, `ClientDetails` separada em seções e páginas de perguntas e exportação preparadas; commit `dcaee5a`.

## Rodei
- 05/12 · S1 · Testes novos antes do código → 3 falhas de API e 2 de web pelo comportamento ausente.
- 05/12 · S1 · `docker compose run --rm dev pytest tests/api/test_api_final_stubs.py -q` → 3 passaram.
- 05/12 · S1 · `docker compose run --rm dev pytest tests/web/test_web_final_base.py -q` → 2 passaram.
- 05/12 · S1 · `pnpm --dir web run build` e `pnpm --dir web run lint` no contêiner → OK; lint com 13 avisos já existentes em CSS.
- 05/12 · S1 · `python tools/harness.py verify` no clone Git comum → ruff e pytest OK; arquitetura e E2E ainda não implementados pelo harness.
- 05/12 · S1 · `python tools/harness.py feature verify NUC-07` → c1, c2, c3, c4 e c5 OK; ficha atualizada pelo harness.
- 05/12 · S1 · `python tools/harness.py check-clean` → 0 achados; conferência de nomes pulada porque a variável não está definida.
- 05/12 · S1 · `git diff --check` e `git diff -- tests web/tests` → sem erros e sem edição dos testes após o commit de correção.

## Falhou
- 05/12 · S1 · `hx verify` no worktree Windows: 806 testes passaram; 2 testes de versionamento falharam porque o `.git` do worktree aponta para um caminho Windows inacessível no contêiner Linux. Repetido com sucesso em clone Git comum.
- 05/12 · S1 · O teste inicial do OpenAPI esperava segmentos literais onde o contrato usa `{kind}` e `{direction}`; corrigido em commit só de testes antes de retomar a implementação.

## Decisões
- 05/12 · S1 · Reaproveitar `AuthorizedClient`/sessão e `live_scope` para as novas rotas, preservando as recusas atuais.
- 05/12 · S1 · Extrair a apresentação da ficha do cliente para componentes com estado e handlers na página, evitando novas chamadas à API.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
