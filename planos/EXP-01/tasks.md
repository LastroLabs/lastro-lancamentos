# Tasks — EXP-01 · Exportação: planilha do Domínio

**Plan:** `planos/EXP-01/plan.md` · **Ficha:** `features/EXP-01.json`
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios (c1–c10) e R16
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7, c8, c9, c10
- **Regra de negócio:** provar todas as regras de prontidão, partidas dobradas, código reduzido como texto, valor sem `float` no XML, layout fora do código, totais/hash, download, P-09/isolamento e conta contábil do banco antes de escrever o código de produção.
- **Critérios de aceite:**
  - [ ] Existem as 10 funções exatas de `verificacao` em `tests/export/test_export_spreadsheet.py`
  - [ ] `tests/api/test_api_final_stubs.py` inclui as 5 rotas da EXP-01 em `IMPLEMENTED` (R16, D5)
  - [ ] Nenhum teste escreve fora de `tmp_path` nem usa dado real (V3, `SECURITY.md`)
  - [ ] Todos os 10 testes novos falham pelo comportamento ausente (rotas 501 / funções inexistentes)
- **Exemplos:** `EMP-1-01.ofx` revisado (26 com conta, 4 pendentes) + banco `1101` + transitória `9999` → `POST /exports` 201 com 30 linhas; `-48626` → `<v>486.26</v>` no `sheet1.xml`; reduzido `0000045` → célula string `"0000045"`; 3 a revisar → 409 com `"Faltam 3 movimentações para revisar em 10/2026."`; `contador_b` → 404, `chefe_1` → 403, ESC-2 → 404.
- **Arquivos:** `tests/export/test_export_spreadsheet.py`, `tests/api/test_api_final_stubs.py`
- **Reaproveitar:** `demo_world`, `synthetic_fixtures_dir`, padrão de helpers de `tests/review/rev01_support.py` · **Não criar:** fixture real nem escrita em `layouts/`
- **Fora do escopo:** código em `src/` ou `layouts/`
- **Decisões relacionadas:** D1–D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/export/test_export_spreadsheet.py -q` falha apenas pelo comportamento ausente e `ruff check tests/` está limpo

## [ ] T2 · Conta contábil do banco em `registry`
- **Critérios da ficha:** c10, c4, c1
- **Regra de negócio:** cada conta bancária do cliente pode apontar para uma conta analítica do plano atual (`conta_bancaria.conta_contabil_id`); essa escolha fica salva no cliente (sobrevive à reatribuição, RF-EXP-04) e é lida pela exportação.
- **Critérios de aceite:**
  - [ ] `set_bank_ledger_account(db, firm_id, client_id, bank_account_id, account_code, member_id)` valida cliente e conta bancária (`ClientNotFoundError` se ausente/malformada), valida conta analítica do plano atual via `_current_analytic_account` (`InvalidRuleAccountError` para sem plano, ausente ou grupo), grava com `update_bank_account_ledger`, faz `commit` no sucesso e `rollback` no erro, e retorna `LedgerAccountSummary`
  - [ ] `bank_account_ledger_codes(db, firm_id, client_id) -> dict[str, str]` devolve `{bank_account_id: classification}` apenas para contas ligadas a conta analítica do plano atual (sem `commit`; id malformado → `{}`)
  - [ ] Funções novas inseridas no **fim** de `registry/service.py` e `registry/repository.py`
- **Exemplos:** `account_code="1101"` → `LedgerAccountSummary(classification="1101", name="Caixa", ...)`; `"41"` (grupo) → `InvalidRuleAccountError`; `"7777"` → `InvalidRuleAccountError`; `bank_account_id` de outro cliente → `ClientNotFoundError`.
- **Arquivos:** `src/lastro/registry/service.py`, `src/lastro/registry/repository.py`
- **Reaproveitar:** `_current_analytic_account`, `lock_client`, `find_bank_account`, `update_bank_account_ledger` · **Não criar:** validação duplicada de conta analítica nem migração
- **Fora do escopo:** rotas HTTP (T5), limpeza manual em carga de plano (já existe na CAD-05)
- **Decisões relacionadas:** D4 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry -q` passa

