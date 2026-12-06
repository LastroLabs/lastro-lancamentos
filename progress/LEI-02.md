# LEI-02 · Ler o PDF do Inter

- Responsável: caio-nascime · Branch: `feat/LEI-02-ler-o-pdf-do-inter` · Início: 06/12/2026
- Ficha: `features/LEI-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Ler o PDF mensal do Inter por código (`parsing/inter_pdf.py::read_inter_pdf`), devolvendo o mesmo `ParsedStatement` do OFX, com prova de integridade (cadeia do saldo por transação e "Saldo total") e recusa com `PDF_INCOMPLETE` se falhar. Sem conteúdo do extrato em log. **Implementado; ficha `passing` (evidência no commit `13ff01b`).**


## Próxima ação
1. Abrir o PR para `developer` (feito nesta sessão; ver link no PR).
2. T6, com quem tem os arquivos reais (caio-nascime): rodar o `read_statement` pronto no PDF e no OFX reais, **fora do repositório** e com `LASTRO_LLM_API_KEY` vazio, e anotar no PR só contagens e "igual ao OFX por (data, valor)".
3. Rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida (nesta sessão a verificação de nomes foi pulada).
4. Aplicar em PR as mudanças sugeridas na ficha (plan, seção 1): c2, c4, c6, c7.


## Bloqueios e perguntas
- Sem bloqueio. Limitações aceitas para o MVP (plan, seção 5; agora em `docs/modulos/parsing.md`): leitor testado só com conta PF (PJ depende de amostra; PJ usa o OFX); saldo bloqueado ≠ 0 pode gerar recusa de arquivo bom; dia entre páginas provado só no sintético; primeira linha removida não é detectável.
- Mudanças sugeridas na ficha (o humano aplica em PR): c2 (comparar com o `MEMO`), c4 (linha do meio), c6 (sem avisos), c7 (motivo e contagem). Ver plan, seção 1.
- Pergunta aberta: os motivos de log além dos três da D6 (`sem_dia`, `sem_periodo`, `sem_saldo_total`, `sem_movimentacoes`) foram escolhidos pelo agente; confirmar ou reduzir.


## Feito
- 06/12 · S1 · `/planejar LEI-02`: plan e tasks escritos e aprovados por caio-nascime (`0001a41`).
- 06/12 · S1 · T1: testes de c1 a c7 (e um da D4) em `tests/parsing/test_parsing_inter_pdf.py`; commit só de testes **`3eaebcb`** (`3eaebcbd39924f8a91db313825dbab56df4f5663`).
- 06/12 · S2 · T2: gerador `tools/pdf_sintetico_inter.py::gerar_extrato_inter` (PDF de 3 páginas, OFX só com `MEMO` em cp1252, gabarito).
- 06/12 · S2 · T3 e T4: `src/lastro/parsing/inter_pdf.py` (cabeçalho, dias que atravessam a página, movimentos por texto, cadeia do saldo, "Saldo total", log só com motivo e contagem).
- 06/12 · S2 · T5: seção "PDF do Inter" e limitações em `docs/modulos/parsing.md`; c6 passou sem mudar `uploads` nem `api`.
- 06/12 · S2 · Commit `13ff01b`; `hx feature verify LEI-02` gravou `passing` em `features/LEI-02.json`.

## Rodei
- 06/12 · S1 · Medida num PDF e num OFX reais do Inter (conta PF), por script local só com contagens (nenhum conteúdo lido; script apagado): 57 movimentos nos dois, (data, valor) iguais, cadeia de saldo sem quebra, "Saldo total" em duas linhas (rótulos e 3 valores), descrição do PDF = `MEMO` e ≠ `NAME MEMO`. Detalhes sem dados no plan, seção 4.
- 06/12 · S1 · `docker compose run --rm dev pytest tests/parsing/test_parsing_inter_pdf.py -q -n 0` → 8 falham por `ModuleNotFoundError: pdf_sintetico_inter` (esperado)
- 06/12 · S1 · `ruff check tests/parsing` e `ruff format --check` → limpos; `test_parsing_dispatch.py` e `test_parsing_ofx.py` → 15 passed
- 06/12 · S1 · Com gerador e leitor descartáveis (fora do repositório, apagados): 8 passed. Com 4 leitores defeituosos de propósito: sem cadeia → c4 e c7 falham; segundo valor como saldo total → c1, c4 e c7; log sem motivo → c7; sem colapso de espaços → nenhum falha (o `pdfplumber` já junta espaços duplos)
- 06/12 · S2 · `pytest tests/parsing/test_parsing_inter_pdf.py tests/parsing/test_parsing_dispatch.py -q -n 0` (container `dev`) → 11 passed
- 06/12 · S2 · `pytest -q` completo (container `dev`) → 842 passed; `ruff check .` → limpo
- 06/12 · S2 · Recusas da D4 conferidas com script descartável fora do repositório: sem movimento → mensagem do OFX; sem "Saldo total" → `PDF_UNKNOWN`; sem linha de dia, dia 32 e linha `R$` desconhecida → `PDF_INCOMPLETE`
- 06/12 · S2 · `hx check-clean` → OK, 0 achados (verificação de nomes pulada: `LASTRO_NOMES_PROIBIDOS` não definida); `hx verify` → OK (arquitetura e E2E pulados: ainda não implementados); `hx feature verify LEI-02` → c1 a c7 ok
- 06/12 · S2 · `git diff 3eaebcb -- tests/` → vazio

## Falhou
- 06/12 · S1 · Primeira rodada com o gerador descartável: c5 falhou porque o modelo do descartável nunca ficava com saldo negativo (erro do descartável, não do teste); corrigido no descartável.
- 06/12 · S2 · Primeira tentativa de `hx feature verify` recusada: árvore de trabalho suja. Resolvido com o commit antes de rodar.

## Decisões
- 06/12 · S1 · Plan aprovado: D1 a D6 e perguntas 1 e 3 com o padrão sugerido; perguntas 2 e 4 resolvidas (sem outras amostras; limitações acima). Detalhe em `planos/LEI-02/plan.md`.
- 06/12 · S1 · O contrato do gerador está no docstring do arquivo de teste (nomes `gerar_extrato_inter`, `paginas`, `pdf`, `ofx`, `gabarito`; `R$` e `-R$`; bloco do saldo como no real). A T2 segue à risca.
- 06/12 · S1 · A junção de espaços duplos da descrição não é provável pelo PDF sintético (o `pdfplumber` já a faz); o leitor mantém a junção por coerência com o `read_ofx`.
- 06/12 · S2 · Motivos extras de log para as recusas da D4 (`sem_dia`, `sem_periodo`, `sem_saldo_total`, `sem_movimentacoes`), além dos três da D6; documentados no módulo. Sem conteúdo em nenhum deles.
- 06/12 · S2 · Linha de dia com mês desconhecido ou data impossível → `PDF_INCOMPLETE` (motivo `linha_desconhecida`), seguindo a D4.

## Fim de sessão
- [x] `hx verify` verde (06/12, S2)
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações