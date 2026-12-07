# Módulo `export`

Exportação do mês de um cliente para o Domínio (`EXP-01`, `I-10`, `I-11`). Tabela (migração `0010`, NUC-05), com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `exportacao` (`ExportRecord`): o arquivo gerado (`conteudo`), o `sha256`, o formato, as linhas (e quantas na transitória), as entradas e saídas em centavos, quem gerou e quando. A fotografia é imutável (I-10).

Contratos em versão 0, publicados pela NUC-06 e ampliados pela EXP-01 (plano da onda final, seção 6). Mudou algo? Issue `contrato:` antes, avisando WEB-08, HAR-07, ENV-06 e EXP-02.

## Contratos (`export/contracts.py`)

| Contrato | Campos / semântica |
|---|---|
| `ExportSummary` | `export_id`, `month` (`date`, dia 1), `format` (`planilha_dominio` ou `txt_dominio`), `filename`, `lines`, `transitory_lines`, `inflow_cents`, `outflow_cents`, `sha256`, `generated_at`, `generated_by_name` |
| `ExportReadiness` | `ready`, `to_review` (`int`), `missing` (`tuple[str, ...]`), `bank_accounts` (`tuple[BankAccountLedger, ...]`) |
| `BankAccountLedger` | `account_id`, `nickname`, `ledger_code` (código contábil atual no plano, ou `None`) |
| `ExportFile` | `filename`, `content` (`bytes`), `sha256` |
| `ExportNotReadyError` | `missing` (`tuple[str, ...]`), `message` (`" ".join(missing)`): mês bloqueado para exportação (`409` na API) |
| `ExportNotFoundError` | exportação ausente, malformada ou de outro cliente/escritório (`404` com corpo único, P-01) |

## Serviço (`export/service.py`)

| Função | O que faz |
|---|---|
| `check_readiness(db, firm_id, client_id, month, *, layout_path=None) -> ExportReadiness` | Avalia se o mês está pronto: extrato recebido, zero movimentações sem revisão (`to_review`, D24), transitória configurada, conta contábil em cada banco com extrato no mês (D1), todas as contas revisadas ainda presentes no plano atual, nenhuma linha na conta do próprio banco e, com `account_code_rule: reduced_only` (EXP-02, E6), código reduzido em toda conta usada no mês (movimentação, transitória das pendentes e conta do banco): uma falta "A conta X não tem código reduzido. O Domínio importa só pelo reduzido. Carregue de novo o plano de contas com o código reduzido dessa conta." por conta. Devolve todas as contas do cliente em `bank_accounts` |
| `generate_export(db, firm_id, client_id, month, member_id, now, *, layout_path=None) -> ExportSummary` | Trava o cliente (`registry.lock_client`), revalida prontidão (`ExportNotReadyError` se faltas), gera o arquivo no formato do `file_type` de `layouts/dominio.yaml` (ou `layout_path`): CSV por padrão (EXP-02), `.xlsx` se o layout pedir; calcula `inflow_cents`/`outflow_cents` inteiros e `sha256`, grava em `exportacao` (`lancamentos_AAAA-MM.csv`; `formato` segue `planilha_dominio`, E9), faz `commit` e retorna `ExportSummary` |
| `list_exports(db, firm_id, client_id, month) -> list[ExportSummary]` | Lista exportações do mês da mais recente para a mais antiga, com `defer(conteudo)` |
| `last_export(db, firm_id, client_id, month) -> ExportSummary \| None` | Devolve a exportação de maior `gerada_em` do mês (dia 1), sem carregar o arquivo, ou `None` |
| `export_file(db, firm_id, client_id, export_id) -> ExportFile \| None` | Devolve o conteúdo imutável da exportação filtrada por escritório e cliente, ou `None` |

## Layout (`layouts/dominio.yaml` e `export/spreadsheet.py`)

- `layouts/dominio.yaml` (`LEIAUTE_214_A_CONFIRMAR_NA_IMPORTACAO`: leiaute 214 do Domínio, com E7 e E8 a confirmar na importação de teste; EXP-02 e `DECISIONS.md` §19, I-11) define `file_type: csv`, separador `;`, vírgula decimal, `encoding: cp1252` (palpite E8, a confirmar), `header: false` (o Domínio recusa linha de título), `uppercase: true`, regra `reduced_only` (E6, revisa a D23), prefixo `PENDENTE - ` (RF-EXP-02) e as 6 colunas em ordem (`Data`, `Cód. Conta Débito`, `Cód. Conta Crédito`, `Valor`, `Cód. Histórico` vazio, `Complemento Histórico`).
- `export/spreadsheet.py` não fixa colunas no código. Valores monetários são calculados com `Decimal(abs(amount_cents)) / Decimal(100)`, sem `float`. `render` escolhe pelo `file_type`: `render_csv` escreve sem aspas (`QUOTE_NONE`), CRLF, valor com duas casas e o separador decimal do layout, troca `;` e quebras de linha do complemento por espaço e codifica com `errors="replace"`; `render_spreadsheet` (`.xlsx`) grava o valor como número (`t="n"`) e os códigos como texto. Os defaults de `SpreadsheetLayout` reproduzem o `.xlsx` da EXP-01 para um YAML sem as chaves novas.

## Rotas (`api/export_routes.py`, sob `/api/v1`, P-09 via `AuthorizedClient`)

| Método e rota | Sucesso | Erros principais |
|---|---|---|
| `PUT /clients/{client_id}/bank-accounts/{account_id}/ledger-account` | `200` `{"account_code", "account_name"}` | `401`, `403`, `404`, `422` (`InvalidRuleAccountError`) |
| `GET /clients/{client_id}/exports/readiness?period=MM/AAAA` | `200` `ExportReadinessResponse` | `401`, `403`, `404`, `422` (`INVALID_PERIOD_MESSAGE`) |
| `POST /clients/{client_id}/exports` `{"period": "MM/AAAA"}` | `201` `ExportSummaryResponse` (`month` em `"MM/AAAA"`) | `401`, `403`, `404`, `409` (`ExportNotReadyError`), `422` |
| `GET /clients/{client_id}/exports?period=MM/AAAA` | `200` `list[ExportSummaryResponse]` | `401`, `403`, `404`, `422` |
| `GET /clients/{client_id}/exports/{export_id}/file` | `200` bytes do arquivo; `.csv` com `text/csv; charset=windows-1252` (`.xlsx` com o tipo do Excel), `Content-Disposition: attachment; filename="lancamentos_AAAA-MM.csv"` | `401`, `403`, `404` (`ExportNotFoundError`, corpo único P-01) |

## Dependências

- `export → access` (`access.service.member_names`)
- `export → review` (`review.service.get_board`)
- `export → uploads` (`uploads.service.list_transactions`, `uploads.service.month_period`)
- `export → registry` (`registry.service.classification_context`, `registry.service.bank_account_ledger_codes`, `registry.service.lock_client`)
- `export → core` (`core.money.format_brl`)
