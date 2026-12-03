# Onda 1: brief para o designer

Leia junto com `plan.md` (critérios e decisões) e `docs/design/base-visual/DESIGN.md`. No
protótipo `Lastro_site.html`, a referência é a tela A4 ("Cadastro de cliente e atribuição") e os
diálogos de troca, com as divergências abaixo.

## Para quem e para quê

- **Chefe do escritório**, no computador (também precisa funcionar a 390 px). Cadastra os
  clientes e escolhe quem cuida de cada um. Quer ver de relance quem está sem responsável.
- **Contador** que abrir `/chefe` pelo endereço: vê a mesma tabela só com a carteira dele, sem
  nenhuma ação.

## O que muda em relação ao protótipo (já decidido, não reabrir)

- O cadastro não tem "Contador responsável". Depois de salvar vem "Atribuir agora".
- Um cliente por vez; não há tela de reatribuição em lote.
- Não há coluna "Situação do mês", visão geral nem histórico.
- Não há toast: o sucesso é um aviso na página.
- Rótulo "Nome do cliente", não "Razão social".

## 1. Página `/chefe`

De cima para baixo (o que já existe fica): barra superior, título "Área do chefe" com a frase
"Cadastre os clientes e escolha o responsável por cada um.", abas "Clientes do escritório" e
"Seus clientes", aviso (sucesso ou erro) e o cartão da lista.

**Cartão da lista**

- Cabeçalho: título "Clientes do escritório" (h2) e o botão principal **"Cadastrar cliente"**.
- Tabela (DESIGN.md "Tabela"):

| Coluna | Conteúdo |
|---|---|
| Cliente | Nome, como link para a página do cliente |
| CNPJ | `00.000.000/0000-00` (pode ter letras), sem quebrar linha |
| Responsável | Nome da pessoa; o chefe com "(você)"; ou ponto de atenção + "Sem responsável" |
| Ação | Botão pequeno "Atribuir" ou "Trocar responsável" (secundário). O título da coluna pode ficar só para leitor de tela |

- A 390 px (`< 760px`), a tabela vira cartões, com o nome do campo antes do valor (`data-l`). Tem
  de ser a mesma marcação: não crie uma segunda lista para o celular.
- Nomes longos quebram linha sem empurrar a ação para fora.

**Estados da página**

| Estado | O que aparece |
|---|---|
| Carregando | "Carregando os clientes…" (pode ter skeleton junto; o texto continua) |
| Vazio | "Nenhum cliente cadastrado ainda. Cadastre um cliente para começar." O botão "Cadastrar cliente" é o do cabeçalho do cartão (um só) |
| Erro da lista | Aviso de erro com o texto da API, ou "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo." |
| Cadastro salvo | Aviso de sucesso "Cliente cadastrado. Ele ainda não tem responsável." + botão "Atribuir agora" dentro do aviso |
| Atribuído | Aviso de sucesso "Responsável atribuído." |
| Trocado | Aviso de sucesso "Responsável trocado." |
| Sem permissão (contador) | Sem botão de cadastro, sem coluna "Ação" |
| Sessão vencida | A pessoa vai para `/entrar`, que já mostra o motivo |

O aviso de sucesso some quando outro diálogo é aberto. Com o botão dentro, o aviso precisa
acomodar texto e ação lado a lado no computador e empilhados no celular.

## 2. Diálogo "Cadastrar cliente"

| Campo | Rótulo | Dica (13 px abaixo) |
|---|---|---|
| Texto | Nome do cliente | nenhuma |
| Texto | CNPJ | Com ou sem pontuação. |

- Ações: **"Salvar cliente"** (principal), "Cancelar" (discreto) e "Fechar" no cabeçalho (ícone
  de x com nome acessível "Fechar").
- Foco inicial em "Nome do cliente". Enter salva.
- Salvando: botões desabilitados; o diálogo não fecha.
- Erro: um aviso de erro dentro do diálogo, com o texto da API. Não há erro por campo nem
  validação na tela. Textos possíveis:
  - "Informe o nome do cliente."
  - "O nome do cliente deve ter no máximo 255 caracteres."
  - "Informe o CNPJ do cliente."
  - "O CNPJ informado não é válido. Confira os números."
  - "Este CNPJ já está cadastrado no seu escritório."
  - "Só o chefe do escritório pode fazer isso."

