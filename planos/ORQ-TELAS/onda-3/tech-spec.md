# ORQ-TELAS, onda 3: especificação técnica

Back intocado. Tipos só de `web/src/api/schema.d.ts`. Textos e critérios no `plan.md`.

## 1. Arquivos

| Arquivo | Mudança |
|---|---|
| `web/src/components/ChartOfAccountsPanel.tsx` | Novo: todo o painel. Props `apiClient`, `clientId` |
| `web/src/pages/accountant/ClientDetails.tsx` | Só o `import` e, depois de `client-grid` e antes de `</AppShell>`, o painel quando `client` existe, com `key={clientId}` |
| `web/src/copy/chart.json` (novo) e `copy/index.ts` | Textos da seção 4 do plano |
| `web/src/styles/base.css` | Estilo (designer) |
| `docs/design/microcopy.md`, `docs/modulos/web.md` | Registrar textos e o painel |

Não mudar `router.tsx`, `accountant.json`, `AccountPicker.tsx`, `ClientUpload.tsx`.

## 2. Chamadas

Base `/api/v1/clients/{client_id}`; `params: { path: { client_id } }`.

| Chamada | Corpo | Sucesso (`components["schemas"]`) |
|---|---|---|
| `GET /chart-of-accounts` | — | 200 `LedgerAccountResponse[]`: `id`, `reduced_code` (`string \| null`), `classification`, `name`, `kind` (`"S"` ou `"A"`), `parent_classification` (`string \| null`). `[]` = sem plano |
| `POST /chart-of-accounts` | multipart, campo `file` | **201** `ChartLoadResponse`: `previous_count`, `current_count`, `errors: string[]`, `warnings: string[]` |
| `GET /transitory-account` | — | 200 `TransitoryAccountReadResponse`: `account` (`TransitoryAccountResponse \| null`: `id`, `classification`, `name`) |
| `PUT /transitory-account` | `TransitoryAccountRequest`: `{ classification }` | 200 `TransitoryAccountResponse` |

**Multipart:** o mesmo que `ClientUpload.tsx` faz: `FormData` com `file`, `body` convertido para o
tipo gerado e `bodySerializer` devolvendo o próprio `FormData` (sem fixar `content-type`). O tipo
vem de `paths[...]["post"]["requestBody"]`, que é opcional no `schema.d.ts`: aplique
`NonNullable` antes de `["content"]["multipart/form-data"]`.

## 3. Erros

Sempre `problemMessage(error, response)`; exceção do `fetch` mostra `copy.general.networkError`.

| Status | `detail` exato | Onde | Tratamento |
|---|---|---|---|
| 401 | "Entre para continuar." / "Sua sessão terminou. Entre de novo." | todas | `navigate({ to: "/entrar", state: { motivo } })` |
| 403 | "Atribua este cliente a você para fazer isso." | todas | `alert` no painel |
| 404 | "Você não tem acesso a este cliente." | todas | `alert` no painel |
| 422 | "Envie o plano de contas em arquivo .txt." | POST | `alert` |
| 422 | "O arquivo não tem nenhuma conta." | POST | `alert` |
| 422 | "Este arquivo não é um plano de contas em texto. Envie o plano de contas em arquivo .txt." (também acima de 20 MiB) | POST | `alert` |
| 422 | "O arquivo não tem nenhuma conta analítica. Confira se é o plano de contas do cliente." | POST | `alert` |
| 422 | "Linha {n}: … Corrija essa linha e envie o arquivo de novo." ou "Linha {n}: … Há mais {m} linha(s) com problema. Corrija e envie o arquivo de novo." ("1 linha", "3 linhas") | POST | `alert`, texto como veio |
| 422 | "Informe a classificação da conta transitória." | PUT | `alert` (o botão impede) |
| 422 | "A conta {c} não existe no plano de contas deste cliente." | PUT | `alert` |
| 422 | "A conta {c} é um grupo. Escolha uma conta analítica." | PUT | `alert` |
| 503 e outros | o `detail` da API, se houver | todas | `alert` |

Falha em qualquer **GET** ao abrir: só o `alert`, sem envio, transitória nem tabela (se o GET da
transitória falhar, o mesmo). Falha em `POST` ou `PUT`: `alert` no bloco correspondente; o resto
fica como estava e não há GET novo.

## 4. Ordem e estado

1. Montagem: nada é chamado.
2. "Mostrar": GET plano; se vier com contas, GET transitória. Em sequência, não em paralelo (um
   401 ou 403 custa um pedido só). Carregando até as duas terminarem.
3. "Carregar plano": limpa aviso e erro; `POST`; no 201, mostra o resultado, esvazia o campo
   (nova `key` no input) e repete o passo 2 sem apagar o que está na tela e sem "Carregando…".
4. "Salvar conta transitória": limpa aviso e erro (inclusive o resultado da carga); `PUT`; no 200
   atualiza a conta atual com a resposta, sem GET.
5. "Ocultar": descarta tudo (D3). Ignore respostas que chegarem depois de ocultar ou desmontar.
6. Enquanto houver `POST` ou `PUT` em curso: o botão do topo, "Carregar plano" e "Salvar conta
   transitória" ficam desabilitados.

Estado do `combobox`: começa na `classification` da conta atual (ou vazio) e volta a ela a cada
nova leitura. "Salvar" desabilitado se vazio ou igual à atual.

## 5. Marcação que os testes usam

- `section` com `aria-labelledby` no título `h2` (vira `region` "Plano de contas").
- Botão do topo com `aria-expanded`.
- No máximo um `role="alert"` e um `role="status"` no painel. O `status` da carga tem o texto
  inteiro num elemento só: `loaded`, `previousCount`, número e ponto, `currentCount`, número e
  ponto, separados por um espaço. As duas listas ficam fora dele.
- Listas: `ul` com `aria-labelledby` no título de cada uma; só quando há itens.
- Tabela: `data-table` com nome "Contas do plano"; `data-l` nas células; `data-depth` na célula
  "Conta". `key` por `id`.
- `data-depth`: número de superiores seguindo `parent_classification` pela lista recebida.

## 6. Reaproveitar

- `AccountPicker`: passe `{ code: classification, name, kind }` de todas as contas; ele filtra as
  analíticas, mostra "{code} {name}" e devolve a classificação.
- `problemMessage`, o tratamento de 401 de `ClientDetails.tsx` e o envio de `ClientUpload.tsx`.
- Não reaproveitar `UploadForm` (é do extrato OFX e pede conta bancária).
- Sem texto literal em JSX (o `check-copy.mjs` varre `components/`). Sem storage, sem log do
  conteúdo do arquivo, sem biblioteca nova.
