# ACE-04 · Revogar acesso do contador anterior ao reatribuir cliente

- Responsável: RaissaOliveira19 · Branch: `feat/ACE-04-revogar-acesso-do-contador-anterior` · Início: 02/12/2026
- Ficha: `features/ACE-04.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Permitir que o chefe troque o responsável por um cliente, revogando o acesso anterior na próxima requisição e preservando o histórico e os dados do cliente.

## Próxima ação
Aguardar revisão e merge do PR #107 para `developer`.

## Bloqueios e perguntas
- Nenhum bloqueio de produto. A lista externa `LASTRO_NOMES_PROIBIDOS` não está definida neste ambiente; a checagem de nomes foi pulada pelo `hx check-clean`.

## Feito
- 02/12 · S1 · Responsabilidade da ficha transferida para RaissaOliveira19 por pedido do usuário; branch isolada criada a partir de `origin/developer`.
- 02/12 · S1 · `hx feature start ACE-04 --sem-branch` criou o progress e atualizou a ficha pelo harness; plano e tasks preparados para aprovação.
- 02/12 · S1 · Usuário aprovou o plano com rota PUT e repetição sem nova linha histórica.
- 02/12 · S1 · Dez testes criados antes do código; os nove critérios da ficha e a repetição idempotente. Commit só de testes `6a0bb0c`; todos falharam inicialmente com 405 porque a rota não existia.
- 02/12 · S1 · Implementadas troca atômica, revogação na próxima requisição, resposta 409 para cliente sem responsável, contrato OpenAPI e documentação. Commit `fac661c`.
- 02/12 · S1 · `hx feature verify ACE-04` atualizou a ficha por harness e aprovou os nove critérios; evidência no commit `56abfdd`.
- 02/12 · S2 · Integrada a `developer` com a ACE-05 no PR #107; os quatro conflitos foram resolvidos preservando ambas as funcionalidades e o contrato da API foi regenerado.

## Rodei
- 02/12 · S1 · Consulta à ficha, dependências, requisitos, decisões e código existente; ACE-02 e ACE-03 estavam `passing` em `origin/developer`.
- 02/12 · S1 · `hx verify` na base da ACE-04: `ruff check .` OK; 588 testes passaram e 2 testes de `tests/web/test_web_foundation.py` falharam porque o contêiner não encontra o diretório `.git` externo deste worktree.
- 02/12 · S1 · `hx verify` em clone compartilhado: 589 testes passaram e 1 teste do front falhou porque objetos Git do clone apontam para fora do contêiner.
- 02/12 · S1 · Dez testes de `tests/access/test_reatribuicao.py` passaram; `ruff check .`, `git diff --check` e `git diff 6a0bb0c -- tests/` passaram.
- 02/12 · S1 · `hx feature verify ACE-04`: c1 a c9 OK.
- 02/12 · S1 · `hx verify` em clone sem compartilhamento: lint e suíte completa OK.
- 02/12 · S1 · `hx check-clean`: 0 achados; checagem de nomes pulada por variável externa ausente.
- 02/12 · S2 · Testes específicos de ACE-04 e ACE-05: 33 passaram. `hx feature verify ACE-04`: c1 a c9 OK após a integração. `hx verify` em clone independente: lint e suíte completa OK.
- 02/12 · S2 · `hx check-clean`: 0 achados; checagem de nomes pulada por variável externa ausente.

## Falhou
- 02/12 · S1 · `hx verify` falhou nos dois testes do front por montagem do worktree no Docker (`fatal: not a git repository`); o resultado não indica falha funcional da ACE-04. Repetir em clone com `.git` interno após a implementação.
- 02/12 · S1 · Clone compartilhado também falhou na leitura de objetos Git pelo contêiner; repetir em clone sem compartilhamento.
- 02/12 · S1 · `hx feature verify ACE-04` recusou árvore suja por atualização deste progress; repetir após commit.
- 02/12 · S2 · `hx verify` no worktree: 621 testes passaram e 2 testes do front falharam porque o contêiner não lê os metadados Git externos ao worktree; a repetição em clone independente passou.

## Decisões
- 02/12 · S1 · Plano aprovado pelo usuário; `PUT` reutiliza corpo/resposta da atribuição inicial e não cria histórico ao repetir o mesmo responsável.
- 02/12 · S1 · Usuário delegou o caso de cliente sem responsável; definido 409 com orientação para usar a primeira atribuição por `POST`.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
