# Tasks — WEB-06 · Página do cliente responsiva e link público

**Plan:** `planos/WEB-06/plan.md` · **Ficha:** `features/WEB-06.json`
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/` nem `web/tests/`)

---

## [ ] T1 · Escrever os testes dos critérios (e ajuste R16)
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio (em linguagem simples):** provar automaticamente que a página pública do cliente não usa moldura de celular, aceita OFX e PDF com texto de ajuda visível, exibe os avisos devolvidos no envio depois da confirmação, mantém o bloco de perguntas montado ao abrir o link e após enviar, e que os links do cliente e do convite respeitam `VITE_PUBLIC_APP_URL` (com fallback para a origem atual e documentação vazia em `web/.env.example`).
- **Critérios de aceite:**
  - [ ] Existem as 4 funções em `tests/web/test_web_client_responsive.py` (`test_web06_c1_sem_moldura`, `test_web06_c2_aceita_ofx_pdf`, `test_web06_c3_mostra_avisos`, `test_web06_c4_monta_perguntas`) e as 3 em `tests/web/test_web_public_link_url.py` (`test_web06_c5_link_sem_configuracao_nada_muda`, `test_web06_c6_link_configuracao`, `test_web06_c7_variavel_documentada`)
  - [ ] Existem os testes Vitest correspondentes em `web/tests/web06_client_responsive.test.tsx` (c1–c4) e `web/tests/web06_public_link_url.test.tsx` (c5–c6), seguindo o padrão `vitest_run` de `tests/web/conftest.py`
  - [ ] Ajuste R16 aplicado em `web/tests/web04_cliente.test.tsx:98` (`accept` esperado `".ofx,.pdf"`)
  - [ ] c1, c2, c3, c6 e c7 falham hoje pelo comportamento ausente; só dados sintéticos (`abc123`, `CLIENTE SINTETICO 1`, `https://exemplo.trycloudflare.com/`)
- **Exemplos:** c1: abrir `/enviar/abc123` → sem `.phone-wrap`, `.phone`, `.phone-head`, `.phone-main`, `.phone-foot` e sem `PhoneShell.tsx` importado; c2: `input[type=file]` com `accept=".ofx,.pdf"` e texto `"Envie o extrato em OFX ou o PDF do extrato mensal do banco."` visível; c3: `POST /statements` 201 com `warnings: ["Este extrato cobre só parte do mês."]` → banner de sucesso aparece antes do banner de aviso no DOM; c4: heading `"Perguntas"` presente ao abrir o link válido e após envio 201 (abaixo do resultado), ausente em link 404; c5: sem `VITE_PUBLIC_APP_URL` em `http://localhost:5173` → `http://localhost:5173/enviar/abc123`; c6: `VITE_PUBLIC_APP_URL="https://exemplo.trycloudflare.com/"` → `https://exemplo.trycloudflare.com/enviar/abc123` no link do cliente e `https://exemplo.trycloudflare.com/convite/codigo-teste` no convite (cópia usa o mesmo endereço); c7: `web/.env.example` contém linha `VITE_PUBLIC_APP_URL=` vazia
- **Arquivos:** `tests/web/test_web_client_responsive.py`, `tests/web/test_web_public_link_url.py`, `web/tests/web06_client_responsive.test.tsx`, `web/tests/web06_public_link_url.test.tsx`, `web/tests/web04_cliente.test.tsx` (R16, linha 98)
- **Fora do escopo:** código de produção em `web/src/`, `web/.env.example`, `docs/`
- **Pronto quando:** `docker compose run --rm --user $(id -u):$(id -g) dev pytest tests/web/test_web_client_responsive.py tests/web/test_web_public_link_url.py -q` executa todos os 7 testes com as falhas esperadas (c1, c2, c3, c6, c7)

## [ ] T2 · Remover `PhoneShell`, aplicar layout responsivo fluido e montar `ClientQuestions`
- **Critérios da ficha:** c1, c4
- **Regra de negócio (em linguagem simples):** o cliente acessa o link tanto no celular pequeno quanto no computador; a página precisa preencher bem qualquer largura (320 a 1280 px) em coluna única sem moldura artificial de telefone, sem rolagem horizontal e com botões fáceis de tocar, mantendo o espaço das perguntas visível quando o link é válido (na abertura e após o envio).
- **Base visual e estados:** seguir `DESIGN.md` (§2 tokens `--bg`, `--surf`, `--ink`, `--ink2`, `--bd`, `--bds`, `--act`; §3 `h1` 24 px e texto 16 px na tela do cliente; §6 `.button-large` 52 px; §10 alvos ≥ 44 px e claro/noturno), MIV (p. 2, 8–9, 12) e `Lastro_cliente.html` (sem moldura arredondada). Estados obrigatórios: carregando (`copy.client.loading`), vazio sem contas (`copy.client.noAccounts`), link inválido/erro (`copy.client.invalidLink` ou detalhe da API), formulário, enviado (`UploadResult`) e perguntas (`ClientQuestions`). Nenhum texto literal em JSX; todo texto vem de `web/src/copy/` e `docs/design/microcopy.md`.
- **Critérios de aceite:**
  - [ ] `web/src/components/PhoneShell.tsx` removido e nenhuma classe `.phone*` restante em `ClientUpload.tsx` ou `base.css`
  - [ ] Layout em coluna única fluida de 320 a 1280 px (`max-width: 600px`, padding fluido, `min-width: 0`, `overflow-wrap: anywhere`), cabeçalho discreto com `Brand` + `ThemeToggle` (≥ 44 px) e rodapé com `copy.general.madeWith` + `Brand`
  - [ ] `ClientQuestions` renderizada abaixo do formulário (ao abrir link válido) e abaixo do `UploadResult` (após envio 201), oculta em erro 404/carregamento, recebendo `apiClient`, `code` e `refreshKey` opcionais
- **Exemplos:** link válido → exibe título, cliente/competência, validade, formulário e seção `Perguntas`; envio 201 → exibe `UploadResult` e seção `Perguntas` abaixo; link 404 → exibe aviso de erro sem formulário nem `Perguntas`
- **Arquivos:** `web/src/pages/client/ClientUpload.tsx`, `web/src/pages/client/ClientQuestions.tsx`, `web/src/styles/base.css`, remover `web/src/components/PhoneShell.tsx`
- **Reaproveitar:** `Brand`, `ThemeToggle`, `Banner`, `Icon`, tokens CSS de `base.css` · **Não criar:** novo shell ou novos tokens fora de `DESIGN.md`
- **Fora do escopo:** implementar busca/resposta de perguntas em `ClientQuestions` (é da REV-02)
- **Decisões relacionadas:** D1, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm --user $(id -u):$(id -g) dev pytest tests/web/test_web_client_responsive.py::test_web06_c1_sem_moldura tests/web/test_web_client_responsive.py::test_web06_c4_monta_perguntas -q` passam

## [ ] T3 · Aceitar OFX e PDF com ajuda visível e exibir avisos no `UploadResult`
- **Critérios da ficha:** c2, c3
- **Regra de negócio (em linguagem simples):** o cliente deve poder escolher arquivos `.ofx` ou `.pdf` sabendo claramente quais formatos enviar, e após um envio aceito que contenha avisos (como extrato cobrindo só parte do mês) precisa ver primeiro a confirmação de recebimento e logo abaixo cada aviso em destaque de atenção.
- **Base visual e estados:** seguir `DESIGN.md` (§2.2 `--ink2`, `--ok`/`--okb`, `--pe`/`--peb`; §6 dica `.hint` 13 px abaixo do campo e aviso `.ban.warning` com ícone, sem borda colorida) e MIV (p. 4, 11). Estados no `UploadForm`: sem arquivo, arquivo escolhido (botão remover ≥ 44 px), erro de validação (dica + erro combinados em `aria-describedby`), enviando (`busy`). Estados no `UploadResult`: sucesso sem avisos, sucesso com 1 ou mais avisos (na ordem), recusa. Textos em `web/src/copy/client.json` e `docs/design/microcopy.md` (§Cliente, R20).
- **Critérios de aceite:**
  - [ ] `UploadForm` define `accept=".ofx,.pdf"` e exibe `copy.client.fileHint` (`"Envie o extrato em OFX ou o PDF do extrato mensal do banco."`) visível e ligada ao campo
  - [ ] Botão de remover arquivo em `UploadForm` tem área de toque ≥ 44 px; `copy.general.ofxFile` e `copy.general.chooseOfxFile` seguem intactos
  - [ ] `UploadResult` aceita `warnings?: readonly string[]` (padrão `[]`) e exibe cada aviso em `<Banner kind="warning" role="status">` após o banner de sucesso; `ClientUpload` passa `data.warnings ?? []` e limpa ao clicar em `"Enviar outro extrato"`
  - [ ] `docs/design/microcopy.md` (§Cliente) lista `fileHint` exatamente igual a `web/src/copy/client.json`
- **Exemplos:** 201 com `warnings: ["Este extrato cobre de 05/11 a 25/11."]` → banner verde de sucesso seguido de banner âmbar com o aviso; 201 sem `warnings` (ou `[]`) → só banner de sucesso; erro de validação sem arquivo → mantém a ajuda visível e mostra o erro
- **Arquivos:** `web/src/components/UploadForm.tsx`, `web/src/components/UploadResult.tsx`, `web/src/pages/client/ClientUpload.tsx`, `web/src/styles/base.css`, `web/src/copy/client.json`, `docs/design/microcopy.md`
- **Reaproveitar:** `Banner` (`kind="warning"`), `.hint`, `.result` · **Não criar:** novo componente de alerta nem textos fora de `copy/`
- **Fora do escopo:** alterar mensagens de recusa do backend ou `copy/general.json`
- **Decisões relacionadas:** D2, D3 (`plan.md`)
- **Pronto quando:** `docker compose run --rm --user $(id -u):$(id -g) dev pytest tests/web/test_web_client_responsive.py tests/web/test_web04_tela_do_cliente.py tests/web/test_web_foundation.py::test_web01_textos_de_tela_centralizados_no_microcopy -q` passam

## [ ] T4 · Configurar `VITE_PUBLIC_APP_URL` no link do cliente, convite e `.env.example`
- **Critérios da ficha:** c5, c6, c7
- **Regra de negócio (em linguagem simples):** quando o sistema está acessível pela internet via túnel ou domínio público, o link copiado pelo contador para o cliente e o link de convite gerado pelo chefe devem usar esse endereço público em vez de `localhost`, sem barra duplicada; sem a variável configurada, tudo continua usando o endereço atual do navegador.
- **Critérios de aceite:**
  - [ ] `buildPublicUrl(path)` em `web/src/format/publicUrl.ts` lê `import.meta.env.VITE_PUBLIC_APP_URL`, remove espaços e barras finais (`/+`), cai para `window.location.origin` se vazia e evita barra dupla
  - [ ] `ClientDetails.tsx` usa `buildPublicUrl` para montar o `address` exibido em `LinkSection` e copiado por `copyLink`
  - [ ] `InvitationPanel.tsx` usa `buildPublicUrl` para montar o `address` exibido e copiado no convite (D29)
  - [ ] `web/.env.example` documenta `VITE_PUBLIC_APP_URL=` vazio (sem valor nem segredo) e `docs/modulos/web.md` registra o uso da variável e do túnel escolhido na pergunta 1 do plano
- **Exemplos:** sem `VITE_PUBLIC_APP_URL` em `http://localhost:5173` → `http://localhost:5173/enviar/abc123`; `VITE_PUBLIC_APP_URL="https://exemplo.trycloudflare.com/"` → `https://exemplo.trycloudflare.com/enviar/abc123` e `https://exemplo.trycloudflare.com/convite/codigo-teste`; `VITE_PUBLIC_APP_URL="   "` → fallback para `window.location.origin`
- **Arquivos:** `web/src/format/publicUrl.ts` (novo), `web/src/pages/accountant/ClientDetails.tsx`, `web/src/components/InvitationPanel.tsx`, `web/.env.example`, `docs/modulos/web.md`
- **Reaproveitar:** `ClientDetails`, `LinkSection`, `InvitationPanel` · **Não criar:** lógica duplicada de origem nem arquivo em `web/src/api/`
- **Fora do escopo:** alterar rotas da API, `docker-compose.yml` ou configurar túnel em servidor de produção
- **Decisões relacionadas:** D4 (`plan.md`), D29 (`DECISIONS.md`)
- **Pronto quando:** `docker compose run --rm --user $(id -u):$(id -g) dev pytest tests/web/test_web_public_link_url.py -q` passa

