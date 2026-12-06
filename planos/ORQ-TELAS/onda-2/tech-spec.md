# ORQ-TELAS, onda 2: especificação técnica

Planejador, 03/12/2026. Para o desenvolvedor. Leia com `plan.md` (textos, chaves, critérios) e o
`design.md`. Conferido em `src/lastro/api/routes.py`, `src/lastro/access/service.py` e
`web/src/api/schema.d.ts`. Não mude o back nem rode `gerar:api`.

## 1. Arquivos

| Arquivo | O que fazer |
|---|---|
| `web/src/router.tsx` | `route("/chefe/equipe", () => <Team apiClient={client} />)`; `/convite/$token` vira `createRoute` próprio, como o `uploadRoute`: `<Invitation apiClient={client} code={inviteRoute.useParams().token} />` |
| `web/src/pages/manager/Team.tsx` (novo) | Página da aba Equipe |
| `web/src/components/NewAccountantDialog.tsx` (novo) | Molde: `NewClientDialog.tsx` |
| `web/src/components/CancelInvitationDialog.tsx` (novo) | Usa `Dialog` |
| `web/src/components/InvitationPanel.tsx` (novo) | Painel do link |
| `web/src/components/ManagerTabs.tsx` | Terceiro `Link` para `/chefe/equipe`, mesmo padrão dos outros |
| `web/src/pages/Invitation.tsx` | Tela pública |
| `web/src/pages/SignIn.tsx` | Aviso `aviso` do estado do histórico |
| `web/src/router-state.d.ts` | `aviso?: string` |
| `web/src/format/formatDate.ts` | `formatTime(value)` (`America/Sao_Paulo`, `hour` e `minute` com 2 dígitos, `hourCycle: "h23"`); não mudar as funções que existem |
| `web/src/copy/manager.json`, `general.json` | Chaves do `plan.md`, seção 6 |
| `docs/design/microcopy.md`, `docs/modulos/web.md` | Registrar textos (inclusive a troca de `tabsLabel`) e a rota nova |

Não mexer: `OfficeClients`, `AssignDialog`, `NewClientDialog`, `Dialog`, `PortfolioPage`,
`ClientDetails`, `Home`.

Reaproveitar: `AppShell`, `ManagerTabs`, `Dialog` (props `title`, `onClose`, `busy`, `opener`,
`fallbackFocusRef`, `initialFocusRef`), `useSessionIdentity`, `problemMessage`, `personName`,
`formatDate`, `.data-table`.

## 2. Tipos (`components["schemas"]`)

| Tipo | Campos |
|---|---|
| `PersonResponse` | `id`, `name`, `username`, `role` (`manager`, `accountant`), `status` (`ativo`, `convite_pendente`, `convite_vencido`, `sem_convite`) |
| `InvitationResponse` | os de `PersonResponse` mais `invitation_code`, `invitation_path`, `expires_at` |
| `AccountantRequest` | `name`, `username` |
| `AcceptInvitationRequest` | `invitation_code`, `username`, `password` |
| `MessageResponse` | `message` |

Use `Record<PersonResponse["status"], string>` e `Record<PersonResponse["role"], string>` para os
textos.

## 3. Chamadas e erros

