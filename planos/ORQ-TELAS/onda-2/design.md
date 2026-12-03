# ORQ-TELAS, onda 2: especificação de design

Designer, 1ª passagem, 03/12/2026. Para o desenvolvedor. Leia com `plan.md` (critérios, textos e
chaves finais) e `tech-spec.md` (chamadas e ordem). Regra visual:
`docs/design/base-visual/DESIGN.md`. Diálogo, tabela, aviso, situação, abas, estado vazio, celular
e escuro seguem `onda-1/design.md`; aqui só está o que muda.

**Fontes conferidas.** `design-brief.md`, `plan.md`, `tech-spec.md`, `onda-1/design.md`,
DESIGN.md, `base.css`, componentes e páginas, chaves de `microcopy.md` sobre convite e, por busca,
os trechos de equipe e convite do `Lastro_site.html`. **O MIV não foi lido de novo** (vale o que a
onda 1 registrou). Nada foi visto no navegador.

O protótipo usa e-mail, coluna de clientes, "Reenviar convite", "Defina sua senha" e "mostrar
senha". Nada disso entra: o `plan.md` vale.

## 1. Aba "Equipe" (`pages/manager/Team.tsx`)

### 1.1 Abas

`ManagerTabs` ganha o terceiro `Link` (`className="tab"`, `to="/chefe/equipe"`,
`activeOptions={{ exact: true }}`, `activeProps={{ "aria-current": "page" }}`, texto `teamTab`).

### 1.2 Estrutura

```tsx
<AppShell …>
  <div className="page-head"><div><h1/><p className="page-lede"/></div></div>
  <ManagerTabs />
  {error && <p className="alert" role="alert">{error}</p>}
  {cancelled && <p className="alert success" role="status">{copy.manager.inviteCancelled}</p>}
  {invitation && <InvitationPanel … />}
  <section className="card" aria-labelledby={titleId}>
    <div className="card-head">
      <h2 id={titleId}>{copy.manager.team}</h2>
      {isManager && (
        <button ref={newButtonRef} className="button button-primary" type="button" disabled={issuing}>
          {copy.manager.newAccountant}
        </button>
      )}
    </div>
    {/* carregando: <p className="muted" role="status"> | tabela */}
    {/* só o chefe: <p className="muted table-note">{copy.manager.noAccountants}</p> abaixo da tabela */}
  </section>
  {/* um diálogo por vez */}
</AppShell>
```

Um `alert` de página só (sair, ação ou carga). No 403 e no erro da primeira carga: sem tabela e
sem "Carregando".

### 1.3 Tabela (uma só marcação)

`<table className="data-table" aria-labelledby={titleId}>`. Cabeçalhos `th scope="col"`; o da ação
com `<span className="sr-only">`.

| Coluna | Classe do `td` | Conteúdo | `data-l` |
|---|---|---|---|
| Nome | `cell-wrap` | `personName(...)` (sem link) | `columnName` |
| Usuário | `cell-wrap` | `username` | `columnUsername` |
| Papel | nenhuma | `roleManager` ou `roleAccountant` | `columnRole` |
| Situação | `cell-nowrap` | `<span className="state-chip" data-state={person.status}>` | `columnStatus` |
| Ação | `cell-action` | `.row-actions`, ou nada | `columnAction` |

```tsx
{isManager && (
  <td className="cell-action" data-l={copy.manager.columnAction}>
    {person.status !== "ativo" && (
      <div className="row-actions">
        <button className="button button-small" type="button" disabled={issuing}
          aria-label={`${copy.manager.renewInvite}: ${person.name}`}>…</button>
        {person.status === "convite_pendente" && (
          <button className="button button-small button-danger" type="button" disabled={issuing}
            aria-label={`${copy.manager.cancelInvite}: ${person.name}`}>…</button>
        )}
      </div>
    )}
  </td>
)}
```

Em pessoa ativa o `td` fica **vazio de verdade** (sem `div`, espaço ou traço): o CSS do celular o
esconde com `:empty`.

## 2. Painel do convite (`InvitationPanel`)

Cartão próprio, acima da lista, com borda mais forte. Não é diálogo nem toast.

