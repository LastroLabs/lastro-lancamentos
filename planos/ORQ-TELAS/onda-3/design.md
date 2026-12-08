# ORQ-TELAS, onda 3: especificação de design

Designer, 1ª passagem, 03/12/2026. Para o desenvolvedor. Leia junto com `plan.md` (critérios,
textos, papéis e chaves, todos finais) e `tech-spec.md` (chamadas e ordem). Regra visual:
`docs/design/base-visual/DESIGN.md`. Padrões da onda 1: `onda-1/design.md`.

**Fontes conferidas.** DESIGN.md; trechos de plano de contas do `Lastro_site.html` (tela C5);
`microcopy.md`; `base.css`; `ClientDetails.tsx`, `UploadForm.tsx`, `AccountPicker.tsx`. O MIV não
foi relido. Nada foi rodado nem visto no navegador.

## 1. Estrutura do painel (`components/ChartOfAccountsPanel.tsx`)

Cartão na largura toda, depois de `.client-grid`. Um cartão só, sem cartão dentro de cartão.

```tsx
<section className="card chart-panel" aria-labelledby={titleId}>
  <div className="card-head">
    <h2 id={titleId}>{copy.chart.title}</h2>
    <button className="button" type="button" aria-expanded={open}
      aria-controls={open ? bodyId : undefined} disabled={saving}>
      {open ? copy.chart.hide : copy.chart.show}
    </button>
  </div>
  {open && (
    <div className="chart-body" id={bodyId}>
      {/* carregando | falha ao abrir | os três blocos */}
    </div>
  )}
</section>
```

Fechado, `.chart-body` não é renderizado (a regra `:last-child` do CSS depende disso). O botão do
topo é sempre o mesmo nó; só o texto e o `aria-expanded` mudam.

| Estado | Conteúdo de `.chart-body` |
|---|---|
| Carregando | `<p className="muted" role="status">{copy.chart.loading}</p>` |
| Falha ao abrir (403, 404, rede) | só `<p className="alert" role="alert">` |
| Sem plano | bloco de envio (com a frase `empty` no começo) |
| Com plano | envio, transitória, lista, nesta ordem |

### 1.1 Bloco de envio

```tsx
<div className="chart-block">
  {!hasPlan && <p className="muted">{copy.chart.empty}</p>}
  <form className="chart-form" onSubmit={…}>
    <div className="field">
      <label htmlFor={fileId}>{copy.chart.fileLabel}</label>
      <input key={fileKey} id={fileId} type="file" accept=".txt" aria-describedby={fileHintId} />
      <p className="field-hint" id={fileHintId}>{hasPlan ? copy.chart.replaceHint : copy.chart.fileHint}</p>
    </div>
    <button className="button button-primary" type="submit" disabled={!file || saving}>
      {copy.chart.upload}
    </button>
  </form>
  {uploadError && <p className="alert" role="alert">{uploadError}</p>}
  {result && (
    <>
      <p className="alert success" role="status">{resultText}</p>
      {result.errors.length > 0 && (
        <div className="chart-notes">
          <h3 id={skippedId}>{copy.chart.skippedLines}</h3>
          <ul aria-labelledby={skippedId}>{/* um li por frase, como veio */}</ul>
        </div>
      )}
      {/* o mesmo para result.warnings, com copy.chart.warnings */}
    </>
  )}
</div>
```

`resultText` é um nó de texto só:
`` `${loaded} ${previousCount} ${antes}. ${currentCount} ${agora}.` `` (chaves de `copy.chart`).
A chave do `li` pode ser o índice junto com o texto (frases podem se repetir).

### 1.2 Bloco da conta transitória (só com plano)

```tsx
<div className="chart-block">
  <h3>{copy.chart.transitoryTitle}</h3>
  <p className="field-hint">{copy.chart.transitoryHint}</p>
  <p>{current ? `${copy.chart.transitoryCurrent} ${current.classification} ${current.name}` : copy.chart.transitoryNone}</p>
  <form className="chart-form" onSubmit={…}>
    <AccountPicker accounts={…} value={choice} onChange={setChoice} />
    <button className="button" type="submit" disabled={saving || !choice || choice === current?.classification}>
      {copy.chart.transitorySave}
    </button>
  </form>
  {saveError && <p className="alert" role="alert">{saveError}</p>}
  {saved && <p className="alert success" role="status">{copy.chart.transitorySaved}</p>}
</div>
```

Sem chip e sem aviso âmbar quando não há conta escolhida: a frase `transitoryNone` basta.

### 1.3 Bloco da lista (só com plano)

