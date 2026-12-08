# Tasks — ENV-06 · Situação do mês na carteira

**Plan:** `planos/ENV-06/plan.md` · **Ficha:** `features/ENV-06.json`
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/` nem `web/tests/`)

---

## [ ] T1 · Escrever os testes dos critérios e atualizações R16
- **Critérios da ficha:** c1, c2, c3, c4
- **Regra de negócio (em linguagem simples):** A carteira mostra, para cada cliente visível e para o mês escolhido (ou o anterior ao atual), em qual das seis etapas o mês está, com avisos de perguntas abertas, extrato parcial, contas faltando ou falha de classificação, respeitando o isolamento por escritório e carteira; a tela exibe a coluna "Situação de 11/2026".
- **Critérios de aceite:**
  - [ ] Existem `test_env06_c1_etapas`, `test_env06_c2_recorte`, `test_env06_c3_parcial` em `tests/api/test_api_month_situation.py` e `test_env06_c4_tela` em `tests/web/test_web_situation_column.py` (chamando `web/tests/env06_situation_column.test.tsx`)
  - [ ] R16 em `tests/api/test_api_final_stubs.py`: `/portfolio/situation` em `IMPLEMENTED` e `test_nuc07_c3_portfolio_situation_alcancavel` espera 200 com `get_session`/`registry.list_clients` mockados (com e sem `period`)
  - [ ] R16 em `web/tests/orq_onda1.test.tsx:196`: cabeçalhos aceitam `"Situação de MM/AAAA"` antes de `"Ação"`
  - [ ] Todos os testes da ENV-06 falham hoje pelo comportamento ausente (501 / coluna ausente)
  - [ ] Só dados sintéticos (`demo_world`, `synthetic_fixtures_dir`, CNPJs sem DV válido ou gerados em memória)
- **Exemplos:** 6 clientes em `ESC-1` (um por etapa: `exportado`, `pronto_para_exportar`, `em_revisao` com perguntas abertas + 1 de 2 contas, `classificando`, `aguardando_extrato`, `sem_link`) + caso `falhou` e mês padrão sem `?period=` → 200 com etapas e textos; `contador_a` vê só os dele, `contador_x` (`ESC-2`) não vê nenhum de `ESC-1`; extrato `05/10`–`31/10` em `10/2026` → `coverage_partial=True` e `"· extrato parcial"`, extrato `01/10`–`31/10` → `coverage_partial=False` e sem `"· extrato parcial"`; tela `/contador` e `/chefe` com `now=07/12/2026` → cabeçalho `"Situação de 11/2026"` e textos das etapas.
- **Arquivos:** `tests/api/test_api_month_situation.py`, `tests/web/test_web_situation_column.py`, `web/tests/env06_situation_column.test.tsx`, `tests/api/test_api_final_stubs.py` (R16), `web/tests/orq_onda1.test.tsx` (R16)
- **Reaproveitar:** `demo_world`, `synthetic_fixtures_dir`, padrão de `tests/export/test_export_spreadsheet.py` e `tests/web/test_web_export.py` · **Não criar:** fixtures à mão com dado real ou CNPJ com DV válido
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/api/test_api_month_situation.py tests/web/test_web_situation_column.py -q` mostra só as falhas esperadas (4/4 falhando pelo comportamento ausente)

## [ ] T2 · Leituras de suporte em `access`, `review` e `uploads`
- **Critérios da ficha:** c1, c3
- **Regra de negócio (em linguagem simples):** Para montar a situação sem quebrar fronteiras entre módulos (I-7), `access` informa quais clientes já têm link ativo do mês, `review` conta quantas movimentações foram revisadas no mês e `uploads` expõe o período (`inicio`/`fim`) gravado no extrato.
- **Critérios de aceite:**
  - [ ] `access.repository.find_clients_with_link(db, firm_id, client_ids, month)` e `access.service.months_with_link(db, firm_id, client_ids, month) -> set[str]` retornam em 1 consulta os clientes com ao menos um `link_cliente` não revogado (`revogado_em IS NULL`) para `Period.mes == month`; ids malformados ignorados; sem `commit`
  - [ ] `review.contracts.ReviewProgress(reviewed: int, total: int)` (`frozen=True, slots=True`) e `review.service.review_progress(db, firm_id, client_id, month) -> ReviewProgress` reutilizam `uploads.list_transactions` e `reviewed_transaction_ids` (2 consultas); ids malformados retornam `ReviewProgress(0, 0)`; sem `commit`
  - [ ] `uploads.contracts.UploadSummary` ganha `start_date: date | None = None` e `end_date: date | None = None`, preenchidos por `uploads.service.list_uploads` a partir de `statement.inicio` e `statement.fim`
