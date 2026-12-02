# CAD-06 · Indicar a conta transitória do cliente dentre as do plano

- Responsável: RaissaOliveira19 · Branch: `feat/CAD-06-conta-transitoria` · Início: 02/12/2026
- Ficha: `features/CAD-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Permitir que o responsável indique uma conta analítica do plano atual como transitória e a veja na ficha do cliente, preservando o isolamento e a regra de troca de plano.

## Próxima ação
Acompanhar a revisão do PR #125 para `developer` e corrigir qualquer ajuste solicitado.

## Bloqueios e perguntas
- Nenhum. A responsável aprovou o plano em conversa em 02/12/2026; as caixas do plano permanecem para marcação manual.

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; plano e tasks propostos para revisão.
- 02/12 · S1 · Responsável aprovou D1–D3 e as tarefas em conversa.
- 02/12 · S1 · O contrato da CAD-07 exige formato exato em `GET /clients/{id}`; D1 foi ajustada para uma rota de leitura da transitória, preservando a ficha existente.
- 02/12 · S1 · Oito testes da CAD-06 escritos antes de qualquer alteração em `src/`.
- 02/12 · S1 · Commit só de testes `e47da18`; `git diff e47da18 -- tests/` permaneceu vazio após a implementação.
- 02/12 · S1 · Rotas GET/PUT da transitória, serviço, repositório, contratos e documentação implementados; OpenAPI e tipos do front regenerados.
- 02/12 · S1 · Issue `contrato:` #124 aberta com aviso a @marrathomaz.
- 02/12 · S1 · PR #125 aberto para `developer` com a tabela critério → teste e as evidências da ficha.

## Rodei
- 02/12 · S1 · `./tools/hx feature start CAD-06 --sem-branch` com `HX_USUARIO=RaissaOliveira19` → ficha em andamento e progress criado; sem commit.
- 02/12 · S1 · `docker compose run --rm -T dev pytest tests/registry/test_conta_transitoria.py -q` → 8 falhas esperadas: a rota ainda não existe (404).
- 02/12 · S1 · `ruff check --fix` e `ruff format` no novo teste → organização dos imports e formatação concluídas antes da implementação.
- 02/12 · S1 · `docker compose run --rm -T dev pytest tests/registry/test_conta_transitoria.py -q` após implementação → 8 passed.
- 02/12 · S1 · `COMPOSE_FILE=docker-compose.yml:/tmp/cad06-compose-override.yml ./tools/hx verify` → ruff e pytest OK; arquitetura e E2E pulados pelo harness.
- 02/12 · S1 · `COMPOSE_FILE=docker-compose.yml:/tmp/cad06-compose-override.yml ./tools/hx feature verify CAD-06` → c1–c7 OK nos oito comandos; ficha atualizada pelo harness.
- 02/12 · S1 · `./tools/hx check-clean` → 0 achados; verificação de nomes pulada porque `LASTRO_NOMES_PROIBIDOS` não está definida.
- 02/12 · S1 · `git diff e47da18 -- tests/` → vazio; `git diff --check` → sem erros.

## Falhou
- 02/12 · S1 · `python tools/harness.py feature --help` não iniciou: o comando `python` não existe neste ambiente. `python3` funcionou.
- 02/12 · S1 · Primeiro `hx verify` no worktree → 642 passaram e 2 testes WEB-01 falharam porque o Git do worktree apontava para fora do container; uma montagem temporária de `.git` resolveu, sem alterar o repositório.
- 02/12 · S1 · Segundo `hx verify` → 643 passaram e 1 WEB-01 falhou porque `openapi.json` regenerado ainda não estava commitado; após o commit, a verificação completa passou.

## Decisões
- 02/12 · S1 · D1–D3 estão propostos no plano e aguardam aprovação; nenhum contrato de produto foi implementado.
- 02/12 · S1 · Aprovação humana de D1–D3 recebida; seguir os contratos descritos no plano.
- 02/12 · S1 · Para preservar o contrato da CAD-07, a transitória é consultada por rota específica; a ficha do cliente não muda de formato.
- 02/12 · S1 · P-09 (acesso antes de dado), P-11 (remapear/limpar na nova carga) e P-13 (422) aplicadas; sem decisão nova de produto.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