```tsx
<div className="chart-block">
  <p className="chart-total">{`${copy.chart.total} ${accounts.length}`}</p>
  <table className="data-table chart-table" aria-label={copy.chart.tableName}>
    <thead>{/* th scope="col": classification, account, kind, reducedCode */}</thead>
    <tbody>
      <tr key={a.id} data-kind={a.kind}>
        <td className="cell-nowrap" data-l={copy.chart.classification}>{a.classification}</td>
        <td className="cell-wrap chart-account" data-l={copy.chart.account} data-depth={depth}>{a.name}</td>
        <td className="cell-nowrap" data-l={copy.chart.kind}>
          {a.kind === "S" ? copy.chart.group : copy.chart.analytic}
        </td>
        <td className="cell-nowrap" data-l={copy.chart.reducedCode}>
          {a.reduced_code ?? <span className="muted">{copy.chart.noReducedCode}</span>}
        </td>
      </tr>
    </tbody>
  </table>
</div>
```

Uma só marcação para computador e celular. Tipo é texto simples, não `.state-chip` (não é
situação). Sem `.button-small`, sem coluna de ação.

## 2. Hierarquia visual

| Sinal | Como |
|---|---|
| Nível (`data-depth`) | recuo da célula "Conta": 16 px por nível no computador, 8 px no celular |
| Níveis 0 a 5 | um recuo cada; do 6 em diante o recuo para de crescer (o atributo leva o número real) |
| Grupo | texto "Grupo" na coluna "Tipo" e nome em peso 700 |
| Analítica | texto "Analítica", nome no peso normal |
| Classificação e código reduzido | `tabular-nums`, sem quebra (`.cell-nowrap`) |

A classificação também mostra a posição na árvore, então nada depende só do recuo ou do peso.

No painel: `h2` (cartão), `h3` (transitória e títulos das listas da carga, estes com 15 px).
Um botão azul: "Carregar plano". "Mostrar/Ocultar" e "Salvar conta transitória" são secundários.

## 3. CSS

**Reaproveitadas:** `.card`, `.card-head`, `.field`, `.field-hint`, `.picker`, `.button`,
`.button-primary`, `.alert`, `.success`, `.muted`, `.data-table`, `.cell-wrap`, `.cell-nowrap`.
Não usar `.empty-state`, `.inline-actions` nem `.review-group`.

**Novas:** `.chart-panel`, `.chart-body`, `.chart-block`, `.chart-form`, `.chart-notes`,
`.chart-total`, `.chart-table`, `.chart-account`.

Colar em `base.css` depois do último bloco das telas internas (equipe e convite) e antes de
`.sign-in-layout`. Precisa ficar **depois** das regras de `.data-table`. Só acrescentar; não
reescrever o que existe.

```css
/* Plano de contas */
.chart-panel {
  margin-top: 24px;
}
.chart-panel > .card-head:last-child {
  margin-bottom: 0;
}
.chart-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 20px;
  overflow-wrap: anywhere;
}
.chart-body > * {
  margin: 0;
}
.chart-block {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
}
.chart-block + .chart-block {
  padding-top: 20px;
  border-top: 1px solid var(--bd);
}
.chart-block > *,
.chart-block .field {
  margin: 0;
}
.chart-form {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  justify-items: start;
  gap: 12px;
  max-width: 560px;
}
.chart-form > .field {
  justify-self: stretch;
  grid-template-columns: minmax(0, 1fr);
}
.chart-notes h3 {
  margin: 0 0 4px;
  font-size: 15px;
}
.chart-notes ul {
  margin: 0;
  padding-left: 20px;
}
.chart-total {
  font-weight: 600;
}
.chart-table .cell-nowrap {
  width: 1%;
}
.chart-table td[data-depth] {
  --depth: 6;
  padding-left: calc(12px + var(--depth) * 16px);
}
.chart-table td[data-depth="0"] {
  --depth: 0;
}
.chart-table td[data-depth="1"] {
  --depth: 1;
}
.chart-table td[data-depth="2"] {
  --depth: 2;
}
.chart-table td[data-depth="3"] {
  --depth: 3;
}
.chart-table td[data-depth="4"] {
  --depth: 4;
}
.chart-table td[data-depth="5"] {
  --depth: 5;
}
.chart-table tr[data-kind="S"] .chart-account {
  font-weight: 700;
}
@media (max-width: 760px) {
  .chart-form > .button {
    justify-self: stretch;
  }
  .chart-table .cell-nowrap {
    width: auto;
  }
  .chart-table td[data-depth] {
    padding-left: calc(var(--depth) * 8px);
  }
}
```

`--depth` é uma medida local, sem cor. Nenhum `style` inline.

## 4. Responsivo

