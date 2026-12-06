# CAD-10 · Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar

- Responsável: jvsauma · Branch: `feat/CAD-10-cadastro-do-cliente-na-tela-socios-conta` · Início: 06/12/2026
- Ficha: `features/CAD-10.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O contador mantém sócios, contas, nome e inativação do cliente pela tela; o chefe responsável inativa.

## Próxima ação
Conferir no navegador (claro e noturno, 390 px) o foco do diálogo; depois `hx check-clean`, `hx verify` e `hx feature verify CAD-10`.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 06/12 · S2 · T2/T3: `rename_client`, `deactivate_client`, filtro `ativo` na carteira, rotas e OpenAPI/schema regerados. T4–T6: cabeçalho, sócios e contas. T7: `docs/modulos/web.md`.

## Rodei
- 06/12 · S2 · `docker compose run --rm dev pytest tests/registry/test_registry_client_admin.py tests/registry/test_cliente.py tests/access/test_carteira.py tests/harness/test_demo_world.py tests/api -q` → 47 passaram
- 06/12 · S2 · `npx vitest run tests/cad10_*` → 16 passaram

## Falhou
- 06/12 · S2 · teste c2/c3 falhava por fixture `BB` compartilhada e mutada (cópia rasa); corrigido pelo humano. `pnpm run lint`: 2 erros antigos em `base.css` (já existiam).

## Decisões
- 06/12 · S2 · dica dos meses usa o exemplo 2026-09 (a de 2026-10 duplicava o texto que o teste procura).
- 06/12 · S2 · Pendência (decisão 2 do plan): cliente inativo ainda abre por id direto (ficha, sócios, contas, gerar link); só some da carteira e o link é recusado.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações