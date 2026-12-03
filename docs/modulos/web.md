# Módulo `web`: front-end SPA

React 19 + TypeScript strict + Vite, em `web/`. Gerenciador de pacotes: pnpm (lockfile versionado).
Tudo roda no contêiner `dev`; não é preciso instalar Node na máquina.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `web/src/api/` | `client.ts` (cliente `openapi-fetch`) e `schema.d.ts` (gerado; não edite) |
| `web/src/copy/` | todo texto de tela, em JSON: `general`, `manager`, `accountant`, `client`; `index.ts` os reúne |
| `web/src/pages/` | `SignIn`, `Invitation`, `NotFound`, `Home`; por papel: `manager/`, `accountant/`, `client/` |
| `web/src/components/` | navegação, tema e componentes de envio e revisão com props |
| `web/src/styles/` | tokens e layout claro/noturno do Pacote_Design |
| `web/src/router.tsx` | TanStack Router em código; `createAppRouter({ history, apiClient, now })` |
| `web/tests/` | testes de componente (Vitest + Testing Library) |

Rotas: `/`, `/entrar`, `/convite/$token`, `/chefe`, `/contador`,
`/contador/clientes/$clientId`, `/contador/clientes/$clientId/revisao/$period`,
`/enviar/$token`; o resto cai em `NotFound`.
A WEB-02 usa sessão da API na entrada, carteira, cliente e link mensal. Convite e envio real seguem
suas próprias fichas; os componentes visuais de envio e revisão não chamam a API.

**Chefe com clientes próprios.** O chefe tem duas abas: "Clientes do escritório" (`/chefe`) e
"Seus clientes" (`/contador`). A API devolve ao chefe todos os clientes do escritório, então em
`/contador` o front filtra pelo responsável igual ao usuário de `GET /session`. Isso é só exibição:
quem decide o acesso é o servidor. "Voltar à carteira" volta à lista de origem (estado `voltar` do
histórico) ou, com a página aberta pelo endereço, à área do papel.

**Revisão mensal (WEB-05).** A ficha do cliente abre
`/contador/clientes/$clientId/revisao/$period`, com competência `AAAA-MM` no caminho. A página
converte para `MM/AAAA` ao pedir `GET /api/v1/clients/{id}/review` e mostra os três grupos,
progresso, avisos e os extratos do mês. Cada saldo é identificado como informado pelo banco;
a interface não afirma que o extrato foi conferido. Em Prontas, o filtro por origem limita os
itens visíveis e o lote `POST /review/accept` envia somente os IDs selecionados que continuam
visíveis. A caixa de seleção aparece apenas em Prontas; os títulos dos grupos usam o `count`
enviado pela API. Por linha, `POST /transactions/{id}/review` aceita, troca para uma conta analítica
oferecida pelo próprio quadro ou deixa pendente. Cada extrato oferece `POST /statements/{id}/classify`
para classificar de novo. Toda ação recarrega o quadro. O tratamento das recusas da API usa o
`detail` quando apropriado; a falha de conexão tem mensagem própria.

**Tela do cliente pelo link (WEB-04).** `/enviar/$token` (`pages/client/ClientUpload.tsx`) não usa
sessão e só chama rotas `/api/v1/publico/{code}`. O fluxo é sequencial:

1. Abre o link: `GET /api/v1/publico/{code}` (cliente, competência e validade).
2. Só se o link abriu, busca as contas: `GET /api/v1/publico/{code}/bank-accounts`.
3. O cliente escolhe a conta e envia o OFX: `POST /api/v1/publico/{code}/statements` (multipart
   com `bank_account_id` e `file`).
4. Mostra a confirmação do servidor e oferece enviar outro extrato.

Um 404 em qualquer passo mostra a mensagem de link inválido do servidor e esconde o formulário.
Outras recusas no envio mostram a mensagem como veio e mantêm a conta escolhida.

**Por que não em paralelo:** na API, todo 404 dessas rotas conta como tentativa recusada no
limitador por IP (ver "Limite de tentativas" em `docs/modulos/access.md`; padrão de 20 em 15
minutos). Abrir e listar em paralelo fazia um link inválido custar duas recusas, e atrás de um
proxy o IP é de todos. Além disso, a tela só mostrava o 404 da abertura depois que a lista de
contas respondia; se ela demorasse, ficava presa em "Abrindo o link…". Os testes de c2 em
`web/tests/web04_cliente.test.tsx` travam as duas coisas.

**Armadilha de datas.** Data de calendário da API (`AAAA-MM-DD`) se formata com `formatDay`, por
texto. `new Date("2026-10-01")` é meia-noite UTC e, no fuso de Brasília, vira 30/09.

## Como rodar

Na raiz do repositório, sempre com `--user` (o contêiner não pode criar arquivos do root na pasta):

```
docker compose run --rm --user $(id -u):$(id -g) dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build'
```

Servidor de desenvolvimento: acrescente `-p 5173:5173` e troque o último comando por
`pnpm exec vite --host`. Com `VITE_API_URL` vazio, as chamadas `/api/v1` usam a mesma origem;
o Vite encaminha `/api` para `http://localhost:8000` por padrão. Defina
`LASTRO_API_PROXY` se a API estiver em outro endereço acessível ao processo do Vite.

## Textos de tela

- Todo texto vem de `web/src/copy/*.json`; nada de texto literal em JSX (nem em `aria-label`,
  `title`, `alt`, `placeholder`). O teste do c5 varre `pages/` e `components/`.
- Todo texto de `copy/` também entra em `docs/design/microcopy.md`, igual, na seção do papel.
- Mensagem ao usuário: o que aconteceu + o que fazer, em português simples (RF-AVI-02).

## Cliente da API

- Os tipos vêm do OpenAPI do backend. Depois de mudar uma rota da API, rode no contêiner:
  `cd web && pnpm run gerar:api`. Ele exporta `docs/api/openapi.json` (módulo
  `lastro.api.export_openapi`, sem subir servidor) e gera `web/src/api/schema.d.ts`. Versione os
  dois arquivos. Rodar de novo não muda nenhum byte.
- Os caminhos gerados já trazem `/api/v1`; por isso o endereço base do cliente é só `VITE_API_URL`.
- Nunca escreva à mão um tipo da API.

## Armadilhas

- **Arquivos do root:** rodar `docker compose run` sem `--user` cria `web/dist/`, `.ruff_cache/` etc.
  como root, e o `hx verify` (que roda com o seu usuário) passa a falhar com "Permission denied".
  Conserto: `docker compose run --rm dev rm -rf web/dist .ruff_cache .pytest_cache`.
- **TypeScript na série 5:** o `openapi-typescript` não funciona com o TypeScript 7.
- **Versões:** Node em três lugares iguais (`Dockerfile`, `web/package.json` em `engines`,
  `web/.nvmrc`); o teste do c1 confere.
- **`git worktree`:** os testes de c1 e c3 usam `git ls-files` dentro do contêiner e falham em um
  worktree, porque o `.git` do worktree aponta para fora da pasta montada. Revise em um clone comum.
- **Aviso do pnpm** ("packages awaiting approval", `@tanstack/react-router`): um script de
  instalação do pacote não foi aprovado. Build e testes passam sem ele; não aprove sem ler o que faz.
- **Formatação:** o Biome usa largura de linha 120 (uma linha do teste `home.test.tsx` passa de 100).