```tsx
<section ref={panelRef} className="card invite-panel" aria-labelledby={titleId} tabIndex={-1}>
  <h2 id={titleId}>{`${copy.manager.inviteFor} ${invitation.name}`}</h2>
  {replaced && <p>{copy.manager.inviteReplaced}</p>}
  <p className="alert warn" role="status">{copy.manager.inviteOnce}</p>
  <p>{`${copy.manager.accountantUsername}: ${invitation.username}`}</p>
  <p>{copy.manager.inviteSend}</p>
  <div className="field">
    <label htmlFor={linkId}>{copy.manager.inviteLink}</label>
    <div className="invite-link-row">
      <input ref={linkRef} id={linkId} readOnly value={address}
        onFocus={(event) => event.currentTarget.select()}
        onClick={(event) => event.currentTarget.select()} />
      <button className="button button-primary" type="button">{copy.accountant.copyLink}</button>
    </div>
  </div>
  <p>{validade}</p>
  <button className="button button-ghost" type="button">{copy.manager.hideInvite}</button>
  {/* copiou: <p className="alert success" role="status">; falhou: <p className="alert" role="alert"> */}
</section>
```

- `section` com `aria-labelledby` já dá o papel `region`; não escreva `role`.
- O `h2` fica com 20 px. "Copiar" é o principal desta região; "Cadastrar contador" continua o do
  cartão.
- O endereço longo rola dentro do campo; a página não rola de lado.
- Na falha de copiar, selecione o campo (`linkRef`).

## 3. Diálogos (`components/Dialog.tsx`, sem mudança)

### 3.1 "Cadastrar contador" (`NewAccountantDialog`)

Mesma marcação do `NewClientDialog`: `form.dialog-form noValidate`, `.dialog-body`, `.dialog-foot`.
Título `newAccountant`.

| Campo | Rótulo | Atributos | Dica |
|---|---|---|---|
| Nome | `accountantName` | `autoComplete="off"`; foco inicial | nenhuma |
| Usuário | `accountantUsername` | `autoComplete="off"`, `autoCapitalize="none"`, `autoCorrect="off"`, `spellCheck={false}`, `aria-describedby` | `.field-hint` com `accountantUsernameHint`, fora do `label` |

Erro: um `.alert` no fim do corpo. Rodapé: "Cancelar" (`button button-ghost`) e `saveAccountant`
(`button button-primary`, `type="submit"`).

### 3.2 "Cancelar convite" (`CancelInvitationDialog`)

Título `cancelInvite`. Corpo, um `p` por linha: `` `${roleAccountant}: ${name}` ``,
`cancelInviteEffect`, `cancelInviteNext` e o `.alert` de erro. Rodapé: `keepInvite`
(`button button-ghost`) e `confirmCancelInvite` (`button button-danger`), os dois `type="button"`.
Sem `initialFocusRef`: o foco fica no `dialog`, e um Enter repetido não confirma. Sem
`.confirm-box`.

## 4. Tela pública do convite (`pages/Invitation.tsx`)

```tsx
<main className="sign-in-layout">
  <section className="sign-in-intro">{/* igual ao SignIn: marca, tema do celular, frase */}</section>
  <section className="sign-in-panel">
    <div className="sign-in-content">
      <div className="page-head sign-in-toggle-only">
        <span className="sign-in-panel-toggle"><ThemeToggle /></span>
      </div>
      <h1>{copy.general.invitation}</h1>
      <p className="muted">{copy.general.invitationIntro}</p>
      {/* A: formulário  ou  B: convite que não vale */}
    </div>
  </section>
</main>
```

**A. Formulário.** O `.alert` (se houver) acima do `<form noValidate>`, como na entrada. Três
`.field`: "Usuário" (com `.field-hint` `invitationUsernameHint`), "Senha" (com `passwordHint`) e
"Repita a senha". Dicas ligadas por `aria-describedby`. `autoComplete`: `username`,
`new-password`, `new-password`; usuário com `autoCapitalize="none"`, `autoCorrect="off"` e
`spellCheck={false}`. Sem botão de mostrar senha (sem `.password-control`). Botão
`button button-primary` "Criar senha": largura total e 52 px já vêm de `.sign-in-content`.

**B. 404.**

```tsx
<div ref={deadRef} tabIndex={-1}>
  <p className="alert" role="alert">{detail}</p>
  <p>{copy.general.invitationRetry}</p>
  <Link className="button" to="/entrar">{copy.general.goToSignIn}</Link>
</div>
```

