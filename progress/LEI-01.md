# LEI-01 · Ler o extrato OFX de qualquer banco e preservar as palavras contábeis na anonimização

- Responsável: arthurlleite · Branch: `feat/LEI-01-ler-o-extrato-ofx-de-qualquer-banco-e-pr` · Início: 02/12/2026
- Ficha: `features/LEI-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Ler o OFX 1.x de qualquer banco em movimentações em centavos, recusando com frase simples o que não dá para ler, e deixar as palavras contábeis legíveis para a IA no nível estrito.

## Próxima ação
Acompanhar a revisão do PR da LEI-01. Depois do merge, avisar camposs04 (ENV-01) e guin409 (CLA-01) para trazerem a `developer` (issue #121).

## Bloqueios e perguntas
- (nenhum)

## Feito
- 02/12 · S1 · `hx feature start LEI-01`; plan e tasks escritos e aprovados por arthurlleite.
- 02/12 · S1 · Contrato `parsing/contracts.py` empurrado antes dos testes (`48cbc45`), para ENV-01 e CLA-01 empilharem.
- 02/12 · S1 · Testes de c1 a c10, commit só de testes `4aa66e0`.
- 02/12 · S1 · Leitor `parsing/ofx.py` e `read_ofx`; 11 palavras novas em `operacao` e ALUGUEL e ENERGIA movidas para `operacao`.
- 02/12 · S1 · `docs/modulos/parsing.md`, seção nova em `docs/modulos/ai.md`, linha no `ARCHITECTURE.md` §6 e issue `contrato:` #121.

## Rodei
- 02/12 · S1 · Testes novos antes do código → 15 falhas pelo motivo certo (`NotImplementedError` e palavras fora da lista).
- 02/12 · S1 · `pytest tests/ai tests/parsing` → 44 passed; `git diff developer -- tests/ai/test_anonimizar.py tests/ai/test_gateway_vazamento.py` vazio.
- 02/12 · S1 · Casos extras à mão: OFX só com `\n`, folha fechada (OFX 2.x), `AVAILBAL` antes do `LEDGERBAL`, transação sem `TRNAMT`, BOM antes de `%PDF` → todos como esperado.
- 02/12 · S1 · API de nomes do IBGE (Censo 2010) para as 13 palavras → nenhuma é prenome.
- 02/12 · S1 · `git diff 4aa66e0 -- tests/` → vazio. `hx check-clean` → 0 achados (nomes pulados: variável não definida aqui). `hx verify` → OK. `hx feature verify LEI-01` → c1 a c11 OK.

## Falhou
- 02/12 · S1 · `pytest` no container recusou `-n auto`: imagem `dev` anterior ao #95 (sem `pytest-xdist`). Resolvido com `docker compose --profile dev build dev`.

## Decisões
- 02/12 · S1 · D1 a D3 do plan aprovadas por arthurlleite (leitor próprio; contrato do contexto; fontes da LC 123, do Pix e da Lei 14.286).
- 02/12 · S1 · D4: `BALAMT` ilegível vira `None` (regra 9 do contexto, D-G), não recusa; só `TRNAMT` é recusado.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações