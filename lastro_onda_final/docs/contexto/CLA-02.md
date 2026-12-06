# CLA-02 · Parecidas: contexto para implementação

**Dono:** Guilherme · **Janela:** Dom 12h → seg 06h · **Prioridade:** must · **Módulo da ficha:** `classification` · **Horas:** 5–8 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Parecidas.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 5 | Classificação: regras, sócio, transferência, histórico, parecidas, IA (sócio, transferência e maquininha **se a CLA-04 entrar**) | Cascata; a IA só vê texto anonimizado e nunca a transitória | CLA-02, CLA-03, CLA-04, IA-07 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start;
- **Sequência do dono (WIP=1):** CLA-02 → IA-07 → CAD-09.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `classification/layers/similar.py` vem da NUC-06, devolvendo `{}`; `TRANSFER_PREFIXES` e `normalize_pattern` em `classification.service` ✔.
- As regras de histórico ativas do cliente já são lidas pela camada de histórico (CLA-01) ✔.
- Script de referência dos trigramas: apêndice B1 do relatório da segunda auditoria (e A1 da primeira).

## 5. Arquivos que esta ficha edita (R11)

`classification/layers/similar.py`, `classification/similarity.py`

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### CLA-02 — Parecidas

- **Módulo:** classification. **Requisitos:** RF-CLA-04. **Depende de:** NUC-06. **Esforço:** 5–8 h. **Dono:** guin409 (Guilherme). **Janela:** domingo 12h → segunda 06h.

**Regra (D15 da demo, ajustada pelas duas auditorias):**
1. Trigramas no estilo `pg_trgm` (palavra com dois espaços antes e um depois), índice de Jaccard, entre o padrão da linha e os padrões das regras de histórico ativas do cliente; sugere com semelhança ≥ 0,6 e um único melhor; origem `parecidas`, média.
2. **Prefixos de transferência a contraparte** (`classification.service.TRANSFER_PREFIXES`, publicada pela NUC-06 e usada também no agrupamento das perguntas; não é a lista da IA): `PIX RECEBIDO`, `PIX RECEBIDA`, `PIX ENVIADO`, `PIX ENVIADO DEVOLVIDO`, `PIX TRANSF`, `TED RECEBIDA`, `TED ENVIADA`, `DOC RECEBIDO`, `DOC ENVIADO`, `TRANSFERENCIA RECEBIDA`, `TRANSFERENCIA ENVIADA`, `TRANSF RECEBIDA`, `TRANSF ENVIADA`, `COMPRA NO DEBITO` `[planejar: completar com os tipos do leitores_pdf.md]`. **Quando o padrão da linha começa por um desses prefixos, a camada não sugere:** o resto é o nome da contraparte, e nomes diferentes passam de 0,6. Parecidas só valem para padrão **sem** prefixo, comparado inteiro.
3. Medido em 05/12 (as duas auditorias): `PAGTO ALUGUEL` × `PAGTO ALUGUEL SALA` = 0,74; `CONTA ENERGIA` × `CONTA ENERGIA ELETRICA` = 0,64 (padrão inteiro, sem prefixo: sugere). Comparando só o resto depois do prefixo (regra da v1.1), erravam: `JOAO EXEMPLO` × `JOSE EXEMPLO` = 0,62 (no Inter, com o `CP` do `Cp :…-NOME`, 0,68); `JOAO PEDRO SILVA` × `JOAO PEDRO SILVEIRA` = 0,68; com prefixo fora da lista, `TRANSF RECEBIDA MARIA SILVA` × `… MARIO SILVA` = 0,87. O que se perde: `MARIA SOUZA` × `MARIA SOUSA` (0,60); o histórico pega na segunda vez. Nas fixtures, nenhum par de padrões passa de 0,6.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Parecida antes da IA | Regra `PAGTO ALUGUEL` → `4102`; `PAGTO ALUGUEL SALA` → `4102`, `parecidas`, média; a IA falsa não recebe |
| c2 | Com prefixo, não sugere | Regra `PIX RECEBIDO CLIENTE` → `1103`; `PIX RECEBIDO CONTRAPARTE` → segue |
| c3 | Empate | Duas regras empatadas com contas diferentes → segue |
| c4 | Nomes diferentes | Regra `PIX RECEBIDO MARIA EXEMPLO SOUZA` → `3101`; `PIX RECEBIDO JOAO TESTE LIMA` → segue |
| c5 | Depois do histórico | Linha com histórico exato → `historico` |
| c6 | Sobrenome igual não basta | Regra `PIX RECEBIDO ANA LIMA` → `3101`; `PIX RECEBIDO JOAO LIMA` → segue |
| c7 | Prefixos diferentes não se comparam | Regra `PIX ENVIADO MARIA EXEMPLO` → `4104`; `PIX RECEBIDO MARIA EXEMPLO` → segue |
| c8 | Nome parecido no Inter | Regra `PIX ENVIADO CP JOAO EXEMPLO` → `4104`; `PIX ENVIADO CP JOSE EXEMPLO` → segue |
| c9 | Prefixo novo da lista | Regra `TRANSF RECEBIDA MARIA SILVA` → `3101`; `TRANSF RECEBIDA MARIO SILVA` → segue |

**Prova:** `tests/classification/test_classification_similar.py` (cálculo de referência: apêndice A1 da auditoria).

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/CLA-02.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/classification/test_classification_similar.py::test_cla02_c1_parecida_antes_ia -q`
- **c2:** `pytest tests/classification/test_classification_similar.py::test_cla02_c2_prefixo_nao_sugere -q`
- **c3:** `pytest tests/classification/test_classification_similar.py::test_cla02_c3_empate -q`
- **c4:** `pytest tests/classification/test_classification_similar.py::test_cla02_c4_nomes_diferentes -q`
- **c5:** `pytest tests/classification/test_classification_similar.py::test_cla02_c5_depois_historico -q`
- **c6:** `pytest tests/classification/test_classification_similar.py::test_cla02_c6_sobrenome_igual_nao_basta -q`
- **c7:** `pytest tests/classification/test_classification_similar.py::test_cla02_c7_prefixos_diferentes_nao_comparam -q`
- **c8:** `pytest tests/classification/test_classification_similar.py::test_cla02_c8_nome_parecido_inter -q`
- **c9:** `pytest tests/classification/test_classification_similar.py::test_cla02_c9_prefixo_novo_lista -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- **Com prefixo de transferência, não sugere**: a regra da v1.1 (comparar o resto) ligava pessoas diferentes (`JOAO EXEMPLO` × `JOSE EXEMPLO` = 0,62).
- Trigramas no estilo `pg_trgm`, calculados em Python (palavra com dois espaços antes e um depois; Jaccard) `[planejar: confirmar que não precisa da extensão no banco]`.
- Um único melhor: empate entre contas diferentes → segue.
- A camada vem **depois** do histórico: linha com histórico exato nunca chega aqui.

## 10. Ponto de corte

Segunda 06h (Corte C).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='guin409'; hx feature start CLA-02`.
2. `/planejar CLA-02` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
