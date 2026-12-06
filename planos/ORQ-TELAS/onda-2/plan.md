# ORQ-TELAS, onda 2: equipe e convite de contador

Planejador, 03/12/2026. Faz o papel da ficha nesta onda (guardrails, seção 3). Requisitos
atendidos pela tela: RF-AUT-01, RF-AUT-02, RF-AUT-03 e RF-AVI-02. Documentos irmãos:
`design-brief.md` e `tech-spec.md`.

## 1. Objetivos

1. O chefe vê a equipe (nome, usuário, papel e situação) numa aba "Equipe".
2. O chefe cadastra um contador e recebe o link do convite, que aparece uma única vez.
3. O chefe gera um novo convite e cancela um convite pendente (com confirmação).
4. O contador abre o link, cria a senha e é levado à entrada.
5. Quem não é chefe não vê nada da equipe. O servidor continua decidindo o acesso.

## 2. Telas e rotas do front

| Rota | O que muda |
|---|---|
| `/chefe/equipe` | **Nova.** Aba "Equipe": lista, "Cadastrar contador", painel do convite, confirmação de cancelamento |
| `/chefe`, `/contador` | Só `ManagerTabs` ganha a terceira aba "Equipe" (para o chefe, como hoje) |
| `/convite/$token` | Deixa de ser só um título: formulário público de criação de senha |
| `/entrar` | Passa a mostrar o aviso de sucesso vindo do estado do histórico |

## 3. Rotas do back usadas (todas já existem)

| Chamada | Quando |
|---|---|
| `GET /api/v1/accountants` | Ao abrir `/chefe/equipe` e depois de gravar, ou de recusa 404 e 409 numa ação de convite |
| `GET /api/v1/session` | Ao abrir `/chefe/equipe` (papel e "(você)") |
| `POST /api/v1/accountants` | "Salvar e gerar convite" |
| `POST /api/v1/accountants/{member_id}/invitation` | "Gerar novo convite" |
| `DELETE /api/v1/accountants/{member_id}/invitation` | "Sim, cancelar o convite" |
| `POST /api/v1/invitations/accept` | "Criar senha" (sem sessão) |
| `DELETE /api/v1/session` | "Sair" |

## 4. Critérios verificáveis

Arquivo de teste do revisor: `web/tests/orq_onda2.test.tsx` (Vitest + Testing Library, API falsa
com `createApiClient({ baseUrl, fetch })`, rota aberta por `createAppRouter` com histórico em
memória).

Os textos, papéis ARIA e nomes de botões desta seção são finais. O `design.md` pode acrescentar
classes e desenho, mas não mudar estes textos. As chaves de `copy` estão na seção 6.

### Regras que valem para todos os critérios

- Diálogo: papel `dialog`, nome acessível igual ao título, só existe no DOM enquanto aberto.
- Tabela: papel `table`, nome acessível "Equipe do escritório".
- Painel do convite: papel `region`, nome acessível "Convite de {nome}". Fica na página, fora de
  diálogo. Existe no máximo um.
- Erro: elemento com papel `alert` e o texto igual ao `detail` da API (dentro do `dialog`, quando
  há um aberto).
- Corpo dos pedidos comparado por igualdade (nenhum campo a mais).
- A tela pede a lista de novo depois de gravar: a API falsa precisa guardar estado.
- "Contador" e "Ativo" aparecem em mais de uma linha: procure dentro da linha (`within(row)`).

### Dados dos exemplos (sintéticos)

- **CHEFE** (`GET /session`): `{"username":"chefe_1","name":"Chefe Teste","role":"manager","firm_id":"firm-1","firm_name":"ESCRITORIO SINTETICO"}`.
- **CONTADOR** (`GET /session`): igual, com `username` "contador_a", `name` "Contador Teste A",
  `role` "accountant".
- **EQUIPE** (`GET /accountants`, nesta ordem):