- **Exemplos:** `months_with_link` com 2 clientes (1 com link não revogado, 1 só com link revogado) → conjunto com só o primeiro; `review_progress` com 30 movimentações e 26 revisadas (incluindo `pendente`) → `ReviewProgress(26, 30)`; `list_uploads` com `inicio=2026-10-05` → `UploadSummary.start_date == date(2026, 10, 5)`
- **Arquivos:** `src/lastro/access/repository.py`, `src/lastro/access/service.py`, `src/lastro/review/contracts.py`, `src/lastro/review/service.py`, `src/lastro/uploads/contracts.py`, `src/lastro/uploads/service.py`
- **Reaproveitar:** `review.service.reviewed_transaction_ids`, `uploads.service.list_transactions`, padrão de `access.service.member_names` · **Não criar:** migração nova (D-O) nem consulta duplicada de `revisao`
- **Fora do escopo:** rotas HTTP e front-end
- **Decisões relacionadas:** D2, D3 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/access tests/review tests/uploads -q` passa sem regressões

## [ ] T3 · Implementar `GET /api/v1/portfolio/situation` e regerar OpenAPI
- **Critérios da ficha:** c1, c2, c3
- **Regra de negócio (em linguagem simples):** A rota lê os clientes visíveis ao usuário autenticado (chefe vê o escritório; contador vê só sua carteira), determina o mês (parâmetro `period` ou anterior ao atual em Brasília), calcula a etapa de cada cliente pela precedência definida e devolve dados estruturados e texto em português simples.
- **Critérios de aceite:**
  - [ ] `MonthSituationResponse` inclui `text: str` e `classification_failed: bool`; `period: str | None = None` aceita omissão (mês anterior ao `get_clock()` em `America/Sao_Paulo`) e devolve 422 RFC 9457 (`INVALID_PERIOD_MESSAGE`) para formato inválido
  - [ ] Recorte usa `registry.list_clients(db, _membership(member), access.responsible_member_ids)`; sem sessão → 401
  - [ ] Precedência das 6 etapas e textos conforme D2 (`exportado` em Brasília `DD/MM, HH:MM` → `pronto_para_exportar` → `classificando` → `em_revisao` com sufixos de perguntas abertas, `extrato parcial`, `M de N contas` e `classificação não terminou` → `aguardando_extrato` → `sem_link`)
  - [ ] Curto-circuito: sem extratos não chama `review_progress`/`count_open`/`check_readiness`; só chama `export.check_readiness` se `total > 0 and reviewed == total`
  - [ ] `coverage_partial` é verdadeiro se algum extrato do mês tem `start_date > dia 1` ou `end_date < último dia`
  - [ ] `docs/api/openapi.json` e `web/src/api/schema.d.ts` regerados via `pnpm run gerar:api` (nunca editados à mão)
- **Exemplos:** `GET /portfolio/situation` em `07/12/2026` sem `period` → `month="11/2026"`; `?period=13/2026` → 422 `"Informe a competência no formato MM/AAAA."`; cliente com 1 de 2 contas, 26/30 revisadas, 3 perguntas abertas e `inicio=05/10` → `"Em revisão: 26 de 30 · 3 perguntas abertas · extrato parcial · 1 de 2 contas"`
- **Arquivos:** `src/lastro/api/situation_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts`
- **Reaproveitar:** `registry.list_clients`, `registry.list_client_bank_accounts`, `access.months_with_link`, `uploads.list_uploads`, `review.review_progress`, `questions.count_open`, `export.last_export`, `export.check_readiness`, `api.routes.{require_signed_in_member,_membership,get_clock}` · **Não criar:** SQL direto em `api/` (I-7)
- **Fora do escopo:** componentes React e copy do front-end
- **Decisões relacionadas:** D1, D2, D3 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/api/test_api_month_situation.py tests/api/test_api_final_stubs.py -q` passa

