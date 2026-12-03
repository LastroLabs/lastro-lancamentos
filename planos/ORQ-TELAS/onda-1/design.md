# ORQ-TELAS, onda 1: especificação de design

Designer, 1ª passagem, 03/12/2026. Para o desenvolvedor. Leia junto com `plan.md` (critérios,
textos finais e chaves) e `tech-spec.md` (chamadas e ordem). Regra visual:
`docs/design/base-visual/DESIGN.md`.

**Fontes conferidas.** DESIGN.md inteiro; MIV (15 páginas: texto extraído com PyMuPDF e páginas
renderizadas em PNG numa pasta temporária; olhei em imagem as páginas 10 a 12, de componentes e
tom de voz); `Lastro_site.html` (CSS de diálogo, tabela, aviso e vazio; tela A4 e diálogos de
troca); `microcopy.md`; `base.css`, componentes e páginas. Nada foi visto no navegador.

## 1. Página `/chefe`

### 1.1 Estrutura

`PortfolioPage` continua dona da barra, do `h1`, da frase, das abas e do erro da lista. No público
`manager`, o `<section class="card">` atual dá lugar a `OfficeClients`.

```tsx
{/* PortfolioPage */}
<div className="page-head"><div><h1/><p className="page-lede"/></div></div>
<ManagerTabs />
{error && <p className="alert" role="alert">{error}</p>}

{/* OfficeClients */}
{notice && (
  <div className="alert success alert-action" role="status">
    <p>{noticeText}</p>
    {notice.kind === "created" && (
      <button className="button button-small" type="button">{copy.manager.assignNow}</button>
    )}
  </div>
)}
<section className="card" aria-labelledby={titleId}>
  <div className="card-head">
    <h2 id={titleId}>{copy.manager.portfolio}</h2>
    {isManager && (
      <button ref={newButtonRef} className="button button-primary" type="button">
        {copy.manager.newClient}
      </button>
    )}
  </div>
  {/* um destes: carregando | vazio | tabela */}
</section>
{/* diálogo aberto (no máximo um) */}
```

Hierarquia: `h1` (tela), `h2` (cartão), `h2` do diálogo com 17 px. Um botão azul por região:
"Cadastrar cliente" no cartão; o principal do diálogo no diálogo. Os botões de linha e "Atribuir
agora" são secundários.

### 1.2 Estados

| Estado | Marcação |
|---|---|
| Carregando | `<p className="muted" role="status">{copy.manager.loadingClients}</p>` no cartão. Sem skeleton |
| Vazio | `.empty-state` (abaixo), sem `table` e sem segundo botão |
| Erro da lista | `.alert` com `role="alert"` acima do cartão. Sem "Carregando". O cabeçalho do cartão fica; a lista antiga, se houver, também |
| Sucesso | `.alert.success.alert-action` com `role="status"`; some ao abrir qualquer diálogo |
| Sem ser chefe, ou papel ainda desconhecido | Sem botão de cadastro, sem `th` e `td` de ação |

```tsx
<div className="empty-state">
  <svg className="empty-art" viewBox="0 0 96 76" width="96" height="76" aria-hidden="true" focusable="false">
    <path className="empty-art-sheet" d="M18 4h46l14 14v54H18z" />
    <path className="empty-art-line" d="M28 24h30M28 36h40M28 48h24" />
    <path className="empty-art-seal" d="M60 52h14v6h6v10H60z" />
  </svg>
  <p>{copy.manager.emptyPortfolio}</p>
</div>
```

O SVG não tem texto. O ramo `accountant` de `PortfolioPage` não muda.

### 1.3 Tabela (uma só marcação)

