# ORQ-TELAS, onda 4: fechamento (levantamento de 03/12/2026)

Levantamento sem mudança de código. Sem lint, testes, build nem docker.

## 1. Como foi conferido

Edge headless por CDP, teclas reais (`Input.dispatchKeyEvent`) e leitura de
`document.activeElement`, sobre uma cópia do `web/dist` tirada no início da passada (tema claro,
1280 px; teclado em 390 px não foi conferido). API falsa com dados sintéticos. "Foco visível" foi
medido pelo `outline` computado, não por captura. Leitor de tela, área de transferência real e API
real não foram conferidos. Edge e servidor foram encerrados.

## 2. O que passou

| Item | Resultado |
|---|---|
| Ordem de Tab e Shift+Tab em `/chefe`, `/chefe/equipe`, `/convite/<código>` e na página do cliente | Segue a ordem visual |
| Foco visível | Todo elemento focado tinha `outline` |
| Foco ao abrir diálogo | Primeiro campo (novo cliente, novo contador, atribuir, trocar); o próprio diálogo ao cancelar convite |
| Foco preso | Nada atrás do diálogo recebe foco. O Tab passa uma vez por fora da página (`body`, interface do navegador), comportamento do `<dialog>` nativo: não é defeito |
| Esc | Fecha e devolve o foco ao botão de origem; se a origem sumiu ("Atribuir agora"), vai para "Cadastrar cliente". Durante o envio da troca, Esc não fecha |
| Enter repetido ao cancelar convite | Não confirma |
| Foco depois de salvar | Cliente: "Cadastrar cliente"; atribuir e trocar: botão da linha; contador e novo convite: painel do link; ocultar link e cancelar convite: "Cadastrar contador" |
| Troca em dois passos | Foco na caixa de confirmação, nunca no botão de confirmar; "Voltar" devolve ao campo |
| Enter nos formulários | Novo cliente, novo contador e criar senha enviam; 422 dos diálogos devolve o foco ao primeiro campo |
| Convite | Senhas diferentes: foco fica no campo; 404: foco vai para o aviso, e o Tab seguinte para "Ir para a entrada" |
| Plano de contas | Enter e espaço abrem; depois de carregar, foco no campo de arquivo; na recusa, em "Carregar plano"; depois de salvar a transitória, no campo da conta; ao ocultar, fica no botão |

## 3. Defeitos

### D1. Convite: o foco se perde na recusa quando o envio é pelo botão "Criar senha"

- ERRO: com o foco em "Criar senha", Enter e resposta 422 deixam `document.activeElement` no
  `body`. Visto no navegador. (`web/src/pages/Invitation.tsx:148`)
- MOTIVO: o botão fica `disabled` durante o envio e perde o foco; nada o devolve. Os diálogos e o
  plano de contas já tratam isso.
- CORREÇÃO: criar `submitRef` no botão (linha 148) e, junto do efeito das linhas 32-34, um efeito
  em `[busy, error]`: se `!busy && error && document.activeElement === document.body`, focar o
  botão. Não mexe em texto nem em chamada. A falha de rede usa o mesmo caminho.

### D2. Só estilo: anel do próprio diálogo pouco visível no tema claro

- ERRO: quando o foco fica no `<dialog>` (cancelar convite; atribuir enquanto carrega as pessoas),
  o anel `--act` cai sobre o fundo escurecido: 2,05:1 (mínimo 3:1 para o foco). No escuro, 4,09:1.
- MOTIVO: `:focus-visible` usa `outline-offset: 2px` (`web/src/styles/base.css:114-117`), que no
  diálogo fica fora da caixa, sobre o `::backdrop`. Valor calculado, não visto em captura.
- CORREÇÃO: depois do bloco `.dialog` (`base.css:618`), `.dialog:focus-visible { outline-offset:
  -2px; }`. Por dentro, sobre `--surf`: 8,21:1 no claro e 3,65:1 no escuro. Conferir por captura
  que o `.dialog-panel` não cobre o anel.

### Observado, sem correção nesta onda