## [ ] T4 · Coluna "Situação de MM/AAAA" na carteira do contador e do chefe
- **Critérios da ficha:** c4
- **Regra de negócio (em linguagem simples):** Tanto o contador ("Sua carteira") quanto o chefe ("Clientes do escritório") veem a coluna "Situação de 11/2026" (mês anterior ao atual) ao lado de cada cliente, com o ponto colorido da etapa e o texto devolvido pela API.
- **Base visual:** `docs/design/base-visual/DESIGN.md` §2.2–2.3 e §6 ("Situação (`chip`)" e "Tabela"), MIV p. 4–5 e 10–12, `Lastro_site.html` (C1 Carteira). Tokens: `--ok` (`exportado`, `pronto_para_exportar`), `--cl` (`classificando`), `--pe` (`aguardando_extrato`, `sem_link`), `--rv` (`em_revisao`), `--er` (`classification_failed`), `--ink`, `--ink2`, `--bd` (nunca cor solta nem selo com fundo colorido).
- **Critérios de aceite:**
  - [ ] `SituationColumn.tsx` renderiza `.state-chip` (ponto 8 px + texto) usando `situation.text` e `data-state` mapeado aos tokens; estado carregando/indisponível exibe fallback de `copy/` (ex.: `"—"`) sem `role="status"` extra durante carga dos clientes
  - [ ] `PortfolioPage.tsx` recebe `now?: Date` (repassado por `router.tsx`, `AccountantHome.tsx`, `ManagerHome.tsx`), calcula `period = previousPeriod(now)`, chama `GET /api/v1/portfolio/situation?period={period}` (captura erro silenciosamente no padrão `useSessionIdentity`, sem derrubar a lista) e renderiza a coluna `"Situação de {period}"` na lista do contador (tabela `.data-table` com `data-l` para `< 760px`) e repassa para `OfficeClients.tsx` (coluna antes de `Ação`)
  - [ ] Estado vazio (sem clientes) continua sem tabela; busca do contador continua filtrando as linhas
  - [ ] Todos os textos novos estão em `web/src/copy/accountant.json` (ou `manager.json`) e documentados exatamente iguais em `docs/design/microcopy.md` (zero literal em JSX)
- **Exemplos:** `now=2026-12-07` → cabeçalho `"Situação de 11/2026"` com `"Link do mês não gerado"` e `"Exportado em 07/12, 10:15"`; falha de rede em `/portfolio/situation` → lista de clientes continua visível com fallback `"—"`
- **Arquivos:** `web/src/pages/accountant/SituationColumn.tsx`, `web/src/pages/PortfolioPage.tsx`, `web/src/components/OfficeClients.tsx`, `web/src/pages/accountant/AccountantHome.tsx`, `web/src/pages/manager/ManagerHome.tsx`, `web/src/router.tsx`, `web/src/styles/base.css`, `web/src/copy/accountant.json`, `docs/design/microcopy.md`
- **Reaproveitar:** `previousPeriod` (`web/src/format/formatDate.ts`), `.state-chip` e `.data-table` (`web/src/styles/base.css`), `useSessionIdentity` (padrão de erro silencioso) · **Não criar:** nova rota ou tela, tipos da API escritos à mão
- **Fora do escopo:** seletor de mês na carteira, filtro por etapa, botões de ação direta por etapa
- **Decisões relacionadas:** D1, D4 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/web/test_web_situation_column.py tests/web/test_web_foundation.py tests/web/test_web_final_base.py -q` passa

## [ ] T5 · Documentação de contratos, módulos e issue `contrato:`
- **Critérios da ficha:** suporte a c1–c4 (regra 11 e `ARCHITECTURE.md` §9)
- **Regra de negócio (em linguagem simples):** Manter o mapa de contratos e a documentação de cada módulo sincronizados com o código entregue e registrar os contratos novos em issue `contrato:`.
- **Critérios de aceite:**
  - [ ] `ARCHITECTURE.md` §6 documenta `access.months_with_link`, `review.review_progress`/`ReviewProgress`, `uploads.UploadSummary` (`start_date`/`end_date`) e `api.MonthSituationResponse`
  - [ ] `docs/modulos/access.md`, `docs/modulos/review.md`, `docs/modulos/uploads.md` e `docs/modulos/web.md` atualizados com os comportamentos novos
  - [ ] Issue `contrato:` aberta (ou atualizada) listando os contratos novos da ENV-06
- **Exemplos:** seção de `ENV-06` nos docs dos módulos descrevendo assinatura, regras de `coverage_partial` e uso na carteira
- **Arquivos:** `ARCHITECTURE.md`, `docs/modulos/access.md`, `docs/modulos/review.md`, `docs/modulos/uploads.md`, `docs/modulos/web.md`
- **Fora do escopo:** alterações em `features/ENV-06.json` ou código
- **Pronto quando:** revisão dos arquivos alterados confere com os contratos implementados em T2–T4

## [ ] T6 · Verificação final
- **Critérios da ficha:** c1, c2, c3, c4
- **Regra de negócio (em linguagem simples):** Provar que todos os critérios da ficha e toda a suíte do projeto passam sem edição posterior nos testes e sem vazamento de dados reais.
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/ web/tests/` vazio
  - [ ] `ruff check .` limpo e `pnpm --dir web run lint && pnpm --dir web run build` verdes
  - [ ] `hx check-clean` (com `LASTRO_NOMES_PROIBIDOS` quando disponível) e `hx verify` em OK
  - [ ] `hx feature verify ENV-06` grava `passing`
  - [ ] `progress/ENV-06.md` atualizado antes de encerrar
- **Arquivos:** `progress/ENV-06.md` (e `features/ENV-06.json` atualizado só pelo `hx feature verify`)
- **Fora do escopo:** edição manual do `estado` na ficha ou edição em `tests/`
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify ENV-06` terminam com código 0