Em toda chamada: falha de rede (`catch`) mostra `copy.general.networkError`; outro status sem
`detail` cai em `problemMessage`. Nas chamadas com sessão, **401** (`detail` "Sua sessão
terminou. Entre de novo." ou "Entre para continuar.") faz
`navigate({ to: "/entrar", state: { motivo: problemMessage(problem, response) } })`.

### 3.1 `GET /api/v1/accountants`

Resposta 200: `PersonResponse[]`, já ordenada (chefe primeiro, depois por nome; só pessoas
ativas). Não reordene.

| Status | `detail` | Tratamento |
|---|---|---|
| 401 | acima | `/entrar` |
| 403 | "Só o chefe do escritório pode fazer isso." | `alert` na página; sem tabela e sem "Carregando" |

### 3.2 `POST /api/v1/accountants`

Corpo `{ name, username }`, como digitado. Resposta 201: `InvitationResponse`.

| Status | `detail` | Tratamento |
|---|---|---|
| 401 | acima | `/entrar` |
| 403 | "Só o chefe do escritório pode fazer isso." | `alert` no diálogo |
| 409 | "Este usuário já existe. Escolha outro." | `alert` no diálogo |
| 422 | "Informe o nome do contador." | `alert` no diálogo |
| 422 | "Informe o usuário de entrada do contador." | `alert` no diálogo |

O back corta espaços, grava o usuário em minúsculas e devolve assim: mostre o `username` da
resposta.

### 3.3 `POST /api/v1/accountants/{member_id}/invitation`

`apiClient.POST("/api/v1/accountants/{member_id}/invitation", { params: { path: { member_id } } })`,
sem corpo. Resposta 201: `InvitationResponse`. Revoga o convite anterior.

| Status | `detail` | Tratamento |
|---|---|---|
| 401 | acima | `/entrar` |
| 403 | "Só o chefe do escritório pode fazer isso." | `alert` na página |
| 404 | "Contador não encontrado no seu escritório." | `alert` na página e recarregar a lista |
| 409 | "Este contador já criou a senha." | `alert` na página e recarregar a lista |

### 3.4 `DELETE /api/v1/accountants/{member_id}/invitation`

Resposta **204 sem corpo** (também quando não há convite). Confira `response.status === 204`, não
`data`.

| Status | `detail` | Tratamento |
|---|---|---|
| 401 | acima | `/entrar` |
| 403 | "Só o chefe do escritório pode fazer isso." | `alert` no diálogo |
| 404 | "Contador não encontrado no seu escritório." | `alert` no diálogo e recarregar a lista |

### 3.5 `POST /api/v1/invitations/accept` (sem sessão)

Corpo `{ invitation_code: code, username, password }`, nada a mais. Resposta 200:
`MessageResponse` (`message`: "Senha criada. Agora é só entrar.").

| Status | `detail` | Tratamento |
|---|---|---|
| 404 | "Este convite não vale mais. Peça um novo ao chefe do escritório." | Esconder o formulário; `alert`, `invitationRetry` e link "Ir para a entrada" |
| 422 | "A senha precisa ter pelo menos 8 caracteres." | `alert`; manter formulário e valores |

- O 404 é um só para convite inexistente, vencido, usado, cancelado **ou usuário que não bate**.
- O back confere convite e usuário **antes** do tamanho da senha; o 422 não gasta o convite.
- A rota **não tem limite de tentativas** (não há 429). Não invente tratamento próprio.
- Não existe rota para consultar o convite: nada é chamado ao abrir a página. Não use
  `useSessionIdentity`.

## 4. Ordem das chamadas

**Abrir `/chefe/equipe`:** `GET /accountants` e `useSessionIdentity` (em paralelo). Recarga como
no `PortfolioPage` (contador `latestLoad`, lista antiga na tela até a nova chegar, 401 vai para
`/entrar`).

Estados separados: `listError` (da carga; a carga com sucesso limpa) e `actionError` (de uma
ação; a recarga **não** limpa; some na próxima ação). Mostre um `alert` na página.

**Cadastrar:** abrir diálogo (limpa `actionError` e o aviso de cancelamento, **não** o painel) →
`POST` → 201: fechar, `setInvitation({ data, replaced: false })`, recarregar. O `onCreated`
devolve a resposta inteira.

**Novo convite:** limpar erro e aviso → marcar `issuing` (desabilita botões de convite e
"Cadastrar contador") → `POST` → 201: `setInvitation({ data, replaced: true })`, recarregar.
Recusa: `actionError`; 404 ou 409, recarregar.

**Cancelar:** botão da linha abre o diálogo (sem chamada) → "Sim, cancelar o convite" → `DELETE`
com `busy` → 204: fechar, aviso `inviteCancelled` (`.alert.success`, `role="status"`), apagar o
painel se `invitation.data.id` for o dessa pessoa, recarregar. O botão que abriu some depois da
recarga: leve o foco a "Cadastrar contador" (num efeito, depois que o `Dialog` devolveu o foco).

**Aceitar:** `preventDefault`; se `password !== repeat`, `alert` `passwordMismatch` e parar;
`busy`; `POST` → 200:
`navigate({ to: "/entrar", state: { aviso: data.message }, replace: true })`.

**Entrada:** `aviso` do estado (se for `string`) vira `<p className="alert success"
role="status">`, só quando não há `error` nem `reason`.

**Sair:** igual ao `PortfolioPage` (`DELETE /api/v1/session`; 204 ou 401 vão para `/entrar`).
Copiar o padrão é aceitável; não precisa refatorar as outras páginas.

## 5. Detalhes de implementação

### Painel do convite

- Props: `invitation: InvitationResponse`, `replaced: boolean`, `onHide()`.
- Endereço: `` `${window.location.origin}${invitation.invitation_path}` ``.
- `<section aria-labelledby={id} tabIndex={-1}>`; foco num `useEffect` que depende de
  `invitation` (a limpeza do `Dialog` roda antes, então o foco fica no painel).
- Campo `<input readOnly value={address}>` com `label` `inviteLink`; selecionar tudo no foco.
- Validade:
  `` `${copy.accountant.expiresAt} ${formatDate(x)} ${copy.manager.atTime} ${formatTime(x)}` ``
  num só nó de texto. "Usuário de entrada: x" também num só nó.
- Copiar: `try { await navigator.clipboard.writeText(address); ok } catch { falhou }`. Sem
  `navigator.clipboard`, o acesso lança `TypeError` e cai no `catch`. Na falha, selecione o
  campo. Zere o retorno ("Link copiado." ou o erro) quando o convite mudar.
- Retorno de sucesso: `role="status"`; falha: `role="alert"`.

### Segredo

O código fica **só** no `useState` de `Team` (dentro de `InvitationResponse`). Nada de
`localStorage`, `sessionStorage`, estado do histórico, URL, `console`, `data-*` ou cache em
módulo. Não use o código como `key` do React. A senha só no estado da tela do convite.

### Tabela

- `aria-labelledby` no `h2` `team`; uma só marcação, com `data-l` em cada `td`; linha chaveada por
  `person.id`.
- Nome: `personName(person, identity?.username)`.
- Situação: `<span className="state-chip" data-state={person.status}>`.
- Botões: `type="button"`, `aria-label={`${texto}: ${person.name}`}`.
- Ações e botão "Cadastrar contador" só com `identity?.role === "manager"`. "Gerar novo convite"
  se `status !== "ativo"`; "Cancelar convite" se `status === "convite_pendente"`.
- `noAccountants` quando a lista chegou e nenhuma pessoa tem `role === "accountant"`.

### Diálogos

- Cadastro: `<form className="dialog-form" noValidate>`, foco no nome; usuário com
  `autoComplete="off"`, `autoCapitalize="none"`, `spellCheck={false}`; dica por
  `aria-describedby`, fora do `label`.
- Cancelamento: `type="button"` nos botões; linha
  `` `${copy.manager.roleAccountant}: ${name}` ``.

### Tela do convite

- Layout da entrada (`.sign-in-layout` etc.). Pode extrair um componente comum com `SignIn`, se a
  marcação de `/entrar` não mudar; copiar também serve.
- `h1` `copy.general.invitation`, presente já na primeira renderização.
- Rótulos exatos "Usuário", "Senha", "Repita a senha"; `autoComplete` `username`,
  `new-password`, `new-password`; os dois de senha com `type="password"`; usuário com
  `autoCapitalize="none"`.
- `<form noValidate>`; nenhuma validação além da comparação das duas senhas.
- `minlength` e `required` não vão nos campos.

## 6. Verificação

No contêiner `dev`: `pnpm run lint && pnpm run test && pnpm run build`; `pytest tests/web -q`;
`hx check-clean` pelo PowerShell. Não edite `web/tests/` nem `tests/`.
