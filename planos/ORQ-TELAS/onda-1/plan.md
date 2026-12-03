# ORQ-TELAS, onda 1: clientes do escritório (cadastro e atribuição)

Planejador, 03/12/2026. Faz o papel da ficha nesta onda (guardrails, seção 3). Requisitos
atendidos pela tela: RF-CAD-01 (cadastro, que a API só libera ao chefe), RF-AUT-02, RF-AUT-03,
RF-AUT-04 e RF-AVI-02. Documentos irmãos: `design-brief.md` e `tech-spec.md`.

## 1. Objetivos

1. Em `/chefe`, o chefe cadastra um cliente com nome e CNPJ, um por vez. O cadastro não atribui;
   depois de salvar, a tela oferece "Atribuir agora".
2. A lista do chefe mostra cliente, CNPJ, responsável ou "Sem responsável" e a ação "Atribuir" ou
   "Trocar responsável".
3. O chefe atribui ou troca o responsável, ele próprio incluído. A troca pede confirmação.
4. Quem não é chefe não vê nenhuma dessas ações. O servidor continua decidindo o acesso.

## 2. Telas e rotas do front

Nenhuma rota nova no front.

| Rota | O que muda |
|---|---|
| `/chefe` | A lista simples vira tabela com ações; botão "Cadastrar cliente"; aviso de sucesso na página; diálogos "Cadastrar cliente", "Atribuir responsável" e "Trocar responsável" |
| `/contador` | Nada muda (lista simples, inclusive a aba "Seus clientes" do chefe) |
| `/contador/clientes/$clientId` | Nada muda |

## 3. Rotas do back usadas (todas já existem)

| Chamada | Quando |
|---|---|
| `GET /api/v1/clients` | Ao abrir `/chefe` e de novo depois de cada gravação ou de recusa 404 e 409 na atribuição |
| `GET /api/v1/session` | Ao abrir `/chefe` (papel e "(você)") |
| `POST /api/v1/clients` | "Salvar cliente" |
| `GET /api/v1/accountants` | Só ao abrir o diálogo de atribuir ou trocar |
| `POST /api/v1/clients/{client_id}/assignment` | Primeira atribuição |
| `PUT /api/v1/clients/{client_id}/assignment` | "Confirmar a troca" |
| `DELETE /api/v1/session` | "Sair" (já existe) |

## 4. Critérios verificáveis

Arquivo de teste do revisor: `web/tests/orq_onda1.test.tsx` (Vitest + Testing Library, API falsa
com `createApiClient({ baseUrl, fetch })`, rota aberta por `createAppRouter`).

Os textos, papéis ARIA e nomes de botões desta seção são finais. O `design.md` pode acrescentar
dicas e classes, mas não mudar estes textos. As chaves de `copy` estão na seção 7.

### Regras que valem para todos os critérios

- O diálogo tem papel `dialog`, o nome acessível é o título dele e ele só existe no DOM enquanto
  está aberto.
- A tabela tem papel `table` e nome acessível "Clientes do escritório".
- Erro dentro de um diálogo: elemento com papel `alert` dentro do `dialog`, com o texto igual ao
  `detail` da API.
- Sucesso: elemento com papel `status` na página, fora de diálogo.
- Nos exemplos o corpo do pedido é comparado por igualdade (nenhum campo a mais).
- Como a tela pede a lista de novo depois de gravar, a API falsa precisa guardar estado.

### Dados dos exemplos (sintéticos; CNPJ sempre com DV inválido)

- **CHEFE** (`GET /session`): `{"username":"chefe_1","name":"Chefe Teste","role":"manager","firm_id":"firm-1","firm_name":"ESCRITORIO SINTETICO"}`.
- **CONTADOR** (`GET /session`): igual, com `username` "contador_a", `name` "Contador Teste A",
  `role` "accountant".
- **PESSOAS** (`GET /accountants`, nesta ordem):
  `{"id":"member-1","name":"Chefe Teste","username":"chefe_1","role":"manager","status":"ativo"}`,
  `{"id":"member-2","name":"Contador Teste A","username":"contador_a","role":"accountant","status":"ativo"}`,
  `{"id":"member-3","name":"Contador Teste B","username":"contador_b","role":"accountant","status":"convite_pendente"}`.
- **C1** (`GET /clients`): `{"id":"client-1","name":"CLIENTE SINTETICO 1","cnpj":"11222333000100","responsible":{"id":"member-2","name":"Contador Teste A","username":"contador_a"}}`.
- **C2**: `{"id":"client-2","name":"CLIENTE SINTETICO 2","cnpj":"00000000000000","responsible":null}`.

A API de verdade recusa `11.222.333/0001-00` por causa do dígito verificador. Nos exemplos de
sucesso isso não importa, porque a API falsa responde o que o teste quiser. Não escreva no
repositório um CNPJ com dígito verificador válido.

### c1: o chefe vê a lista com CNPJ, responsável e a ação de cada cliente

- **Entrada:** abrir `/chefe` com CHEFE e a lista [C1, C2, C3], onde C3 é
  `{"id":"client-3","name":"CLIENTE SINTETICO 3","cnpj":"00000000000000","responsible":{"id":"member-1","name":"Chefe Teste","username":"chefe_1"}}`.
- **Saída:**
  - Antes de `GET /clients` responder, há um `status` com "Carregando os clientes…".
  - A tabela tem os cabeçalhos "Cliente", "CNPJ", "Responsável" e "Ação".
  - Linha de C1: link "CLIENTE SINTETICO 1" (destino `/contador/clientes/client-1`),
    "11.222.333/0001-00", "Contador Teste A" e botão com nome acessível
    "Trocar responsável: CLIENTE SINTETICO 1" (texto visível "Trocar responsável").
  - Linha de C2: "00.000.000/0000-00", "Sem responsável" e botão
    "Atribuir: CLIENTE SINTETICO 2" (texto visível "Atribuir").
  - Linha de C3: "Chefe Teste (você)".
  - Há um botão "Cadastrar cliente".
  - Nenhum pedido a `GET /api/v1/accountants`.
- **Entrada (vazio):** a mesma tela com `GET /clients` devolvendo `[]`.
- **Saída:** "Nenhum cliente cadastrado ainda. Cadastre um cliente para começar.", o botão
  "Cadastrar cliente" (um só) e nenhuma `table`.
- **Entrada (erro):** `GET /clients` falha na rede (o `fetch` falso lança `TypeError`).
- **Saída:** `alert` com "Não foi possível falar com o Lastro. Confira sua conexão e tente de
  novo." e nenhum "Carregando os clientes…".

### c2: o chefe cadastra um cliente sem atribuir e recebe "Atribuir agora"

- **Entrada:** `/chefe` com CHEFE e lista `[]`; clicar em "Cadastrar cliente"; escrever
  "CLIENTE SINTETICO 4" em "Nome do cliente" e "11.222.333/0001-00" em "CNPJ"; clicar em
  "Salvar cliente". `POST /api/v1/clients` responde 201
  `{"id":"client-4","name":"CLIENTE SINTETICO 4","cnpj":"11222333000100"}` e o `GET /clients`
  seguinte devolve esse cliente com `responsible: null`.
- **Saída:**
  - O diálogo "Cadastrar cliente" tem só os campos "Nome do cliente" e "CNPJ" (nenhum
    `combobox`), os botões "Salvar cliente", "Cancelar" e "Fechar", e o foco começa em
    "Nome do cliente".
  - `POST` com corpo `{"name":"CLIENTE SINTETICO 4","cnpj":"11.222.333/0001-00"}`.
  - O diálogo fecha; um `status` contém "Cliente cadastrado. Ele ainda não tem responsável." e
    o botão "Atribuir agora".
  - A tabela mostra "CLIENTE SINTETICO 4" com "Sem responsável".
  - Nenhum pedido a `/accountants` nem a `/assignment`.
- **Entrada (Esc):** clicar em "Cadastrar cliente" e disparar `keydown` com `key: "Escape"` num
  campo do diálogo.