## [ ] T5 · Evidência manual responsiva (320, 390 e 1280 px) e suíte web completa
- **Critérios da ficha:** evidência manual do plano (R21) e não-regressão de c1–c7
- **Regra de negócio (em linguagem simples):** garantir visualmente no navegador que a página do cliente não quebra nem cria rolagem lateral em telas estreitas ou largas, nos modos claro e noturno, e que o bundle compila sem erros de tipo ou lint.
- **Critérios de aceite:**
  - [ ] Verificação visual no Chrome em 320 px, 390 px e 1280 px (claro e noturno, só dados sintéticos) confirmando coluna única, sem rolagem horizontal e toque ≥ 44 px; registrar resultado/capturas no PR (ou nota em `progress/WEB-06.md`)
  - [ ] `pnpm run lint`, `pnpm run build` e `pytest tests/web -q` passam sem erros
- **Arquivos:** nenhum arquivo de código (apenas verificação)
- **Fora do escopo:** adicionar capturas ou arquivos reais no repositório (regra 1 / `SECURITY.md`)
- **Pronto quando:** `docker compose run --rm --user $(id -u):$(id -g) dev sh -c 'cd web && pnpm run lint && pnpm run build'` e `docker compose run --rm --user $(id -u):$(id -g) dev pytest tests/web -q` terminam com código 0

## [ ] T6 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/ web/tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify WEB-06` grava `passing`
- **Pronto quando:** os comandos do `hx` terminam com código 0 e `features/WEB-06.json` é gravada como `passing` pelo script