```tsx
<table className="data-table" aria-labelledby={titleId}>
  <thead>
    <tr>
      <th scope="col">{copy.manager.columnClient}</th>
      <th scope="col">{copy.manager.columnCnpj}</th>
      <th scope="col">{copy.manager.columnResponsible}</th>
      {isManager && <th scope="col"><span className="sr-only">{copy.manager.columnAction}</span></th>}
    </tr>
  </thead>
  <tbody>
    <tr key={client.id}>
      <td className="cell-wrap" data-l={copy.manager.columnClient}><Link …>{client.name}</Link></td>
      <td className="cell-nowrap" data-l={copy.manager.columnCnpj}>{formatCnpj(client.cnpj)}</td>
      <td className="cell-wrap" data-l={copy.manager.columnResponsible}>
        {responsibleText ?? (
          <span className="state-chip" data-state="pendente">{copy.manager.noResponsible}</span>
        )}
      </td>
      {isManager && (
        <td className="cell-action" data-l={copy.manager.columnAction}>
          <button className="button button-small" type="button" aria-label={`${label}: ${client.name}`}>
            {label}
          </button>
        </td>
      )}
    </tr>
  </tbody>
</table>
```

- O nome do cliente aparece **uma vez** como texto (no link). No botão ele vai só no `aria-label`,
  que começa pelo texto visível.
- Sem `caption`, sem lista paralela para o celular.
- Use **um só** `<button>` por linha, que troca de rótulo entre "Atribuir" e "Trocar responsável",
  com a linha chaveada por `client.id`. Assim o foco volta ao mesmo elemento depois de recarregar.

## 2. Componente de diálogo (`components/Dialog.tsx`)

### 2.1 Marcação

```tsx
<dialog className="dialog" aria-labelledby={titleId} tabIndex={-1} …>
  <div className="dialog-panel">
    <header className="dialog-head">
      <h2 id={titleId}>{title}</h2>
      <button className="dialog-close" type="button" aria-label={copy.general.close} disabled={busy}>
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
    </header>
    {children} {/* .dialog-body e .dialog-foot; no cadastro, dentro de <form className="dialog-form"> */}
  </div>
</dialog>
```

Rodapé, nesta ordem no DOM (o principal fica à direita): "Cancelar" (`button button-ghost`,
`type="button"`) e o principal (`button button-primary`). No passo 2 da troca: "Voltar" (`button`)
e "Confirmar a troca" (`button button-primary`).

### 2.2 Comportamento e foco

1. **Abrir:** `showModal` se existir e `!el.open`; senão `setAttribute("open", "")`. Só **depois**
   disso foque o campo, no mesmo efeito, recebendo um `initialFocusRef`. Se o foco for pedido num
   efeito de componente filho, ele roda antes do `showModal` e não vale. Sem campo, foque o próprio
   `dialog`.
2. **Foco preso:** é o do `showModal` nativo (o resto da página fica inerte). Não escreva armadilha
   de foco à mão. No jsdom não há como conferir.
3. **Esc:** `onKeyDown` (`Escape`, `preventDefault`) e `onCancel` (`preventDefault`), os dois
   chamando `onClose` quando não estiver gravando. Se ouvir também `onClose` do elemento (o
   navegador pode fechar sozinho), só aja quando `!ref.current?.open`.
4. **Clique fora:** feche quando `event.target` for o próprio `dialog`. Guarde no `onPointerDown` se
   o toque começou dentro, para que selecionar texto e soltar fora não feche; um clique sem
   `pointerdown` (o do teste) continua fechando.
5. **Foco que volta:** receba o elemento que abriu (`event.currentTarget` do clique) e devolva o
   foco na limpeza de um `useEffect` (o diálogo já saiu do DOM). Se o elemento não está mais no
   documento (caso de "Atribuir agora"), foque "Cadastrar cliente".
6. **Gravando:** desabilite os três botões; ignore Esc e clique fora. Não desabilite os campos
   (o foco se perderia). Não há texto novo de "salvando".
7. **Depois de um erro:** se o foco saiu do diálogo (botão desabilitado perde o foco), leve-o ao
   primeiro campo ou ao `dialog`.

### 2.3 Aviso de erro

Um só, `<p className="alert" role="alert">`, no fim de `.dialog-body`, logo acima do rodapé (mesmo
padrão de `UploadForm`). Sem borda vermelha no campo e sem `aria-invalid`: não há erro por campo
(D4 do plan). Limpe a cada envio.

## 3. Diálogo "Cadastrar cliente" (`NewClientDialog`)

```tsx
<form className="dialog-form" noValidate>
  <div className="dialog-body">
    <div className="field">
      <label htmlFor={nameId}>{copy.manager.clientName}</label>
      <input id={nameId} autoComplete="off" />
    </div>
    <div className="field">
      <label htmlFor={cnpjId}>{copy.manager.columnCnpj}</label>
      <input id={cnpjId} autoComplete="off" spellCheck={false} aria-describedby={hintId} />
      <p className="field-hint" id={hintId}>{copy.manager.cnpjHint}</p>
    </div>
    {error && <p className="alert" role="alert">{error}</p>}
  </div>
  <footer className="dialog-foot">…Cancelar, Salvar cliente (type="submit")…</footer>
</form>
```

Título: `newClient`. Foco inicial em "Nome do cliente". Enter salva.

## 4. Diálogo "Atribuir responsável" e "Trocar responsável" (`AssignDialog`)

Use `type="button"` com `onClick` em todos os botões deste diálogo, sem `<form>`.

### 4.1 Atribuir

Em `.dialog-body`:

1. `<p>{`${copy.manager.columnClient}: ${client.name}`}</p>`
2. Carregando: `<p className="muted" role="status">{copy.manager.loadingPeople}</p>`.
3. Com as pessoas: `.field` com `label` `columnResponsible`, `select` (primeira opção
   `choosePerson`, com `value=""`) e `<p className="field-hint">` com `assignHint`, ligado por
   `aria-describedby`.
4. Erro: `.alert` (sem `select` quando o erro é da busca de pessoas).

Principal `assignTitle`, desabilitado enquanto não houver escolha. Quando as pessoas chegarem e o
foco ainda estiver no `dialog`, foque o `select`.

### 4.2 Trocar, passo 1

`Cliente: {nome}`, `Responsável atual: {nome}` (dois `p`, cada um um só nó de texto), campo
`newResponsible` e o principal `continueChange`. Sem dica.

Sem outra pessoa: no lugar do campo, `<p className="alert notice" role="status">` com
`noOtherPerson`; "Continuar" desabilitado. Só mostre isso depois que a busca terminar bem.

### 4.3 Trocar, passo 2 (mesmo diálogo, mesmo título)

```tsx
<div className="dialog-body">
  <p>{`${copy.manager.columnClient}: ${client.name}`}</p>
  <div className="confirm-box" ref={confirmRef} tabIndex={-1}>
    <p className="confirm-title">{copy.manager.confirmIntro}</p>
    <p>{newLine}</p>
    <ul>
      <li>{losesLine}</li>
      <li>{gainsLine}</li>
      <li>{copy.manager.dataUnchanged}</li>
    </ul>
  </div>
  {error && <p className="alert" role="alert">{error}</p>}
</div>
```

- Dê `key` diferente ao corpo e ao rodapé de cada passo. Sem isso o React reaproveita o nó de
  "Continuar" como "Confirmar a troca", o foco fica nele e um segundo Enter confirma sem leitura.
- Ao entrar no passo 2, foque `.confirm-box` (não o botão de confirmar). Ao "Voltar", foque o
  `select`, com a mesma pessoa escolhida. O elemento focado antes some do DOM: sem mover o foco, o
  Esc deixa de chegar ao diálogo.
- Nada de botão de perigo e nada de faixa lateral.

## 5. CSS

### 5.1 Reaproveitar

`.page-head`, `.page-lede`, `.card`, `.tabs`, `.tab`, `.muted`, `.sr-only`, `.field`, `.button`,
`.button-primary`, `.button-ghost`, `.button-small`, `.alert`, `.alert.success`, `.alert.notice`,
`.state-chip[data-state="pendente"]`. `.picker`, `.portfolio-list` e `.inline-actions` não são
necessárias nas telas novas (a lista antiga segue na área do contador).

