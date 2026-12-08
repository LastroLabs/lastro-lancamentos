# ORQ-TELAS, onda 3: brief para o designer

Textos, nomes de botões e papéis ARIA estão fechados no `plan.md` (seções 3 e 4). Base:
`docs/design/base-visual/DESIGN.md` e as classes que já existem em `web/src/styles/base.css`
(`card`, `card-head`, `field`, `field-hint`, `button`, `button-primary`, `alert`, `success`,
`muted`, `data-table`, `empty-state`).

## Tela

`/contador/clientes/$clientId` (responsável pelo cliente). Abaixo dos cartões "Contas bancárias"
e "Link do mês", um cartão "Plano de contas" na largura toda.

## Blocos, de cima para baixo

1. **Cabeçalho:** título "Plano de contas" e o botão secundário "Mostrar plano de contas" /
   "Ocultar plano de contas". Fechado, o cartão é só isso.
2. **Envio:** campo "Arquivo do plano de contas (.txt)", dica (`fileHint` sem plano,
   `replaceHint` com plano) e **"Carregar plano", a ação principal** do cartão.
3. **Resultado da carga:** aviso verde com a contagem; abaixo, "Linhas deixadas de fora" e
   "Avisos" (título + lista; cada item é uma frase "Linha N: …"). Podem ser longas. Na recusa, um
   aviso vermelho com a mensagem única, e só.
4. **Conta transitória** (só com plano): título, `transitoryHint`, "Conta atual: …" ou "Nenhuma
   conta transitória escolhida.", escolha "Conta contábil" e botão secundário "Salvar conta
   transitória". Sucesso e erro ficam neste bloco.
5. **Lista:** "Contas no plano: N" e a tabela "Contas do plano" com Classificação, Conta, Tipo,
   Código reduzido.

## Estados

| Estado | O que aparece |
|---|---|
| Fechado | Só o cabeçalho |
| Carregando | "Carregando o plano de contas…" |
| Sem plano | Frase de vazio (`empty`) e o envio; sem transitória e sem tabela |
| Com plano | Envio, transitória e tabela |
| Enviando | "Carregar plano" e o botão do topo desabilitados |
| Carga aceita | Aviso verde; listas só se tiverem itens |
| Carga recusada | Aviso vermelho; o resto como estava |
| Falha ao abrir (403, 404, rede) | Cabeçalho e o aviso vermelho |

## Pontos de atenção

- Hierarquia: recuo da célula "Conta" por `data-depth` (0 a, na prática, 6 ou mais). Usar CSS por
  atributo, sem estilo inline; do nível 6 em diante o recuo pode parar de crescer.
- Nível e tipo não podem depender só de cor. Grupo pode ter peso maior, além do texto "Grupo".
- Classificação e código reduzido com `tabular-nums`, sem quebra.
- Nome de conta tem até 40 caracteres e pode vir em maiúsculas.
- 390 px: a tabela vira cartões (padrão `data-table` com `data-l`); definir como o recuo fica ali
  sem estourar a largura.
- Plano com centenas de contas: a transitória fica **antes** da tabela por isso. Cabeçalho fixo ou
  rolagem interna são opcionais.
- Claro e escuro só pelos tokens. Foco visível; o botão do topo não some ao abrir.
