---
name: Lastro
description: >
  Sistema de design do Lastro, produto que recebe o extrato bancário do mês
  direto da cliente de um escritório de contabilidade, confere o saldo,
  classifica as movimentações e entrega a planilha pronta para o Domínio.
  Estilo: Flat funcional. Superfícies chapadas, bordas finas, cantos pouco
  arredondados, quase sem sombra. Cor com função.
version: 1.0
language: pt-BR

colors:
  light:
    navy: "#0F2038"
    act: "#1F4C9A"
    act-text: "#1F4C9A"
    act-hover: "#173B7A"
    selected-bg: "#EAF0FA"
    bg: "#F4F6F9"
    surface: "#FFFFFF"
    surface-2: "#F0F3F7"
    ink: "#0B1626"
    ink-2: "#4A5A70"
    border: "#DDE3EA"
    border-strong: "#7A8AA0"
    on-dark-accent: "#9DB9EC"
    ok: "#0E6455"
    ok-bg: "#E4F2EE"
    info: "#0B6E8A"
    info-bg: "#E3F1F5"
    warn: "#8A5300"
    warn-bg: "#FBF1DE"
    error: "#A12622"
    error-bg: "#FBEAE8"
    review: "#4A5A70"
    positive: "#0B7A5C"
    negative: "#B3261E"
  dark:
    navy: "#0A1120"
    act: "#3E73D6"
    act-text: "#6B97E8"
    act-hover: "#2E5FBE"
    selected-bg: "#1C2A44"
    bg: "#0F1622"
    surface: "#161F2E"
    surface-2: "#1D2839"
    ink: "#E6EBF2"
    ink-2: "#9DAABD"
    border: "#2A3649"
    border-strong: "#6F7F98"
    on-dark-accent: "#9DB9EC"
    ok: "#5CC9A7"
    ok-bg: "#12312A"
    info: "#5BBBD4"
    info-bg: "#0F2E37"
    warn: "#E3AC55"
    warn-bg: "#33260F"
    error: "#F2837B"
    error-bg: "#3B1815"
    review: "#9DAABD"
    positive: "#5CC9A7"
    negative: "#F2837B"

typography:
  heading:
    fontFamily: "Archivo, system-ui, sans-serif"
    weights: [700, 800]
    letterSpacing: "-0.01em"
    lineHeight: 1.25
  body:
    fontFamily: "'Public Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
    weights: [500, 600, 700]
    fontSize: 15px
    lineHeight: 1.55
  scale:
    h1: { size: 26px, weight: 800, letterSpacing: "-0.02em", mobileClient: 24px }
    h2: { size: 20px, weight: 700 }
    h3: { size: 17px, weight: 700 }
    h4: { size: 15px, weight: 700 }
    body: { size: 15px, weight: 500, mobileClient: 16px }
    small: { size: 13px, weight: 500-600 }
    button: { size: 15px, weight: 600, small: 13px, large: 16px }
    numbers: { variant: tabular-nums, weight: 600-700, whiteSpace: nowrap }

rounded:
  control: 4px      # botões, campos
  card: 6px         # cartões, avisos
  overlay: 8px      # diálogos, toasts
  sheet: 16px       # painel que sobe de baixo (só cantos de cima)
  phone: 24px       # moldura do celular da cliente
  dot: 50%

spacing:
  base: 4px
  scale: [4, 8, 12, 16, 20, 24, 28]
  page-gutter: 28px
  page-max: 1440px
  card-padding: 20px          # 16px na tela da cliente
  section-gap: 24px
  topbar-height: 56px

sizes:
  control-height: 40px
  control-height-small: 32px
  control-height-large: 52px   # tela da cliente
  answer-option-height: 56px   # tela da cliente
  phone-frame-width: 360px
  desktop-min-width: 1160px
  side-panel: 380px

breakpoints:
  stack-panels: 980px
  mobile: 760px

elevation:
  default: none
  dialog: "0 12px 32px rgba(11,22,38,.20)"
  toast: "0 10px 28px rgba(11,22,38,.24)"
  bottom-sheet: "0 -12px 32px rgba(0,0,0,.28)"
  focus: "2px solid var(--act), offset 2px (branco sobre fundo navy)"

motion:
  micro: "120ms (hover, pressionar)"
  progress: "500ms cubic-bezier(.2,.8,.2,1)"
  theme-switch: "círculo (clip-path) via View Transitions API, a partir do botão"
  reduced-motion: "tudo desligado ou instantâneo"
---

# Lastro · DESIGN.md

