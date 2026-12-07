# Plan — EXP-01 · Exportação: planilha do Domínio

**Status:** aprovado
**Branch:** `feat/EXP-01-exportacao-planilha-do-dominio` · **Data:** 06/12/2026 · **Responsável:** marrathomaz
**Tasks:** `planos/EXP-01/tasks.md`

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | Confirmar R16 em `tests/api/test_api_final_stubs.py` (adicionar as 5 rotas da EXP-01 a `IMPLEMENTED` no commit de testes, como fez a CAD-10)? | ATENÇÃO | Sim; sem isso `test_nuc07_c1` falha no `hx verify` | marrathomaz / RaissaOliveira19 |
| 2 | Confirmar inclusão de `COPY layouts/ ./layouts/` no estágio `runtime` do `Dockerfile` (fora da lista de arquivos do contexto §5)? | ATENÇÃO | Sim; sem isso o contêiner `api` falha ao ler `layouts/dominio.yaml` | marrathomaz / integrador |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma obrigatória. Nota: nos exemplos de c1 ("−R$ 25,00") e c2 ("+R$ 1.500,00"), os valores são ilustrativos; o teste usa os valores reais da fixture sintética `EMP-1-01.ofx` (`-4417` na tarifa, `+491218` no `PIX RECEBIDO CLIENTE 50`, `-48626` no c6).

## 2. Decisões tomadas pelo agente

### D1 · Escopo da falta "banco sem conta contábil"
- **Alternativas:** A) exigir `conta_contabil_id` só nas contas bancárias com extrato no mês · B) exigir em todas as contas do cliente.
- **Escolhida:** A — **motivo:** `EMP-1` tem duas contas (`Conta movimento` e `Conta reserva`), mas c1 sobe só `EMP-1-01` e configura só o banco `1101`; contas sem extrato no mês não geram lançamento. `ExportReadiness.bank_accounts` devolve **todas** as contas do cliente (contrato `docs/modulos/export.md` para a WEB-08).
- **Fontes:** `features/EXP-01.json` (c1), `docs/modulos/export.md`.
- **Impacto:** T1, T4, c1, c4.
- [x] confirmar

### D2 · Combinar `review.get_board` com `uploads.list_transactions`
- **Alternativas:** A) ler só `review.get_board` e inferir banco por `bank_account_nickname` · B) ler `review.get_board` (conta efetiva e `ReviewState`) e `uploads.list_transactions(..., month=month)` (`bank_account_id` e ordem original do extrato).
- **Escolhida:** B — **motivo:** `ReviewItem` não expõe `bank_account_id` e `get_board` separa itens em 3 grupos, perdendo a ordem do extrato. As duas setas (`export → review`, `export → uploads`) já estão em `ARCHITECTURE.md` §6.
- **Fontes:** `src/lastro/review/contracts.py:41-67`, `src/lastro/uploads/repository.py:141-167`.
- **Impacto:** T4, c1, c2, c4, c5.
- [x] confirmar

### D3 · Formato do `layouts/dominio.yaml`, células e `month` na API
- **Alternativas:** A) `Data` como texto `DD/MM/AAAA`, contas como texto (`number_format="@"`), `Valor` com `Decimal(abs(cents)) / Decimal(100)` e `number_format="0.00"`, `PENDENTE - ` antes do corte em 200 caracteres, `ExportSummaryResponse.month` em `"MM/AAAA"` · B) `Data` como serial de data Excel e `month` em `"AAAA-MM"`.
- **Escolhida:** A — **motivo:** evita ambiguidade de época do Excel na data, garante zeros à esquerda (c3), garante `<v>486.26</v>` sem `float` (c6) e mantém `month` coerente com `period` (`"MM/AAAA"`) da onda final e da REV-01. Singular/plural em prontidão: `"Falta 1 movimentação..."` / `"Faltam N movimentações..."`.
- **Fontes:** `lastro_onda_final/plano/plano_onda_final_v1_4.md` §9.15, `src/lastro/api/export_routes.py:44`.
- **Impacto:** T1, T3, T4, T5, c1–c3, c6–c8.
- [x] confirmar

### D4 · Contratos novos em `registry` e `export` e mapeamento HTTP
- **Alternativas:** A) reaproveitar `InvalidRuleAccountError` e `ClientNotFoundError` em `set_bank_ledger_account`, criar `bank_account_ledger_codes(db, firm_id, client_id) -> dict[str, str]` em `registry/service.py`, e em `export/contracts.py` criar `ExportFile`, `ExportNotReadyError` (409 com `" ".join(missing)` em `detail`) e `ExportNotFoundError` (404 corpo único) · B) criar exceções novas no `registry` e devolver 409 com lista fora do `Problem`.
- **Escolhida:** A — **motivo:** mantém RFC 9457 (`Problem`, I-14), P-01 (404 único) e P-13 (422), reusa `_current_analytic_account` e `update_bank_account_ledger`, e respeita I-7 (`export` não toca `registry/repository.py`). `set_bank_ledger_account` mantém `member_id: str | None = None` da assinatura §6 (sem coluna de autor, D-O) e retorna `LedgerAccountSummary`.
- **Fontes:** `src/lastro/registry/service.py:825-854`, `src/lastro/registry/repository.py:565-581`, `src/lastro/api/export_routes.py`.
- **Impacto:** T2, T4, T5, c4, c8–c10.
- [x] confirmar

### D5 · `layouts/` no `Dockerfile` e R16 em `tests/api/test_api_final_stubs.py`
- **Alternativas:** A) copiar `layouts/` no `Dockerfile` (`runtime`) e adicionar as 5 rotas da EXP-01 a `IMPLEMENTED` em `test_api_final_stubs.py` na T1 · B) mover `dominio.yaml` para `src/` e deixar `test_api_final_stubs.py` intocado.
- **Escolhida:** A — **motivo:** I-11 e `ARCHITECTURE.md:46` fixam o caminho `layouts/dominio.yaml`; sem `COPY layouts/`, o contêiner `api` quebra na demo. A CAD-10 (`1da89ed`) já adotou `IMPLEMENTED` em `test_api_final_stubs.py` (R16).
- **Fontes:** `Dockerfile:77-79`, `tests/api/test_api_final_stubs.py:44-48,93-97`.
- **Impacto:** T1, T3, T7.
- [x] confirmar

## 3. Resumo e abordagem
Implementar a exportação mensal no formato provisório do Domínio (I-10, I-11, RF-EXP-01 a 04): configuração da conta contábil do banco, checagem de prontidão, geração da planilha `.xlsx` dirigida por `layouts/dominio.yaml`, fotografia imutável com `sha256` e totais em centavos, listagem e download mediado pela API.

Ordem: (1) T1 escreve `tests/export/test_export_spreadsheet.py` (c1–c10) + R16 em `test_api_final_stubs.py` (commit só de testes); (2) T2 adiciona `set_bank_ledger_account` e `bank_account_ledger_codes` no fim de `registry/service.py` e consulta no fim de `registry/repository.py`; (3) T3 cria `layouts/dominio.yaml`, atualiza `Dockerfile` e implementa `export/spreadsheet.py`; (4) T4 implementa `ExportFile`/`ExportNotReadyError`/`ExportNotFoundError`, `export/repository.py` e `export/service.py` (`check_readiness`, `generate_export`, `list_exports`, `export_file`); (5) T5 preenche `api/export_routes.py` e regera `openapi.json` e `schema.d.ts` (`pnpm run gerar:api`); (6) T6 atualiza docs e abre issue `contrato:`; (7) T7 roda `hx check-clean`, `hx verify` e `hx feature verify EXP-01`.

## 4. Contexto encontrado
- **Onda 4 lida:** `lastro_onda_final/docs/contexto/EXP-01.md` e `README.md`; `plano_onda_final_v1_4.md` §2, 4–8, 9.15 e 17; `docs/decisoes/onda_final_para_colar.md` (já coladas em `DECISIONS.md` §17 — confere).
- **DECISIONS lidas:** D-05 (layout provisório em `layouts/dominio.yaml`) · P-01/P-09/P-13 (401/403/404/422, chefe só com atribuição) · P-11/T6/T7 (`codigo_reduzido`, remapeamento de banco e transitória na troca do plano) · NUC-03/R1 e R4 (RLS forçada em `exportacao`; só colunas em `usuario` via `access.member_names`) · V2/V3 (`pytest-xdist`: `tmp_path` e `monkeypatch`, sem escrita na raiz) · §16 D3 (conta em texto sem FK em `revisao`, pode sair do plano) · §17 D-K, D-L, D-M, D-O, D23, D24, F3 (ficha densa multimódulo não é achado).
- **Dependências e planos conferidos com o código:**
  - `NUC-05` (`passing`, `629c2e9`; `planos/NUC-05/plan.md` **aprovado**): `openpyxl` em `pyproject.toml:16`, tabela `exportacao` + RLS + `ExportRecord` (`export/models.py`) — **confere**.
  - `NUC-06` (`passing`, `e3d9553`; `planos/NUC-06/plan.md` **aprovado**): `ExportSummary`, `ExportReadiness`, `BankAccountLedger`, `export.last_export`, `access.member_names`, `uploads.month_period`, `registry.classification_context` — **confere**.
  - `NUC-07` (`passing`, `c5834d9`; `planos/NUC-07/plan.md` em status **pronto para revisão** → intenção; vale o código): 5 rotas 501 em `api/export_routes.py` com `AuthorizedClient` e modelos Pydantic — **divergente** do plano quanto ao teste: `test_api_final_stubs.py:93-97` exige 501 para rotas fora de `IMPLEMENTED` (R16).