## [ ] T3 · Layout `layouts/dominio.yaml`, `Dockerfile` e gerador `export/spreadsheet.py`
- **Critérios da ficha:** c1, c2, c3, c6, c7
- **Regra de negócio:** o layout da planilha do Domínio fica fora do código Python (I-11, D-05), descrevendo colunas, ordem, formatos, regra de código de conta (D23) e prefixo `PENDENTE - ` (RF-EXP-02). O gerador lê o YAML e monta o `.xlsx` em memória usando `Decimal` (nunca `float`) e texto para códigos de conta.
- **Critérios de aceite:**
  - [ ] `layouts/dominio.yaml` criado com marca `PROVISORIO` (D-05), regra `reduced_or_classification` e as 7 colunas do plano §9.15 (`Data`, `Cód. Conta Débito`, `Cód. Conta Crédito`, `Valor`, `Cód. Histórico`, `Complemento Histórico`, `Inicia Lote`)
  - [ ] `export/spreadsheet.py` não tem lista fixa de colunas; alterar a ordem no YAML muda a planilha (c7)
  - [ ] `Valor` gravado de `Decimal(abs(amount_cents)) / Decimal(100)` (quantizado em `0.01`, `number_format="0.00"`), produzindo `<v>486.26</v>` para `-48626` (c6)
  - [ ] Códigos de conta gravados como texto (`number_format="@"`), preservando `"0000045"` (c3); pendentes recebem `"PENDENTE - "` antes do corte em 200 caracteres
  - [ ] `Dockerfile` (`runtime`) inclui `COPY layouts/ ./layouts/` (D5)
- **Exemplos:** saída `-4417` (`4101`, banco `1101`) → débito `reduzido(4101)`, crédito `reduzido(1101)`, valor `44.17`; entrada `+491218` (`1103`, banco `1101`) → débito `reduzido(1101)`, crédito `reduzido(1103)`; pendente → conta `reduzido(9999)`, complemento `"PENDENTE - ..."`.
- **Arquivos:** `layouts/dominio.yaml`, `src/lastro/export/spreadsheet.py`, `Dockerfile`
- **Reaproveitar:** `openpyxl` e `pyyaml` já instalados · **Não criar:** dependência nova (R15) nem colunas hardcoded
- **Fora do escopo:** formato TXT de lote (EXP-02), acesso a banco
- **Decisões relacionadas:** D3, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/export/test_export_spreadsheet.py -k "c3 or c6 or c7" -q` passa (após T4/T5, ou via teste unitário se chamado direto)

## [ ] T4 · Prontidão, geração imutável, listagem e arquivo em `export`
- **Critérios da ficha:** c1, c2, c4, c5, c8
- **Regra de negócio:** só exporta mês com extrato recebido, zero movimentações "a revisar" (D24), transitória configurada, conta contábil em cada banco com extrato no mês, todas as contas revisadas ainda presentes no plano e nenhuma linha na conta do próprio banco. Ao gerar, grava fotografia imutável em `exportacao` com `sha256` (I-10) e totais de entradas/saídas em centavos (RF-EXP-03).
- **Critérios de aceite:**
  - [ ] `export/contracts.py` preserva intactos os campos de `ExportSummary`, `ExportReadiness`, `BankAccountLedger` e acrescenta `ExportFile`, `ExportNotReadyError`, `ExportNotFoundError`
  - [ ] `check_readiness(db, firm_id, client_id, month)` devolve `ExportReadiness` com `to_review`, todas as mensagens oficiais do plano §9.15 em `missing` e todas as contas do cliente em `bank_accounts` (D1, D2)
  - [ ] `generate_export(db, firm_id, client_id, month, member_id, now, *, layout_path=None)` trava o cliente (`lock_client`), revalida prontidão (`ExportNotReadyError` se faltas), calcula `inflow_cents`/`outflow_cents` inteiros, gera `.xlsx` e `sha256`, nomeia `lancamentos_AAAA-MM.xlsx`, grava em `exportacao`, faz `commit` e retorna `ExportSummary`
  - [ ] `list_exports(db, firm_id, client_id, month)` (com `defer(conteudo)`) e `export_file(db, firm_id, client_id, export_id)` (retorna `ExportFile | None`, filtrado por escritório e cliente)
- **Exemplos:** 3 a revisar → `ExportReadiness(ready=False, to_review=3, missing=("Faltam 3 movimentações para revisar em 10/2026.",))`; linha de `01/10/2026` (`R$ -44,17`) na conta do banco → `"A movimentação de 01/10/2026 (R$ -44,17) está na conta do próprio banco. Troque a conta."`.
- **Arquivos:** `src/lastro/export/contracts.py`, `src/lastro/export/repository.py`, `src/lastro/export/service.py`
- **Reaproveitar:** `review.get_board`, `uploads.list_transactions`, `uploads.month_period`, `registry.classification_context`, `registry.bank_account_ledger_codes`, `registry.lock_client`, `access.member_names`, `core.money.format_brl`, `export.last_export` · **Não criar:** leitura direta de tabelas de outro módulo (I-7)
- **Fora do escopo:** rotas HTTP (T5), tela WEB-08
- **Decisões relacionadas:** D1, D2, D3, D4 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/questions/test_questions_reads.py tests/classification/test_classification_layers_base.py -q` segue verde

