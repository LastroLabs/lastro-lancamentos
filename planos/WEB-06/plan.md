# Plan — WEB-06 · Página do cliente responsiva e link público

**Status:** pronto para revisão
**Branch:** `feat/WEB-06-pagina-do-cliente-responsiva-e-link-publ` · **Data:** 06/12/2026 · **Responsável:** marrathomaz
**Tasks:** `planos/WEB-06/tasks.md`

## 1. A decidir (humano)

| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | Qual túnel documentar para a apresentação (`[definir: cloudflared ou ngrok]` no contexto da WEB-06)? | ATENÇÃO | `cloudflared` (alinha com `trycloudflare.com` no c6) | marrathomaz / integrador |
| 2 | Confirma as props opcionais `apiClient`, `code` e `refreshKey` em `ClientQuestions` para a REV-02? | ATENÇÃO | Aceitar opcionais agora para a REV-02 não editar `ClientUpload.tsx` | Raissa / marrathomaz |
| 3 | Manter `ofxFile` ("Arquivo OFX") e `chooseOfxFile` intactos e mostrar a ajuda OFX/PDF em `copy.client.fileHint`? | ATENÇÃO | Sim — cumpre c2 sem alterar testes de WEB-02 e WEB-04 fora da R16 | marrathomaz |
| 4 | Aprova este plano e as tarefas antes do commit de testes (T1)? | Processo obrigatório | Aprovar o plano e as decisões D1–D5 | marrathomaz |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma. Os 7 critérios e comandos de `features/WEB-06.json` cobrem a entrega e respeitam R21 e F3.

## 2. Decisões tomadas pelo agente

### D1 · Layout fluido sem `PhoneShell`, preservando marca, tema e rodapé do MIV
- **Alternativas:** A) Remover `PhoneShell.tsx` e `.phone*`, usando coluna única fluida em `ClientUpload.tsx` (320–1280 px, `max-width: 600px`, cabeçalho discreto com `Brand` + `ThemeToggle` ≥ 44 px, rodapé com `copy.general.madeWith` + `Brand`) · B) Remover cabeçalho e rodapé, deixando só `<main>` · C) Manter `PhoneShell.tsx` alterando apenas CSS.
- **Escolhida:** A — cumpre c1 ("Nenhum elemento do `PhoneShell`"), evita rolagem horizontal em 320 px, mantém identidade do MIV (p. 2 e 12) e tema claro/noturno, e assegura alvos de toque ≥ 44 px.
- **Fontes:** `features/WEB-06.json` (c1), `lastro_onda_final/docs/contexto/WEB-06.md` §6, `DESIGN.md` (§2, §6, §10), MIV (p. 2, 8–9, 12), `web/src/components/PhoneShell.tsx`, `web/src/styles/base.css:2349-2533`.
- **Impacto:** T1, T2, c1.
- [x] confirmar

### D2 · Ajuda OFX/PDF em `copy/client.json` preservando `copy/general.json` (R16/R20)
- **Alternativas:** A) `accept=".ofx,.pdf"` em `UploadForm.tsx` e ajuda visível `"Envie o extrato em OFX ou o PDF do extrato mensal do banco."` em `copy.client.fileHint` (e `microcopy.md` §Cliente), mantendo `copy.general.ofxFile` e `chooseOfxFile` · B) Alterar também `ofxFile` e `chooseOfxFile` em `copy/general.json` (exigiria editar `web02_componentes.test.tsx` e 3 linhas extras de `web04_cliente.test.tsx` fora da R16).
- **Escolhida:** A — atende c2, respeita R11/R20 e restringe a R16 apenas a `web/tests/web04_cliente.test.tsx:98`.
- **Fontes:** `web/src/components/UploadForm.tsx`, `web/tests/web04_cliente.test.tsx:69,82,98,226`, `web/tests/web02_componentes.test.tsx:29,32,37`, `lastro_onda_final/docs/contexto/WEB-06.md` §6–§7.
- **Impacto:** T1, T3, c2.
- [x] confirmar