- **Saída:** o diálogo sai do DOM, nenhum `POST`, e o foco volta ao botão "Cadastrar cliente".
- **Entrada (Cancelar):** abrir de novo, escrever um nome, clicar em "Cancelar" e reabrir.
- **Saída:** os campos voltam vazios.

### c3: recusa do cadastro aparece no diálogo, como a API mandou, sem validação no front

- **Entrada:** no diálogo, "CLIENTE SINTETICO 4" e "11.222.333/0001-00"; o `POST` responde 422
  `{"type":"about:blank","title":"Dados inválidos","status":422,"detail":"O CNPJ informado não é válido. Confira os números."}`.
- **Saída:** o diálogo continua aberto; `alert` dentro dele com "O CNPJ informado não é válido.
  Confira os números."; os dois campos mantêm o que foi escrito; nenhum aviso de sucesso.
- **Entrada (repetido):** o `POST` responde 409 com `detail` "Este CNPJ já está cadastrado no
  seu escritório.".
- **Saída:** o mesmo comportamento, com esse texto.
- **Entrada (vazio):** abrir o diálogo e clicar em "Salvar cliente" sem escrever nada; o `POST`
  responde 422 com `detail` "Informe o nome do cliente.".
- **Saída:** o `POST` foi enviado com `{"name":"","cnpj":""}` e o `alert` mostra "Informe o nome
  do cliente.".

### c4: o chefe atribui um responsável, buscando as pessoas só ao abrir o diálogo

- **Entrada:** `/chefe` com CHEFE e lista [C1, C2]; clicar em "Atribuir: CLIENTE SINTETICO 2".
- **Saída:**
  - Só agora há um `GET /api/v1/accountants`.
  - Diálogo "Atribuir responsável" com o texto "Cliente: CLIENTE SINTETICO 2".
  - Campo "Responsável" (`combobox`) com as opções, nesta ordem: "Escolha uma pessoa",
    "Chefe Teste (você)", "Contador Teste A", "Contador Teste B · convite pendente".
  - O botão "Atribuir responsável" começa desabilitado.
- **Entrada:** escolher "Contador Teste A" e clicar em "Atribuir responsável"; o `POST` responde
  201 `{"responsible":{"id":"member-2","name":"Contador Teste A","username":"contador_a"}}`.
- **Saída:** `POST /api/v1/clients/client-2/assignment` com corpo `{"member_id":"member-2"}`;
  nenhum `PUT`; o diálogo fecha; `status` "Responsável atribuído."; a linha de
  "CLIENTE SINTETICO 2" mostra "Contador Teste A" e o botão
  "Trocar responsável: CLIENTE SINTETICO 2".
- **Entrada (Atribuir agora):** depois do cadastro do c2, clicar em "Atribuir agora".
- **Saída:** abre "Atribuir responsável" com "Cliente: CLIENTE SINTETICO 4"; o aviso de cadastro
  some; ao confirmar, o `POST` vai para `/api/v1/clients/client-4/assignment`.

### c5: a troca de responsável pede confirmação e só afirma o que a ACE-04 prova

- **Entrada:** `/chefe` com CHEFE e lista [C1, C2]; clicar em
  "Trocar responsável: CLIENTE SINTETICO 1".
- **Saída:** diálogo "Trocar responsável" com "Cliente: CLIENTE SINTETICO 1" e
  "Responsável atual: Contador Teste A"; campo "Novo responsável" com "Escolha uma pessoa",
  "Chefe Teste (você)" e "Contador Teste B · convite pendente" (o atual fica de fora); botão
  "Continuar" desabilitado.
- **Entrada:** escolher "Contador Teste B · convite pendente" e clicar em "Continuar".
- **Saída:** nenhum `PUT` ainda. O diálogo mostra "Confira antes de confirmar.",
  "Novo responsável: Contador Teste B",
  "Contador Teste A perde o acesso a este cliente na hora, mesmo que já esteja no sistema.",
  "Contador Teste B passa a ter acesso a este cliente na hora.",
  "O nome e o CNPJ do cliente não mudam.", e os botões "Confirmar a troca" e "Voltar".
