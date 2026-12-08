# Plan — HAR-07 · Material da demo final

**Branch:** `feat/HAR-07-material-da-demo-final` · **Data:** 07/12/2026

## Escopo e decisões

- Preservar `tools/fixtures_sinteticas.py` e o PDF de recusa da HAR-06. A conta Santander 033 entra só no `hx demo setup`, após o cadastro original.
- Gerar dois PDFs sintéticos de 11/2026 (Inter e Santander), mais o gabarito conjunto, por funções puras e determinísticas em `tools/`; `hx demo pdf` grava os arquivos. Usar os leitores atuais para conferir as descrições do gabarito.
- Completar o setup por API/CLI existente: terceira conta, plano, regras (`despesa` e `receita` incluídas), contas dos sócios, transitória e conta contábil dos bancos. A segunda execução deve conferir o estado completo antes de informar que nada mudou.
- Preparar o histórico de 10/2026 por envio, classificação e revisão de linhas sintéticas; a operação deve ser repetível.
- Incluir `parecidas` e `cliente` no placar; o roteiro documenta apenas números medidos pelo comando, com as camadas disponíveis.
- Nenhuma biblioteca nova. Gerador de PDF já existe em `tools/pdf_sintetico.py`; leitor existente é usado apenas nos testes executados dentro do container.

## Achados no contexto

- `docs/contexto/INT-01.md` diz que o antigo escopo da HAR-07 entrou na INT-01. Essa parte já está implementada; esta ficha cobre o material novo de 11/2026, conforme `lastro_onda_final/docs/contexto/HAR-07.md`.
- A ficha cita BD-07, registrada como emenda em `DECISIONS.md`; o identificador não consta em `docs/requisitos/requisitos_lastro.json`. Sem mudança de requisito nesta entrega.
- A branch iniciada em 06/12 estava 12 commits atrás de `developer`; o merge foi feito antes dos testes. LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 estão presentes.

## Prova

`tests/harness/test_demo_final.py` cobre c1 a c5, incluindo uso da API real em banco descartável, leitura dos PDFs sintéticos, preservação das fixtures e placar por origem. `tests/harness/test_demo_tools.py` continua sem edição. Primeiro commit só de testes, depois código; `hx verify`, `hx feature verify HAR-07` e `hx check-clean` ao final.
