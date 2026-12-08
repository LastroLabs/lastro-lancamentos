# CLA-03 · Transitória de verdade

- Responsável: jvsauma · Branch: `feat/CLA-03-transitoria-de-verdade` · Início: 06/12/2026
- Ficha: `features/CLA-03.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
A IA nunca recebe a conta transitória do cliente (configurada, ou reserva pelo nome sem configuração) e uma resposta com ela vale "não sei" (`nenhuma`).

## Próxima ação
Rodar `hx verify` e `hx feature verify CLA-03` (via PowerShell/docker, fora do ambiente do agente); depois abrir o PR com a exceção R16 descrita.

## Bloqueios e perguntas
- Revisão humana do plan/tasks ainda sem nome e data (plan.md, seção 8).
- PR deve explicar a exceção R16: testes da CLA-01 e da INT-01 ajustados no commit de testes.

## Feito
- 06/12 · S1 · `layers/ai.py`: `_allowed_accounts` filtra uma cópia das candidatas; envio e validação da resposta usam a lista filtrada; lista vazia não chama a IA (commit 6f522a6).
- 06/12 · S1 · `docs/modulos/classification.md`: parágrafo da IA sem a transitória.
- 06/12 · S1 · Testes ajustados pelo dev (R16): teste da INT-01 (12 `ia` e 4 `nenhuma`), imports do teste da CLA-03; c4 da ficha com a exceção. Commits 2cd63e0, 123d745, d547d2b.

## Rodei
- 06/12 · S1 · `pytest tests/classification tests/review tests/ai` (PYTHONPATH=src) → 109 passed
- 06/12 · S1 · `ruff check .` → limpo após o ajuste dos imports do teste
- 06/12 · S1 · `hx verify` (dev, antes do ajuste de imports) → pytest 870 passed, ruff I001; `hx check-clean` → OK (verificação de nomes pulada, variável não definida)

## Falhou
- 06/12 · S1 · `test_int01_classificar_de_novo_preserva_revisado` falhou (esperava `ia` 16): conflito com o c2; resolvido ajustando o teste (R16).
- 06/12 · S1 · ruff I001 em `test_classification_transitory.py`: ordem dos imports, corrigido.

## Decisões
- 06/12 · S1 · Teste da INT-01 ajustado em vez de limitar a IA falsa: mantém a IA respondendo `9999` para provar que é descartada.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações