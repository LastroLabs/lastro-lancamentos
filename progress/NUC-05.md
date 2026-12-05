# NUC-05 · Fundação: leitura de PDF, dependências e migração

- Responsável: caio-nascime · Branch: `feat/NUC-05-fundacao-leitura-de-pdf-dependencias-e-m` · Início: 05/12/2026
- Ficha: `features/NUC-05.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Fundação da onda 4: `pdfplumber` e `openpyxl`, `read_statement` com as recusas de PDF, gerador de PDF sintético e a migração `0010` (perguntas e exportação).

## Próxima ação
Sessão nova: T2 de `planos/NUC-05/tasks.md` (dependências). Não editar `tests/`; conferir com `git diff f2aaa34 -- tests/`.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 05/12 · S1 · Plan e tasks aprovados (`8137f79`).
- 05/12 · S1 · T1: testes de c1 a c7 e R16, commit só de testes **`f2aaa34`** (`f2aaa34033392bb57d6ba8418c03bae7001f3f95`).

## Rodei
- 05/12 · S1 · `docker compose run --rm dev ruff check tests/` → limpo
- 05/12 · S1 · `docker compose run --rm dev pytest` (testes novos, R16, `test_parsing_ofx.py`, `test_demo_smoke.py`) → 11 falham pelo motivo esperado (sem 0010, sem `read_statement`, sem `pdfplumber`, sem `pdf_sintetico`), 33 passam
- 05/12 · S1 · `uv lock --locked` no contêiner `dev` → código 0 (funciona sem ajuste; pergunta 4 do plan)

## Falhou
- (nada além das falhas esperadas da T1)

## Decisões
- 05/12 · S1 · D1 a D5 e perguntas 1 a 5 do plan confirmadas por caio-nascime.
- 05/12 · S1 · c5 sem o caso "PDF cortado pela metade": conforme o corte, viraria `PDF_NO_TEXT` em vez de `PDF_UNKNOWN`; o corrompido segue coberto por dois outros arquivos.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações