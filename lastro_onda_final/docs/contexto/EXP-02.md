# EXP-02 · Layout final do Domínio: CSV — contexto da refatoração

**Dono:** quem implementar (vai em `responsavel` da ficha) · **Janela:** segunda 07/12, merge até 20h (entrega 23h59) · **Prioridade:** should · **Módulo:** `export` · **Esforço:** 3–4 h (o código já foi escrito e testado num clone; o trabalho é revisar, aplicar, separar os commits e verificar) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`. Ele **substitui** a versão de reserva (`lastro_onda_final/reserva/docs/contexto/EXP-02.md`), escrita antes da resposta da contadora.

---

## 0. Resumo

A EXP-01 gera uma planilha `.xlsx` com o layout **provisório** do Domínio (D-05). A contadora respondeu em 07/12 e mandou o **leiaute de importação 214 "Excel (3.1)"** que o escritório dela usa. O formato real é **texto separado por `;`**, sem linha de título, com 6 colunas e conta pelo código reduzido. Esta ficha troca o formato padrão da exportação para esse CSV, sem apagar o gerador `.xlsx`, sem migração de banco e sem mudança de tela.

Tudo o que é configurável fica no `layouts/dominio.yaml` (I-11). Se a importação de teste da contadora apontar um palpite errado (codificação ou zeros do reduzido), a correção é uma linha no YAML, sem PR de código.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 8 | Exporta: vê linhas, entradas e saídas; baixa o arquivo | Saída utilizável **no formato que o Domínio importa** | EXP-01, WEB-08, **EXP-02** |

Frase para a banca: "o arquivo segue o leiaute de importação 214 que a contadora usa no Domínio dela". É verdadeira mesmo sem a importação real; se a contadora importar o CSV de teste antes da banca, diga que foi importado.

## 2. Fontes (o que a contadora disse)

| Fonte | Conteúdo relevante |
|---|---|
| Leiaute 214 (`conjunto_de_dados_leiaute_de_import_excel.xml`) | `tipo_arquivo T` (texto); `separador_campos ;`; `separador_decimal ,`; sem delimitador de texto. Campos por posição: 1 Data (`DD/MM/AAAA`), 2 Cód. Conta Débito ("Código **Reduzido** da Conta", numérico), 3 Cód. Conta Crédito (idem), 4 Valor (2 casas, **sem separador de milhar**), 5 Cód. Histórico (opcional), 6 Complemento, 7 Indicador de início de lote, 8 Filial, 9 e 10 Centro de custo (opcionais). Com débito **e** crédito preenchidos, vale a definição "Um para Um" (lote por linha, indicador desnecessário). O valor passa por uma manipulação `SN` (leitura nossa: tira o sinal). |
| Resposta 1 | "Eu uso Excel em csv"; colunas: Data, Conta débito, Conta crédito, Valor sem separador de milhar, Hist padrão, Descrição completa **em maiúsculo**. |
| Resposta 2 (histórico) | O código puxa um texto cadastrado (ex.: 78 → "REFERENTE"); **vazio é aceito**; o código só funciona se estiver cadastrado nos parâmetros da empresa no Domínio. |
| Resposta 3 (título) | "Já é o lançamento, **não aceita cabeçalho**, dá erro se tiver." |
| `MOTOR_CONCILIACAO_BANCARIA.md` (processo dela) | Não traz o layout exato. Confirma: valor positivo com a direção dada pelas contas; uso do código reduzido; o que não foi identificado também vai no arquivo (para nós, transitória com `PENDENTE - `). |

## 3. Antes (o que a EXP-01 entregou, `developer` em `f1f21fa`)

- `layouts/dominio.yaml`: `status: PROVISORIO`; 7 colunas (Data, Cód. Conta Débito, Cód. Conta Crédito, Valor, Cód. Histórico, Complemento Histórico, **Inicia Lote = 1**); complemento cortado em 200 caracteres; `account_code_rule: reduced_or_classification`.
- `export/spreadsheet.py`: só `.xlsx` (openpyxl), **com linha de título**; valor numérico `486.26` escrito sem `float`; códigos como texto (`@`).
- `export/service.py`: `generate_export` chama `render_spreadsheet`; nome `lancamentos_AAAA-MM.xlsx`; **D23**: sem reduzido, usa a classificação.
- `api/export_routes.py`: download sempre `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.
- `exportacao.formato`: CHECK aceita só `planilha_dominio` e `txt_dominio`; a EXP-01 grava `planilha_dominio`.
- Tela (WEB-08, `ExportPage.tsx`): baixa como blob e usa `item.filename` vindo da API.

## 4. Depois (decisões, registradas como §19 do `DECISIONS.md` no diff)

| ID | Decisão | Origem |
|---|---|---|
| E1 | CSV: `;`, vírgula decimal, sem milhar, sem aspas, CRLF; `.xlsx` continua disponível por `file_type` | Leiaute 214 + contadora |
| E2 | **Sem linha de título** | Contadora (dá erro) |
| E3 | 6 colunas; sai "Inicia Lote" | Leiaute 214 (posições 1–6) + contadora |
| E4 | Cód. Histórico vazio | Contadora (vazio aceito) |
| E5 | Complemento em maiúsculo, sem corte; `;` e quebras de linha viram espaço | Contadora + leiaute sem delimitador |
| E6 | Só código reduzido; conta sem reduzido vira falta na prontidão (**revisa a D23**) | Leiaute 214 |
| E7 | Reduzido como gravado (7 dígitos) | **A confirmar** na importação de teste |
| E8 | cp1252; caractere fora vira `?`; download `text/csv; charset=windows-1252` | **Palpite** (Excel BR / Windows), a confirmar |
| E9 | Sem migração: `formato` segue `planilha_dominio`; arquivo `.csv` | Evitar migração na véspera |
| E10 | Exceção de procedimento: ficha e `progress` criados à mão na branch, sem `hx feature start` (seção 12) | Sem tempo para PR aprovado antes de começar |

## 5. O que muda, arquivo por arquivo (é o conteúdo do diff)

