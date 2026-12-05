# CLA-04 · Sócio, transferência, maquininha e regra por operação: contexto para implementação

**Dono:** Júlia · **Janela:** Dom 18h → seg 18h · **Prioridade:** should · **Módulo da ficha:** `classification` · **Horas:** 9–14 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Sócio, transferência, maquininha e regra por operação.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 5 | Classificação: regras, sócio, transferência, histórico, parecidas, IA (sócio, transferência e maquininha **se a CLA-04 entrar**) | Cascata; a IA só vê texto anonimizado e nunca a transitória | CLA-02, CLA-03, CLA-04, IA-07 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06.
- **Sequência do dono (WIP=1):** ENV-05 → LEI-03 → CLA-04 → (EXP-02).

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- A palavra-chave da CLA-01 marca 13 linhas nas fixtures, inclusive `VENDA CARTAO LOTE nn` como outra coisa ✔.
- Sócios sintéticos ficam iguais depois da normalização; as contas são por direção, não por sócio ✔.
- As camadas `partner.py`, `own_transfer.py` e `operation.py` vêm da NUC-06, devolvendo `{}`; `partner_accounts` e `client_name` no `LayerContext`.

## 5. Arquivos que esta ficha edita (R11)

`classification/layers/{partner,own_transfer,operation}.py`, `classification/rules.py` (maquininha)

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### CLA-04 — Sócio, transferência, maquininha e regra por operação

- **Módulo:** classification. **Requisitos:** RF-CLA-02c, RF-MAQ-01, RF-CLA-02a, RF-CLA-02b (restrito, D-R). **Depende de:** NUC-06. **Esforço:** 9–14 h. **Dono:** camposs04 (Júlia). **Janela:** domingo 18h → segunda 18h (merge até 20h). **Prioridade:** should.

**Regras** (descrição original, só no servidor; cada camada só age com a conta configurada, por isso os testes atuais não mudam):
1. **Maquininha (palavra-chave, entrada):** palavras inteiras `CIELO`, `STONE`, `GETNET`, `REDE`, `PAGBANK`, `PAGSEGURO`, `MERCADOPAGO` / `MERCADO PAGO`, `SUMUP`, `SAFRAPAY` (RF-MAQ-01). **Sem** `VENDA CARTAO` e `ANTECIPACAO` (casariam `VENDA CARTAO LOTE nn` das fixtures e quebrariam o teste da CLA-01). Precedência: IOF → imposto → maquininha → aplicação → tarifa `[planejar]`. Sem conta → `missing_rule_kind` `maquininha`.
2. **Sócio:** o nome normalizado de um sócio ativo aparece na descrição normalizada **por palavras inteiras**; o **prefixo truncado** (Santander corta em 25 caracteres) só vale quando o trecho **termina no fim da descrição** e tem ao menos duas palavras completas. Entrada → conta de entrada; saída → conta de saída; sem a conta da direção → segue. (Nas fixtures, os sócios "SOCIO TESTE 01/02" ficam iguais depois da normalização; como as contas são por direção e não por sócio, o resultado não muda.)
3. **Transferência própria (por texto, D-R):** `TRANSFERENCIA ENTRE CONTAS`, ou o nome do próprio cliente como contraparte. `TRANSF VALOR P/ CONTA DIF TITULAR` não é própria. Conta: regra `transferencia`.
4. **Regra por operação:** `PIX RECEBIDO`, `PIX RECEBIDA`, `TED RECEBIDA` em entrada, não sócio nem transferência → regra `receita`, média; depois do histórico e das parecidas.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Maquininha | Regra `1104`; `PIX RECEBIDO CIELO` +R$ 300,00 → `1104`, `regra`, alta; como saída → não; `VENDA CARTAO LOTE 46` → não é maquininha; teste da CLA-01 com 13 marcadas continua com 13 |
| c2 | Sócio com truncamento no fim | Sócio "SOCIO TESTE DA SILVA OLIVEIRA"; `2301`/`4104`; `PIX RECEBIDO SOCIO TESTE DA SILVA OLIV` (fim da descrição) → `2301`; `PIX ENVIADO SOCIO TESTE DA SILVA OLIVEIRA` → `4104` |
| c3 | Nome parecido não é sócio | Sócio "ANA TESTE"; `PIX RECEBIDO ANA TESTEMUNHA LTDA` → não |
| c4 | Transferência própria | Cliente "CLIENTE SINTETICO 1"; regra `1199`; `Pix enviado: "Cp :00000000-CLIENTE SINTETICO 1"` → `1199`; `TRANSFERENCIA ENTRE CONTAS` → `1199`; `TRANSF VALOR P/ CONTA DIF TITULAR` → não |
| c5 | PIX de terceiro | Regra `receita` `3101`; `PIX RECEBIDO NOME FICTICIO` +R$ 200,00 → `3101`, `regra`, média; não vai à IA |
| c6 | Histórico ganha | Histórico do mesmo padrão → `1103`, `historico` |
| c7 | Sem conta, segue | Sem `receita` → vai à IA |
| c8 | Ordem | Uma linha de cada caso → origem de cada camada (seção 4.2) |
| c9 | Testes atuais | `tests/classification`, `tests/review`, `tests/api` verdes sem edição |

**Prova:** `tests/classification/test_classification_partner_transfer_machine.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/CLA-04.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c1_maquininha -q`
- **c2:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c2_socio_truncamento_fim -q`
- **c3:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c3_nome_parecido_nao_socio -q`
- **c4:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c4_transferencia_propria -q`
- **c5:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c5_pix_terceiro -q`
- **c6:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c6_historico_ganha -q`
- **c7:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c7_sem_conta_segue -q`
- **c8:** `pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c8_ordem -q`
- **c9:** `pytest tests/classification -q`
- **c9:** `pytest tests/review -q`
- **c9:** `pytest tests/api -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Maquininha só com adquirentes (RF-MAQ-01); `VENDA CARTAO` e `ANTECIPACAO` quebrariam o teste da CLA-01.
- Truncamento do nome do sócio só vale no **fim** da descrição e com ao menos duas palavras inteiras.
- Transferência própria por texto (D-R); `TRANSF VALOR P/ CONTA DIF TITULAR` não é própria.
- Regra por operação vem depois do histórico e das parecidas.
- Cada camada só age com a conta configurada: sem conta, os testes atuais não mudam.

## 10. Ponto de corte

Segunda 18h; merge até 20h. É a `should` que mais pesa na demo: se cair, o roteiro da HAR-07 diz "sem sócio, transferência e maquininha".

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='camposs04'; hx feature start CLA-04`.
2. `/planejar CLA-04` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