| id | name | username | role | status |
|---|---|---|---|---|
| member-1 | Chefe Teste | chefe_1 | manager | ativo |
| member-2 | Contador Teste A | contador_a | accountant | ativo |
| member-3 | Contador Teste B | contador_b | accountant | convite_pendente |
| member-4 | Contador Teste C | contador_c | accountant | convite_vencido |
| member-5 | Contador Teste D | contador_d | accountant | sem_convite |

- **CONVITE_E** (resposta 201 do cadastro): `{"id":"member-6","name":"Contador Teste E","username":"contador_e","role":"accountant","status":"convite_pendente","invitation_code":"codigo-teste","invitation_path":"/convite/codigo-teste","expires_at":"2026-12-05T17:30:00Z"}`.
- Senhas de exemplo: "senha-teste", "senha-outra" e "curta".

### c1: o chefe vê a equipe com a situação e as ações de cada pessoa

- **Entrada:** abrir `/chefe` com CHEFE e clicar no link "Equipe".
- **Saída:**
  - A rota é `/chefe/equipe`; o link "Equipe" tem `aria-current="page"` e o link "Clientes do
    escritório" não tem. Há o `h1` "Área do chefe" e o botão "Cadastrar contador".
  - Antes de `GET /accountants` responder, há um `status` com "Carregando a equipe…".
  - Cabeçalhos: "Nome", "Usuário", "Papel", "Situação" e "Ação".
  - member-1: "Chefe Teste (você)", "chefe_1", "Chefe", "Ativo"; nenhum botão.
  - member-2: "Contador Teste A", "contador_a", "Contador", "Ativo"; nenhum botão.
  - member-3: "Convite pendente"; botões "Gerar novo convite: Contador Teste B" (visível "Gerar
    novo convite") e "Cancelar convite: Contador Teste B" (visível "Cancelar convite").
  - member-4: "Convite vencido"; só "Gerar novo convite: Contador Teste C".
  - member-5: "Sem convite"; só "Gerar novo convite: Contador Teste D".
  - Nenhum `region` de convite.
- **Entrada (só o chefe):** `GET /accountants` devolve só member-1.
- **Saída:** a tabela com a linha do chefe e o texto "Nenhum contador ainda. Cadastre um contador
  para dividir os clientes.".
- **Entrada (erro):** `GET /accountants` falha na rede (`TypeError`).
- **Saída:** `alert` com "Não foi possível falar com o Lastro. Confira sua conexão e tente de
  novo.", nenhum "Carregando a equipe…" e nenhuma `table`.

### c2: o cadastro mostra o link do convite uma única vez, com validade e "Copiar"

- **Entrada:** em `/chefe/equipe`, clicar em "Cadastrar contador"; escrever "Contador Teste E" em
  "Nome do contador" e "contador_e" em "Usuário de entrada"; clicar em "Salvar e gerar convite".
  `POST` responde 201 CONVITE_E; o `GET` seguinte traz member-6.
- **Saída:**
  - O diálogo "Cadastrar contador" tem os dois campos, os botões "Salvar e gerar convite",
    "Cancelar" e "Fechar", e o foco começa em "Nome do contador".
  - `POST /api/v1/accountants` com `{"name":"Contador Teste E","username":"contador_e"}`.
  - O diálogo fecha e aparece o `region` "Convite de Contador Teste E", que recebe o foco, com:
    `status` "Copie o link agora. Ele não aparece de novo."; "Usuário de entrada: contador_e";
    "Mande para a pessoa o link e o usuário de entrada."; campo somente leitura "Link do convite"
    com valor `${window.location.origin}/convite/codigo-teste`; "Vale até 05/12/2026 às 14:30"
    (horário de Brasília); botões "Copiar" e "Ocultar link".
  - Não há "Um link anterior desta pessoa não vale mais.".
  - Há um novo `GET /api/v1/accountants`; a linha de "Contador Teste E" mostra "Convite pendente".
  - Nem `localStorage`, nem `sessionStorage`, nem `router.state.location` (endereço e estado)
    contêm "codigo-teste".
- **Entrada (copiar):** com `navigator.clipboard.writeText` falso que resolve, clicar em "Copiar".
- **Saída:** chamado com o endereço inteiro; `status` "Link copiado." no painel.
- **Entrada (sem área de transferência):** `navigator.clipboard` indefinido; clicar em "Copiar".
- **Saída:** `alert` "Não foi possível copiar o link. Selecione o endereço e copie manualmente.";
  o campo continua com o endereço; nenhum "Link copiado.".
- **Entrada (ocultar):** clicar em "Ocultar link".
- **Saída:** o `region` some e nenhum elemento tem "codigo-teste" no texto ou no valor.
- **Entrada (sair da aba):** com o painel aberto, ir a "Clientes do escritório" e voltar a
  "Equipe".
- **Saída:** nenhum `region` de convite.

### c3: recusa do cadastro aparece no diálogo, sem validação no front

- **Entrada:** no diálogo, "Contador Teste E" e "contador_a"; `POST` responde 409 com `detail`
  "Este usuário já existe. Escolha outro.".
- **Saída:** o diálogo continua aberto, com `alert` desse texto e os campos preenchidos; nenhum
  `region`.
- **Entrada (vazio):** abrir o diálogo e salvar sem escrever nada; `POST` responde 422 com
  `detail` "Informe o nome do contador.".
- **Saída:** o `POST` foi enviado com `{"name":"","username":""}`; `alert` com esse texto.
- **Entrada (sem usuário):** só o nome; 422 "Informe o usuário de entrada do contador.".
- **Saída:** o mesmo comportamento, com esse texto.
- **Entrada (Esc):** `keydown` `Escape` num campo do diálogo.
- **Saída:** o diálogo sai do DOM, sem `POST` novo, e o foco volta a "Cadastrar contador". Ao
  reabrir, os campos estão vazios e sem `alert`.

### c4: o chefe gera um novo convite e cancela um convite com confirmação

- **Entrada (novo):** clicar em "Gerar novo convite: Contador Teste C"; `POST` responde 201 com os
  dados de member-4, `status` "convite_pendente" e os mesmos `invitation_code`, `invitation_path`
  e `expires_at` de CONVITE_E.
- **Saída:** `POST /api/v1/accountants/member-4/invitation` sem corpo, sem diálogo antes;
  `region` "Convite de Contador Teste C" com o conteúdo do c2 (usuário "contador_c") mais "Um link
  anterior desta pessoa não vale mais."; novo `GET`; a linha passa a "Convite pendente".
- **Entrada (já criou a senha):** o `POST` responde 409 "Este contador já criou a senha.".
- **Saída:** `alert` na página com esse texto; nenhum `region`; novo `GET /api/v1/accountants`
  (o `alert` continua depois que a lista chega).
- **Entrada (cancelar):** clicar em "Cancelar convite: Contador Teste B".
- **Saída:** diálogo "Cancelar convite" com "Contador: Contador Teste B", "O link enviado para
  esta pessoa deixa de valer.", "Para convidar de novo, gere um novo convite." e os botões
  "Manter convite", "Sim, cancelar o convite" e "Fechar". Nenhum `DELETE`.
- **Entrada:** "Manter convite".
- **Saída:** o diálogo fecha, sem `DELETE`; o foco volta ao botão que abriu.
- **Entrada:** abrir de novo e clicar em "Sim, cancelar o convite"; `DELETE` responde 204 e o
  `GET` seguinte traz member-3 com `sem_convite`.
- **Saída:** `DELETE /api/v1/accountants/member-3/invitation`; o diálogo fecha; `status` "Convite
  cancelado. O link não vale mais."; a linha mostra "Sem convite" e não tem mais "Cancelar
  convite: Contador Teste B". Se o painel aberto era o dessa pessoa, ele some.
- **Entrada (recusa):** o `DELETE` responde 404 "Contador não encontrado no seu escritório.".
- **Saída:** o diálogo continua aberto, com `alert` desse texto; há um novo `GET`.

### c5: o contador cria a senha pela tela pública do convite

- **Entrada:** abrir `/convite/codigo-teste`.
- **Saída:** `h1` "Criar sua senha"; "Use o convite que o chefe do escritório mandou para você.";
  campos "Usuário", "Senha" e "Repita a senha"; botão "Criar senha". Nenhum pedido à API (nem
  `GET /session`).
- **Entrada (senhas diferentes):** "contador_e", "senha-teste", "senha-outra"; "Criar senha".
- **Saída:** `alert` "As duas senhas não são iguais. Digite de novo."; nenhum pedido.
- **Entrada (curta):** "curta" nos dois campos; `POST` responde 422 "A senha precisa ter pelo
  menos 8 caracteres.".
- **Saída:** `alert` com esse texto; o formulário continua, com os campos preenchidos.
- **Entrada (sucesso):** "contador_e" e "senha-teste" nos dois; `POST` responde 200
  `{"message":"Senha criada. Agora é só entrar."}`.
- **Saída:** `POST /api/v1/invitations/accept` com
  `{"invitation_code":"codigo-teste","username":"contador_e","password":"senha-teste"}`; a rota
  passa a `/entrar`; `status` "Senha criada. Agora é só entrar."; `heading` "Entrar"; o endereço
  não contém "codigo-teste".
- **Entrada (convite morto):** `POST` responde 404 com `detail` "Este convite não vale mais. Peça
  um novo ao chefe do escritório.".
- **Saída:** `alert` com esse texto; nenhum campo nem botão "Criar senha"; o texto "Se você
  digitou o usuário errado, abra o link do convite de novo."; link "Ir para a entrada" para
  `/entrar`.
- **Entrada (rede):** o `fetch` falso lança `TypeError`.
- **Saída:** `alert` com a mensagem de rede do c1; o formulário continua.

### c6: quem não é chefe e sessão vencida

- **Entrada (contador):** abrir `/chefe/equipe` com CONTADOR; `GET /accountants` responde 403
  "Só o chefe do escritório pode fazer isso.".
- **Saída:** `alert` com esse texto; nenhuma `table`, nenhum botão "Cadastrar contador" e nenhum
  "Carregando a equipe…".
- **Entrada (sessão vencida):** 401 "Sua sessão terminou. Entre de novo." em cada um, em separado:
  `GET /accountants`, `POST /accountants`, `POST .../invitation` e `DELETE .../invitation`.
- **Saída:** a rota passa a `/entrar` e o texto aparece na tela.

## 5. Riscos para os testes que já existem

| Arquivo | O que exige | Cuidado |
|---|---|---|
| `web/tests/routes.test.tsx` | `/convite/abc123` mostra "Criar sua senha", sem `apiClient` | O `h1` aparece de imediato; nenhuma chamada ao abrir. O botão se chama "Criar senha", outro texto |
| `web/tests/web02_manager_clients.test.tsx` | Links "Clientes do escritório" e "Seus clientes" com `aria-current`; `fetch` falso recusa chamada desconhecida | A aba nova não busca nada fora de `/chefe/equipe`; usar `activeOptions={{ exact: true }}` |
| `web/tests/web02_contador.test.tsx` e `web02_api_local.test.tsx` | Comportamento de `/entrar` (rótulos "Usuário" e "Senha", `alert` da recusa) | Só acrescentar o aviso `status`; não mudar o resto de `SignIn` |
| `tests/web/test_web_foundation.py` (c5) | Todo texto de `copy/*.json` igual em `microcopy.md`; nenhum literal em JSX | Atualizar o `microcopy.md` junto, inclusive a troca de `tabsLabel` |
| `web/tests/orq_onda1.test.tsx` (revisor) | Telas de `/chefe` | Não mexer em `OfficeClients`, `AssignDialog` e `NewClientDialog` |
| `hx check-clean` | Sem segredo aparente | Códigos e senhas de exemplo curtos (menos de 16 caracteres) e óbvios |

## 6. Chaves de `copy`

`web/src/copy/manager.json` (novas; `tabsLabel` **muda**):

| Chave | Texto |
|---|---|
| `tabsLabel` | Áreas do escritório |
| `teamTab` | Equipe |
| `teamDescription` | Convide os contadores e veja quem já criou a senha. |
| `team` | Equipe do escritório |
| `loadingTeam` | Carregando a equipe… |
| `noAccountants` | Nenhum contador ainda. Cadastre um contador para dividir os clientes. |
| `columnName` | Nome |
| `columnUsername` | Usuário |
| `columnRole` | Papel |
| `columnStatus` | Situação |
| `roleManager` | Chefe |
| `roleAccountant` | Contador |
| `statusActive` | Ativo |
| `statusPending` | Convite pendente |
| `statusExpired` | Convite vencido |
| `statusNoInvite` | Sem convite |
| `newAccountant` | Cadastrar contador |
| `accountantName` | Nome do contador |
| `accountantUsername` | Usuário de entrada |
| `accountantUsernameHint` | É com ele que a pessoa entra. Fica em letras minúsculas. |
| `saveAccountant` | Salvar e gerar convite |
| `renewInvite` | Gerar novo convite |
| `cancelInvite` | Cancelar convite |
| `inviteFor` | Convite de |
| `inviteOnce` | Copie o link agora. Ele não aparece de novo. |
| `inviteSend` | Mande para a pessoa o link e o usuário de entrada. |
| `inviteReplaced` | Um link anterior desta pessoa não vale mais. |
| `inviteLink` | Link do convite |
| `atTime` | às |
| `hideInvite` | Ocultar link |
| `cancelInviteEffect` | O link enviado para esta pessoa deixa de valer. |
| `cancelInviteNext` | Para convidar de novo, gere um novo convite. |
| `keepInvite` | Manter convite |
| `confirmCancelInvite` | Sim, cancelar o convite |
| `inviteCancelled` | Convite cancelado. O link não vale mais. |

`web/src/copy/general.json` (novas):

| Chave | Texto |
|---|---|
| `invitationIntro` | Use o convite que o chefe do escritório mandou para você. |
| `invitationUsernameHint` | Use o usuário que o chefe do escritório passou a você. |
| `passwordHint` | Pelo menos 8 caracteres. |
| `repeatPassword` | Repita a senha |
| `passwordMismatch` | As duas senhas não são iguais. Digite de novo. |
| `createPassword` | Criar senha |
| `invitationRetry` | Se você digitou o usuário errado, abra o link do convite de novo. |

Reaproveitadas sem mudança: `manager.title`, `manager.columnAction`, `manager.you`,
`accountant.expiresAt` ("Vale até"), `accountant.copyLink` ("Copiar"), `accountant.linkCopied`,
`general.copyFailed`, `general.invitation`, `general.username`, `general.password`,
`general.goToSignIn`, `general.cancel`, `general.close`, `general.networkError`. O título do
diálogo de cadastro é `newAccountant`; o do cancelamento é `cancelInvite`; "Contador:" usa
`roleAccountant`; "Usuário de entrada:" usa `accountantUsername`. "Senha criada. Agora é só
entrar." vem da API (`message`), não de `copy`.

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| D1 | A aba é a rota `/chefe/equipe`, com o mesmo `h1` "Área do chefe" | É o exemplo dos guardrails; as três abas ficam na mesma área |
| D2 | `tabsLabel` passa a "Áreas do escritório" | "Listas de clientes" deixa de descrever a navegação |
| D3 | O link do convite aparece num painel da página, não num diálogo | Diálogo fecha com Esc ou clique fora, e o link se perderia |
| D4 | O painel fica até "Ocultar link", outro convite, o cancelamento do dele ou a saída da aba; abrir um diálogo não o apaga | Evita perder o link sem querer |
| D5 | O código só vive no estado do componente; nada em storage, log ou estado do histórico | É segredo |
| D6 | O painel mostra o usuário de entrada | O aceite exige o usuário igual; errar dá a mesma recusa do convite morto |
| D7 | Validade com data e hora de Brasília | O convite vale 48 h por padrão; só a data engana |
| D8 | "Copiar" usa `navigator.clipboard` dentro de `try`; sem ele, mostra `copyFailed` e o campo fica selecionável | Mesmo padrão do link do mês; vale para jsdom e http fora de `localhost` |
| D9 | "Gerar novo convite" não pede confirmação; o painel avisa que o link anterior morreu | Os guardrails só pedem confirmação no cancelamento; o link novo aparece na hora |
| D10 | "Gerar novo convite" para toda pessoa não ativa; "Cancelar convite" só para convite pendente | Convite vencido já não vale; cancelar não muda nada de útil |
| D11 | Os botões da confirmação são "Manter convite" e "Sim, cancelar o convite" | "Cancelar" ao lado de "Cancelar convite" confunde |
| D12 | Enquanto um convite é gerado, os botões de convite e "Cadastrar contador" ficam desabilitados | Dois pedidos juntos poderiam mostrar um link já revogado |
| D13 | Nenhuma validação no front no cadastro; a tela não passa o usuário para minúsculas | O back faz as duas coisas; mesma regra da onda 1 |
| D14 | A tela do convite pede "Repita a senha" e compara no front | Está no protótipo; não há recuperação de senha nem novo convite para quem já criou a senha, então um erro de digitação trancaria a pessoa |
| D15 | O tamanho mínimo da senha só é conferido pelo back | Regra num lugar só |
| D16 | Sem botão de mostrar senha na tela do convite | "Repita a senha" já cobre o erro de digitação |
| D17 | O 404 esconde o formulário e acrescenta a dica de abrir o link de novo, mais "Ir para a entrada" | O 404 também sai com usuário errado, sem gastar o convite; sem a dica a pessoa pediria outro à toa |
| D18 | Sucesso do aceite: ir a `/entrar` com `replace`, mensagem da API no estado `aviso`, mostrada como `status` verde | Mostra e leva, num passo; o `motivo` de hoje é vermelho (erro); o código sai do histórico |
| D19 | Botão "Cadastrar contador" só com `GET /session` dizendo `manager`; contador na rota vê o 403 da API, sem redirecionar | Mesma regra da onda 1 (D14 e D15) |
| D20 | O aviso "Cadastre um contador antes de trocar o responsável." não muda | A aba "Equipe" é o caminho; mexer no diálogo da onda 1 não é preciso |
| D21 | Nenhuma biblioteca nova | Tudo se faz com o que já existe |

## Fora desta onda / pendências

| Item | Motivo |
|---|---|
| Editar nome ou usuário, excluir ou inativar contador | Fora de todas as ondas; um usuário digitado errado fica na lista (dá para cancelar o convite) |
| Recuperar ou trocar senha | Fora de todas as ondas |
| `POST /invitations/accept` não tem limite de tentativas (o `PublicLinkLimiter` só cobre as rotas `publico`) | Pendência do back. O código de 256 bits segura a adivinhação, mas não há 429 nem freio de volume |
| `DELETE .../invitation` responde 204 mesmo se a pessoa já criou a senha | Pendência do back. A tela diz que o link não vale mais (verdade) e a lista nova mostra "Ativo"; o acesso da pessoa não é retirado |
| O código vai no caminho da página; o log do servidor que entregar o front pode gravá-lo | Hospedagem `[definir]` |
| Botão que copia mensagem pronta (link e usuário) para mandar ao contador; envio por e-mail | Não há texto nem envio definidos |
| Quantidade de clientes por pessoa e "Reativar" ou "Redefinir senha" do protótipo | A API não oferece |
| Painel não se atualiza quando o convite vence com a tela aberta | Raro; gerar novo convite resolve |
