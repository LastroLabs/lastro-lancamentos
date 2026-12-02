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
Registrar o commit só de testes, implementar o contrato das duas rotas da transitória e verificar a ficha.

## Bloqueios e perguntas
- Nenhum. A responsável aprovou o plano em conversa em 02/12/2026; as caixas do plano permanecem para marcação manual.

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; plano e tasks propostos para revisão.
- 02/12 · S1 · Responsável aprovou D1–D3 e as tarefas em conversa.
- 02/12 · S1 · O contrato da CAD-07 exige formato exato em `GET /clients/{id}`; D1 foi ajustada para uma rota de leitura da transitória, preservando a ficha existente.
- 02/12 · S1 · Oito testes da CAD-06 escritos antes de qualquer alteração em `src/`.

## Rodei
- 02/12 · S1 · `./tools/hx feature start CAD-06 --sem-branch` com `HX_USUARIO=RaissaOliveira19` → ficha em andamento e progress criado; sem commit.
- 02/12 · S1 · `docker compose run --rm -T dev pytest tests/registry/test_conta_transitoria.py -q` → 8 falhas esperadas: a rota ainda não existe (404).
- 02/12 · S1 · `ruff check --fix` e `ruff format` no novo teste → organização dos imports e formatação concluídas antes da implementação.

## Falhou
- 02/12 · S1 · `python tools/harness.py feature --help` não iniciou: o comando `python` não existe neste ambiente. `python3` funcionou.

## Decisões
- 02/12 · S1 · D1–D3 estão propostos no plano e aguardam aprovação; nenhum contrato de produto foi implementado.
- 02/12 · S1 · Aprovação humana de D1–D3 recebida; seguir os contratos descritos no plano.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