Este arquivo é a fonte única de decisões visuais do Lastro. Foi extraído do
design final (`Lastro_site.html` e `Lastro_cliente.html`). Quando um valor aqui
divergir do código, o código vence até alguém corrigir este arquivo.
Para o racional de marca (logotipo, tom, princípios), veja o MIV.

## 1. Visão geral

O Lastro atende dois públicos com necessidades opostas:

- **Contador e chefe** (computador): muita informação, pouco tempo. Precisam
  achar o que importa, decidir e agir.
- **Cliente do escritório** (celular, abre um link por mês): quase nunca usa
  o sistema. Precisa entender tudo de primeira, sem login.

O estilo é **Flat funcional**: chapado, bordas finas, cantos pouco
arredondados, sombra só em elementos que flutuam. A cor existe para dizer
**ação** (azul) ou **situação** (verde, azul-petróleo, âmbar, vermelho).

### Princípios

1. Informação antes de enfeite.
2. Cor com significado. Azul é ação. O resto é situação.
3. Números firmes: largura fixa, alinhados à direita.
4. Uma ação principal por região da tela.
5. Português simples, sem jargão.

## 2. Cores

### 2.1 Como usar

No CSS use sempre as variáveis. Nunca valores soltos.

```css
:root {
  --navy:#0F2038; --act:#1F4C9A; --actt:#1F4C9A; --acth:#173B7A; --selb:#EAF0FA;
  --bg:#F4F6F9; --surf:#FFFFFF; --surf2:#F0F3F7;
  --ink:#0B1626; --ink2:#4A5A70; --bd:#DDE3EA; --bds:#7A8AA0; --light:#9DB9EC;
  --ok:#0E6455;  --okb:#E4F2EE;
  --cl:#0B6E8A;  --clb:#E3F1F5;
  --pe:#8A5300;  --peb:#FBF1DE;
  --er:#A12622;  --erb:#FBEAE8;
  --rv:#4A5A70;
  --pos:#0B7A5C; --neg:#B3261E;
  --head:'Archivo',system-ui,sans-serif;
  --body:'Public Sans',system-ui,-apple-system,'Segoe UI',sans-serif;
}
html[data-theme=dark] {
  color-scheme: dark;
  --navy:#0A1120; --act:#3E73D6; --actt:#6B97E8; --acth:#2E5FBE; --selb:#1C2A44;
  --bg:#0F1622; --surf:#161F2E; --surf2:#1D2839;
  --ink:#E6EBF2; --ink2:#9DAABD; --bd:#2A3649; --bds:#6F7F98; --light:#9DB9EC;
  --ok:#5CC9A7; --okb:#12312A; --cl:#5BBBD4; --clb:#0F2E37;
  --pe:#E3AC55; --peb:#33260F; --er:#F2837B; --erb:#3B1815;
  --rv:#9DAABD; --pos:#5CC9A7; --neg:#F2837B;
}
```

### 2.2 Papéis

| Variável | Papel |
|---|---|
| `--navy` | Barra superior, hero da página inicial, avatar do escritório |
| `--act` | **Fundo** de ação: botão principal, item selecionado, foco, barra de progresso |
| `--actt` | **Texto** de ação: links, botão discreto, número de passo. No modo noturno é mais claro |
| `--acth` | Botão principal com o mouse em cima |
| `--selb` | Fundo de item selecionado |
| `--bg` | Fundo da página |
| `--surf` | Cartões, tabelas, campos, diálogos |
| `--surf2` | Fundo de apoio, hover de botão, skeleton |
| `--ink` / `--ink2` | Texto principal / texto de apoio |
| `--bd` / `--bds` | Divisões / borda de campos e botões (3:1 ou mais sobre `--surf` e `--bg`) |
| `--light` | Azul-claro sobre fundo escuro |
| `--ok`, `--cl`, `--pe`, `--er`, `--rv` | Situação: concluído, informação, atenção, erro, em revisão |
| `--okb`, `--clb`, `--peb`, `--erb` | Fundo suave do aviso da situação |
| `--pos` / `--neg` | Valor de dinheiro positivo / negativo. Só para dinheiro |

### 2.3 Regras

- Azul = clicável ou selecionado. Nada mais é azul de ação.
- **Texto azul usa `--actt`, nunca `--act`.** `--act` é só para fundo, borda e foco
  (no modo noturno, `--act` como texto reprova o contraste).
- Situação = **ponto de 8 px + texto por extenso**. Nunca selo com fundo.
- Cor nunca sozinha: sempre com texto ou ícone.
- Aviso usa o fundo suave da situação, sem borda colorida e sem faixa lateral.
- Sem gradientes, neon, vidro ou sombras grandes.

### 2.4 Contraste medido (WCAG)