| Largura | O que muda |
|---|---|
| `< 980px` | `.client-grid` já empilha; o painel, na largura toda, não muda. Nomes longos quebram na coluna "Conta" |
| `<= 760px` | Cada conta vira um cartão "Campo: valor" (regras de `.data-table`); os três botões ficam em largura total (o do topo pela regra de `.card-head`) |
| 390 px | Recuo só na linha "Conta", no máximo 48 px: sobra largura para 40 caracteres em duas linhas. Conferir que o campo de arquivo e a lista de escolha não criam rolagem lateral |

## 5. Modo escuro

Só variáveis já existentes (`--surf`, `--ink`, `--ink2`, `--bd`, `--bds`, `--ok`/`--okb`,
`--er`/`--erb`); nenhuma regra de `[data-theme="dark"]`. O botão nativo do campo de arquivo segue o
`color-scheme: dark`. Contrastes dos pares usados já estão no DESIGN.md §2.4.

## 6. Acessibilidade

- `section` com `aria-labelledby` (vira `region`). Botão do topo com `aria-expanded`.
- Rótulo visível no arquivo e em "Conta contábil" (vem do `AccountPicker`). Dica do arquivo por
  `aria-describedby`. `transitoryHint` fica em texto antes do formulário (o `AccountPicker` não
  muda).
- Formulários separados: Enter envia o do bloco em foco. Sem `autoFocus`.
- Listas com `aria-labelledby`; tabela com `aria-label`.
- No máximo um `alert` e um `status` no painel: cada envio limpa os dois (tech-spec, seção 4).
- Abrir e ocultar: o foco fica no botão do topo.
- **Foco depois de gravar.** Botão desabilitado perde o foco. Quando a resposta chegar, e **só se**
  `document.activeElement` for o `body`:
  - carga aceita: focar o campo de arquivo (o novo, depois da troca de `key`);
  - carga recusada ou rede: focar "Carregar plano" (volta habilitado);
  - transitória salva ou recusada: focar a lista "Conta contábil" (`#ledger-account`).
  Faça num efeito, depois de o DOM atualizar.
- Cartões no celular: valem as ressalvas da onda 1 (alguns leitores deixam de anunciar a tabela;
  `data-l` mantém o sentido). Nada testado com leitor de tela.

## 7. Textos finais

Todos do `plan.md`, seção 4. **Nenhum texto ou chave nova.**

| Onde | Chaves (`copy.chart`, salvo indicação) |
|---|---|
| Cabeçalho | `title`, `show`, `hide` |
| Abertura | `loading`, `empty`, `general.networkError` |
| Envio | `fileLabel`, `fileHint`, `replaceHint`, `upload` |
| Resultado | `loaded`, `previousCount`, `currentCount`, `skippedLines`, `warnings` |
| Transitória | `transitoryTitle`, `transitoryHint`, `transitoryCurrent`, `transitoryNone`, `transitorySave`, `transitorySaved`, `accountant.ledgerAccount`, `accountant.chooseLedgerAccount` |
| Lista | `total`, `tableName`, `classification`, `account`, `kind`, `reducedCode`, `group`, `analytic`, `noReducedCode` |

Em `docs/design/microcopy.md`: subseção nova dentro de "Contador" com as chaves de `chart`.

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| G1 | "Sem plano" é um parágrafo `.muted`, sem `.empty-state` nem ilustração | Segue "Contas bancárias" na mesma página e a nota da equipe; o próximo passo (envio) vem logo abaixo |
| G2 | Resultado e recusa da carga ficam **abaixo** do botão "Carregar plano" | É a ordem do brief, e sucesso e erro aparecem no mesmo lugar |
| G3 | Blocos separados por linha de 1 px, sem cartões internos | Flat funcional; a borda é o jeito de dar forma |
| G4 | Recuo por `data-depth` com variável local, teto no nível 6, metade no celular | Sem estilo inline e sem estourar 390 px |
| G5 | Grupo em peso 700, com `data-kind` na linha; tipo em texto, sem chip e sem cor | Nível e tipo não dependem de cor; tipo não é situação |
| G6 | Sem cabeçalho fixo nem rolagem interna na tabela | Opcional no brief; a transitória já vem antes. Rolagem dentro de rolagem atrapalha teclado e celular |
| G7 | Listas da carga sem altura máxima | Área rolável pediria `tabindex` em elemento não interativo (o lint do Biome tende a recusar) |
| G8 | No celular o recuo vale só na linha "Conta", não no cartão inteiro | O plano põe `data-depth` na célula; evita `:has()` |
| G9 | Sem ícones e sem skeleton | Mesmo que G2 e G3 da onda 1 |
| G10 | Campos limitados a 560 px | Lista de escolha na largura de 1440 px fica difícil de ler |
| G11 | Foco devolvido depois de gravar (seção 6) | O botão desabilitado ou o campo recriado jogam o foco no `body` |
| G12 | MIV não relido | Pouco tempo; o DESIGN.md é a regra e a onda 1 já o conferiu |