| Arquivo | Mudança |
|---|---|
| `layouts/dominio.yaml` | `status: LEIAUTE_214_A_CONFIRMAR_NA_IMPORTACAO` (na revisão do PR #211 saiu `CONFIRMADO_PELA_CONTADORA`, porque E7 e E8 seguem abertos); `file_type: csv`, `delimiter: ";"`, `decimal_separator: ","`, `encoding: cp1252`, `header: false`, `uppercase: true`, `account_code_rule: reduced_only`; 6 colunas; sem `max_length`, sem `number_format`, sem "Inicia Lote". |
| `src/lastro/export/spreadsheet.py` | `SpreadsheetLayout` ganha `file_type`, `delimiter`, `decimal_separator`, `encoding`, `header`, `uppercase` (defaults = comportamento antigo, então um YAML antigo continua gerando `.xlsx` igual) e a propriedade `extension`; `load_layout` lê as chaves novas; `resolve_account_code` aceita `reduced_only` (sem reduzido → `ValueError`, que a prontidão impede de acontecer); `_cell_value` aplica maiúsculo; novas `render_csv` (módulo `csv`, `QUOTE_NONE`, CRLF, `Decimal` formatado com o separador do layout, `encode(..., errors="replace")`) e `render` (escolhe por `file_type`). |
| `src/lastro/export/service.py` | `_evaluate_month` recebe `layout_path` e, se a regra for `reduced_only`, junta as contas usadas no mês (movimentação, transitória das pendentes e conta do banco) sem reduzido e acrescenta uma falta por conta: "A conta X não tem código reduzido. O Domínio importa só pelo reduzido."; `generate_export` passa o `layout_path`, chama `spreadsheet.render` e monta o nome com `layout.extension`. |
| `src/lastro/api/export_routes.py` | `_CSV_MEDIA_TYPE = "text/csv; charset=windows-1252"` (sem charset explícito o Starlette acrescenta `utf-8`, o que seria falso); o download escolhe o tipo pela extensão do `filename`; a resposta 200 declara `text/csv` no OpenAPI. |
| `docs/api/openapi.json`, `web/src/api/schema.d.ts` | **Gerados** pelo `pnpm run gerar:api` (uma entrada `text/csv` a mais). Nunca editar à mão. |
| `tests/export/test_export_dominio_layout.py` (novo) | c1, c2, c3 da ficha. |
| `tests/export/test_export_spreadsheet.py` | R16 da EXP-01 (seção 7). |
| `docs/decisoes/DECISIONS.md` | Nova §19 (E1–E10 e a tabela R16). |

## 6. Partes já implementadas que são afetadas

| Parte | Afeta? | Detalhe |
|---|---|---|
| **EXP-01** (gerador, serviço, rota, testes) | **Sim** | É a ficha alterada. Comportamento novo: CSV por padrão, prontidão exige reduzido. Seis testes mudam (seção 7). c4, c5, c9, c10 e o teste da transitória fora do plano **não mudam e continuam verdes**. |
| **WEB-08** (`ExportPage.tsx`, `copy/export.json`) | **Não** | O download usa `parseAs: "blob"` e `item.filename` da API, então baixa `lancamentos_AAAA-MM.csv` sem mudança. Nenhum teste de tela depende do texto "planilha" nem do tipo de arquivo (224/224 verdes com o diff). |
| **Copy** ("Gerar planilha do mês", "Planilha gerada…") | **Opcional** | Continua correto (o CSV abre no Excel). Trocar por "Gerar arquivo do Domínio" exige mexer em `web/src/copy/export.json` **e** na seção Exportação do `docs/design/microcopy.md`. **Fora do diff**; só se o time quiser. |
| **OpenAPI / cliente gerado** | **Sim, gerado** | `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` compara os gerados com a versão commitada: os dois arquivos regerados precisam entrar no commit. |
| **Banco / migrações** | **Não** | Sem migração (E9). |
| **Registry / plano TXT (CAD-02, CAD-05)** | **Não** (só leitura) | O TXT já exige reduzido de 7 dígitos; a falta nova aparece só para conta gravada sem reduzido por outro caminho. |
| **Review / Questions / IA** | **Não** | O diff não toca esses módulos. |
| **Demo (HAR-07, roteiro)** | **Texto** | Onde o roteiro disser "baixa a planilha", vale "baixa o arquivo de importação do Domínio (CSV)". Se a demo abrir o arquivo no Excel, ele abre (separador `;` é o padrão do Excel BR). |
| **Ficha de reserva** | **Sim** | `lastro_onda_final/reserva/features/EXP-02.json` e `lastro_onda_final/reserva/docs/contexto/EXP-02.md` ficam obsoletos: remover no mesmo PR para não haver duas versões. |
| **Harness (`tools/harness.py`)** | **Não** | O código do `hx` não muda. O que se contorna é o procedimento: a ficha nasce na branch, em `in_progress`, em vez de chegar mergeada antes do `hx feature start` (seção 12). |

## 7. Testes de outra ficha a atualizar (R16)

Todos em `tests/export/test_export_spreadsheet.py` (dona: EXP-01, `marrathomaz`). Entram no **commit de testes** da EXP-02, listados no `plan.md`, revisão do dono da EXP-01 ou do integrador:

| Teste | Mudança | Motivo |
|---|---|---|
| auxiliares | `EXPECTED_HEADERS` → `EXPECTED_COLUMNS = 6` e `CSV_ENCODING`; `EXPECTED_FILENAME` → `.csv`; `_load_sheet_rows` → `_load_rows` (decodifica cp1252, exige CRLF e 6 campos) e `_money`; saem `openpyxl`, `zipfile`, `ElementTree`, `io` | O arquivo é CSV |
| `test_exp01_c1_mes_pronto_gera_planilha` | sem título; 6 colunas; histórico vazio; complemento em maiúsculo; valor `44,17`; pendente = `PENDENTE - ` + descrição em maiúsculo | E2, E3, E5 |
| `test_exp01_c2_entrada_inverte` | lê o CSV | E1 |
| `test_exp01_c3_codigo_reduzido` | mantém `0000045`; a parte "sem reduzido usa a classificação" **sai** e vira o c3 da EXP-02 | E6, E7 |
| `test_exp01_c6_valor_sem_float` | confere o texto `486,26` e duas casas em toda linha, em vez do XML | E1 |
| `test_exp01_c7_layout_fora_codigo` | confere a troca de colunas no CSV (não há título para conferir) | E2 |
| `test_exp01_c8_baixar` | nome `.csv`; `content-type == "text/csv; charset=windows-1252"` | E1, E8 |

**A ficha `features/EXP-01.json` não muda** (os critérios dela descrevem o comportamento da época; a mudança fica registrada no `DECISIONS.md` §19). Se o revisor preferir atualizar o texto dos exemplos c3, c6 e c8 da EXP-01, é edição de texto, nunca de `estado`/`evidencia` (só pelo `hx`).

## 8. Critérios → testes

Comandos de `features/EXP-02.json` (nomes únicos, R21):

- **c1:** `pytest tests/export/test_export_dominio_layout.py::test_exp02_c1_arquivo_gerado_segue_layout_confirmado_pela -q`
- **c2:** `pytest tests/export/test_export_dominio_layout.py::test_exp02_c2_csv_maiusculo_acentos_e_separador -q`
- **c3:** `pytest tests/export/test_export_dominio_layout.py::test_exp02_c3_conta_sem_reduzido_bloqueia_exportacao -q`

## 9. Provas já feitas (clone da `developer` em `f1f21fa`, 07/12)

- `git apply --check` limpo sobre `f1f21fa`.
- `tests/export`: **14 passed** (11 da EXP-01 ajustados + 3 da EXP-02).
- Front: `tsc` sem erro; `vitest` **224 passed**.
- `ruff check` limpo nos arquivos tocados.
- `hx state` aceita a ficha; `tests/harness` igual com e sem a ficha.
- Suíte completa: 936 passed; as 5 falhas eram do ambiente da prova (Postgres 16 em vez de 18, Node 22, `fsync` do servidor, fuso do servidor), nenhuma no código tocado. **No CI e no `hx verify` (contêiner oficial) precisam sair verdes.**

## 10. Armadilhas

- **Não editar os gerados à mão**: rodar `pnpm run gerar:api` em `web/` e commitar os dois arquivos.
- **Não criar migração** para `csv_dominio`: E9.
- **Ordem de commits (regra 3):** um commit só de testes (os 3 novos + os R16) **antes** do commit de código. Nesse commit os testes falham; é esperado.
- **Não rode `hx feature start`** (nem com `--sem-branch`): a ficha já nasce `in_progress`, e o `start` recusaria uma ficha que não está `not_started`. Ver seção 12.
- **cp1252 e zeros do reduzido são palpites** (E7, E8): não "corrigir" no código; quem decide é a importação de teste da contadora, e a correção é no YAML.
- **Dados reais**: nenhum. O CSV de teste para a contadora tem códigos fictícios; ela troca pelos reduzidos de uma empresa de teste.

## 11. Ponto de corte

Merge até 20h de segunda. Se atrasar, o corte é a falta de reduzido (E6/c3): volta `account_code_rule: reduced_or_classification` no YAML e o c3 da EXP-02 sai da ficha. O CSV sem título (c1, c2) é o que vale para a banca.

## 12. Ordem de trabalho (exceção aprovada: ficha criada à mão, sem `hx feature start`)

**Exceção (Caio, 07/12, véspera da banca):** o `hx feature start` exige que a ficha já esteja na `developer`, o que pede PR aprovado e mergeado antes de começar, e não há tempo. A ficha `features/EXP-02.json` e o `progress/EXP-02.md` são **criados à mão, dentro da própria branch** da feature, e a feature é implementada nessa mesma branch. O `hx feature verify`, o `hx verify` e o CI continuam valendo, sem alteração do harness.

Regras desta exceção:

- **O código do harness (`tools/harness.py`) não muda.** A regra que se contorna é o *procedimento* (ficha mergeada antes do `start`), não o validador. O `hx state`, o `hx check-clean` e o `hx feature verify` seguem aceitando a ficha como as outras.
- A ficha nasce **`in_progress`**, com `responsavel` preenchido com um handle de `gitpages/src/data/equipe.ts` (`caio-nascime`), que é o estado em que o `start` a deixaria. Ela é **a única ficha que muda de estado à mão**; depois disso, `passing` e `evidencia` só pelo `hx feature verify` (nunca à mão).
- O `progress/EXP-02.md` sai do template `docs/templates/progress.md` (marcadores `{{ID}}`, `{{TITULO}}`, `{{RESPONSAVEL}}`, `{{BRANCH}}`, `{{DATA}}`).
- A exceção entra no `DECISIONS.md` (§19, linha E10) e no corpo do PR, para o revisor saber que a ficha chegou junto com o código.
- Vale só para a EXP-02. Não vira regra geral nem muda o `LEIA-ME`.

Ordem:

1. `git fetch origin`; branch nova `feat/EXP-02-layout-final-do-dominio-csv` a partir de `origin/developer` (`git switch -c ... origin/developer`). Nenhuma `feat/EXP-02-*` pode existir no `origin`.
2. Criar `features/EXP-02.json` (já `in_progress`), `progress/EXP-02.md` (do template) e este contexto; remover as versões de reserva; atualizar as duas menções à EXP-02 no `LEIA-ME.md` e no `README.md` da onda final. `hx state` deve listar `EXP-02 in_progress`. `hx check-clean` sem achados. Commit `chore(EXP-02): ficha criada na branch e contexto do layout final`.
3. Avaliar o plano e obter a aprovação humana (`/planejar EXP-02` ou equivalente).
4. Commit **só de testes** (os 3 novos + os R16).
5. Commit de código (resto do diff + gerados + `DECISIONS.md`).
6. `ruff check .`, `pytest tests/export -q`, `hx verify`, `hx feature verify EXP-02` (árvore limpa; grava `passing` e `evidencia`). Commit `chore(EXP-02): evidência da verificação` com a ficha e o `progress`.
7. PR para `developer` com a nota de 3 linhas, a lista R16 e a exceção do item acima.
