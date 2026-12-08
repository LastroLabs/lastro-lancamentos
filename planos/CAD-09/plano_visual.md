# Plano visual — CAD-09 · Contas das regras e dos sócios

**Data:** 07/12/2026 · **Plan:** planos/CAD-09/plan.md · **Status:** aplicado
Só visual: sem mudança de texto, de `role` nem de lógica. Base: `RuleAccountsSection.tsx` (hoje vazia) e `ClientDetails.tsx` (coluna esquerda da `client-grid`, entre contas bancárias e sócios).

## 1. Referências
- DESIGN.md: §2.3 (situação = ponto + texto; aviso sem borda colorida), §5 (cartão 6 px, sem sombra, foco 2 px), §6 (Tabela, Campo, Botões `.btn.s`, Cartão e aviso, Situação, Skeleton), §4 (breakpoints 980/760, múltiplos de 4), §9 e §10.
- MIV: p. 8 (espaçamento: célula 10×12, seção 24, bloco 12–16), p. 9 (alvos 40/32 px, abaixo de 760 px a tabela vira cartões), p. 10 (ponto de situação), p. 10–11 (componentes), p. 14 (movimento, "falta configurar" dito em texto).
- Protótipo `Lastro_site.html`, tela c6 "Mapeamentos": tabela "Tipo | Conta do plano", seletor por linha com rótulo oculto, aviso âmbar de conta faltando.
- Código: `base.css` (`.card`, `.card-head`, `.data-table`, `.picker`, `.button-small`, `.state-chip`, `.ban.warning`, `.reveal`, `.sr-only`, `.field-hint`), `ChartOfAccountsPanel` (recolher), `PartnersSection` e `BankAccountsSection` (cartão da coluna), `ListSkeleton`, `Banner`.

## 2. Tokens (só variáveis, nomes confirmados em `base.css`)
`--surf` (cartão, campo), `--surf2` (hover, campo desabilitado, skeleton), `--bd` (divisões), `--bds` (borda do seletor e do botão), `--ink`/`--ink2` (texto/cabeçalho), `--act` (foco e borda de foco), `--actt` (texto de ação), `--ok`/`--pe`/`--rv` (ponto), `--peb` (aviso). Sem cor nova, sem `#fff` solto, sem `--act` como texto. Claro e noturno vêm das variáveis: nada a duplicar.

## 3. Layout
- Cartão `card` de 20 px, 6 px de raio, borda `--bd`, sem sombra; irmão dos outros na coluna (gap de 20 px já existente). Cabeçalho `card-head` (título à esquerda, "Mostrar/Ocultar contas" à direita, 40 px). Recolhida: só o cabeçalho, sem margem inferior (como `.chart-panel`).
- Aberta: corpo em `reveal`, grade de gap 16 px: aviso (se houver), tabela de 3 elementos por linha.
- Tabela `data-table`, colunas "Tipo | Conta do plano". Tipo ≈ 40%, texto 15 px, quebra de linha permitida. Conta: seletor de 40 px (`picker`, borda `--bds`, raio 4 px) e, ao lado, `Salvar` pequeno de 32 px (`button button-small`, secundário: nenhum botão principal na região). Gap de 8 px; o par quebra linha se a coluna estreitar (≈ 660 px úteis a partir de 980 px de janela).
- Abaixo do seletor, 4 px de respiro e o `state-chip` de 13 px (ponto de 8 px + texto): "Não indicada" com ponto neutro `--rv`; conta indicada com ponto `--ok`; "saiu do plano" com ponto `--pe`.
- Células `10px 12px`; sem faixa nem selo coloridos; dados à esquerda (não são dinheiro).

## 4. Estados
- **Recolhida:** só cabeçalho; `aria-expanded` no botão; nada buscado.
- **Carregando:** `ListSkeleton` com 6 linhas (o máximo dele) no lugar da tabela; brilho só sem "reduzir movimento" (já em `.sk`).
- **Sem plano:** `Banner kind="warning"` (fundo `--peb`, ícone de alerta, texto em `--ink`) acima da tabela; os 11 seletores e botões `disabled` (novo `.picker:disabled`: fundo `--surf2`, opacidade .5, `not-allowed`). A tabela continua visível.
- **Não indicada:** seletor em "Escolher…", `Salvar` desabilitado, ponto `--rv`. Cinza de propósito: 9 linhas âmbar ao abrir seriam ruído.
- **Saiu do plano:** ponto `--pe` + texto por extenso; seletor vazio; é a única linha âmbar (pede ação).
- **Salvando:** `aria-busy` na linha, seletor e botão da linha `disabled` (.5); sem girador, sem texto novo.
- **Sucesso:** o `Banner` de sucesso fica no topo da página (`feedback.done`); a linha muda de ponto/texto no lugar. Sem animação de destaque.
- **Erro:** `Banner` de erro do topo (`feedback.problem`/`network`); a linha mantém a escolha e continua editável.

## 5. Responsivo e acessibilidade
- `< 980 px`: a `client-grid` já empilha. `< 760 px`: a tabela vira cartões (regras existentes de `.data-table`); cada `td` leva `data-l` ("Tipo", "Conta do plano") para o nome do campo vir antes do valor; seletor em linha inteira (40 px) e `Salvar` em linha inteira de 40 px (alvo de toque), pela regra nova do `.rule-pick`. O botão do cabeçalho já fica em largura total (`.card-head .button`).
- Foco: o `:focus-visible` global (2 px `--act`, afastamento 2 px) vale para seletor, botões e toggle; `.reveal-inner` já reserva 4 px para o anel não ser cortado.
- Rótulo do seletor `sr-only` (já nos testes); `th scope="col"`; cabeçalho da coluna do botão fica só para leitor de tela se for criada. Estado dito em texto, nunca só pela cor do ponto.
- Contraste: texto `--ink`/`--ink2` sobre `--surf` (18,1/7,0 claro; 13,8/7,0 noturno); pontos e bordas ≥ 3:1 (`--bds`). Desabilitado é isento, mas o texto continua legível.
- Movimento: nada novo; `reveal` e `.sk` já respeitam `prefers-reduced-motion`; novo bloco `reduce` zera a transição de 120 ms do `Salvar` da linha.
- Sugestão ao DEV (a11y, não é texto novo): após salvar o botão fica desabilitado e o foco cai no `body`; devolver o foco ao seletor da mesma linha, como faz `ChartOfAccountsBody`. Dar ao `Salvar` o tipo da linha como nome acessível (`aria-describedby` no rótulo da linha) sem mudar o texto visível.

