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
Obter aprovação humana de `planos/CAD-06/plan.md` e `tasks.md`; então escrever os oito testes da ficha antes de alterar código.

## Bloqueios e perguntas
- A aprovação humana do plano é obrigatória antes dos testes (AGENTS.md §2).

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; plano e tasks propostos para revisão.

## Rodei
- 02/12 · S1 · `./tools/hx feature start CAD-06 --sem-branch` com `HX_USUARIO=RaissaOliveira19` → ficha em andamento e progress criado; sem commit.

## Falhou
- 02/12 · S1 · `python tools/harness.py feature --help` não iniciou: o comando `python` não existe neste ambiente. `python3` funcionou.

## Decisões
- 02/12 · S1 · D1–D3 estão propostos no plano e aguardam aprovação; nenhum contrato de produto foi implementado.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