- **Entrada:** clicar em "Voltar".
- **Saída:** volta ao campo "Novo responsável", com a mesma pessoa escolhida, sem pedido.
- **Entrada:** "Continuar" e "Confirmar a troca"; o `PUT` responde 200
  `{"responsible":{"id":"member-3","name":"Contador Teste B","username":"contador_b"}}`.
- **Saída:** `PUT /api/v1/clients/client-1/assignment` com `{"member_id":"member-3"}`; nenhum
  `POST` de atribuição; o diálogo fecha; `status` "Responsável trocado."; a linha mostra
  "Contador Teste B".
- **Entrada (chefe assume):** na troca de C1, escolher "Chefe Teste (você)" e "Continuar".
- **Saída:** "Novo responsável: Chefe Teste (você)" e "Você passa a ter acesso a este cliente na
  hora.".
- **Entrada (chefe devolve):** cliente cujo responsável é `member-1` (C3 do c1); escolher
  "Contador Teste A" e "Continuar".
- **Saída:** "Você deixa de abrir este cliente na hora. Ele continua na lista do escritório.".

### c6: papel, recusas da atribuição e sessão vencida

- **Entrada (contador):** abrir `/chefe` com CONTADOR e lista [C1].
- **Saída:** o cliente e o responsável aparecem; depois que `GET /session` responde, não há botão
  "Cadastrar cliente", nem "Atribuir…", nem "Trocar responsável…", nem coluna "Ação", e nenhum
  pedido a `/accountants`.
- **Entrada (recusa):** como no c4, mas o `POST` de atribuição responde 409 com `detail`
  "Este cliente já tem um responsável. Use a reatribuição.".
- **Saída:** o diálogo continua aberto, com `alert` desse texto; nenhum "Responsável atribuído.";
  há um novo `GET /api/v1/clients`.
- **Entrada (pessoas recusadas):** `GET /accountants` responde 403 com `detail` "Só o chefe do
  escritório pode fazer isso.".
- **Saída:** o diálogo mostra o `alert` com esse texto e não mostra `combobox`.
- **Entrada (sessão vencida):** o `POST /clients` (ou o `GET /accountants`) responde 401 com
  `detail` "Sua sessão terminou. Entre de novo.".
- **Saída:** a rota passa a `/entrar` e esse texto aparece na tela.

## 5. Riscos para os testes que já existem

| Arquivo | O que exige | Cuidado |
|---|---|---|
| `web/tests/web02_manager_clients.test.tsx` | `fetch` falso responde só `GET /session`, `/clients`, `/clients/client-1` e `/bank-accounts`; qualquer outra chamada lança | `GET /accountants` só ao abrir o diálogo; nada novo no carregamento de `/chefe` além de `GET /session` |
| idem | `findByText("CLIENTE SINTETICO 2")` e `findByText(OWN.name)` aceitam um só elemento | Uma única marcação para desktop e celular (sem lista duplicada); o nome do cliente não se repete em texto escondido dentro do botão: use `aria-label` |
| idem | `findByRole("link", { name: <nome do cliente> })` em `/chefe`, e "Voltar à carteira" volta a `/chefe` | O nome continua sendo link, com `state={{ voltar: "/chefe" }}` |
| idem | `findByText("Área do chefe")` aceita um só elemento | Não repetir esse texto (nem em `caption`) |
| idem | Links "Clientes do escritório" e "Seus clientes" com `aria-current="page"`; `/contador` do chefe filtra os próprios e mostra `OWN_EMPTY` | Não mexer em `ManagerTabs` nem no ramo do contador |
| `web/tests/routes.test.tsx` | "Área do chefe" em `/chefe` sem API (as chamadas falham) | O `h1` aparece sem esperar resposta; falha de `GET /session` não quebra a tela |
| `tests/web/test_web_foundation.py` (c5) | Todo texto de `copy/*.json` está igual em `docs/design/microcopy.md`; nenhum texto literal em JSX de `pages/` e `components/` | Atualizar o `microcopy.md` junto; evitar `\|` nos textos |
| idem (c1) | `pnpm run lint`, `test` e `build` | O Biome tem regras de acessibilidade (clique sem teclado, `autoFocus`) |

