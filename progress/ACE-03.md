# ACE-03 · Mostrar a cada contador só os clientes da sua carteira

- Responsável: arthurlleite · Branch: `feat/ACE-03-mostrar-a-cada-contador-so-os-clientes-d` · Início: 30/11/2026
- Ficha: `features/ACE-03.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Cada contador lista só a própria carteira; o chefe lista o escritório inteiro com o responsável ativo de cada cliente (P-09).

## Próxima ação
Acompanhar a revisão do PR da ACE-03 e avisar o Thomaz (ACE-04) que a dependência está pronta e que `access.service.responsibles_of` pode ser reaproveitada.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 30/11 · S1 · `hx feature start ACE-03`; plan e tasks escritos e aprovados por arthurlleite.
- 30/11 · S1 · Testes dos 8 critérios em `tests/access/test_carteira.py`, commit só de testes `a5bbd9b`.
- 30/11 · S1 · `access.service.responsibles_of` e `ClientListItem` em `GET /api/v1/clients`; OpenAPI e `web/src/api/schema.d.ts` regenerados; docs de `access`, `registry` e `ARCHITECTURE.md`.

## Rodei
- 30/11 · S1 · `pytest tests/access/test_carteira.py` antes do código → 6 passed, 2 failed (c6 e c8, falta `responsible`), como esperado.
- 30/11 · S1 · `pytest tests/access/test_carteira.py tests/registry tests/access/test_cadastro_contador.py` → 69 passed.
- 30/11 · S1 · `git diff a5bbd9b -- tests/` → vazio.
- 30/11 · S1 · `hx check-clean` → 0 achados (nomes pulados: variável não definida neste ambiente).
- 30/11 · S1 · `hx verify` → OK. `hx feature verify ACE-03` → c1 a c8 OK, ficha gravada.

## Falhou
- 30/11 · S1 · `hx feature start` recusou: a branch local da ACE-01 (squash no #57) contava como feature aberta. Renomeada para `arquivo/ACE-01-mergeada-no-pr57`.
- 30/11 · S1 · `ruff format --check src` acusa 7 arquivos anteriores à ACE-03 (ACE-02 e `core/db.py`); fora do escopo, o `hx verify` só roda `ruff check`.

## Decisões
- 30/11 · S1 · Perguntas 1 a 3 e D1 a D3 do plan, aprovadas por arthurlleite (ver `planos/ACE-03/plan.md`, seção 5).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações