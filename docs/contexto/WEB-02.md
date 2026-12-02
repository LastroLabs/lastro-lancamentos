# WEB-02 · TELAS DO CONTADOR: contexto para implementação

**Dono:** jvsauma · **Janela:** Qua 15h → madrugada (WEB-02 primeiro, depois o link) · **Módulo da ficha:** `web` (toca também `tests/web/` e `docs/design/microcopy.md`) · **Junta:** WEB-02 e WEB-03 do plano v0.3 · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

Hoje as telas são só um título. Esta ficha dá ao contador:
- entrar e sair;
- a carteira;
- a página do cliente com as contas bancárias;
- gerar, copiar e invalidar o link do mês.

Ela também cria os **componentes de apresentação** do envio e da revisão (só props, sem chamar API). Com eles, a Raissa (WEB-04) e o Arthur (WEB-05) montam as telas deles na quinta de manhã sem esperar nada além das rotas.

## 1. Onde entra na demo

São os primeiros minutos da apresentação: o contador entra, abre o cliente, vê as contas, gera o link e copia. Na quinta, a página do cliente ganha o botão "Revisar" da WEB-05.

## 2. Dependências

- **`depende_de` (`passing`):** WEB-01 (Vite, router, cliente `openapi-fetch`, copy), ACE-01 (sessão), CAD-03 (clientes), CAD-04 (contas).
- **WIP:** a DB-05 (sua) precisa estar mergeada antes do `hx feature start WEB-02`.
- **Empilhada sobre:** ACE-05, só nos critérios c6 a c9 (as rotas do link no `schema.d.ts`). Faça c1 a c5 primeiro.
- **Desbloqueia:** WEB-04 (`UploadForm`, `UploadResult`) e WEB-05 (`ReviewBoard`, `AccountPicker`, `SourceBadge`). **Empurre os componentes cedo**, mesmo antes do link.

## 3. O que já existe

| Onde | O que importa |
|---|---|
| `web/src/router.tsx` | `createAppRouter({ history, apiClient })`; rotas `/`, `/entrar`, `/convite/$token`, `/chefe`, `/contador`, `/enviar/$token`. Crie as rotas novas aqui, recebendo o `apiClient` como a `Home` recebe |
| `web/src/api/client.ts` | `createApiClient({ baseUrl, fetch })` com `openapi-fetch`. O `fetch` falso dos testes entra aqui |
| `web/src/api/schema.d.ts` | Gerado. Rotas que já existem: `POST/GET/DELETE /api/v1/session`, `GET /api/v1/clients`, `GET /api/v1/clients/{client_id}` (com sócios), `GET /api/v1/clients/{client_id}/bank-accounts`. As do link (`POST /clients/{id}/links`, `DELETE /clients/{id}/links/{link_id}`) chegam com a ACE-05 |
| `web/src/copy/*.json` e `index.ts` | Todo texto de tela. **Cada texto novo também entra em `docs/design/microcopy.md`, igual, na seção do papel** |
| `web/tests/home.test.tsx` | Como testar com API falsa: `createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch })`, `createMemoryHistory`, `RouterProvider`, `screen.findByText` |
| `web/tests/routes.test.tsx` (WEB-01, `passing`) | **Não pode quebrar:** sem API, `/contador` mostra "Área do contador", `/chefe` mostra "Área do chefe" e `/entrar` mostra "Entrar" |
| `tests/web/test_web_foundation.py` | `_run`, `_install`, `_run_component_tests(test_file, report_dir)`: roda um arquivo do Vitest com relatório JSON e exige todos os testes do arquivo `passed`. `test_web01_textos_de_tela_centralizados_no_microcopy` varre `pages/` e `components/` atrás de texto literal em JSX |
| `docs/modulos/web.md` | Como rodar no contêiner (`--user`), `gerar:api`, armadilhas (`git worktree`, Biome 120 colunas) |
| Rotas da API | Login: `POST /session {username, password}` → 200 `{username, name, role: "manager"\|"accountant", firm_id, firm_name}`; 401 `detail` "Usuário ou senha incorretos."; 401 "Sua sessão terminou. Entre de novo."; 401 "Entre para continuar." |

## 4. O que criar

### 4.1 Infra

- **`web/vite.config.ts`:** `server.proxy["/api"] = process.env.LASTRO_API_PROXY ?? "http://localhost:8000"`. Dentro do contêiner `dev`, a API é `http://host.docker.internal:8000`; documente em `docs/modulos/web.md`.
- **`web/.env.example`:** `VITE_API_URL=` (vazio = mesma origem). Já está assim; o c1 confere.
- **`web/src/format/formatMoney.ts`:** `formatMoney(cents: number): string`. Só aritmética inteira: `Number.isInteger` ou erro; o mesmo formato do `format_brl` (`"R$ -611,63"`, `"R$ 10.213,92"`).
- **`web/src/format/formatDate.ts`:** `"2026-12-10T17:05:00Z"` → `"10/12/2026"` no fuso de São Paulo (`Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo" })`).
- **`web/src/api/problem.ts`:** `problemMessage(error, response)`. Usa o `detail` do problem+json quando há; com 403 usa o texto da P-09; em falha de rede (o `fetch` lança), "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo."

### 4.2 Telas

| Rota | O que faz |
|---|---|
| `/entrar` | Formulário usuário e senha → `POST /session`. Sucesso: `manager` → `/chefe`, `accountant` → `/contador`. Erro: o `detail`. Se veio de sessão vencida, mostra o motivo (passe por estado da navegação ou por `?motivo=`) |
| `/contador` e `/chefe` | Título que já existe ("Área do contador" / "Área do chefe") + carteira (`GET /clients`), cada cliente com link para `/contador/clientes/$clientId` + botão Sair (`DELETE /session` → `/entrar`). Sem sessão (401), vai para `/entrar`. **O título aparece antes da resposta da API**; em falha de rede, mostra a mensagem e não redireciona (assim o teste de rotas da WEB-01 continua verde) |
| `/contador/clientes/$clientId` | Nome do cliente (`GET /clients/{id}`), contas (`GET /clients/{id}/bank-accounts`) como "Conta movimento · 001 Banco do Brasil S.A.", e o painel do link (4.3). 404 → "Você não tem acesso a este cliente." (o `detail`) |

O chefe usa a mesma página do cliente: se não for o responsável, a API devolve 403 e a tela mostra o texto da P-09.

### 4.3 Painel do link (era a WEB-03)

- **Competência:** padrão é o mês anterior ao de hoje, como `MM/AAAA`. O "hoje" vem de uma prop `now?: Date` (testes passam 01/12/2026). Fora de `^(0[1-9]|1[0-2])/\d{4}$` → "Escolha um mês válido." sem chamar a API.
- **"Gerar link do mês":** `POST /clients/{id}/links {period}` → mostra `${window.location.origin}/enviar/${code}`, "Vale até DD/MM/AAAA", e os botões Copiar (`navigator.clipboard.writeText`; depois "Link copiado.") e Invalidar.
- **Invalidar:** `DELETE /clients/{id}/links/{link_id}` → "Link invalidado. Gere outro quando precisar." e o endereço some.
- **Erros:** os de `problemMessage`.
- **O contador não digita valor de dinheiro** (D-G).

### 4.4 Componentes de apresentação (`web/src/components/`)

Só props, sem chamada de API, sem texto literal. Cada um com tipos exportados, que a WEB-04 e a WEB-05 importam:

| Componente | Props principais | Comportamento |
|---|---|---|
| `UploadForm` | `accounts: {id, nickname, bankCode, bankName}[]`, `onSubmit(accountId, file)`, `busy`, `defaultAccountId?` | Lista de contas, `<input type="file" accept=".ofx">`; sem arquivo → "Escolha o arquivo OFX do extrato."; sem conta → "Escolha a conta bancária." |
| `UploadResult` | `kind: "received" \| "refused"`, `message`, `onSendAnother` | Mostra a frase da API e o botão "Enviar outro extrato" |
| `ReviewBoard` | `statements`, `groups: {ready, client_confirmed, pending}` (forma da REV-01, seção 4.3 do contexto da REV-01), `selectedIds`, `onToggle`, `sourceFilter`, `onAccept(ids)`, `onChange(id)`, `onPending(id)`, `reviewedCount`, `totalCount`, `notices` | Três seções "Prontas (N)", "Confirmadas pelo cliente (N)", "Pendentes (N)"; cada linha com data, valor (`formatMoney`), descrição, conta sugerida, `SourceBadge`, situação; "Revisadas X de Y" |
| `AccountPicker` | `accounts: {code, name, kind}[]`, `value`, `onChange` | Mostra **só** `kind === "A"`, como "4102 Aluguel" |
| `SourceBadge` | `source`, `confidence` | "Regra · alta", "Histórico · alta", "IA · média", "Sem sugestão" |

Para a forma do `ReviewBoard`, use a seção 4.3 do `docs/contexto/REV-01.md`. Se a REV-01 mudar um nome depois, a WEB-05 ajusta o adaptador; o componente fica.

### 4.5 Textos

Todos em `web/src/copy/accountant.json` e `general.json` (os comuns, como Sair, erro de rede e as mensagens do `UploadForm`, que a WEB-04 também usa), e **os mesmos** em `docs/design/microcopy.md`. Sem texto literal em `pages/` e `components/`.

## 5. Critérios → testes

Arquivos do Vitest: `web/tests/web02_contador.test.tsx` (c2 a c4), `web/tests/web02_componentes.test.tsx` (c5), `web/tests/web03_link.test.tsx` (c6 a c9).

Arquivo pytest: `tests/web/test_web02_telas_do_contador.py`, com o `_run_component_tests` copiado do `test_web_foundation.py`. Cada teste roda o arquivo do Vitest do seu critério e confere que os testes com o prefixo do critério passaram (por exemplo, nomes `"c2 ..."` no `describe`). O c1 lê o `vite.config.ts` e o `.env.example` como texto.

| Critério | Teste pytest | Teste Vitest |
|---|---|---|
| c1 | `::test_web02_mesma_origem_pelo_proxy` | (leitura de arquivo) |
| c2 | `::test_web02_entrar_leva_a_carteira` | `web02_contador.test.tsx`, "c2 ..." |
| c3 | `::test_web02_sair_e_sessao_vencida` | "c3 ..." |
| c4 | `::test_web02_pagina_do_cliente_mostra_contas` | "c4 ..." |
| c5 | `::test_web02_componentes_com_dados_de_exemplo` | `web02_componentes.test.tsx` |
| c6 a c9 | `::test_web03_*` | `web03_link.test.tsx`, "c6 ..." a "c9 ..."; `navigator.clipboard` falso com `vi.stubGlobal` |

## 6. Passo a passo

1. Com a DB-05 mergeada: `hx feature start WEB-02`, `/planejar WEB-02`.
2. **T1:** testes Vitest e pytest (commit só de testes).
3. **T2:** infra (proxy, `formatMoney`, `formatDate`, `problem.ts`) (c1).
4. **T3:** componentes (c5). **Empurre e avise a Raissa e o Arthur.**
5. **T4:** Entrar, Sair, carteira, sessão vencida (c2, c3).
6. **T5:** página do cliente (c4).
7. **T6:** painel do link, com o schema da ACE-05 (`pnpm run gerar:api` depois do rebase) (c6 a c9).
8. **T7:** `microcopy.md`, `pnpm run lint`, `test` e `build` no contêiner, `hx verify`, `hx feature verify WEB-02`, PR.

## 7. Armadilhas

- **Cookie `Secure`:** funciona em `http://localhost` no Chrome; o Safari recusa. Demo no Chrome.
- **`openapi-fetch` não lança erro em 4xx:** devolve `{ error, response }`. Só a falha de rede lança.
- **Texto literal em JSX** reprova o teste da WEB-01 (inclusive `aria-label`, `title` e `placeholder`).
- **`git worktree`:** os testes do front falham num worktree. Use um clone.
- **Arquivos de root no contêiner:** rode com `--user $(id -u):$(id -g)`.
- **Não escreva tipo da API à mão.** Se uma rota ainda não existe no schema, espere o merge ou gere localmente a partir da branch dela, sem versionar.

## 8. Fora do escopo

Tela do cliente (WEB-04), tela da revisão ligada à API (WEB-05), cadastro de cliente, conta e sócio pelo front, tela de equipe e atribuição.

## 9. Pronto quando

- [ ] 9 critérios verdes; `routes.test.tsx` e `home.test.tsx` da WEB-01 intactos e verdes; `hx verify` verde.
- [ ] Aviso no canal: "componentes na developer: Raissa (WEB-04) e Arthur (WEB-05), rebase".
- [ ] Depois do merge, o João fica livre (a REV-01 passou para o Caio): ofereça a CAD-06 ou a ACE-04 se sobrar tempo.
