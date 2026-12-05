# LEI-03 · Ler o PDF do Santander (Extrato Consolidado Inteligente PJ): contexto para implementação

**Dono:** Júlia · **Janela:** Corte A → dom 18h · **Prioridade:** must · **Módulo da ficha:** `parsing` · **Horas:** 10–14 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Ler o PDF do Santander (Extrato Consolidado Inteligente PJ).

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 4 | Envia o PDF sintético do Santander e o do Inter | Leitura de PDF por código, com integridade; aviso de período incompleto | LEI-02, LEI-03, ENV-05 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start;
- **Sequência do dono (WIP=1):** ENV-05 → LEI-03 → CLA-04 → (EXP-02).

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `extract_lines`, `read_statement` (reconhece por `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente`) e `write_text_pdf` vêm da NUC-05.
- Especificação completa: `docs/contexto/leitores_pdf.md`, seções 6 a 9 e 12.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `parsing` | `read_inter_pdf(data)`, `read_santander_pdf(data)` | `bank_code` "077" e "033" | LEI-02, LEI-03 (NUC-05: recusam com `PDF_UNKNOWN`) |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`parsing/santander_pdf.py`, `tools/pdf_sintetico_santander.py`

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### LEI-03 — Ler o PDF do Santander (Extrato Consolidado Inteligente PJ)

- **Módulo:** parsing. **Requisitos:** RF-LEI-03 (D-H), RF-LEI-04. **Depende de:** NUC-05. **Esforço:** 10–14 h. **Dono:** camposs04 (Júlia). **Janela:** Corte A → domingo 18h (Corte B; ela não está domingo de manhã).
- **Especificação:** `leitores_pdf.md`, seções 6 a 9 e 12.

**Passo a passo:**
1. `tools/pdf_sintetico_santander.py`: 7 páginas no padrão (propaganda; Resumo e início; movimentação; `SALDO EM` final e textos; informações), cabeçalho por página com o modelo e `Pagina: n/7`; data só na primeira linha do dia; dia que atravessa a página; complemento na linha de baixo (nome, número de 11 dígitos, competência de tarifa, tipo de tributo); débito com `-` no fim; "Nº Documento" com `-` e com número; saldo do dia na última linha do dia; uma página com espaçamento de 14 pt (as outras com 8 a 10 pt). Gabarito com linhas e totais. O mês é parâmetro; o sintético da demo declara 11/2026 inteiro.
2. `parsing/santander_pdf.py::read_santander_pdf`: confere o modelo; lê o Resumo (saldo inicial, totais, saldo final, mês e ano); lê do primeiro `SALDO EM dd/mm` até o seguinte e para (ignora Investimentos); linha com valor = movimentação; linha sem valor logo abaixo = complemento; sinal pelo `-` **depois** do valor; **o `-` isolado entre a descrição e o valor é o "Nº Documento" vazio e é ignorado** (provado: `01/10 PIX RECEBIDO - 200,00`); o `-` colado ao fim do nome também é tirado; primeiro valor = movimento, segundo = saldo do dia (ignorado); descrição = `<TIPO> <complemento>` com um espaço; data = dd/mm + ano do cabeçalho; mês diferente → `PDF_UNKNOWN`; `start_date` e `end_date` = primeiro e último dia do mês do cabeçalho (assim o período declarado cobre o mês).
3. **Integridade:** créditos e débitos lidos = totais do Resumo; saldo inicial + créditos − débitos = saldo final; linha com valor não reconhecida → `PDF_INCOMPLETE`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lê o sintético | Linhas, créditos e débitos = gabarito; 033; período do mês; saldo final do Resumo |
| c2 | Data herdada na virada de página | Primeira linha da página 3 recebe a última data da página 2 |
| c3 | Complemento | `PIX RECEBIDO` + `NOME FICTICIO` → `PIX RECEBIDO NOME FICTICIO`; `PAGAMENTO DARF EM CANAIS` + `INTERNET SIMPLES NACIONAL` → uma movimentação |
| c4 | Sinal e documento | `1.700,00-` → −170000; `200,00` → 20000; `- 200,00` com documento vazio → +20000; página de 14 pt lê igual |
| c5 | Integridade | Total adulterado ou linha removida → `PDF_INCOMPLETE` |
| c6 | Outros modelos | Sintético `Extrato_PF_A4_Inteligente` → `PDF_UNKNOWN`; formato do comprovante do Internet Banking → `PDF_UNKNOWN` |
| c7 | Investimentos fora | Tabela de investimentos depois do `SALDO EM` final → ignorada |
| c8 | Ponta a ponta | Conta 033 criada no teste, PDF pelo link → 201 |

**Prova:** `tests/parsing/test_parsing_santander_pdf.py`. **Validação manual:** PDF real de outubro → 124 linhas e totais impressos; só os números no PR.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/LEI-03.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c1_le_sintetico -q`
- **c2:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c2_data_herdada_virada_pagina -q`
- **c3:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c3_complemento -q`
- **c4:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c4_sinal_documento -q`
- **c5:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c5_integridade -q`
- **c6:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c6_outros_modelos -q`
- **c7:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c7_investimentos_fora -q`
- **c8:** `pytest tests/parsing/test_parsing_santander_pdf.py::test_lei03_c8_ponta_ponta -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A data só aparece na primeira linha do dia; o complemento (nome, número, competência) vem na linha de baixo, sem valor.
- O `-` isolado entre a descrição e o valor é o "Nº Documento" vazio, **não** sinal; o débito é o `-` colado **depois** do valor (provado: `01/10 PIX RECEBIDO - 200,00`).
- O segundo valor da linha é o saldo do dia: ignore.
- Leia do primeiro `SALDO EM dd/mm` até o seguinte e pare: a tabela de Investimentos vem depois.
- O nome pode vir truncado (o Santander corta em 25 caracteres): isso pesa na camada de sócio (CLA-04), não aqui.
- Modelo PF e comprovante do Internet Banking → `PDF_UNKNOWN`.

## 10. Ponto de corte

Domingo 18h (Corte B). Se não fechar, a entrega segue com Inter e OFX e diz isso na banca.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='camposs04'; hx feature start LEI-03`.
2. `/planejar LEI-03` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