- **Outras conferências com o código:** `CAD-10` já mergeada (`1da89ed`) no fim de `registry/service.py` (conflito `EXP-01 × CAD-10` não existe mais) · `docs/SECURITY.md:97` já registra dados de terceiros na planilha · `InvalidRuleAccountError` não está em `api/routes.py::EXCEPTION_HANDLERS` (`export_routes.py` registra em `ERROR_HANDLERS`) · `Dockerfile:77-79` não copia `layouts/` (divergência) · `layouts/dominio.yaml` ainda não existe.
- **Reaproveitar:** `registry/service.py::_current_analytic_account`, `classification_context`, `lock_client`; `registry/repository.py::update_bank_account_ledger`, `find_bank_account`; `review/service.py::get_board`; `uploads/service.py::list_transactions`, `month_period`; `access/service.py::member_names`; `core/money.py::format_brl`; `api/client_access.py::AuthorizedClient`; `api/review_routes.py::_month` (mesma regra com `INVALID_PERIOD_MESSAGE`); `api/rule_account_routes.py::{AccountCodeRequest,AccountSelectionResponse}`; `tests/conftest.py::demo_world`, `synthetic_fixtures_dir`; padrão de `tests/review/rev01_support.py`.
- **Não criar:** migração nova (D-O); segundo parser de competência divergente de `INVALID_PERIOD_MESSAGE`; coluna fixa no código Python (I-11); biblioteca nova (R15).
- **Pesquisa externa:** sem pesquisa externa necessária (`openpyxl` e `pyyaml` já fixados no projeto; layout inicial definido no plano §9.15).

## 5. Decisões (já resolvidas)
- 05/12 · D-K, D-L, D-O, D23, D24 e F3 aprovadas em `docs/decisoes/DECISIONS.md` §17 (por caio-nascime).
- 06/12 . Sim; sem isso `test_nuc07_c1` falha no `hx verify`(pergunta 1, Thomaz).
- 06/12 . Sim; sem isso o contêiner `api` falha ao ler `layouts/dominio.yaml` (pergunta 2, Thomaz).
- 06/12 . Ajuste de `+1 min` no relógio de `c4` e `c5` em `tests/export/test_export_spreadsheet.py`, feito após o commit só de testes `f438a68`: `review/repository.py::latest_reviews` desempata timestamps iguais por UUIDv4 aleatório (autorizado pelo dev; abrir issue no módulo `review`).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | `test_api_final_stubs.py` exige 501 fora de `IMPLEMENTED` (R16 não listada no contexto §7) | ATENÇÃO | c1, c8, c10 |
| 2 | `Dockerfile` (`runtime`) não copia `layouts/`; `api` falharia na demo sem `COPY layouts/` | ATENÇÃO | c7 |
| 3 | Exemplos de c1 ("−R$ 25,00") e c2 ("+R$ 1.500,00") diferem dos valores sorteados em `EMP-1-01.ofx` | ATENÇÃO | c1, c2 |
| 4 | Ficha densa (10 critérios; `export`, `api`, `registry`): coberta por F3, não é achado | — | — |

## 7. Riscos
- **Float acidental no XML da planilha** → usar `Decimal(abs(cents)) / Decimal(100)` com `quantize(Decimal("0.01"))` e provar lendo `sheet1.xml` direto no ZIP (c6).
- **Zeros à esquerda perdidos no Excel** → gravar códigos de conta como `str` com `number_format="@"` (c3).
- **Corrida entre carga de plano/revisão e geração da exportação** → `lock_client` antes de checar prontidão e gravar `exportacao` na mesma transação.
- **Dados de terceiros em logs ou vazamento no repo** → nunca logar descrições/valores; testes usam apenas `demo_world` e `synthetic_fixtures_dir`; `hx check-clean` antes do PR.
- **OpenAPI/`schema.d.ts` dessincronizados** → regerar com `pnpm run gerar:api` após remover `UNAVAILABLE` de `export_routes.py` e rodar `pytest tests/web/test_web_foundation.py -q`.

## 8. Aprovação
- [x] Perguntas ATENÇÃO (1 e 2) confirmadas (nenhuma BLOQUEANTE)
- [x] Decisões do agente D1–D5 confirmadas
- [x] Plan e tasks revisados por marrathomaz em 06/12
