# Onda 1: especificação técnica para o desenvolvedor

Leia junto com `plan.md` (critérios c1 a c6, textos e chaves) e o `design.md` do designer. Rotas
e mensagens conferidas em `src/lastro/api/routes.py`, `src/lastro/access/service.py`,
`src/lastro/registry/service.py` e `web/src/api/schema.d.ts` na base `b16fbfc`.

## 1. Tipos (sempre de `web/src/api/schema.d.ts`, nunca à mão)

```ts
type ClientListItem = components["schemas"]["ClientListItem"]; // id, name, cnpj, responsible | null
type ClientRequest = components["schemas"]["ClientRequest"]; // name, cnpj
type ClientResponse = components["schemas"]["ClientResponse"]; // id, name, cnpj
type Person = components["schemas"]["PersonResponse"]; // id, name, username, role, status
type AssignmentRequest = components["schemas"]["AssignmentRequest"]; // member_id
type AssignmentResponse = components["schemas"]["AssignmentResponse"]; // responsible | null
type Responsible = components["schemas"]["ResponsibleResponse"]; // id, name, username
type SessionIdentity = components["schemas"]["SessionIdentity"]; // username, name, role, firm_id, firm_name
```

`status` de `Person`: `"ativo" | "convite_pendente" | "convite_vencido" | "sem_convite"`.

## 2. Chamadas

| # | Método e caminho | Corpo | Sucesso |
|---|---|---|---|
| A | `GET /api/v1/clients` | nenhum | 200 `ClientListItem[]`, ordenada por nome pelo servidor |
| B | `GET /api/v1/session` | nenhum | 200 `SessionIdentity` |
| C | `POST /api/v1/clients` | `{ name, cnpj }` | 201 `ClientResponse` (sem `responsible`) |
| D | `GET /api/v1/accountants` | nenhum | 200 `Person[]`: pessoas ativas, chefe primeiro, depois por nome |
| E | `POST /api/v1/clients/{client_id}/assignment` | `{ member_id }` | 201 `AssignmentResponse` |
| F | `PUT /api/v1/clients/{client_id}/assignment` | `{ member_id }` | 200 `AssignmentResponse` |

```ts
apiClient.POST("/api/v1/clients", { body: { name, cnpj } });
apiClient.GET("/api/v1/accountants");
apiClient.POST("/api/v1/clients/{client_id}/assignment", {
  params: { path: { client_id: client.id } },
  body: { member_id },
});
// PUT: mesma assinatura do POST de atribuição.
```

`name` e `cnpj` vão exatamente como foram escritos (sem `trim`, sem máscara, sem validar). O
servidor tira os espaços e a máscara.

## 3. Erros e tratamento

Mensagem sempre por `problemMessage(error, response)` (`web/src/api/problem.ts`). Exceção do
`fetch` (rede): `copy.general.networkError`. **401 em qualquer chamada** (A, C, D, E, F):
`navigate({ to: "/entrar", state: { motivo: message } })`. Os dois `detail` do 401 são
"Entre para continuar." e "Sua sessão terminou. Entre de novo.". B falha em silêncio (o hook
`useSessionIdentity` já faz isso).

| Chamada | Status | `detail` exato | Tratamento |
|---|---|---|---|
| A | 401 | os dois acima | `/entrar` |
| C | 403 | "Só o chefe do escritório pode fazer isso." | aviso no diálogo |
| C | 409 | "Este CNPJ já está cadastrado no seu escritório." | aviso no diálogo; manter os campos |
| C | 422 | "Informe o nome do cliente." | idem |
| C | 422 | "O nome do cliente deve ter no máximo 255 caracteres." | idem |
| C | 422 | "Informe o CNPJ do cliente." | idem |
| C | 422 | "O CNPJ informado não é válido. Confira os números." | idem |
| D | 403 | "Só o chefe do escritório pode fazer isso." | aviso no diálogo, sem campo de escolha |
| E, F | 403 | "Só o chefe do escritório pode fazer isso." | aviso no diálogo |
| E, F | 404 | "Você não tem acesso a este cliente." | aviso no diálogo e recarregar a lista (A) |
| E, F | 404 | "Responsável não encontrado no seu escritório." | idem |
| E | 409 | "Este cliente já tem um responsável. Use a reatribuição." | idem |
| F | 409 | "Este cliente ainda não tem responsável. Faça a primeira atribuição." | idem |