Mínimo de 4,5 para texto e 3,0 para bordas de componentes. Valores já com as
correções de dezembro de 2026.

| Combinação | Claro | Noturno |
|---|---|---|
| `--ink` sobre `--surf` | 18,1 | 13,8 |
| `--ink2` sobre `--surf` | 7,0 | 7,0 |
| Branco sobre `--act` | 8,2 | 4,5 |
| Branco sobre `--acth` (hover do botão) | 10,8 | 6,0 |
| `--actt` sobre `--surf` | 8,2 | 5,7 |
| `--actt` sobre `--selb` | 7,2 | 4,9 |
| Situação sobre fundo suave | 5,0 a 6,4 | 6,3 a 7,2 |
| `--pos` / `--neg` sobre `--surf` | 5,3 / 6,5 | 8,2 / 6,5 |
| `--bds` sobre `--surf` | 3,5 | 4,1 |
| `--bds` sobre `--bg` | 3,3 | 4,5 |

### 2.5 O que foi corrigido

Antes: texto azul no noturno com 3,7, borda de campo com 2,1 (claro) e 1,9 (noturno).

1. Nova variável `--actt` para texto azul. No noturno vale `#6B97E8`.
   `#5585E0` passaria no cartão (4,6), mas dá 4,0 sobre linha selecionada e
   fundo de apoio. O fundo do botão continua `--act` (`#3E73D6`).
2. `--bds` passou para `#7A8AA0` (claro) e `#6F7F98` (noturno).
3. `--acth` no noturno ficou mais escuro (`#2E5FBE`), como no claro, para o
   texto branco do botão em hover continuar legível.

Ao criar uma cor nova, meça antes. Se for texto, precisa de 4,5 sobre `--surf`,
`--surf2`, `--selb` e `--bg`.

## 3. Tipografia

- **Archivo** 700 e 800: títulos e iniciais do avatar. O h1 usa 800.
- **Public Sans** 500, 600 e 700: todo o resto.
- Ambas são embutidas no HTML (base64, `font-display: swap`).

| Uso | Tamanho | Peso | Observação |
|---|---|---|---|
| h1 | 26 px (24 no celular da cliente) | 800 | `letter-spacing: -.02em` |
| h2 | 20 px | 700 | `-.01em` |
| h3 | 17 px | 700 | `-.01em` |
| h4 | 15 px | 700 | `-.01em` |
| Texto | 15 px, 1,55 (16 px na cliente) | 500 | |
| Pequeno | 13 px | 500 a 600 | cabeçalho de tabela, apoio, datas |
| Botão | 15 px (13 pequeno, 16 grande) | 600 | |
| Dinheiro | herda | 600 a 700 | `font-variant-numeric: tabular-nums; white-space: nowrap` |

Regras:

- Títulos em frase (só a primeira maiúscula).
- Dinheiro sempre com `tabular-nums` e alinhado à direita.
- Formato brasileiro: `1.234,56`, datas `dd/mm/aaaa`, sinal de menos `−` (U+2212).
- Nada abaixo de 13 px. Texto de leitura não desce de 15 px.
- Links: peso 600, cor `--actt`, `text-underline-offset: 2px`.

## 4. Layout

- Telas internas: `max-width: 1440px`, margem lateral 28 px, centrado.
  Largura mínima da área interna: 1160 px no computador.
- Painel lateral de detalhe: 380 px (ex.: "Por que esta conta?").
  Esse painel é `position: sticky; top: 16px; max-height: calc(100vh - 32px)`.
  O container pai deve ter `overflow: visible`, ou o sticky não funciona.
- Barra superior: 56 px, `--navy`, menu no centro, pessoa/tema/Sair à direita.
- Tela da cliente: moldura de 360 px no computador, largura total no celular.
- Espaçamento em múltiplos de 4. Mais usados: 8, 12, 16, 20, 24, 28.

### Pontos de quebra

| Largura | O que muda |
|---|---|
| `< 980px` | Painéis em duas colunas passam a empilhar |
| `< 760px` | Tabelas viram cartões com o nome do campo antes do valor (`td[data-l]::before`). Diálogos e painel de revisão sobem de baixo (bottom sheet, 16 px nos cantos de cima) |

## 5. Forma e elevação

| Elemento | Raio |
|---|---|
| Botão, campo | 4 px |
| Cartão, aviso | 6 px |
| Diálogo, toast | 8 px |
| Painel que sobe de baixo | 16 px (cantos de cima) |
| Moldura do celular | 24 px |
| Ponto, avatar | 50% |