### 5.2 Novas

Cole em `base.css` logo depois do bloco das abas (antes da página inicial). O bloco `@media` abaixo
fica junto, depois das regras que ele sobrescreve. Só variáveis de `base.css`; a redução de
movimento já é global.

```css
/* Cartão da lista */
.card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}
.card-head h2 {
  margin: 0;
}

/* Aviso com ação abaixo do texto (DESIGN.md, "Cartão e aviso") */
.alert-action {
  display: grid;
  justify-items: start;
  gap: 8px;
}
.alert-action p {
  margin: 0;
}

/* Tabela */
.data-table {
  width: 100%;
  border-collapse: collapse;
}
.data-table th {
  padding: 10px 12px;
  border-bottom: 1px solid var(--bd);
  color: var(--ink2);
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  white-space: nowrap;
}
.data-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--bd);
  vertical-align: middle;
}
.data-table tbody tr:last-child td {
  border-bottom: 0;
}
.data-table .cell-wrap {
  overflow-wrap: anywhere;
}
.data-table .cell-nowrap {
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.data-table .cell-action {
  width: 1%;
  white-space: nowrap;
  text-align: right;
}

/* Estado vazio */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 44px 20px;
  text-align: center;
}
.empty-state p {
  max-width: 52ch;
  margin: 0;
  color: var(--ink2);
}
.empty-art {
  fill: none;
  stroke-width: 2.2;
  stroke-linecap: square;
  stroke-linejoin: miter;
}
.empty-art-sheet {
  fill: var(--surf2);
  stroke: var(--bds);
}
.empty-art-line {
  stroke: var(--bds);
}
.empty-art-seal {
  fill: var(--light);
}

/* Campo: dica */
.field-hint {
  margin: 0;
  color: var(--ink2);
  font-size: 13px;
}

/* Diálogo. Sem padding nem borda no <dialog>: o clique nele é o clique fora. */
.dialog {
  position: fixed;
  inset: 0;
  z-index: 40;
  width: min(560px, calc(100% - 32px));
  max-width: none;
  height: fit-content;
  max-height: calc(100vh - 40px);
  margin: auto;
  padding: 0;
  overflow: hidden;
  border: 0;
  border-radius: 8px;
  background: var(--surf);
  color: var(--ink);
  box-shadow: 0 12px 32px color-mix(in srgb, var(--navy) 20%, transparent);
}
.dialog::backdrop {
  background: color-mix(in srgb, var(--navy) 55%, transparent);
}
.dialog-panel {
  display: flex;
  flex-direction: column;
  max-height: inherit;
  border: 1px solid var(--bd);
  border-radius: inherit;
}
.dialog-head {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 12px 12px 20px;
  border-bottom: 1px solid var(--bd);
}
.dialog-head h2 {
  margin: 0;
  font-size: 17px;
}
.dialog-close {
  display: grid;
  flex: none;
  place-items: center;
  width: 40px;
  height: 40px;
  padding: 0;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: var(--ink2);
}
.dialog-close:hover {
  background: var(--surf2);
  color: var(--ink);
}
.dialog-close svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 2.2;
  stroke-linecap: square;
}
.dialog-form {
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.dialog-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  gap: 16px;
  min-height: 0;
  padding: 20px;
  overflow-y: auto;
  overflow-wrap: anywhere;
}
.dialog-body p,
.dialog-body .field {
  margin: 0;
}
.dialog-body .field {
  grid-template-columns: minmax(0, 1fr);
}
.dialog-foot {
  display: flex;
  flex: none;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
  padding: 14px 20px;
  border-top: 1px solid var(--bd);
}

/* Confirmação da troca */
.confirm-box {
  display: grid;
  gap: 8px;
  padding: 12px 16px;
  border-radius: 6px;
  background: var(--peb);
  color: var(--ink);
}
.confirm-title {
  font-weight: 700;
}
.confirm-box ul {
  display: grid;
  gap: 4px;
  margin: 0;
  padding-left: 20px;
}

@media (max-width: 760px) {
  .card-head .button {
    width: 100%;
  }
  .alert-action .button {
    min-height: 40px;
  }
  .data-table,
  .data-table tbody,
  .data-table tr,
  .data-table td {
    display: block;
  }
  .data-table thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
  }
  .data-table tbody tr {
    padding: 12px;
    border: 1px solid var(--bd);
    border-radius: 6px;
  }
  .data-table tbody tr + tr {
    margin-top: 12px;
  }
  .data-table td {
    padding: 4px 0;
    border: 0;
  }
  .data-table td[data-l]::before {
    content: attr(data-l) ": ";
    color: var(--ink2);
    font-size: 13px;
    font-weight: 500;
  }
  .data-table td.cell-action::before {
    content: none;
  }
  .data-table .cell-action {
    width: auto;
    padding-top: 8px;
    text-align: left;
  }
  .data-table .cell-action .button {
    width: 100%;
    min-height: 40px;
  }
  .data-table .cell-wrap a {
    display: inline-block;
    padding: 8px 0;
  }
  .dialog {
    inset: auto 0 0;
    width: 100%;
    max-height: 92vh;
    margin: 0;
    border-radius: 16px 16px 0 0;
    box-shadow: 0 -12px 32px color-mix(in srgb, var(--navy) 28%, transparent);
  }
  .dialog-foot .button {
    flex: 1 1 140px;
  }
}
```