## [ ] T5 · Rotas HTTP em `api/export_routes.py` e regeneração do OpenAPI
- **Critérios da ficha:** c1–c10
- **Regra de negócio:** expor as 5 rotas da exportação sob P-09 (`AuthorizedClient`), validar `period` (`MM/AAAA` → 422), traduzir `InvalidRuleAccountError` (422), `ExportNotReadyError` (409) e `ExportNotFoundError` (404) em RFC 9457, e entregar o arquivo baixado com `Content-Disposition`.
- **Critérios de aceite:**
  - [ ] Corpo real das 5 rotas em `api/export_routes.py` (sem 501), usando `get_session`, `get_clock` e `AuthorizedClient`
  - [ ] `ERROR_HANDLERS` em `export_routes.py` mapeia `InvalidRuleAccountError` → 422, `ExportNotReadyError` → 409, `ExportNotFoundError` → 404 (e período inválido → 422 com `INVALID_PERIOD_MESSAGE`)
  - [ ] `GET …/exports/{export_id}/file` responde `200`, `Content-Disposition: attachment; filename="lancamentos_AAAA-MM.xlsx"` e os bytes exatos gravados
  - [ ] `docs/api/openapi.json` e `web/src/api/schema.d.ts` regerados com `pnpm run gerar:api` (nunca editados à mão)
- **Exemplos:** `PUT …/ledger-account` `{"account_code": "1101"}` → `200 {"account_code": "1101", "account_name": "Caixa"}`; `POST …/exports` com pendência de revisão → `409 application/problem+json`; `GET …/exports?period=invalido` → `422`.
- **Arquivos:** `src/lastro/api/export_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts`
- **Reaproveitar:** `AuthorizedClient`, `get_clock`, `INVALID_PERIOD_MESSAGE`, `problem`, `INVALID_DATA_TITLE`, `AccountCodeRequest`, `AccountSelectionResponse` · **Não criar:** novo middleware de autorização
- **Fora do escopo:** tela `ExportPage.tsx` (WEB-08)
- **Decisões relacionadas:** D3, D4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/export/test_export_spreadsheet.py tests/api/test_api_final_stubs.py tests/api/test_api_demo_base.py -q` passa

## [ ] T6 · Documentação dos módulos e issue `contrato:`
- **Critérios da ficha:** regra 11 (`AGENTS.md`), `ARCHITECTURE.md` §9
- **Regra de negócio:** manter contratos, setas de arquitetura e aviso de segurança alinhados ao código entregue.
- **Critérios de aceite:**
  - [ ] `docs/modulos/export.md` e `docs/modulos/registry.md` documentam os contratos, funções, erros, rotas e `layouts/dominio.yaml`
  - [ ] `ARCHITECTURE.md` §6 atualiza as setas de `export` e `registry` implementadas na EXP-01
  - [ ] `docs/SECURITY.md` §8 atualiza o estado da nota da planilha exportada; issue `contrato:` aberta citando WEB-08, HAR-07, ENV-06 e EXP-02
- **Exemplos:** `docs/modulos/export.md` lista `check_readiness`, `generate_export`, `list_exports`, `export_file`, `ExportFile`, `ExportNotReadyError`, `ExportNotFoundError`.
- **Arquivos:** `docs/modulos/export.md`, `docs/modulos/registry.md`, `ARCHITECTURE.md`, `docs/SECURITY.md`
- **Reaproveitar:** estrutura atual dos docs · **Não criar:** arquivo de doc novo
- **Fora do escopo:** código de produção e testes
- **Decisões relacionadas:** D4 (`plan.md`)
- **Pronto quando:** `git diff --check` limpo e referências batem com o código

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `docker compose run --rm dev ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify EXP-01` grava `passing`
- **Pronto quando:** os três comandos do `hx` terminam com código 0