- Borda de 1 px (`--bd`) é o jeito principal de dar forma.
- **Sem sombra** em página e cartões. Sombra só em:
  diálogo `0 12px 32px rgba(11,22,38,.2)`,
  toast `0 10px 28px rgba(11,22,38,.24)`,
  painel inferior `0 -12px 32px rgba(0,0,0,.28)`.
- Foco de teclado: `outline: 2px solid var(--act); outline-offset: 2px`.
  Sobre fundo `--navy`, o contorno é branco.

## 6. Componentes

### Botões

| Variante | Visual | Quando |
|---|---|---|
| `.btn.pri` | fundo `--act`, texto branco, hover `--acth` | Ação principal. **Um por região** |
| `.btn` | fundo `--surf`, borda `--bds`, texto `--ink`, hover `--surf2` | Secundária |
| `.btn.danger` | borda e texto `--er` | Inativar, invalidar, remover |
| `.btn.ghost` | sem borda, texto `--actt` | Apoio, "Cancelar" |
| `.btn.s` | 32 px, 13 px | Dentro de linhas de tabela |
| `.btn.lg` | 52 px, 16 px, largura total | Tela da cliente |

Altura mínima 40 px, `padding: 0 16px`, peso 600, ícone opcional à esquerda
(gap 8 px). Desabilitado: opacidade .5 e `cursor: not-allowed`. Ao pressionar:
`translateY(1px)`.

### Campo de texto

`min-height: 40px`, borda `--bds`, raio 4 px, `padding: 8px 12px`.
Rótulo **sempre visível** acima. Dica 13 px `--ink2` abaixo.
Erro: borda `--er` e mensagem 13 px em `--er`, peso 600, com ícone.
Foco: borda `--act`.

### Cartão e aviso

- Cartão: `--surf`, borda 1 px `--bd`, raio 6 px, padding 20 px.
- Aviso (`.ban`): fundo suave da situação, ícone, título curto em negrito,
  uma frase, ação opcional abaixo. Padding `12px 16px`.

### Situação (`chip`)

Ponto de 8 px na cor da situação + texto por extenso, 13 px, peso 600, cor `--ink`.
Nunca com fundo colorido.

### Tabela

Cabeçalho 13 px, peso 600, `--ink2`, borda inferior `--bd`. Células
`padding: 10px 12px`, 15 px. Valores à direita, `tabular-nums`. Linha
selecionada: fundo `--selb`. Em `< 760px` vira lista de cartões.

### Abas

Texto 15 px, peso 600, `--ink2`. Atual: `--ink` com sublinhado de 2 px
(`box-shadow: inset 0 -2px 0`). Sem fundo, sem pílula.

### Diálogo

Centralizado, `width: min(560px, 100%)` (largo: 720 px), raio 8 px, sombra de
diálogo, cabeçalho fixo com título (17 px) e botão de fechar. Fecha com Esc e
clique fora. Foco preso dentro. O foco volta ao elemento que abriu.

### Toast

Container fixo `right: 20px; bottom: 20px; width: min(420px, 100vw - 32px)`,
empilha com gap 8 px. Fundo `--ink`, texto branco, raio 8 px. Some sozinho,
pausa com o mouse em cima, pode ter "Desfazer".

### Tooltip

Ativado por `[data-tip]`, ao passar o mouse e ao focar. Explica termos
técnicos. Não cobre o que está sendo lido.

### Skeleton

Blocos de `--surf2` com brilho que passa, no formato da tela. Dura cerca de
0,5 s na troca de tela. Nunca um girador solto.

### Estado vazio

Centralizado, `padding: 44px 20px`, ilustração de 96×76 px, título, frase de
até 52 caracteres por linha (`max-width: 52ch`), botão do próximo passo.

### Opção de resposta (cliente)

`min-height: 56px`, borda `--bds`, raio 6 px, texto 16 px peso 600, ícone de 24 px à esquerda.
Selecionada (`aria-pressed=true`): fundo `--selb`, borda `--act`.

### Barra de progresso

Altura 6 px, raio 3 px, preenchimento `--act`, `transition: width .5s`.

### Alternador de tema

Botão sol/lua na barra. Grava `lastro-tema` em `localStorage`. A troca usa a
View Transitions API com `clip-path` em círculo a partir do botão.

## 7. Logotipo

- Símbolo: bloco em L com cantos cortados + bloco pequeno no canto superior
  direito. Viewbox 48×48. Logotipo completo: viewbox 172×48.
- Caminhos: L `M4 10L10 4H26V22H44V38L38 44H4Z`, bloco
  `M30 7L33 4H44V15L41 18H30Z`. O nome é um desenho próprio (não é fonte).
