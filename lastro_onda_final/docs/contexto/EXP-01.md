# EXP-01 · Exportação: planilha do Domínio: contexto para implementação

**Dono:** Thomaz · **Janela:** Dom 12h → seg 06h · **Prioridade:** must · **Módulo da ficha:** `export` · **Horas:** 10–14 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Exportação: planilha do Domínio.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 8 | Exporta: vê linhas, entradas e saídas; baixa a planilha | Saída utilizável | EXP-01, WEB-08, EXP-02 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05, NUC-06, NUC-07.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start; ENV-06 precisa de PER-01, EXP-01 e REV-02 no merge; EXP-02 precisa da EXP-01; WEB-08 testa com API falsa e só fica útil depois da EXP-01;
- **Sequência do dono (WIP=1):** LEI-02 → EXP-01 → HAR-07 → ENV-06.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `conta_bancaria.conta_contabil_id` tem FK para `conta_contabil.id`; a carga de um plano novo a remapeia pelo código ou anula ✔.
- `review.get_board` dá a conta efetiva de cada linha (aceita ou trocada) ✔; `LedgerAccountSummary.reduced_code` existe ✔.
- PyYAML já é dependência (o `ai/` usa); `openpyxl` entra pela NUC-05 ✔.
- A NUC-06 publica `ExportSummary`, `ExportReadiness` e `last_export`; a NUC-07, as rotas 501.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `registry` | `set_bank_ledger_account(db, firm_id, client_id, bank_account_id, account_code, member_id)` | Grava `conta_contabil_id` pelo código | EXP-01 |
| `export` | `check_readiness`, `generate_export`, `export_file` |  | EXP-01 |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| PUT | `/clients/{id}/bank-accounts/{account_id}/ledger-account` | `api/export_routes.py` | EXP-01 | responsável | `{account_code}` | 200 |
| GET | `/clients/{id}/exports/readiness?period=MM/AAAA` | `api/export_routes.py` | EXP-01 | responsável | — | 200 |
| POST | `/clients/{id}/exports` | `api/export_routes.py` | EXP-01 | responsável | `{period}` | 201 `ExportSummary` |
| GET | `/clients/{id}/exports?period=MM/AAAA` | `api/export_routes.py` | EXP-01 | responsável | — | 200 lista |
| GET | `/clients/{id}/exports/{export_id}/file` | `api/export_routes.py` | EXP-01 | responsável | — | 200 arquivo |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`export/{service,repository,spreadsheet}.py`; `layouts/dominio.yaml`; `api/export_routes.py` (corpo); `registry/service.py::set_bank_ledger_account` (fim do arquivo)

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| EXP-01 × CAD-10 | `registry/service.py` | Dom/seg | Funções no fim; EXP-01 → CAD-10 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### EXP-01 — Exportação: planilha do Domínio

- **Módulos:** export, api, registry (`set_bank_ledger_account`). **Requisitos:** RF-EXP-01 a 03; RF-EXP-04 (conta do banco e transitória por cliente). RF-EXP-05 é `could` e RF-EXP-06 é `won't` (fora). O "número do documento" e o "fornecedor" do RF-EXP-01 não estão no layout inicial: dependem da contadora (D-05). **Depende de:** NUC-05, NUC-06, NUC-07. **Esforço:** 10–14 h. **Dono:** marrathomaz (Thomaz). **Janela:** domingo 12h → segunda 06h.

**Layout (I-11):** `layouts/dominio.yaml` com as colunas, a ordem, o formato de cada uma e a regra do código de conta; `export/spreadsheet.py` lê o arquivo e não tem coluna fixa no código. Conteúdo inicial (Central de Atendimento Domínio, código 4707; a contadora confirma na EXP-02):

| Coluna | Conteúdo |
|---|---|
| Data | `DD/MM/AAAA` |
| Cód. Conta Débito | partidas abaixo; texto (preserva zeros) |
| Cód. Conta Crédito | partidas abaixo; texto |
| Valor | número com `number_format "0.00"`, de `Decimal(abs(cents)) / 100` (sem `float` no nosso código; provado) |
| Cód. Histórico | vazio `[definir com a contadora]` |
| Complemento Histórico | descrição como está, até 200 caracteres `[definir]`, inclusive nomes, CPF/CNPJ, agência e conta de terceiros (o contador já tem o extrato; o RF-EXP-01 pede o fornecedor) `[confirmar com a contadora: 8ª pergunta]`; **pendentes começam com `PENDENTE - `** (RF-EXP-02) |
| Inicia Lote | `1` em todas `[confirmar]` |

**Partidas:** cada conta bancária precisa de `conta_contabil_id` (gravada por `PUT …/ledger-account`; a carga de um plano novo a remapeia ou anula ✔). Saída: débito = conta da movimentação, crédito = banco. Entrada: débito = banco, crédito = conta da movimentação. Conta da movimentação = **conta efetiva de `review.get_board`** (aceita ou trocada); pendente → transitória. Código (D23): reduzido quando houver, senão a classificação.