Ordem das checagens no servidor: cadastro = papel, nome, CNPJ, repetido; atribuição = cliente,
papel, pessoa, situação da atribuição. O 422 em lista do FastAPI (corpo malformado) já é tratado
por `problemMessage`. Um 500 sem corpo JSON cai em `networkError`, também por `problemMessage`.

`PUT` com o responsável atual responde 200 sem mudar nada (a tela nem oferece essa opção).

## 4. Quem é o usuário atual

- `GET /session` **não devolve o id do membro**: só `username`, `name`, `role`, `firm_id` e
  `firm_name`.
- `Person.id` (D) e `ClientListItem.responsible.id` (A) são o mesmo id de **membro** (no back,
  `_person_response` e `_responsible_response` usam `member_id`). Eles se comparam entre si, mas
  não com nada de `GET /session`.
- Para marcar "(você)": `person.username === identity.username` e
  `responsible.username === identity.username`. Os dois vêm da coluna `identificador_login`, que
  é única e é gravada em minúsculas; compare direto.
- Para tirar o atual das opções na troca: `person.id !== client.responsible.id`.
- Para mostrar ações: `identity?.role === "manager"`.

## 5. Ordem das chamadas

1. Abrir `/chefe`: A e B, independentes e em paralelo. Não chame D aqui
   (`web02_manager_clients` falha em chamada inesperada). Enquanto A não responde e não há erro,
   mostre `loadingClients` num elemento com `role="status"`. O "Carregando as pessoas…" do diálogo
   também é `role="status"`; o aviso de erro é `.alert` com `role="alert"` e o de sucesso
   `.alert.success` com `role="status"`.
2. "Salvar cliente": C. No 201: fechar o diálogo, mostrar `createdNotice` com "Atribuir agora"
   (guardando `id` e `name` da resposta) e chamar A.
3. Abrir "Atribuir", "Trocar responsável" ou "Atribuir agora": limpar o aviso e chamar D (a cada
   abertura, sem cache). Se o diálogo fechar antes da resposta, ignore-a.
4. Confirmar: E (sem responsável) ou F (com responsável, só depois de "Confirmar a troca"). No
   sucesso: fechar, mostrar `assignedNotice` ou `changedNotice` e chamar A.
5. Recarregar a lista mantém a antiga na tela até a resposta chegar (não volte para `null`: o
   botão que abriu o diálogo precisa continuar montado). Se o recarregamento falhar, mostre o
   erro na página e mantenha a lista.

"Atribuir agora" usa o `id` e o `name` de `ClientResponse`; não depende de a lista já ter
voltado.

## 6. Componentes e arquivos

| Arquivo | O que fazer |
|---|---|
| `web/src/pages/PortfolioPage.tsx` | Chamar `useSessionIdentity(apiClient)` nos dois públicos (o filtro `managerOwn` continua igual); extrair o carregamento da lista numa função que também serve para recarregar; no público `manager`, desenhar `OfficeClients` no lugar da lista. O ramo `accountant` não muda |
| `web/src/pages/manager/ManagerHome.tsx` | Sem mudança necessária |
| `web/src/components/OfficeClients.tsx` (novo) | Cartão, tabela, botão de cadastro, aviso de sucesso e qual diálogo está aberto |
| `web/src/components/Dialog.tsx` (novo) | Diálogo reutilizável (a onda 2 também usa) |
| `web/src/components/NewClientDialog.tsx` (novo) | Formulário e chamada C |
| `web/src/components/AssignDialog.tsx` (novo) | D, E, F e os dois passos da troca |
| `web/src/format/formatCnpj.ts` (novo) | Máscara de exibição |
| `web/src/copy/manager.json`, `general.json` | Chaves da seção 7 do `plan.md` |
| `docs/design/microcopy.md` | Mesmos textos, nas tabelas "Chefe" e "Geral" |
| `web/src/api/session.ts`, `problem.ts`, `components/AppShell.tsx`, `ManagerTabs.tsx` | Reaproveitar sem mudar |

Não toque em `Home.tsx`, `homeSample.ts`, `ClientDetails.tsx` nem `router.tsx` (a WEB-05, fora
desta branch, mexe nos dois últimos). Não edite testes. Sem biblioteca nova.

### Diálogo

- `<dialog>` com `aria-labelledby` apontando para o título; renderizado só enquanto aberto.
- Ao montar: `if (typeof el.showModal === "function") el.showModal(); else el.setAttribute("open", "")`.
  O jsdom não implementa `showModal`; sem o plano B os testes quebram. Em `StrictMode` o efeito
  roda duas vezes: não chame `showModal` se `el.open` já for verdadeiro, ou feche na limpeza.