### D3 · Exibir `warnings` como prop opcional de `UploadResult`, logo após o sucesso
- **Alternativas:** A) Prop opcional `warnings?: readonly string[]` em `UploadResult` (padrão `[]`), renderizando cada aviso com `<Banner kind="warning" role="status">` após o banner de sucesso; `ClientUpload` grava `data.warnings ?? []` e limpa em `sendAnother` · B) Renderizar avisos diretamente em `ClientUpload` fora de `UploadResult`.
- **Escolhida:** A — segue o contexto da WEB-06 (§6 e §9), garante a ordem sucesso → aviso (c3), reaproveita `Banner` (`--peb`/`--pe`) e mantém retrocompatibilidade com testes existentes da WEB-02 e WEB-04 que omitem `warnings`.
- **Fontes:** `web/src/components/UploadResult.tsx`, `web/src/components/Banner.tsx`, `web/src/api/schema.d.ts:1535-1544`, `DESIGN.md` (§2.2, §6).
- **Impacto:** T1, T3, c3.
- [x] confirmar

### D4 · Função pura `buildPublicUrl` em `web/src/format/publicUrl.ts`
- **Alternativas:** A) Criar `buildPublicUrl(path)` em `web/src/format/publicUrl.ts` lendo `import.meta.env.VITE_PUBLIC_APP_URL` (trim e remoção de barras finais; fallback `window.location.origin`), usada em `ClientDetails.tsx` e `InvitationPanel.tsx` · B) Duplicar a lógica nos dois componentes · C) Colocar em `web/src/api/` (área vigiada por `test_web_foundation.py:259`).
- **Escolhida:** A — centraliza a regra de D29, respeita o desenho da NUC-07 (onde `ClientDetails` calcula `address` para `LinkSection` e `copyLink`) e mantém `web/src/api/` só para HTTP.
- **Fontes:** `web/src/pages/accountant/ClientDetails.tsx:154`, `web/src/pages/accountant/client/LinkSection.tsx`, `web/src/components/InvitationPanel.tsx:24`, `web/src/api/client.ts:17`, `DECISIONS.md` §17 (D29).
- **Impacto:** T1, T4, c5, c6.
- [x] confirmar

### D5 · Props opcionais em `ClientQuestions` para desacoplar da REV-02
- **Alternativas:** A) `ClientUpload` passa `apiClient`, `code` e `refreshKey` (incrementado a cada envio 201) para `ClientQuestions`, que aceita essas props como opcionais mantendo o placeholder atual · B) Manter `<ClientQuestions />` sem props (a REV-02 precisaria alterar `ClientUpload.tsx`).
- **Escolhida:** A — cumpre c4 nos dois momentos (ao abrir o link e após o envio) e reduz conflito futuro com a REV-02 em `ClientUpload.tsx` (R11).
- **Fontes:** `web/src/pages/client/ClientUpload.tsx:140`, `web/src/pages/client/ClientQuestions.tsx`, `lastro_onda_final/docs/contexto/WEB-06.md` §9, `lastro_onda_final/docs/contexto/REV-02.md` §6.
- **Impacto:** T1, T2, c4.
- [x] confirmar

## 3. Resumo e abordagem

Tornar a página pública do cliente (`/enviar/:token`) responsiva sem moldura de celular, aceitando OFX e PDF com ajuda visível, exibindo avisos do servidor e mantendo o espaço de perguntas montado; configurar o prefixo público `VITE_PUBLIC_APP_URL` no link do cliente e no convite de contador.

1. Em T1, criar `tests/web/test_web_client_responsive.py` (c1–c4), `tests/web/test_web_public_link_url.py` (c5–c7) e os respectivos testes Vitest em `web/tests/`, além do ajuste R16 em `web/tests/web04_cliente.test.tsx:98`; validar falhas esperadas e fazer commit só de testes.
2. Em T2, remover `PhoneShell.tsx` e os estilos `.phone*`, substituir por layout responsivo fluido (320–1280 px, toque ≥ 44 px) em `ClientUpload.tsx` e `base.css`, mantendo `ClientQuestions` montada abaixo do conteúdo com `refreshKey`.
3. Em T3, atualizar `UploadForm.tsx` (`accept=".ofx,.pdf"`, ajuda visível, botão remover ≥ 44 px), `UploadResult.tsx` (renderizar `warnings` após sucesso), `copy/client.json` e `docs/design/microcopy.md` (§Cliente).
4. Em T4, criar `web/src/format/publicUrl.ts`, aplicá-lo em `ClientDetails.tsx` e `InvitationPanel.tsx`, documentar `VITE_PUBLIC_APP_URL=` vazio em `web/.env.example` e registrar o uso em `docs/modulos/web.md`.
5. Em T5–T6, realizar conferência manual responsiva (320, 390 e 1280 px), lint, build e `hx check-clean` / `hx verify` / `hx feature verify WEB-06`.

