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
| `check_readiness(db, firm_id, client_id, month) -> ExportReadiness` | Avalia se o mês está pronto: extrato recebido, zero movimentações sem revisão (`to_review`, D24), transitória configurada, conta contábil em cada banco com extrato no mês (D1), todas as contas revisadas ainda presentes no plano atual e nenhuma linha na conta do próprio banco. Devolve todas as contas do cliente em `bank_accounts` |
| `generate_export(db, firm_id, client_id, month, member_id, now, *, layout_path=None) -> ExportSummary` | Trava o cliente (`registry.lock_client`), revalida prontidão (`ExportNotReadyError` se faltas), gera `.xlsx` dirigido por `layouts/dominio.yaml` (ou `layout_path`), calcula `inflow_cents`/`outflow_cents` inteiros e `sha256`, grava em `exportacao` (`lancamentos_AAAA-MM.xlsx`), faz `commit` e retorna `ExportSummary` |
| `list_exports(db, firm_id, client_id, month) -> list[ExportSummary]` | Lista exportações do mês da mais recente para a mais antiga, com `defer(conteudo)` |
| `last_export(db, firm_id, client_id, month) -> ExportSummary \| None` | Devolve a exportação de maior `gerada_em` do mês (dia 1), sem carregar o arquivo, ou `None` |
| `export_file(db, firm_id, client_id, export_id) -> ExportFile \| None` | Devolve o conteúdo imutável da exportação filtrada por escritório e cliente, ou `None` |

## Layout (`layouts/dominio.yaml` e `export/spreadsheet.py`)

- `layouts/dominio.yaml` (marcado `PROVISORIO`, D-05, I-11) define nome da aba, regra `reduced_or_classification` (D23), prefixo `PENDENTE - ` (RF-EXP-02) e a lista ordenada de colunas (`Data`, `Cód. Conta Débito`, `Cód. Conta Crédito`, `Valor`, `Cód. Histórico`, `Complemento Histórico`, `Inicia Lote`).
- `export/spreadsheet.py` não fixa colunas no código. Valores monetários são calculados com `Decimal(abs(amount_cents)) / Decimal(100)` e gravados como número (`t="n"`, `number_format="0.00"`) sem conversão por `float`. Códigos de conta saem como texto (`number_format="@"`), preservando zeros à esquerda.

## Rotas (`api/export_routes.py`, sob `/api/v1`, P-09 via `AuthorizedClient`)

| Método e rota | Sucesso | Erros principais |
|---|---|---|
| `PUT /clients/{client_id}/bank-accounts/{account_id}/ledger-account` | `200` `{"account_code", "account_name"}` | `401`, `403`, `404`, `422` (`InvalidRuleAccountError`) |
| `GET /clients/{client_id}/exports/readiness?period=MM/AAAA` | `200` `ExportReadinessResponse` | `401`, `403`, `404`, `422` (`INVALID_PERIOD_MESSAGE`) |
| `POST /clients/{client_id}/exports` `{"period": "MM/AAAA"}` | `201` `ExportSummaryResponse` (`month` em `"MM/AAAA"`) | `401`, `403`, `404`, `409` (`ExportNotReadyError`), `422` |
| `GET /clients/{client_id}/exports?period=MM/AAAA` | `200` `list[ExportSummaryResponse]` | `401`, `403`, `404`, `422` |
| `GET /clients/{client_id}/exports/{export_id}/file` | `200` bytes `.xlsx`, `Content-Disposition: attachment; filename="lancamentos_AAAA-MM.xlsx"` | `401`, `403`, `404` (`ExportNotFoundError`, corpo único P-01) |

## Dependências

- `export → access` (`access.service.member_names`)
- `export → review` (`review.service.get_board`)
- `export → uploads` (`uploads.service.list_transactions`, `uploads.service.month_period`)
- `export → registry` (`registry.service.classification_context`, `registry.service.bank_account_ledger_codes`, `registry.service.lock_client`)
- `export → core` (`core.money.format_brl`)