- Esc: trate `onKeyDown` (`key === "Escape"`, com `preventDefault`) e também `onCancel` (com
  `preventDefault`), os dois chamando `onClose`. No jsdom a tecla não dispara `cancel`.
- Clique fora: no clique cujo `event.target` é o próprio `<dialog>` (o conteúdo fica num elemento
  interno que ocupa a caixa toda).
- Foco: ao abrir, no primeiro campo (por `ref`, sem `autoFocus`); sem campo, no próprio diálogo.
  Guarde quem abriu com `event.currentTarget` (o `fireEvent.click` não move o foco, nem o clique
  no Safari) e devolva o foco ao fechar, se o elemento ainda estiver no documento; senão, no botão
  "Cadastrar cliente".
- Enquanto grava (`busy`): ignore Esc, clique fora, "Fechar" e "Cancelar".
- O botão do cabeçalho tem `aria-label={copy.general.close}`.

### Formulário de cadastro

- `<form noValidate onSubmit>`, sem `required`, `maxLength`, `pattern` ou `inputMode="numeric"`
  (o CNPJ pode ter letras). `autoComplete="off"` nos dois campos e `spellCheck={false}` no CNPJ.
- A dica fica fora do `<label>`, ligada por `aria-describedby`: o nome acessível do campo é só
  "CNPJ".
- Estado do formulário morre com o diálogo (reabrir vem vazio). Limpe o erro a cada envio.

### Tabela

- `<table aria-labelledby={id do h2}>` com `thead` e `th`; cabeçalho "Ação" com `.sr-only`.
- Cada `td` com `data-l={copy.manager.columnX}` para os cartões do celular. Uma só marcação.
- Nome: `<Link to="/contador/clientes/$clientId" params={{ clientId: client.id }} state={{ voltar: "/chefe" }}>`.
- Responsável: texto único `` `${name} ${copy.manager.you}` `` quando for você, ou só o nome; sem
  responsável, `<span className="state-chip" data-state="pendente">{copy.manager.noResponsible}</span>`.
- Botão: texto visível `assign` ou `changeResponsible`, com
  `` aria-label={`${copy.manager.assign}: ${client.name}`} `` (e o equivalente para a troca). Não
  repita o nome do cliente em texto escondido.
- Coluna "Ação" e botão de cadastro só existem para o chefe.
- Sem `<caption>` repetindo o título.

### Textos compostos (um nó de texto só, para os critérios)

- `` `${copy.manager.columnClient}: ${client.name}` ``
- `` `${copy.manager.currentResponsible}: ${nome}` `` e `` `${copy.manager.newResponsible}: ${nome}` ``
  (com `copy.manager.you` quando for o caso)
- `` `${nome} ${copy.manager.losesAccess}` `` e `` `${nome} ${copy.manager.gainsAccess}` ``; para o
  próprio chefe, `youLoseAccess` e `youGainAccess`
- Opção: `Nome`, `Nome (você)` ou `` `Nome · ${copy.manager.invitePending}` `` (`inviteExpired`,
  `noInvite`); `ativo` sem sufixo. Um chefe sem `ativo` leva os dois: `Nome (você) · …`
- Primeira opção: `<option value="">{copy.manager.choosePerson}</option>`
- Não reordene a lista de D.

### `formatCnpj`

Com `/^[A-Z0-9]{12}[0-9]{2}$/`, devolve `XX.XXX.XXX/XXXX-XX`; senão, devolve o valor como veio.
Os testes antigos usam `"00000000000000"`, que vira `00.000.000/0000-00`.

### Textos

Só de `web/src/copy/*.json`; nada literal em JSX, `aria-label`, `title`, `alt` ou `placeholder`
(`web/scripts/check-copy.mjs` confere). Todo valor novo precisa estar igual em
`docs/design/microcopy.md` (`tests/web/test_web_foundation.py`).

## 7. Verificação

Guardrails, seção 6: no contêiner `dev`,
`cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build`,
depois `pytest tests/web -q`. Testes que não podem quebrar: ver a seção 5 do `plan.md`.

## 8. Pendências de API (registrar, não contornar)

- `GET /session` não traz o id do membro (resolvido pela comparação de `username`).
- `POST /clients` não devolve `responsible`; por isso a lista é recarregada.
- Pessoa com vínculo inativo aparece como "Sem responsável" na lista, mas o `POST` de atribuição
  responde 409. O app não tem como inativar hoje; mostre o `detail`.