## 4. Contexto encontrado

- **Ficha e progresso:** `features/WEB-06.json` (`in_progress`, onda 4, responsável `marrathomaz`) e `progress/WEB-06.md`.
- **Dependências:** `NUC-07` (`passing`, mergeada em `c5834d9`; sem dependências próprias). Lidos `planos/NUC-07/plan.md` (status no arquivo ficou `pronto para revisão`, embora `progress/NUC-07.md` registre aprovação pela responsável no chat) e `progress/NUC-07.md`. Conferência com o código: D3 da NUC-07 (`ClientDetails` mantém estado e passa `address` a `LinkSection`) **confere** (`ClientDetails.tsx:154`, `LinkSection.tsx:12`). `ENV-05` já mergeou (`5b18225`): `StatementResponse.warnings: string[]` já existe em `web/src/api/schema.d.ts:1535-1544`.
- **Onda 4 lida:** `lastro_onda_final/docs/contexto/WEB-06.md`, `README.md`, `plano_onda_final_v1_4.md` (§2, §4–§8, §9.4, §17) e `onda_final_para_colar.md`. As decisões já estão coladas em `docs/decisoes/DECISIONS.md` §17. Lido também `lastro_onda_final/docs/contexto/REV-02.md` por compartilhar `ClientQuestions.tsx` e `copy/client.json` (sem `planos/REV-02/plan.md` ainda).
- **Entradas do `DECISIONS.md`:** §17 `W2`/`W3` (Vitest compartilhado em `tests/web/conftest.py`, nota sobre PR #150 já mergeado), `D29` (convite usa `VITE_PUBLIC_APP_URL`), `F3` (ficha densa > 4 critérios sem achado de tamanho), `R16`/`R20`/`R21`.
- **Base visual lida:** `DESIGN.md`, MIV completo (15 páginas), `Lastro_site.html` e `Lastro_cliente.html` (CSS/JS sem `@font-face`), `docs/design/microcopy.md` e `docs/modulos/web.md`. A página `/enviar/:token` apoia-se em `Lastro_cliente.html` (telas L1–L6, sem moldura arredondada) e nos tokens/acessibilidade de `DESIGN.md` (§2–§3, §6, §10) e MIV (p. 2–14); os links do contador e do chefe mantêm as telas existentes de `ClientDetails` e `Team`.
- **Código relacionado:** `web/src/pages/client/ClientUpload.tsx`, `ClientQuestions.tsx`, `web/src/components/PhoneShell.tsx` (usado só por `ClientUpload`), `UploadForm.tsx`, `UploadResult.tsx`, `Banner.tsx`, `InvitationPanel.tsx`, `web/src/pages/accountant/ClientDetails.tsx`, `LinkSection.tsx`, `web/src/styles/base.css`, `web/.env.example`, `tests/web/conftest.py`.
- **Reaproveitar:** `Banner` (`kind="warning"`), `ThemeToggle`, `Brand`, `Icon`, tokens CSS de `base.css`, fixture `vitest_run` de `tests/web/conftest.py`.
- **Não criar:** nova cópia de banner de aviso, novos tokens fora de `DESIGN.md`, tipos manuais em `web/src/api/` ou dependência nova (R15).
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)