Ambiente de teste: o jsdom não implementa `HTMLDialogElement.showModal`. O componente de diálogo
precisa funcionar sem ele (ver `tech-spec.md`, seção 6).

## 6. Decisões

| # | Decisão | Motivo |
|---|---|---|
| D1 | O cadastro não tem campo de responsável; um cliente por vez | Divergência já decidida; `POST /clients` só recebe nome e CNPJ |
| D2 | Sem coluna "Situação do mês", sem lote e sem toast; sucesso em aviso na página | Divergência já decidida; a API não dá a situação do mês |
| D3 | Rótulo "Nome do cliente" (o protótipo diz "Razão social") | Casa com a mensagem da API "Informe o nome do cliente." |
| D4 | Nenhuma validação no front: o pedido vai como foi escrito e o erro da API aparece no diálogo | Divergência já decidida; as regras de CNPJ ficam num lugar só |
| D5 | O campo CNPJ não usa teclado numérico, máscara nem limite de tamanho | O CNPJ alfanumérico (CAD-01) tem letras |
| D6 | Máscara só na exibição da coluna; fora do padrão de 14 caracteres, mostra como veio | Divergência já decidida |
| D7 | "(você)" compara `username` de `GET /session` com o da pessoa e o do responsável | `GET /session` não devolve o id do membro; o login é único e vem da mesma coluna |
| D8 | "(você)" aparece na opção do diálogo e na coluna "Responsável" | Mesma pessoa, mesmo rótulo nos dois lugares |
| D9 | Pessoas por nome, na ordem da API (chefe primeiro, depois por nome); situação do convite depois do nome ("· convite pendente"); `ativo` sem sufixo | Não reordenar é o mais simples; a API deixa atribuir a quem ainda não criou a senha |
| D10 | Na troca, o responsável atual sai das opções (comparação de ids de membro) | Repetir o atual não muda nada; os dois ids são de membro |
| D11 | O botão principal do diálogo de atribuição fica desabilitado até escolher alguém | Sem isso a API responderia "Responsável não encontrado no seu escritório.", que confunde; não é mensagem de validação |
| D12 | A troca tem dois passos no mesmo diálogo: escolher ("Continuar") e confirmar ("Confirmar a troca"); a primeira atribuição não pede confirmação | Segue o protótipo; só a troca tira acesso de alguém |
| D13 | A confirmação diz: o anterior perde o acesso, o novo passa a ter, nome e CNPJ não mudam; com o chefe como anterior, "deixa de abrir" e continua na lista | É o que a ACE-04 prova (c1, c2, c4, c6, c7). Nada sobre histórico, regras ou revisões, que ela não prova |
| D14 | Ações só aparecem quando `GET /session` diz `manager`; carregando ou falha: sem ações | Conveniência de tela; o servidor continua recusando |
| D15 | Contador que abre `/chefe` não é redirecionado; vê a tabela sem ações | Menor mudança; a API já filtra a carteira |
| D16 | Depois de gravar, e depois de 404 ou 409 na atribuição, a tela pede a lista de novo e mantém a antiga enquanto espera | Uma regra só; a lista não pisca nem fica velha |
| D17 | Diálogo com `<dialog>` nativo e plano B sem `showModal`; fecha com Esc, "Fechar", "Cancelar" e clique fora; fica aberto enquanto grava | DESIGN.md "Diálogo"; sem biblioteca nova |
| D18 | Um só botão "Cadastrar cliente", no topo do cartão da lista, também no estado vazio | Uma ação principal por região; evita dois botões iguais |
| D19 | `portfolioDescription` do chefe passa a "Cadastre os clientes e escolha o responsável por cada um." | O texto antigo manda abrir o cliente, o que dá 403 ao chefe que não é o responsável |
| D20 | Nenhuma biblioteca nova | Tudo se faz com o que já existe |

## 7. Chaves de `copy`