## 5. Entrada (`SignIn.tsx`)

No mesmo lugar do erro, e só sem `error` e sem `reason`:
`<p className="alert success" role="status">{notice}</p>`. Nada mais muda.

## 6. CSS

### 6.1 Reaproveitar

`.page-head`, `.page-lede`, `.tabs`, `.tab`, `.card`, `.card-head`, `.muted`, `.sr-only`,
`.data-table` (`cell-wrap`, `cell-nowrap`, `cell-action`), `.state-chip`, `.field`, `.field-hint`,
`.button` (`-primary`, `-ghost`, `-danger`, `-small`), `.alert`, `.success`, `.dialog*`,
`.sign-in-*`. `.empty-state`, `.link-address` e `.inline-actions` não são usadas aqui.

### 6.2 Novas

Cole em `base.css` depois do `@media (max-width: 760px)` da onda 1 e antes de `.sign-in-layout`,
nesta ordem (os `@media` por último).

```css
/* Equipe: situação, ações da linha e nota abaixo da tabela */
.state-chip[data-state="ativo"]::before {
  background: var(--ok);
}
.state-chip[data-state="convite_pendente"]::before {
  background: var(--cl);
}
.state-chip[data-state="convite_vencido"]::before {
  background: var(--pe);
}
.state-chip[data-state="sem_convite"]::before {
  background: var(--ink2);
}
.row-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
.table-note {
  margin: 16px 0 0;
}

/* Aviso de atenção */
.warn {
  background: var(--peb);
  color: var(--pe);
}

/* Painel do convite */
.invite-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
  margin-bottom: 24px;
  border-color: var(--bds);
  overflow-wrap: anywhere;
}
.invite-panel > * {
  margin: 0;
}
.invite-panel .field {
  grid-template-columns: minmax(0, 1fr);
}
.invite-panel > .button {
  justify-self: start;
}
.invite-link-row {
  display: flex;
  gap: 10px;
  max-width: 640px;
}
.invite-link-row input {
  flex: 1;
  min-width: 0;
  background: var(--surf2);
}
.invite-link-row .button {
  flex: none;
}

/* Tela pública do convite: só o alternador de tema no topo do painel */
.sign-in-content .sign-in-toggle-only {
  justify-content: flex-end;
}

@media (max-width: 980px) {
  .row-actions {
    flex-direction: column;
    align-items: stretch;
  }
}
@media (max-width: 760px) {
  .tabs {
    column-gap: 16px;
  }
  .data-table td.cell-action:empty {
    display: none;
  }
  .invite-link-row {
    flex-direction: column;
  }
  .invite-link-row input {
    flex: none;
  }
  .sign-in-content .sign-in-toggle-only {
    display: none;
  }
}
```

## 7. Responsivo

| Largura | O que muda |
|---|---|
| `<= 980px` | As duas ações da linha ficam uma embaixo da outra, para não esmagar nome e usuário |
| `<= 760px` | Linhas viram cartões "Campo: valor" (regra da onda 1); botões da linha em largura total e 40 px; "Cadastrar contador" em largura total; "Copiar" abaixo do campo; diálogos sobem de baixo; na tela do convite o tema fica na faixa azul |
| 390 px | Conferir: as três abas (podem quebrar em duas linhas, sem rolagem lateral); painel e campo do link sem rolagem lateral; nome e usuário longos quebram; rodapé "Manter convite" e "Sim, cancelar o convite" sem cortar texto |

## 8. Modo escuro

Só variáveis, sem regra própria de `[data-theme="dark"]`. `.warn` (`--pe` sobre `--peb`) está na
faixa de "Situação sobre fundo suave" do DESIGN.md 2.4. As demais combinações são as já usadas.
Não medido no navegador.

## 9. Acessibilidade

- Rótulo visível em todo campo; dica por `aria-describedby`. Sem `autoFocus`.
- `aria-current="page"` na aba atual (e só nela).
- Botões de linha com `aria-label` "{ação}: {nome}". Situação: ponto e texto, nunca só a cor.
- Diálogos: Esc, clique fora, foco preso e foco que volta já vêm de `Dialog`;
  `fallbackFocusRef={newButtonRef}`. Gravando, Esc não fecha.
