# Santander — estrutura do Extrato Consolidado Inteligente PJ

Esta nota descreve somente a **estrutura** reconhecida pelo leitor LEI-03. Não contém extrato,
nome, conta, documento ou movimentação real. O PDF dos testes é gerado em memória por
`tools/pdf_sintetico.py` a partir de texto inventado.

## Área lida

- Marcas do modelo: `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente`.
- Cabeçalho com mês/ano. O leitor devolve os limites desse mês como período coberto.
- Resumo da conta corrente: saldo de abertura, total de créditos, total de débitos e saldo de
  fechamento.
- Tabela `Conta Corrente` / `Movimentação`: data, descrição, número de documento, movimento e
  saldo. A data pode faltar em linhas subsequentes do mesmo dia, inclusive após uma virada de
  página. A descrição pode continuar na linha seguinte.
- Primeiro `SALDO EM` = saldo de abertura. Segundo `SALDO EM` = saldo de fechamento e fim da
  área lida. Tabelas de investimentos posteriores ficam fora.

## Conferência e recusa

O leitor confere, em centavos inteiros, cada saldo impresso com o saldo anterior e o movimento.
Também confere o total de créditos, o total de débitos e o saldo final contra o resumo. Se
qualquer parte necessária não puder ser lida ou as contas não fecharem, recusa o arquivo com
`PDF_INCOMPLETE`. Outros modelos recebem `PDF_UNKNOWN`.

A estrutura foi reproduzida de forma sintética para os testes. Um PDF real, se usado para
validação manual autorizada, permanece fora do Git, dos testes, dos logs e dos prompts.
