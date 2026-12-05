# LEI-02 · Ler o PDF do Inter: contexto para implementação

**Dono:** Thomaz · **Janela:** Corte A → dom 15h · **Prioridade:** must · **Módulo da ficha:** `parsing` · **Horas:** 6–8 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Ler o PDF do Inter.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 4 | Envia o PDF sintético do Santander e o do Inter | Leitura de PDF por código, com integridade; aviso de período incompleto | LEI-02, LEI-03, ENV-05 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start;
- **Sequência do dono (WIP=1):** LEI-02 → EXP-01 → HAR-07 → ENV-06.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `parsing/pdf_text.py::extract_lines`, `read_statement` (que reconhece o Inter por `Instituição: Banco Inter` e `Saldo do dia:`) e `tools/pdf_sintetico.py::write_text_pdf` vêm da NUC-05.
- Contrato: `ParsedStatement(bank_code, start_date, end_date, closing_balance_cents, transactions)` e `ParsedTransaction(posted_on, amount_cents, description, external_id)`; dinheiro em centavos `int`.
- Especificação completa: `docs/contexto/leitores_pdf.md`, seções 4.2, 8, 9 e 12.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `parsing` | `read_inter_pdf(data)`, `read_santander_pdf(data)` | `bank_code` "077" e "033" | LEI-02, LEI-03 (NUC-05: recusam com `PDF_UNKNOWN`) |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`parsing/inter_pdf.py`, `tools/pdf_sintetico_inter.py`

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### LEI-02 — Ler o PDF do Inter

- **Módulo:** parsing. **Requisitos:** RF-LEI-03 (D-H), RF-LEI-04. **Depende de:** NUC-05. **Esforço:** 6–8 h. **Dono:** marrathomaz (Thomaz). **Janela:** Corte A → domingo 15h.
- **Especificação:** `leitores_pdf.md`, seções 4.2, 8, 9 e 12.

**Passo a passo:**
1. `tools/pdf_sintetico_inter.py` (com `write_text_pdf`): cabeçalho (`Solicitado em`, nome fictício, `CPF/CNPJ`, `Instituição: Banco Inter`, `Agência: 0001-9`, `Conta`, `Período`), "Saldo total", linhas de dia e de movimento em **3 páginas**, dia que continua na página seguinte, rodapé "Fale com a gente", linhas a 8 pt ou mais; e o OFX equivalente. Determinístico. O período é parâmetro; o par usado na demo declara o mês inteiro (01/11 a 30/11), no PDF e no OFX.
2. `parsing/inter_pdf.py::read_inter_pdf`: período → `start_date`/`end_date`; "Saldo total" → `closing_balance_cents`; linha de dia → data corrente; linha de movimento (`<Tipo>: "<texto>"  -R$ <valor>  R$ <saldo>`, numa linha só, provado) → transação com descrição de espaços colapsados, `external_id` None; ignora cabeçalho e rodapé; dinheiro por texto.
3. **Integridade (D-I):** saldo anterior + valor = saldo da linha (o anterior da primeira é derivado dela); última = "Saldo total"; linha com `R$` não reconhecida → `PDF_INCOMPLETE`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lê o sintético | 3 páginas → `bank_code` 077, período, saldo final e N linhas iguais ao gabarito |
| c2 | PDF = OFX | As linhas do PDF e do OFX equivalente, comparadas como **lista ordenada por (data, valor, descrição)**, são iguais |
| c3 | Dia que atravessa a página | A primeira linha da página 2 recebe a data do último dia da página 1 |
| c4 | Integridade | Valor trocado, linha removida ou "Saldo total" diferente → `PDF_INCOMPLETE` |
| c5 | Saldo negativo no meio do dia | Aceito |
| c6 | Ponta a ponta | Conta 077 do EMP-1, PDF de 10/2026 pelo link → 201 com N movimentações |
| c7 | Sem conteúdo em log | Erro → log com tipo e contagem |

**Prova:** `tests/parsing/test_parsing_inter_pdf.py`. **Validação manual:** o dono roda `extract_lines` e o leitor nos PDFs reais (dois meses), na máquina dele; registra no PR só a contagem e "igual ao OFX".

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/LEI-02.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c1_le_sintetico -q`
- **c2:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c2_pdf_ofx -q`
- **c3:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c3_dia_atravessa_pagina -q`
- **c4:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c4_integridade -q`
- **c5:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c5_saldo_negativo_meio_dia -q`
- **c6:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c6_ponta_ponta -q`
- **c7:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c7_sem_conteudo_log -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A linha de movimento sai numa linha só do `extract_text` (tipo, texto, valor e saldo), provado no sintético; confirme no PDF real no sábado, antes do Corte A.
- O saldo anterior da primeira linha é derivado dela (o Inter não traz saldo inicial).
- Dia que atravessa a página: a data vem do último cabeçalho de dia.
- O OFX do Inter junta `NAME` e `MEMO` na descrição; o PDF só tem o equivalente do `MEMO`. Não mexa no OFX; anote como limitação.
- Nenhum conteúdo do extrato em log; nenhum arquivo real no repositório (`hx check-clean`).

## 10. Ponto de corte

Domingo 15h. Se atrasar, a EXP-01 começa mesmo assim (não depende dela).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='marrathomaz'; hx feature start LEI-02`.
2. `/planejar LEI-02` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
