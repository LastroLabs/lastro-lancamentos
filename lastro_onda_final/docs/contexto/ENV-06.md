# ENV-06 · Situação do mês na carteira: contexto para implementação

**Dono:** Thomaz · **Janela:** Seg 14–18h · **Prioridade:** should · **Módulo da ficha:** `api` · **Horas:** 6–8 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Situação do mês na carteira.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 1 | Carteira: "Situação de 11/2026: Link do mês não gerado" (**se a ENV-06 entrar**; sem ela, pular) | Situação do mês | ENV-06 |
| 9 | Carteira: "Exportado em …"; `hx demo preview`; isolamento (**se a ENV-06 entrar**; sem ela, pular) | Anonimização e RLS | ENV-06, IA-07 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06, NUC-07, EXP-01 (o c1 usa `export.check_readiness`, que só a EXP-01 cria).
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** ENV-06 precisa de PER-01 e REV-02 no merge;
- **Sequência do dono (WIP=1):** LEI-02 → EXP-01 → HAR-07 → ENV-06.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `registry.list_clients` aplica o recorte (chefe: escritório; contador: carteira) e filtra inativos ✔.
- Não há coluna de "parcial" no `extrato`: use `inicio`/`fim` contra o mês `[planejar]`.
- A NUC-07 cria `GET /portfolio/situation` (501) e a `SituationColumn` vazia.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `review` | `review_progress(db, firm_id, client_id, month) -> ReviewProgress(reviewed, total)` |  | ENV-06 |
| `access` | `months_with_link(db, firm_id, client_ids, month) -> set[str]` (nome proposto) | Clientes com link do mês | ENV-06 |
| `api` | `MonthSituation` | `client_id`, `month`, `stage`, `statements_received`, `bank_accounts`, `coverage_partial`, `open_questions`, `reviewed`, `total`, `exported_at`; recorte de `registry.list_clients` | ENV-06 |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| GET | **`/portfolio/situation?period=MM/AAAA`** | `api/situation_routes.py` | ENV-06 | sessão (recorte de `list_clients`) | — | 200 lista |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`api/situation_routes.py`; `review/service.py::review_progress`; `access/service.py::months_with_link`; `pages/accountant/SituationColumn.tsx`; `pages/PortfolioPage.tsx` (lista do contador) e `components/OfficeClients.tsx` (tabela do chefe), que montam a coluna

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| REV-02 × ENV-06 | `review/service.py` | Dom → seg | REV-02 → ENV-06 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### ENV-06 — Situação do mês na carteira

- **Módulos:** api, review, access, web. **Requisitos:** RF-ENV-03 (com "parcial", D-S). **Depende de** (hx): NUC-06, NUC-07, EXP-01; **no merge:** PER-01, REV-02. **Esforço:** 6–8 h. **Dono:** marrathomaz. **Janela:** segunda 14–18h (merge até 20h).

**Etapas** (a primeira que valer, de cima para baixo):

| Etapa | Condição | Texto |
|---|---|---|
| `exportado` | há exportação do mês | "Exportado em 07/12, 10:15" |
| `pronto_para_exportar` | prontidão sem faltas | "Pronto para exportar" |
| `em_revisao` | extrato recebido e classificado | "Em revisão: 26 de 30" (+ "· 3 perguntas abertas"; + "· extrato parcial" se houve aviso de cobertura) |
| `classificando` | extrato `aguardando` | "Lendo o extrato…" |
| `aguardando_extrato` | link do mês gerado, extrato não recebido em todas as contas | "Aguardando extrato (1 de 2 contas)" |
| `sem_link` | sem link do mês | "Link do mês não gerado" |

**Precedência:** quando há extrato recebido e falta extrato de alguma conta, o texto de `em_revisao` e `classificando` ganha "· 1 de 2 contas" (a etapa `aguardando_extrato` só vale sem nenhum extrato). Extrato `falhou` cai em `em_revisao` com "· classificação não terminou". "Parcial" é calculado pelo `inicio`/`fim` gravado: arquivo sem período declarado grava a primeira e a última data e aparece como parcial mesmo sem aviso no envio (aceito nesta onda).

**Regras:** `GET /portfolio/situation`; recorte de `registry.list_clients` (chefe: escritório; contador: carteira) ✔; link do mês por `access.service.months_with_link` (nova); N+1 aceito no MVP (dezenas de clientes) `[planejar: medir com 20 clientes]`; mês padrão = anterior ao atual. O aviso de cobertura precisa ser lembrado: `[planejar: guardar a marca "parcial" no extrato exigiria coluna; alternativa sem migração: recalcular pelo `inicio`/`fim` do `extrato` contra o mês]`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Etapas | Seis clientes, um por etapa → as seis etapas e textos |
| c2 | Recorte | `contador_a` → só os dele; `contador_x` → nenhum do ESC-1 |
| c3 | Parcial | Extrato com `inicio` 05/10 em 10/2026 → "· extrato parcial"; extrato que declara o mês inteiro (01/10 a 31/10) → **sem** "· extrato parcial" |
| c4 | Tela | Coluna "Situação de 11/2026" na carteira |

**Prova:** `tests/api/test_api_month_situation.py`, `tests/web/test_web_situation_column.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/ENV-06.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/api/test_api_month_situation.py::test_env06_c1_etapas -q`
- **c2:** `pytest tests/api/test_api_month_situation.py::test_env06_c2_recorte -q`
- **c3:** `pytest tests/api/test_api_month_situation.py::test_env06_c3_parcial -q`
- **c4:** `pytest tests/web/test_web_situation_column.py::test_env06_c4_tela -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- N+1 aceito no MVP, mas meça com 20 clientes no `/planejar`.
- Merge só depois de PER-01, EXP-01 e REV-02.
- Mês padrão = o anterior ao atual.

## 10. Ponto de corte

Segunda 18h; merge até 20h. É a primeira `should` a cair.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='marrathomaz'; hx feature start ENV-06`.
2. `/planejar ENV-06` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