## 6. Reaproveitar e não copiar
- Reaproveitar: `card`, `card-head`, `reveal`, `data-table`, `cell-wrap`, `picker`, `button`, `button-small`, `state-chip`, `Banner`, `ListSkeleton`, `sr-only`. Não criar outro `AccountPicker` (id fixo).
- Não copiar do protótipo: "Comece por um modelo", "Copiar de outro cliente", cartão `navy`, blocos por grupo com `h2`, `Salvar mapeamentos` principal, `Escolher conta…`, o aviso por `color:var(--pe)` e `style` inline.
- **Divergências (vale o DESIGN.md/código):** (a) protótipo mostra "Sem conta" só em texto âmbar; DESIGN §2.3 manda ponto + texto em `--ink`. (b) protótipo salva tudo num botão principal; D2 salva por linha, sem principal. (c) DESIGN/protótipo dizem `.btn.s`, `.sr`, `.tbl`; o código usa `.button-small`, `.sr-only`, `.data-table` (o código vence). (d) protótipo mostra "código · nome"; o seletor do produto usa "código nome" (testes).

## 7. Mudanças previstas
- **`base.css`** (bloco novo no fim, comentário CAD-09): `.rule-accounts` (+ `> .card-head:last-child` sem margem), `.rule-body` (grade, gap 16, filhos sem margem), `.rule-table` (largura da 1.ª coluna), `.rule-cell` (grade, gap 4), `.rule-pick` (flex, gap 8, quebra; `.picker` com `flex: 1 1 200px`, `min-width: 0`), `.picker:disabled`, `.state-chip[data-state="indicada"]` (`--ok`) e `[data-state="saiu"]` (`--pe`), `.rule-cell .state-chip::before` (`flex: none`), `@media (max-width: 760px)` do `.rule-pick`, `@media (prefers-reduced-motion: reduce)` do `.rule-pick .button`.
- **`RuleAccountsSection.tsx` (`className`):** raiz `card rule-accounts`; cabeçalho `card-head`; toggle `button`; corpo `reveal` > `reveal-inner` > `rule-body`; tabela `data-table rule-table` (`th` com `scope`; `td` com `data-l`, o do tipo com `cell-wrap`); célula da conta `rule-cell` > `rule-pick` > (rótulo `sr-only`, `picker`, `button button-small`) e `state-chip` com `data-state` (`indicada`, `saiu`; vazio sem atributo).
- **`ClientDetails.tsx`:** nenhuma `className` muda (só as props da T5).

## Desvios
Aplicado sobre o `.tsx` real (4 colunas: Tipo | Conta atual | Escolher | Salvar), sem mudar colunas, texto, `aria-*` nem lógica. Testes (`test_web_rule_accounts.py`, `test_web_final_base.py`) verdes.
- **Ponto de situação (seção 3):** o plano previa um `state-chip` abaixo do seletor. Não existe esse elemento; o ponto ficou na célula "Conta atual", num `<span class="state-chip rule-state">` que envolve o texto que já existia (sem duplicar). `data-state="indicada"` (ponto `--ok`), `"saiu"` (`--pe`) e sem atributo para "Não indicada" (ponto `--rv`). Texto em 15 px (dado da tabela), peso 400 quando há conta indicada.
- **`rule-cell` e `rule-pick` (seção 7):** como seletor e `Salvar` ficam em células separadas, não há grade `rule-cell` nem par flex `rule-pick`. `rule-pick` virou classe do `td` do seletor (`picker` com largura mínima de 160 px; no celular, `td` em grade com 4 px de respiro para o prefixo "Escolher:" ficar acima do seletor). `rule-cell` não foi criada.
- **`Salvar` (seção 3 e 5):** usa as regras existentes de `.cell-action` (32 px na tabela; largura total de 40 px abaixo de 760 px). Nada novo.
- **Cartão e corpo:** a raiz perdeu `stack` (daria espaço duplo com o `card-head`) e ficou `card rule-accounts`; o corpo usa `rule-body` (grade de 16 px) no lugar de `stack`. Recolhido, o cabeçalho fica sem margem inferior.
- **Skeleton:** mantido `ListSkeleton rows={4}` (prop do componente, fora do escopo visual); o plano dizia 6 linhas.
- **Salvando (`aria-busy` na linha):** não aplicado (é `aria-*`); permanece só o `disabled` do seletor e do botão, já com opacidade .5.
- **Sem plano:** novo `.picker:disabled` (fundo `--surf2`, opacidade .5, `not-allowed`), conforme o plano.
- **Sugestão ao DEV (seção 5):** não aplicada, por ser nome acessível (`aria-describedby`) e lógica de foco. Segue como sugestão para o DEV.
- **Movimento:** bloco `reduce` zera a transição de `.rule-table .button`.
- **CSS:** bloco "CAD-09" no fim de `web/src/styles/base.css`; nenhum valor solto de cor; sem novos avisos do biome (14 pré-existentes).