**Prontidão:** "A revisar" (D24) = linha **sem nenhuma revisão do contador**, inclusive as "Confirmadas pelo cliente" e as que ficaram sem pergunta (teto da PER-01). Mensagens: "Faltam N movimentações para revisar em MM/AAAA."; "Indique a conta transitória deste cliente."; "Indique a conta contábil da conta bancária <apelido>." (também quando o remapeamento a anulou); "Nenhum extrato recebido em MM/AAAA."; "A conta <código> não está mais no plano. Revise a movimentação de <data> (<valor>)."; **débito igual ao crédito** (a movimentação classificada na própria conta do banco) → "A movimentação de <data> (<valor>) está na conta do próprio banco. Troque a conta." A resposta da prontidão leva também `bank_accounts: [{bank_account_id, nickname, account_code}]`: nenhuma outra rota devolve a conta contábil atual do banco.

**Gravação:** `generate_export` grava o arquivo, **`sha256`** (I-10), linhas, linhas na transitória, **total de entradas e de saídas** (RF-EXP-03; iguais à soma dos créditos e dos débitos dos extratos do mês), quem e quando. Nome `lancamentos_AAAA-MM.xlsx`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Mês pronto gera a planilha | EMP-1-01 revisado (26 com conta, 4 pendentes), banco `1101`, transitória `9999` → 201; 30 linhas na ordem do `dominio.yaml`; tarifa de −R$ 25,00: **débito = reduzido de `4101`**, crédito = reduzido de `1101`, 25,00; as 4 pendentes na transitória (reduzido de `9999`) com `PENDENTE - ` |
| c2 | Entrada inverte | `PIX RECEBIDO CLIENTE` +R$ 1.500,00 trocada para `1103` → débito = reduzido de `1101`, crédito = reduzido de `1103` |
| c3 | Código reduzido | Reduzido `0000045` para `4101` → a célula tem `0000045` (texto) |
| c4 | Faltas | 3 a revisar → 409 com a mensagem; sem transitória → falta; banco sem conta → falta; linha na conta do banco → falta |
| c5 | Totais e hash | `ExportSummary.inflow_cents` e `outflow_cents` = soma dos créditos e dos débitos do extrato; `sha256` = hash do conteúdo baixado |
| c6 | Valor sem float | O XML da planilha tem `<v>486.26</v>` para −48626 (o teste lê o XML, não o `openpyxl`) |
| c7 | Layout fora do código | Trocar a ordem de duas colunas no `dominio.yaml` de teste → a planilha segue a nova ordem |
| c8 | Baixar | `GET …/file` → `lancamentos_2026-10.xlsx`, mesmo conteúdo |
| c9 | P-09 e isolamento | `contador_b` → 404; `chefe_1` → 403; ESC-2 não vê |
| c10 | Conta do banco | `PUT …/ledger-account` `{1101}` → 200; grupo → 422; fora do plano → 422 |

**Prova:** `tests/export/test_export_spreadsheet.py`. **Registrar em `SECURITY.md`:** a planilha leva a descrição com nomes, CPF/CNPJ, agência e conta de contraparte (necessário ao lançamento, a confirmar com a contadora).

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/EXP-01.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c1_mes_pronto_gera_planilha -q`
- **c2:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c2_entrada_inverte -q`
- **c3:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c3_codigo_reduzido -q`
- **c4:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c4_faltas -q`
- **c5:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c5_totais_hash -q`
- **c6:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c6_valor_sem_float -q`
- **c7:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c7_layout_fora_codigo -q`
- **c8:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c8_baixar -q`
- **c9:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c9_p_09_isolamento -q`
- **c10:** `pytest tests/export/test_export_spreadsheet.py::test_exp01_c10_conta_banco -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Valor por `Decimal(abs(cents)) / 100`, **nunca `float`**; o teste lê o XML (`<v>486.26</v>`).
- "A revisar" = sem nenhuma revisão do contador (inclusive "Confirmadas pelo cliente" e as linhas do teto): bloqueia (D24).
- Débito igual ao crédito (linha classificada na conta do próprio banco) é falta de prontidão.
- A descrição vai como está, com nomes, CPF/CNPJ, agência e conta de terceiros: registrar no `SECURITY.md`; a contadora confirma (8ª pergunta).
- Colunas só no `layouts/dominio.yaml` (I-11); `sha256` do arquivo (I-10).
- Funções novas no **fim** de `registry/service.py` (a CAD-10 também acrescenta lá na segunda).
- "Número do documento" e "fornecedor" do RF-EXP-01 não estão no layout inicial: dependem da contadora.

## 10. Ponto de corte

Segunda 06h (Corte C). Se atrasar, a HAR-07 monta a demo sem exportação e a exportação é mostrada pelo `/docs`.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='marrathomaz'; hx feature start EXP-01`.
2. `/planejar EXP-01` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
