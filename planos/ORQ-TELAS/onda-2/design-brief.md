# ORQ-TELAS, onda 2: brief para o designer

Planejador, 03/12/2026. Textos, papéis ARIA e nomes de botões são finais (`plan.md`, seções 4 e
6). Seu trabalho: estrutura, classes, tokens, 390 px, claro e noturno. Regra visual:
`docs/design/base-visual/DESIGN.md`. Reaproveite o que a onda 1 criou: `.card-head`,
`.data-table`, `.empty-state`, `.alert` (`success`, `notice`, `alert-action`), `.state-chip`,
`.field`, `.field-hint`, `.dialog*`, `.inline-actions`, `.link-address`, `.tabs`. Na tela do
convite, `.sign-in-*`.

## 1. Aba "Equipe" (`/chefe/equipe`)

**Para quem:** o chefe, no computador (e a 390 px). Ver quem está na equipe e dar acesso a um
contador.

Ordem na página: barra com "Sair"; `h1` "Área do chefe" e a frase `teamDescription`; abas
"Clientes do escritório", "Seus clientes", "Equipe"; erro de página (se houver); aviso de
cancelamento (se houver); **painel do convite** (se houver); cartão com `h2` "Equipe do
escritório", botão **"Cadastrar contador"** (principal) e a tabela.

Tabela: Nome (com "(você)"), Usuário, Papel ("Chefe" ou "Contador"), Situação, Ação (cabeçalho
só para leitor de tela).

| Situação | `data-state` | Cor sugerida do ponto | Ações da linha |
|---|---|---|---|
| Ativo | `ativo` | `--ok` | nenhuma |
| Convite pendente | `convite_pendente` | `--cl` | "Gerar novo convite", "Cancelar convite" |
| Convite vencido | `convite_vencido` | `--pe` | "Gerar novo convite" |
| Sem convite | `sem_convite` | `--ink2` | "Gerar novo convite" |

Botões de linha: secundários e pequenos ("Cancelar convite" pode ser `.button-danger`). São até
dois por célula; no celular, um embaixo do outro ou lado a lado sem cortar texto.

| Estado | O que aparece |
|---|---|
| Carregando | "Carregando a equipe…" no cartão |
| Só o chefe | Tabela com a linha dele e, abaixo, "Nenhum contador ainda. Cadastre um contador para dividir os clientes." (sem segundo botão) |
| Erro da lista ou sem permissão (403) | Aviso de erro com o texto da API; sem tabela. Sem ser chefe, sem o botão |
| Sessão vencida | Vai para `/entrar` (já existe) |
| Gerando convite | Botões de convite e "Cadastrar contador" desabilitados (sem texto novo) |
| Recusa de uma ação | Aviso de erro na página (ou dentro do diálogo aberto) |
| Convite cancelado | Aviso verde "Convite cancelado. O link não vale mais." |

## 2. Painel do convite (o ponto mais delicado)

O link aparece **uma única vez**. Precisa chamar atenção sem parecer erro, e não pode sumir por
acidente (não é diálogo nem toast). Recebe o foco ao aparecer.

Conteúdo, em ordem:

1. `h2` "Convite de {nome}".
2. "Um link anterior desta pessoa não vale mais." (só em convite regerado).
3. Aviso (informação ou atenção): "Copie o link agora. Ele não aparece de novo."
4. "Usuário de entrada: {usuário}" e "Mande para a pessoa o link e o usuário de entrada."
5. Campo somente leitura "Link do convite" (endereço longo: não pode causar rolagem lateral a
   390 px), com **"Copiar"** (ação principal do painel) ao lado ou abaixo.
6. "Vale até dd/mm/aaaa às hh:mm".
7. "Ocultar link" (apoio).
8. Retorno de copiar: "Link copiado." (verde) ou "Não foi possível copiar o link. Selecione o
   endereço e copie manualmente." (erro).

O painel é uma região à parte do cartão da lista, então pode ter o seu botão principal.

## 3. Diálogo "Cadastrar contador"

| Campo | Rótulo | Dica | Observação |
|---|---|---|---|
| Nome | "Nome do contador" | nenhuma | foco inicial |
| Usuário | "Usuário de entrada" | "É com ele que a pessoa entra. Fica em letras minúsculas." | sem correção nem maiúscula automática |

Rodapé: "Cancelar" (apoio) e **"Salvar e gerar convite"** (principal). Erro: um aviso no fim do
corpo, como na onda 1.

## 4. Diálogo "Cancelar convite"

Corpo: "Contador: {nome}", "O link enviado para esta pessoa deixa de valer.", "Para convidar de
novo, gere um novo convite." Rodapé: "Manter convite" (apoio) e **"Sim, cancelar o convite"**
(`.button-danger`). Erro dentro do corpo.

## 5. Tela pública do convite (`/convite/$token`)

**Para quem:** o contador convidado, muitas vezes no celular, sem sessão. Mesmo desenho da
entrada (`.sign-in-layout`, marca, tema), sem "Sair".

- `h1` "Criar sua senha"; frase "Use o convite que o chefe do escritório mandou para você."
- Campos: "Usuário" (dica "Use o usuário que o chefe do escritório passou a você."), "Senha"
  (dica "Pelo menos 8 caracteres."), "Repita a senha".
- Botão **"Criar senha"** (principal, largura total como na entrada).

| Estado | O que aparece |
|---|---|
| Enviando | Botão desabilitado |
| Senhas diferentes, senha curta, rede | Aviso de erro; formulário e valores continuam |
| Convite não vale (404) | Aviso de erro com o texto da API, "Se você digitou o usuário errado, abra o link do convite de novo." e o link "Ir para a entrada"; sem formulário |
| Sucesso | Vai para `/entrar`, que mostra o aviso verde "Senha criada. Agora é só entrar." |

## 6. Entrada (`/entrar`)

Só um aviso `.alert.success` no lugar onde hoje fica o aviso de erro.

## 7. Entregue

`onda-2/design.md`: marcação, classes novas (só variáveis de `base.css`), 390 px, noturno, foco.
Não mude textos nem acrescente textos sem avisar no próprio documento.
