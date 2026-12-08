# NUC-07 · Fundação: rotas 501, páginas e copy: contexto para implementação

**Dono:** Raissa · **Janela:** Sáb, quando chegar; merge até H_PR + 8 h · **Prioridade:** must · **Módulo da ficha:** `api` · **Horas:** 5–6 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Dar às telas de domingo os tipos gerados e os arquivos onde trabalhar, sem conflito.

## 1. Onde entra na demo

Não aparece como passo próprio no roteiro; sustenta os passos de outras fichas.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** — (começa sem esperar ninguém).
- **Sequência do dono (WIP=1):** NUC-07 → REV-02 → WEB-08.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- As rotas públicas chamam `_live_scope` (privada em `api/public_routes.py`), que aplica o limitador e a recusa de link ✔.
- `tests/api/test_api_demo_base.py:175` compara os caminhos do OpenAPI com o `docs/api/openapi.json` versionado ✔.
- Rotas do front em `web/src/router.tsx` ✔; `ClientDetails.tsx` monta o link com `window.location.origin` ✔; `PhoneShell` só na `ClientUpload` ✔.
- `tests/web/test_web_foundation.py` exige que todo texto de `web/src/copy/` esteja em `docs/design/microcopy.md` ✔.
- O PR #150 não entra: os testes de front seguem o padrão atual (Vitest chamado pelo pytest, como na WEB-01).

## 5. Arquivos que esta ficha edita (R11)

`api/{public_question,question,rule_account,export,situation,client_admin}_routes.py` (novos); `api/app.py`; `api/public_routes.py` (só expor `live_scope`); `docs/api/openapi.json`; `web/src/api/schema.d.ts`; `web/src/router.tsx`; `pages/accountant/ClientDetails.tsx` (composição por seções); seções vazias `pages/accountant/client/{ClientHeader,LinkSection,RuleAccountsSection,PartnersSection,BankAccountsSection}.tsx`, `pages/client/ClientQuestions.tsx`, `pages/accountant/ExportPage.tsx`, `pages/accountant/SituationColumn.tsx`, `pages/accountant/review/ClientAnswerNote.tsx`; um JSON de copy por página nova; uma seção por ficha no `docs/design/microcopy.md`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| ENV-05 × NUC-07 | `api/public_routes.py` (trechos diferentes) | Sáb | Quem mergear depois faz o rebase (sem `depende_de`) |
| NUC-07 × WEB-06 | `ClientUpload.tsx`, `LinkSection.tsx` | Sáb → dom | NUC-07 → WEB-06 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### NUC-07 — Fundação: rotas 501, páginas e copy

- **Módulo:** api (exceção de fundação, inclui web). **Depende de:** — (o conflito com a ENV-05 em `public_routes.py` é em trechos diferentes e se resolve por rebase: quem mergear depois). **Esforço:** 5–6 h. **Dono:** RaissaOliveira19. **Janela:** sábado, quando a Raissa chegar; merge até H_PR + 8 h (teto domingo 09h).
- **Objetivo:** dar às telas de domingo os tipos gerados e os arquivos onde trabalhar, sem conflito.

**Passo a passo:**
1. Roteadores novos da seção 7, com modelos Pydantic de entrada e saída **finais** (os campos da seção 6), respondendo 501 "Ainda não disponível." em RFC 9457; incluídos no `create_app`. Os públicos chamam `live_scope` (nome público para `_live_scope`, R19). Formas fixadas: `GET …/rule-accounts` → `{rules: [{kind, account_code, account_name, missing_code}], partner_accounts: {inflow, outflow}}` (`account_code`/`account_name` nulos sem configuração; `missing_code` é o código configurado que saiu do plano); os três `PUT` → 200 `{account_code, account_name}`; `PATCH /clients/{id}` → o mesmo corpo de `GET /clients/{id}`; `readiness` → `{ready, to_review: int, missing: [str], bank_accounts: [{bank_account_id, nickname, account_code}]}`.
2. `pnpm run gerar:api`; `openapi.json` versionado atualizado (o teste do OpenAPI compara caminhos).
3. Front: rotas no `router.tsx`; `ClientDetails` composta das seções (`ClientHeader`, `LinkSection`, `RuleAccountsSection`, `PartnersSection`, `BankAccountsSection`) mostrando exatamente o que mostra hoje; páginas e componentes vazios da 8.3 com título; um JSON de copy por página nova e uma seção por ficha no `microcopy.md` (R20). A rota da exportação é `/contador/clientes/$clientId/exportacao/$period` (a mesma da WEB-08).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Rotas existem, com os modelos finais | O `openapi.json` regerado tem cada rota e modelo; cada rota nova privada sem sessão → 401; cada rota pública nova com link inválido → 404 "Este link não vale mais…". O teste **não** exige 501 (a ficha dona troca a resposta e o teste continua valendo); o 501 vai como evidência no PR |
| c2 | Rotas públicas novas passam pelo limitador e pela recusa de link | 21 códigos inválidos em `/publico/{code}/questions` → 429 na 21ª; link vencido → 404 "Este link não vale mais…" |
| c3 | `/portfolio/situation` é alcançável | `GET /api/v1/portfolio/situation` com sessão → nem 404, nem 405, nem 422 (501 hoje, 200 depois da ENV-06) |
| c4 | Telas atuais inalteradas | Testes atuais do front verdes; `ClientDetails` mostra o mesmo conteúdo |
| c5 | Páginas novas abrem | As rotas novas renderizam o título; `test_web_foundation` (copy no `microcopy.md`) verde |

**Prova:** `tests/api/test_api_final_stubs.py`, `tests/web/test_web_final_base.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/NUC-07.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/api/test_api_final_stubs.py::test_nuc07_c1_rotas_existem_respondem_501 -q`
- **c2:** `pytest tests/api/test_api_final_stubs.py::test_nuc07_c2_rotas_publicas_novas_passam_pelo_limitador -q`
- **c3:** `pytest tests/api/test_api_final_stubs.py::test_nuc07_c3_portfolio_situation_alcancavel -q`
- **c4:** `pytest tests/web/test_web_final_base.py::test_nuc07_c4_telas_atuais_inalteradas -q`
- **c4:** `pytest tests/web -q`
- **c5:** `pytest tests/web/test_web_final_base.py::test_nuc07_c5_paginas_novas_abrem -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A rota de situação é **`/portfolio/situation`**: `/clients/situation` seria capturada por `/clients/{client_id}` (provado).
- Sem `depende_de` da ENV-05: as duas mexem em `public_routes.py` em trechos diferentes; quem mergear depois faz o rebase.
- Os modelos Pydantic já são os **finais** (campos da seção 6 do plano): as telas de domingo geram os tipos daqui.
- Cada seção nova no `microcopy.md` separada da vizinha por ao menos uma linha fixa (o git acusa conflito em trechos vizinhos).
- Exponha `live_scope` sem mudar o comportamento de `_live_scope` (as rotas atuais continuam usando o mesmo código).

## 10. Ponto de corte

H_PR + 8 h (teto domingo 09h). Se atrasar, as telas de domingo começam com os tipos gerados da branch da NUC-07 (sem versionar o schema gerado de outra base).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='RaissaOliveira19'; hx feature start NUC-07`.
2. `/planejar NUC-07` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