- 05/12 · D29 (`DECISIONS.md` §17): convite de contador também usa `VITE_PUBLIC_APP_URL`.
- 05/12 · F3 (`DECISIONS.md` §17): WEB-06 junta WEB-06 + ACE-07 em ficha densa (7 critérios).
- 05/12 · R16/R20/R21 (`DECISIONS.md` §17): atualizar `web/tests/web04_cliente.test.tsx:98` no commit de testes; textos de tela em `copy/client.json` e `microcopy.md` (§Cliente); evidência visual em 320/390/1280 px é manual.
- 06/12 . `cloudflared` (alinha com `trycloudflare.com` no c6) (pergunta 1, Thomaz).
- 06/12 . Aceitar opcionais agora para a REV-02 não editar `ClientUpload.tsx` (pergunta 2, Thomaz).
- 06/12 . Sim — cumpre c2 sem alterar testes de WEB-02 e WEB-04 fora da R16 (pergunta 3, Thomaz).



## 6. Avaliação da ficha

| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Divergência contexto × código: `address` do link do cliente é montado em `ClientDetails.tsx:154` (não em `LinkSection.tsx`, que só exibe a prop), e `InvitationPanel.tsx` fica em `web/src/components/`. Sugestão: atualizar o contexto se necessário; o código prevalece. | ATENÇÃO | c5, c6 |
| 2 | Divergência base visual × ficha: `DESIGN.md` (§4–§5) e MIV (p. 8–9, 12) citam moldura de 360 px / raio 24 px no desktop; `Lastro_cliente.html` e c1 da WEB-06 removem a moldura. A ficha prevalece. | ATENÇÃO | c1 |
| 3 | Botões secundários na página do cliente (`.phone-head .theme-toggle` 34 px e remover arquivo `.button-small` 32 px em `UploadForm.tsx`) estão abaixo de 44 px. Corrigir em T2/T3. | ATENÇÃO | c1 |
| 4 | `web02_componentes.test.tsx` e `web04_cliente.test.tsx:69,82,226` fixam `"Arquivo OFX"` e `"Escolha o arquivo OFX do extrato."` (fora da R16). D2 preserva esses textos e exibe a ajuda OFX/PDF. | ATENÇÃO | c2 |
| 5 | c4 (`ClientQuestions` já montada pela NUC-07 em `ClientUpload.tsx:140`) e c5 (comportamento padrão atual) já passam parcialmente antes do código; T1 ainda falha nos demais critérios (c1, c2, c3, c6, c7). | ATENÇÃO | c4, c5 |
| 6 | Testes antigos de WEB-04 (`web04_cliente.test.tsx:175,210,272`) e WEB-02 (`web02_componentes.test.tsx:44`) omitem `warnings`; `ClientUpload` e `UploadResult` devem aceitar `warnings` ausente/vazio. | ATENÇÃO | c3 |
| 7 | Túnel da demo em aberto (`[definir: cloudflared ou ngrok]`) e capturas 320/390/1280 px como evidência manual (R21). | ATENÇÃO | c1, c7 |

## 7. Riscos

- Quebrar `test_web01_textos_de_tela_centralizados_no_microcopy` por texto literal em JSX ou falta no `microcopy.md` → colocar toda copy nova em `copy/client.json` e espelhar exatamente em `docs/design/microcopy.md` (§Cliente).
- Quebrar testes existentes de `web02_componentes`, `web03_link`, `web04_cliente` ou `nuc07_foundation` → manter props opcionais, usar `data.warnings ?? []`, preservar `ofxFile`/`chooseOfxFile` e rodar `pytest tests/web -q`.
- Barra dupla (`//enviar/...`) ou espaço em `VITE_PUBLIC_APP_URL` → normalizar com `.trim().replace(/\/+$/, "")` em `buildPublicUrl` e cobrir em c6.
- Estouro horizontal em 320 px (nomes longos de arquivo/cliente ou URLs) → usar `min-width: 0`, `overflow-wrap: anywhere` e checar em 320/390/1280 px no Chrome (T5).
- Vazamento de segredo/valor real em `web/.env.example` → deixar `VITE_PUBLIC_APP_URL=` vazio e rodar `hx check-clean`.

## 8. Aprovação

- [x] Perguntas da seção 1 revisadas (sem BLOQUEANTES abertos)
- [x] Decisões D1–D5 confirmadas
- [x] Plan e tasks revisados por marrathomaz em 06/12/2026