- Versão **clara**: L e nome `#0F2038`, bloco `#1F4C9A`. Em CSS: `--lg1`, `--lg2`.
- Versão **escura**: L e nome `#FFFFFF`, bloco `#9DB9EC`.
- Área de respeito: metade da altura do símbolo, nos quatro lados.
- Tamanho mínimo: 16 px de altura. Abaixo disso, só o símbolo.
- Nunca: esticar, girar, mudar as cores, aplicar degradê, sombra ou contorno.

## 8. Ícones e ilustração

- Grade 24×24, só linhas, `stroke-width: 2.2`, `stroke-linecap: square`,
  `stroke-linejoin: miter`, `stroke: currentColor`, sem preenchimento.
- Tamanhos: 14, 18 (padrão) e 24 px. Decorativos (`aria-hidden`), com texto ao lado.
- Conjunto atual: check, clock, chat, alert, x, upload, download, file, link,
  copy, search, user, users, lock, tag, undo, bank, box, wrench, cart, home,
  pencil, help, coin, ret, plus, filter, wifi, refresh, send, list, dot, spin,
  eye, key.
- Proibido: emoji, ícone de brilho/estrela para sugerir IA.
- Ilustrações: só cinzas da paleta + `--light`. Sem gradiente, sem foto de banco de imagem.

## 9. Movimento

| Onde | Duração |
|---|---|
| Botão, aba, opção | ~120 ms |
| Barra de progresso | 500 ms, `cubic-bezier(.2,.8,.2,1)` |
| Troca de tema | círculo a partir do botão (View Transitions) |
| Visto de conclusão | desenha dentro de um círculo |
| Rota dos quatro passos (página inicial) | desenhada pela rolagem |

Tudo respeita `prefers-reduced-motion`: sem animação ou instantâneo.

## 10. Acessibilidade

- Todo elemento interativo é alcançável por Tab e mostra foco.
- Diálogos: Esc, foco preso, foco devolvido.
- Texto para leitor de tela (`.sr`) onde ícone ou cor carregam sentido.
- `aria-current="page"` no menu e nas abas.
- Alvos de toque: 40 px ou mais (52 a 56 na tela da cliente).
- Na revisão: `J` sobe e `K` desce entre as linhas.
- Contraste: ver 2.4 e 2.5. Conferido no navegador nas telas da chefe, do
  contador e da cliente, em claro e noturno. Não cobre telas que só aparecem
  com dados reais (revisão preenchida).
- Não foi testado com leitor de tela real.

## 11. Tom de voz

Colega de escritório atencioso: claro, direto, calmo. "Você", frases curtas,
verbo de ação. Todo erro diz o que aconteceu **e** o que fazer. Na tela da
cliente, o erro é do arquivo, nunca da pessoa.

| Tipo | Regra | Exemplo |
|---|---|---|
| Botão | Verbo claro | Gerar link · Copiar mensagem · Revisar outubro |
| Estado vazio | Fato + o que vai aparecer + próximo passo | Nenhum cliente ainda. Cadastre os clientes… |
| Erro de campo | Diz o problema | Informe a razão social. |
| Erro de login | Neutro | E-mail ou senha não conferem. |
| Sucesso | Passado, curto | Link gerado. |

Usar: conferir o saldo, pergunta, extrato, link do mês, não foi possível ler.
Evitar: validar integridade, payload, parsing, termos em inglês.

## 12. O que fazer e o que não fazer

**Fazer**

- Um botão principal por região.
- Usar as variáveis de cor, nunca valores soltos.
- Dinheiro com `tabular-nums`, à direita, verde/vermelho só para saldo.
- Situação com ponto + texto.
- Estado vazio com o próximo passo.
- Testar claro e noturno, e a 390 px de largura.

**Não fazer**

- Gradientes (roxo, azul), neon sobre preto, vidro, sombras grandes.
- Selos coloridos, faixa colorida na borda do cartão, rótulo em maiúsculas
  acima do título, ícone colorido em cartão de indicador.
- Gráficos de rosca ou coloridos demais, minigráficos decorativos.
- Emojis, ícones de brilho, "bem-vindo de volta".
- Filtro que não filtra, menu lateral decorativo.
- Cor como único sinal.

## 13. Notas para quem programa

- O HTML entregue carrega código de telas antigas que não aparecem. Não copie
  esse código como fonte de verdade.
- `localStorage` (`lastro-dados`, `lastro-tema`) é só para o protótipo.
  O backend substitui `lastro-dados`.
- Domínios provisórios no código: `lastro.example` e `privacidade@lastro.example`.
- O texto dos termos de uso é rascunho e precisa de revisão jurídica.