- Painel: recebe o foco ao aparecer e a cada convite novo (efeito que depende de `invitation`). Não
  fecha com Esc.

| Depois de | O foco vai para |
|---|---|
| Fechar um diálogo sem gravar | O botão que abriu |
| Cadastrar ou gerar convite | O painel |
| Cancelar o convite (204) | "Cadastrar contador" |
| "Ocultar link" | "Cadastrar contador" |
| Recusa de "Gerar novo convite" | O botão clicado, se ainda existir; senão "Cadastrar contador" |
| 404 na tela do convite | O bloco B |

Nos dois últimos casos e em "Ocultar link", o elemento focado some ou fica desabilitado; sem mover
o foco, ele cai no `body`. Faça num efeito, depois que o botão voltar a estar habilitado.

## 10. Textos finais

Todos do `plan.md` (seção 6). **Nenhum texto nem chave nova.**

| Onde | Chaves (`manager`, salvo indicação) |
|---|---|
| Abas e página | `tabsLabel` (muda), `officeTab`, `ownTab`, `teamTab`, `title`, `teamDescription`, `team`, `newAccountant`, `loadingTeam`, `noAccountants`, `general.signOut`, `general.networkError` |
| Tabela | `columnName`, `columnUsername`, `columnRole`, `columnStatus`, `columnAction`, `you`, `roleManager`, `roleAccountant`, `statusActive`, `statusPending`, `statusExpired`, `statusNoInvite`, `renewInvite`, `cancelInvite` |
| Painel | `inviteFor`, `inviteReplaced`, `inviteOnce`, `accountantUsername`, `inviteSend`, `inviteLink`, `accountant.copyLink`, `accountant.expiresAt`, `atTime`, `hideInvite`, `accountant.linkCopied`, `general.copyFailed` |
| Cadastro | `newAccountant` (título), `accountantName`, `accountantUsername`, `accountantUsernameHint`, `saveAccountant`, `general.cancel`, `general.close` |
| Cancelamento | `cancelInvite` (título), `roleAccountant`, `cancelInviteEffect`, `cancelInviteNext`, `keepInvite`, `confirmCancelInvite`, `inviteCancelled`, `general.close` |
| Convite (`general`) | `invitation`, `invitationIntro`, `username`, `invitationUsernameHint`, `password`, `passwordHint`, `repeatPassword`, `passwordMismatch`, `createPassword`, `invitationRetry`, `goToSignIn`, `signInPromise`, `networkError` |

"Senha criada. Agora é só entrar." vem da API.

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| G1 | O painel é um cartão com borda `--bds`, sem borda azul, faixa lateral ou sombra | DESIGN.md: azul é ação ou seleção; sem faixa; sombra só no que flutua. O foco e o aviso já chamam atenção |
| G2 | "Copie o link agora" usa atenção (`.warn`, `--peb` e `--pe`) | É urgente sem ser erro; o azul-petróleo de informação passaria batido |
| G3 | Campo com fundo `--surf2`, "Copiar" ao lado (abaixo até 760 px) e seleção de tudo ao focar ou tocar | Mostra que é só leitura e facilita a cópia manual |
| G4 | Ações da linha empilham até 980 px | Dois botões lado a lado esmagariam as colunas que quebram |
| G5 | "Cancelar convite" e a confirmação em `.button-danger`; "Manter convite" discreto | DESIGN.md: perigo para invalidar |
| G6 | "Só o chefe": a frase abaixo da tabela, sem ilustração nem segundo botão | Há uma linha na tabela, então não é tela vazia; o botão do cartão é o próximo passo |
| G7 | Destino do foco da seção 9, inclusive nos casos que o `plan.md` não cita | Evita o foco cair no `body` |
| G8 | Tela do convite sem "Voltar ao início" | O brief não pede; quem chega tem uma tarefa só |
| G9 | "Ir para a entrada" é um link com aparência de botão secundário | Alvo de 40 px no celular sem classe nova; continua link |
| G10 | Entre as abas, 16 px até 760 px | Com 24 px a terceira aba quebra mais cedo |
| G11 | Sem ícone, skeleton ou toast | Mesmo padrão da onda 1 (G2 e G3) |