`web/src/copy/manager.json` (novas, menos `portfolioDescription`, que muda):

| Chave | Texto |
|---|---|
| `portfolioDescription` | Cadastre os clientes e escolha o responsável por cada um. |
| `loadingClients` | Carregando os clientes… |
| `columnClient` | Cliente |
| `columnCnpj` | CNPJ |
| `columnResponsible` | Responsável |
| `columnAction` | Ação |
| `noResponsible` | Sem responsável |
| `you` | (você) |
| `newClient` | Cadastrar cliente |
| `clientName` | Nome do cliente |
| `cnpjHint` | Com ou sem pontuação. |
| `saveClient` | Salvar cliente |
| `createdNotice` | Cliente cadastrado. Ele ainda não tem responsável. |
| `assignNow` | Atribuir agora |
| `assign` | Atribuir |
| `changeResponsible` | Trocar responsável |
| `assignTitle` | Atribuir responsável |
| `assignHint` | O responsável é quem abre o cliente e gera o link do mês. |
| `currentResponsible` | Responsável atual |
| `newResponsible` | Novo responsável |
| `choosePerson` | Escolha uma pessoa |
| `loadingPeople` | Carregando as pessoas do escritório… |
| `noOtherPerson` | Não há outra pessoa para escolher. Cadastre um contador antes de trocar o responsável. |
| `invitePending` | convite pendente |
| `inviteExpired` | convite vencido |
| `noInvite` | sem convite |
| `continueChange` | Continuar |
| `confirmIntro` | Confira antes de confirmar. |
| `losesAccess` | perde o acesso a este cliente na hora, mesmo que já esteja no sistema. |
| `youLoseAccess` | Você deixa de abrir este cliente na hora. Ele continua na lista do escritório. |
| `gainsAccess` | passa a ter acesso a este cliente na hora. |
| `youGainAccess` | Você passa a ter acesso a este cliente na hora. |
| `dataUnchanged` | O nome e o CNPJ do cliente não mudam. |
| `confirmChange` | Confirmar a troca |
| `backStep` | Voltar |
| `assignedNotice` | Responsável atribuído. |
| `changedNotice` | Responsável trocado. |

`web/src/copy/general.json` (novas): `cancel` "Cancelar", `close` "Fechar".

Reaproveitadas sem mudança: `manager.title`, `manager.portfolio`, `manager.emptyPortfolio` e
`general.networkError`. O título de "Cadastrar cliente" é `newClient`; o de "Trocar responsável"
é `changeResponsible`; o rótulo do campo "Responsável" é `columnResponsible`; "Cliente:" usa
`columnClient`; o rótulo "CNPJ" usa `columnCnpj`.

## 8. Fora desta onda / pendências

| Item | Motivo |
|---|---|
| Editar e excluir cliente; contas bancárias e sócios pelo chefe | Fora de todas as ondas |
| Atribuição em lote, histórico de atribuições, situação do mês | Fora de todas as ondas; a API não devolve histórico nem situação |
| Cadastrar e convidar contador | Onda 2 (até lá, "Cadastre um contador" no aviso de troca não tem tela) |
| Responsável cujo vínculo foi inativado: a lista mostra "Sem responsável", mas o `POST` responde 409 "Este cliente já tem um responsável. Use a reatribuição." | Pendência do back. Hoje o app não inativa ninguém; a tela só mostra o `detail` |
| Duas pessoas com o mesmo nome ficam iguais nas opções e na coluna | "Pessoas por nome" foi decidido; mostrar o login quando houver homônimo fica para depois |
| Botão "Tentar de novo" na falha da lista ou das pessoas | A mensagem já diz o que fazer; recarregar ou reabrir o diálogo resolve |
| Contador em `/chefe` ainda vê o título "Área do chefe" e as abas | Comportamento que já existe; não mudar nesta onda |
| Abrir pela lista um cliente que não é do chefe leva ao 403 "Atribua este cliente a você para fazer isso." | Comportamento que já existe (P-09) |
| CNPJ sem máscara na página do cliente | Fora do escopo; a WEB-05 também mexe nesse arquivo |