## 6. Responsivo

| Largura | O que muda |
|---|---|
| `< 980px` | Nada de novo: a tela não tem painéis lado a lado |
| `<= 760px` (mesmo corte que `base.css` já usa) | Cada linha da tabela vira um cartão com "Campo: valor"; botão da linha em largura total e 40 px; "Cadastrar cliente" em largura total; diálogo sobe de baixo, 16 px nos cantos de cima, no máximo 92% da altura, corpo com rolagem, cabeçalho e rodapé fixos |
| 390 px | Conferir: nome longo quebra sem rolagem lateral; CNPJ numa linha; os dois botões do rodapé lado a lado ou empilhados sem cortar o texto |

**Leitura como tabela no celular.** Mudar o `display` faz alguns navegadores (em especial o Safari)
deixarem de anunciar a tabela como tabela. Fica anotado: o conteúdo continua compreensível porque
cada célula leva o nome do campo (`data-l`). Não acrescentei `role` redundante, e nada disso foi
testado com leitor de tela.

## 7. Modo escuro

Tudo usa variáveis, então não há regra própria de `[data-theme="dark"]`.

- O `dialog` precisa de `background` e `color` explícitos (o padrão do navegador não segue o tema).
- A sombra quase some no escuro; a borda `--bd` do `.dialog-panel` dá o contorno.
- O fundo atrás do diálogo é `--navy` a 55%.

| Combinação | Claro | Noturno |
|---|---|---|
| `--ink` sobre `--peb` (confirmação) | 16,2 | 12,3 |
| `--ink2` sobre `--surf` (dica, cabeçalho da tabela) | 7,0 | 7,0 |
| `--ok` sobre `--okb` (sucesso) | 6,1 | 6,9 |
| `--cl` sobre `--clb` (informação) | 5,0 | 6,5 |
| `--er` sobre `--erb` (erro) | 6,4 | 6,3 |
| `--pe` (ponto) sobre `--surf` | 6,3 | 8,1 |
| `--actt` sobre `--surf` (link, "Cancelar") | 8,2 | 5,7 |

Razões calculadas pela fórmula do WCAG com os valores de `base.css`; não medidas no navegador.

## 8. Acessibilidade (resumo para conferir)