- Trocar de aba pelo teclado (`ManagerTabs`) e o redirecionamento após "Senha criada" deixam o
  foco no `body`. É o padrão das rotas do app, não só das telas novas: vai para `pendencias.md`.

## 4. Contraste das combinações de texto

| Combinação | Onde | Claro | Escuro |
|---|---|---|---|
| `--ink` sobre `--peb` | confirmação da troca | 16,20 | 12,30 |
| `--pe` sobre `--peb` | aviso `.warn` do convite | 5,65 | 7,23 |
| `--er` sobre `--surf` / `--surf2` | `.button-danger` e hover | 7,46 / 6,70 | 6,54 / 5,87 |
| `--ink2` sobre `--surf` | dicas, cabeçalhos, rótulos em 390 px | 7,03 | 7,02 |
| `--ink` sobre `--surf2` | link do convite, hover do fechar | 16,31 | 12,39 |
| `--ink` sobre `--surf` | diálogo, plano de contas | 18,15 | 13,81 |

Todas passam o AA (4,5:1). A onda 3 não criou combinação de cor nova.

## 5. Pendências

### Fechar agora (só front, baratas)

1. **CNPJ sem máscara na página do cliente.** `web/src/pages/accountant/ClientDetails.tsx:159`:
   trocar `{client.cnpj}` por `{formatCnpj(client.cnpj)}` e importar de `../../format/formatCnpj`.
   Não achei teste que espere o valor cru. A WEB-05 também mexe nesse arquivo: mudar só essas duas
   linhas.
2. **Contador em `/chefe` com carteira vazia lê "Cadastre um cliente para começar." sem ter o
   botão.** `web/src/components/OfficeClients.tsx:105`: se `identity?.role === "accountant"`, usar
   um texto novo em `web/src/copy/manager.json` (sugestão: `emptyOffice`, "Nenhum cliente
   cadastrado ainda."), repetido em `docs/design/microcopy.md`. Nos demais casos fica
   `emptyPortfolio`, que o `orq_onda1` espera para o chefe. O revisor roda a suíte para confirmar.

Só duas: não vi uma terceira que valha o risco. D1 e D2 entram como defeitos.

### Ficam

- Dependem do back: vínculo inativado, limite de tentativas no aceite do convite, `DELETE` do
  convite já aceito, remover transitória, histórico, edição, exclusão, regras.
- Fora do escopo ou sem definição: busca e paginação do plano, envio do convite por e-mail ou
  mensagem pronta, recuperar senha, hospedagem e log do código na URL.
- Baixo valor agora: "Tentar de novo", homônimos, aparência em 390 px, diálogo desatualizado após
  404 ou 409, aviso que reaparece em `/entrar`, "voltar" durante o envio, convite que vence com a
  tela aberta.
- Não conferido: leitor de tela, área de transferência real, ponta a ponta com a API real.

## 6. Documentos a atualizar

- `docs/modulos/web.md`: registrar em "Armadilhas" que botão `disabled` durante o envio perde o
  foco e a tela precisa devolvê-lo (diálogos, plano de contas e convite); conferir se as rotas
  `/chefe`, `/chefe/equipe`, `/convite/$token` e o painel do plano de contas estão descritos.
- `docs/design/microcopy.md`: o texto novo da pendência 2, na seção "Chefe".
- `planos/ORQ-TELAS/pendencias.md`: fechar as linhas de teclado (ondas 1 e 2), CNPJ sem máscara e
  carteira vazia do contador; manter leitor de tela; acrescentar o foco após navegação.
- `planos/ORQ-TELAS/diario.md`: linha do levantamento e resumo final (o que ficou de fora e por
  quê).

## 7. Critérios da onda

1. Em `/convite/<código>`, depois de um 422 enviado pelo botão, o foco está em "Criar senha"
   (conferir no navegador).
2. O anel do diálogo focado aparece nos dois temas.
3. A página do cliente mostra o CNPJ com máscara.
4. O contador com carteira vazia em `/chefe` não lê "Cadastre um cliente".
5. Verificação completa da seção 6 do `guardrails.md`, incluindo o `hx verify` adiado.
