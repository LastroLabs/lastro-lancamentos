# Módulo `export`

Exportação do mês de um cliente para o Domínio. Tabela (migração `0010`, NUC-05), com RLS
forçada e chave `(escritorio_id, cliente_id, id)`:

- `exportacao` (`ExportRecord`): o arquivo gerado (`conteudo`), o `sha256`, o formato, as
  linhas (e quantas na transitória), as entradas e saídas em centavos, quem gerou e quando.
  A fotografia é imutável (I-10).

Contratos em versão 0, publicados pela NUC-06 (plano da onda final, seção 6). Mudou algo?
Issue `contrato:` antes, avisando EXP-01, WEB-08 e ENV-06.

## Contratos (`export/contracts.py`)

| Contrato | Campos |
|---|---|
| `ExportSummary` | `export_id`, `month`, `format` (`planilha_dominio` ou `txt_dominio`), `filename`, `lines`, `transitory_lines`, `inflow_cents`, `outflow_cents`, `sha256`, `generated_at`, `generated_by_name` |
| `ExportReadiness` | `ready`, `to_review` (`int`), `missing` (`tuple[str, ...]`), `bank_accounts` |
| `BankAccountLedger` | `account_id`, `nickname`, `ledger_code` (código contábil atual, ou `None`) |

## Serviço (`export/service.py`)

| Função | Situação | Quem implementa |
|---|---|---|
| `last_export(db, firm_id, client_id, month) -> ExportSummary \| None` | real | NUC-06 |
| `check_readiness`, `generate_export`, `export_file` | ainda não existem | EXP-01 |

`last_export` devolve a exportação de maior `gerada_em` do mês (dia 1), sem carregar o
arquivo, ou `None`. Id malformado → `None`; nada é gravado. `generated_by_name` vem de
`access.service.member_names` (membro que saiu do escritório mantém o nome; desconhecido →
`""`).

## Dependências

`export → access` só por `access.service.member_names`. As setas `export → review`,
`export → registry` e `export → uploads` (`uploads.service.statement_period` e
`month_period`, para o `competencia_id`) entram com a EXP-01.