- Rótulo visível em todo campo; dica por `aria-describedby`, fora do `<label>`.
- `aria-current="page"` nas abas: já vem de `ManagerTabs`; não mexer.
- Diálogo com `aria-labelledby`; "Fechar" com `aria-label`; SVGs com `aria-hidden`.
- Botões de linha com `aria-label` "Atribuir: {cliente}" e "Trocar responsável: {cliente}".
- Situação "Sem responsável": ponto e texto, nunca só a cor.
- Esc, foco preso, foco que volta e foco entre os passos: seção 2.2 e 4.3.
- Não coloque `autoFocus`.
- O aviso de sucesso entra no DOM já com o texto (é o que o `plan.md` pede); alguns leitores de
  tela não anunciam região `status` criada assim. Fica anotado.

## 9. Textos finais

Todos são do `plan.md` (seção 7). **Não acrescentei nenhum texto nem chave nova.** As duas dicas
são as que o plano já traz (`cnpjHint` e `assignHint`).

| Onde | Chaves (`manager`, salvo indicação) |
|---|---|
| Página | `title`, `portfolioDescription` (texto novo do plano), `officeTab`, `ownTab`, `portfolio`, `newClient`, `loadingClients`, `emptyPortfolio` |
| Tabela | `columnClient`, `columnCnpj`, `columnResponsible`, `columnAction`, `noResponsible`, `you`, `assign`, `changeResponsible` |
| Avisos | `createdNotice`, `assignNow`, `assignedNotice`, `changedNotice`, `general.networkError` |
| Cadastro | `newClient` (título), `clientName`, `columnCnpj`, `cnpjHint`, `saveClient`, `general.cancel`, `general.close` |
| Atribuir | `assignTitle` (título e botão), `columnClient`, `loadingPeople`, `columnResponsible`, `choosePerson`, `assignHint`, `invitePending`, `inviteExpired`, `noInvite` |
| Trocar | `changeResponsible` (título), `currentResponsible`, `newResponsible`, `noOtherPerson`, `continueChange`, `confirmIntro`, `losesAccess`, `youLoseAccess`, `gainsAccess`, `youGainAccess`, `dataUnchanged`, `confirmChange`, `backStep` |

`docs/design/microcopy.md`: acrescente as chaves nas tabelas "Chefe" e "Geral" e **troque** a linha
de `portfolioDescription` do Chefe. A do Contador fica como está.

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| G1 | A ação do aviso fica abaixo do texto, no computador e no celular. **Diverge do brief**, que pede lado a lado no computador | DESIGN.md ("ação opcional abaixo") e o MIV dizem abaixo, e o DESIGN.md é a regra. Também é o mais simples |
| G2 | Avisos sem ícone | O `.alert` de hoje não tem ícone e não há conjunto de ícones no front; o texto já diz a situação. Mudar o padrão em todas as telas fica fora da onda |
| G3 | Sem skeleton no carregamento | O brief o dá como opcional; o texto já informa, e skeleton é mais marcação para testar |
| G4 | Estado vazio com ilustração e a frase, sem título nem segundo botão | Um título repetiria a frase e exigiria texto novo; o botão único é a D18 do plano |
| G5 | Foco preso só pelo `showModal` nativo | Sem biblioteca; armadilha manual é código a mais para um caso que o navegador já resolve |
| G6 | Sombra e fundo do diálogo com `color-mix` sobre `--navy` | O DESIGN.md dá a sombra em `rgba`; `color-mix` mantém "só variáveis" com resultado quase igual |
| G7 | No passo 2 mantém "Cliente: {nome}" acima do bloco de atenção | Confirmar uma troca sem ver de qual cliente é um risco; não é texto novo |
| G8 | No passo 2 o foco vai ao bloco de confirmação, não ao botão | Evita confirmar com um Enter repetido e faz o bloco ser lido |
| G9 | Cartões do celular com borda e "Campo: valor" na mesma linha | DESIGN.md "Tabela" e o protótipo |
| G10 | Corte em `max-width: 760px` | É o que `base.css` já usa; um segundo corte quase igual só confundiria |
| G11 | Sem animação de abertura do diálogo | Não é exigida e não ajuda a decidir |
