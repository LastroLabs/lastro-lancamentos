# Tasks — NUC-07 · Fundação: rotas 501, páginas e copy

**Plan:** `planos/NUC-07/plan.md` · **Ficha:** `features/NUC-07.json`
**Ordem:** T1 → revisão humana dos testes → commit só de testes → T2 em diante, sem editar `tests/`.

## [ ] T1 · Escrever as provas antes do código
- **Critérios:** c1–c5. **Regra:** cada contrato novo deve existir e recusar acesso indevido antes de executar função futura.
- **Aceite:** os cinco testes com os nomes da ficha existem; c4 inclui a suíte `tests/web`; as falhas iniciais apontam comportamento ausente; apenas dados sintéticos.
- **Exemplo:** 21 códigos inventados inválidos em `/publico/{code}/questions` → 429 no último; link vencido → 404.
- **Arquivos:** `tests/api/test_api_final_stubs.py`, `tests/web/test_web_final_base.py`.
- **Reaproveitar:** fixtures de API e padrão de Vitest pelo pytest. **Não criar:** fixtures de cliente real. **Fora:** código de produção.
- **Prova:** `pytest tests/api/test_api_final_stubs.py tests/web/test_web_final_base.py -q` falha pelo motivo esperado.

## [ ] T2 · Publicar os roteadores e contratos protegidos
- **Critérios:** c1–c3. **Regra:** cada rota nova retorna 501 até a ficha dona assumir, mas autorização, link e limitador já funcionam.
- **Aceite:** seis roteadores registrados; rotas privadas sem sessão dão 401, cliente fora da carteira é recusado; rotas públicas usam `live_scope`; `/portfolio/situation` é alcançável; resposta 501 segue RFC 9457; OpenAPI e tipos gerados.
- **Exemplo:** `GET /api/v1/portfolio/situation` com sessão → 501; link inválido → 404; 21ª tentativa inválida → 429.
- **Arquivos:** `src/lastro/api/{public_question,question,rule_account,export,situation,client_admin}_routes.py`, `app.py`, `public_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts`.
- **Reaproveitar:** `AuthorizedClient`, `require_signed_in_member`, `live_scope`, `problem`. **Não criar:** segunda lógica de autorização. **Fora:** serviços de perguntas, contas, exportação e cadastro.
- **Prova:** `pytest tests/api/test_api_final_stubs.py -q` e `pnpm run gerar:api`.

## [ ] T3 · Preservar a ficha do cliente com seções próprias
- **Critério:** c4. **Regra:** o contador continua vendo os mesmos dados, gerando e invalidando o link e abrindo a revisão.
- **Aceite:** `ClientDetails` mantém chamadas, estados, mensagens e navegação; `ClientHeader`, `LinkSection`, `RuleAccountsSection`, `PartnersSection` e `BankAccountsSection` têm arquivos separados; as seções futuras só exibem título até a ficha dona.
- **Exemplo:** link gerado em `MM/AAAA` continua aparecendo e pode ser invalidado; carteira vazia continua igual.
- **Arquivos:** `web/src/pages/accountant/ClientDetails.tsx`, `web/src/pages/accountant/client/*.tsx`.
- **Reaproveitar:** `AppShell`, `copy.accountant`, tokens CSS existentes. **Não criar:** requisições repetidas em cada seção. **Fora:** configuração real de regras ou cadastro.
- **Referência visual:** `docs/design/base-visual/DESIGN.md` e ficha atual do cliente; estados atuais de carregamento, erro e vazio permanecem.
- **Prova:** `pytest tests/web -q` e `pytest tests/web/test_web_final_base.py::test_nuc07_c4_telas_atuais_inalteradas -q`.

## [ ] T4 · Abrir páginas e componentes vazios com copy documentada
- **Critério:** c5. **Regra:** as próximas fichas encontram as rotas e os arquivos de tela preparados, sem prometer comportamento ainda inexistente.
- **Aceite:** rotas de perguntas e exportação abrem títulos; `SituationColumn` e `ClientAnswerNote` existem; texto em JSON de copy e seções correspondentes no `microcopy.md`; sem literal de interface no JSX.
- **Exemplo:** `/contador/clientes/ID/exportacao/2026-11` abre “Exportação” sem fazer download; link do cliente mostra a seção de perguntas preparada.
- **Arquivos:** `web/src/router.tsx`, `web/src/pages/client/ClientQuestions.tsx`, `web/src/pages/accountant/ExportPage.tsx`, `SituationColumn.tsx`, `review/ClientAnswerNote.tsx`, `web/src/copy/*.json`, `docs/design/microcopy.md`.
- **Reaproveitar:** `AppShell`, `PhoneShell`, tokens existentes. **Não criar:** fluxo real de exportação ou perguntas. **Fora:** novas escolhas de visual; referência à estrutura atual e `docs/design/base-visual/DESIGN.md`.
- **Prova:** `pytest tests/web/test_web_final_base.py::test_nuc07_c5_paginas_novas_abrem -q` e `pytest tests/web -q`.

## [ ] T5 · Verificar e entregar
- **Critérios:** c1–c5. **Aceite:** testes de produção não foram alterados depois do commit de T1; OpenAPI e schema regenerados; `hx check-clean` e `hx verify` verdes; `hx feature verify NUC-07` grava `passing`; progress atualizado; PR para `developer`.
- **Prova:** `python tools/harness.py check-clean`, `python tools/harness.py verify`, `python tools/harness.py feature verify NUC-07`.