## 3. Diálogo "Atribuir responsável"

- Texto: "Cliente: {nome}".
- Campo de escolha com rótulo "Responsável"; primeira opção "Escolha uma pessoa". Opções por
  nome: "Chefe Teste (você)", "Contador Teste A", "Contador Teste B · convite pendente" (também
  "· convite vencido" e "· sem convite"). Opção de `select` só aceita texto, sem ponto colorido.
- Dica abaixo do campo: "O responsável é quem abre o cliente e gera o link do mês."
- Ações: **"Atribuir responsável"** (principal, desabilitada até escolher), "Cancelar", "Fechar".
- Carregando: "Carregando as pessoas do escritório…" no lugar do campo.
- Erro: aviso de erro dentro do diálogo. Textos possíveis: "Este cliente já tem um responsável.
  Use a reatribuição.", "Responsável não encontrado no seu escritório.", "Você não tem acesso a
  este cliente.", "Só o chefe do escritório pode fazer isso." e a falha de rede.

## 4. Diálogo "Trocar responsável" (dois passos)

**Passo 1, escolher**

- "Cliente: {nome}" e "Responsável atual: {nome}".
- Campo "Novo responsável", com "Escolha uma pessoa"; o atual não aparece.
- Ações: **"Continuar"** (principal, desabilitada até escolher), "Cancelar", "Fechar".
- Sem outra pessoa: "Não há outra pessoa para escolher. Cadastre um contador antes de trocar o
  responsável." (aviso de informação; sem campo, "Continuar" desabilitado).

**Passo 2, confirmar** (mesmo diálogo, mesmo título)

- "Confira antes de confirmar."
- "Novo responsável: {nome}"
- Três frases, que podem virar uma lista:
  1. "{anterior} perde o acesso a este cliente na hora, mesmo que já esteja no sistema." Quando o
     anterior é o próprio chefe: "Você deixa de abrir este cliente na hora. Ele continua na lista
     do escritório."
  2. "{novo} passa a ter acesso a este cliente na hora." Quando o novo é o chefe: "Você passa a
     ter acesso a este cliente na hora."
  3. "O nome e o CNPJ do cliente não mudam."
- Ações: **"Confirmar a troca"** (principal, não é botão de perigo) e "Voltar" (secundário).
- Pode usar o fundo de atenção (`--peb`) para destacar o bloco, sem faixa lateral.
- Não acrescente promessas sobre histórico, revisões ou regras: nada disso está provado.
- Erro possível além dos do item 3: "Este cliente ainda não tem responsável. Faça a primeira
  atribuição."

## 5. Forma, responsivo e acessibilidade

- Diálogo: `width: min(560px, 100%)`, raio 8 px, sombra de diálogo, cabeçalho com título (17 px)
  e botão de fechar. Abaixo de 760 px sobe de baixo (16 px nos cantos de cima). Altura máxima com
  rolagem interna.
- Fecha com Esc, "Fechar", "Cancelar" e clique fora; o foco fica preso dentro e volta a quem
  abriu.
- Claro e noturno só com as variáveis de `web/src/styles/base.css`. Situação é ponto de 8 px +
  texto, sem selo com fundo.
- Alvos de 40 px ou mais no celular (os botões pequenos de linha têm 32 px no computador).
- Se as regras do celular mudarem o `display` da tabela, confira se ela continua sendo lida como
  tabela ou deixe isso anotado.

## Classes que já existem (reaproveite)

`.card`, `.page-head`, `.page-lede`, `.muted`, `.sr-only`, `.field`, `.picker`, `.button`,
`.button-primary`, `.button-ghost`, `.button-small`, `.alert`, `.alert.success`, `.alert.notice`,
`.inline-actions`, `.tabs`, `.state-chip` (com `data-state="pendente"` o ponto fica âmbar, que é
o de "Sem responsável").

Faltam: tabela, versão em cartões, diálogo, dica de campo e aviso com ação. Dê nome a essas
classes no `design.md`.

## Entrega

`onda-1/design.md`: estrutura de cada tela, classes, tokens, estados, 390 px e noturno. Os textos
do `plan.md` (seção 7) são finais; se precisar de texto novo, proponha chave e texto.
