# ORQ-TELAS, onda 3: plano de contas do cliente

Planejador, 03/12/2026. Faz o papel da ficha nesta onda (guardrails, seção 3). Requisitos
atendidos pela tela: RF-CAD-03 (carga do plano em TXT), conta transitória (CAD-06), RF-AUT-02,
RF-SEG-01/02 (a API decide) e RF-AVI-02. Documentos irmãos: `design-brief.md` e `tech-spec.md`.

## 1. Objetivos

1. Na página do cliente, um painel "Plano de contas" para enviar o TXT e ver o resultado
   (contagem antes e agora, linhas deixadas de fora, avisos ou a recusa).
2. Listar as contas do plano atual com hierarquia, tipo e código reduzido, ou dizer que não há
   plano.
3. Ver e escolher a conta transitória, só entre as analíticas.

## 2. Telas e rotas

Nenhuma rota nova no front e `router.tsx` não muda. Só `/contador/clientes/$clientId` ganha o
painel, em componente próprio (`components/ChartOfAccountsPanel.tsx`), depois dos dois cartões
atuais, e só quando o cliente carregou.

| Chamada (todas já existem) | Quando |
|---|---|
| `GET /api/v1/clients/{client_id}/chart-of-accounts` | "Mostrar plano de contas" e depois de cada carga com sucesso |
| `GET /api/v1/clients/{client_id}/transitory-account` | Depois do GET acima, só se o plano tem contas |
| `POST /api/v1/clients/{client_id}/chart-of-accounts` | "Carregar plano" |
| `PUT /api/v1/clients/{client_id}/transitory-account` | "Salvar conta transitória" |

**O painel começa fechado e não chama nada ao abrir a página.** Ver D1.

## 3. Critérios verificáveis

Arquivo do revisor: `web/tests/orq_onda3.test.tsx` (Vitest + Testing Library, API falsa com
`createApiClient({ baseUrl, fetch })`, rota aberta por `createAppRouter`). Textos, papéis ARIA e
nomes de botões desta seção são finais.

### Regras para todos os critérios

- O painel é uma `region` com nome "Plano de contas". Todo `alert` e `status` citado aqui fica
  **dentro** dela (use `within`). Há no máximo um `alert` e um `status` no painel por vez.
- A API falsa também responde `GET /api/v1/clients/client-1` (PADRÃO abaixo),
  `GET .../bank-accounts` (`[]`) e `GET /api/v1/session` (a página aberta pelo endereço o pede).
  Qualquer outra chamada deve lançar erro.
- Arquivo no teste: `File` de `node:buffer` (o `File` do jsdom é recusado, ver
  `web04_cliente.test.tsx`). O corpo multipart se lê com `request.clone().text()`.
- Não escreva linha de TXT em largura fixa no teste: a API é falsa e o conteúdo é livre
  (`"conteudo sintetico"`). Mantenha `reduced_code` e `classification` em campos separados.

### Dados sintéticos

- **PADRÃO** (cliente): `{"id":"client-1","name":"CLIENTE SINTETICO 1","cnpj":"00000000000000","partners":[]}`.
- **PLANO**, nesta ordem (campos `id`, `reduced_code`, `classification`, `name`, `kind`,
  `parent_classification`):

| id | reduced_code | classification | name | kind | parent_classification |
|---|---|---|---|---|---|
| `acc-1` | `"0000001"` | `"1"` | `ATIVO SINTETICO` | `S` | `null` |
| `acc-2` | `"0000002"` | `"11"` | `DISPONIVEL SINTETICO` | `S` | `"1"` |
| `acc-3` | `"0000003"` | `"11001"` | `CAIXA SINTETICO` | `A` | `"11"` |
| `acc-4` | `null` | `"11002"` | `TRANSITORIA SINTETICA` | `A` | `"11"` |

- **TRANSITÓRIA** (`GET .../transitory-account`):
  `{"account":{"id":"acc-4","classification":"11002","name":"TRANSITORIA SINTETICA"}}`;
  sem escolha: `{"account":null}`.

### c1: o painel começa fechado e, sem plano, diz o que fazer

- **Entrada:** abrir `/contador/clientes/client-1`.
- **Saída:** `region` "Plano de contas" com o botão "Mostrar plano de contas"
  (`aria-expanded="false"`). Nenhum pedido a `chart-of-accounts` nem a `transitory-account`.
- **Entrada:** clicar no botão; o GET do plano responde `[]`.
- **Saída:**
  - Antes da resposta, `status` "Carregando o plano de contas…".
  - Depois: "Este cliente ainda não tem plano de contas. Carregue o arquivo .txt para começar.";
    nenhuma `table`; nenhum `combobox` dentro do painel.
  - Campo rotulado "Arquivo do plano de contas (.txt)" (`accept=".txt"`) e botão
    "Carregar plano", desabilitado enquanto não há arquivo.
  - O botão do topo passa a "Ocultar plano de contas" (`aria-expanded="true"`).
  - Nenhum pedido a `transitory-account`.
- **Entrada:** clicar em "Ocultar plano de contas".
- **Saída:** o campo de arquivo sai do DOM; volta "Mostrar plano de contas".

### c2: a lista mostra hierarquia, tipo, código reduzido e a conta transitória

- **Entrada:** abrir o painel; plano = PLANO; transitória = TRANSITÓRIA.
- **Saída:**
  - Texto "Contas no plano: 4".
  - `table` com nome "Contas do plano" e cabeçalhos "Classificação", "Conta", "Tipo",
    "Código reduzido", com 4 linhas de dados na ordem da API.
  - Linha de `11001`: "11001", "CAIXA SINTETICO", "Analítica", "0000003". Linha de `1`: "Grupo".
    Linha de `11002`: "Sem código".
  - A célula "Conta" tem o atributo `data-depth` com o nível: `0`, `1`, `2`, `2`.
  - Título "Conta transitória" e o texto "Conta atual: 11002 TRANSITORIA SINTETICA".
  - `combobox` "Conta contábil" com as opções, nesta ordem: "Escolha uma conta analítica",
    "11001 CAIXA SINTETICO", "11002 TRANSITORIA SINTETICA" (nenhum grupo). Valor `11002`.
  - Botão "Salvar conta transitória", desabilitado.
  - Texto "Um novo arquivo substitui o plano atual. Confira a conta transitória depois de carregar."

### c3: a carga mostra a contagem, as linhas de fora e os avisos, e atualiza a lista

- **Entrada:** painel aberto com plano `[]`; escolher o arquivo `plano.txt`; clicar em
  "Carregar plano". O `POST` responde 201
  `{"previous_count":0,"current_count":4,"errors":["Linha 7: falta o nome da conta."],"warnings":["Linha 9: a conta sintética 2 não tem contas abaixo dela."]}`;
  o GET seguinte devolve PLANO e o da transitória, `{"account":null}`.
- **Saída:**
  - Um só `POST`, com `content-type` começando em `multipart/form-data; boundary=` e corpo com
    `name="file"` e `filename="plano.txt"`.
  - Enquanto o `POST` não responde, "Carregar plano" e "Ocultar plano de contas" ficam
    desabilitados.
  - `status` com o texto exato "Plano de contas carregado. Contas antes: 0. Contas agora: 4."
  - `list` com nome "Linhas deixadas de fora", com o item "Linha 7: falta o nome da conta.".
  - `list` com nome "Avisos", com o item "Linha 9: a conta sintética 2 não tem contas abaixo dela.".
  - Depois do `POST`: GET do plano e GET da transitória; a tabela "Contas do plano" aparece e o
    texto "Nenhuma conta transitória escolhida.".
  - O campo de arquivo volta vazio e "Carregar plano" fica desabilitado.
- **Entrada:** carga que responde `errors: []` e `warnings: []`.
- **Saída:** só o `status`; nenhuma das duas listas.

### c4: a recusa aparece como veio e nada muda

- **Entrada:** painel aberto com PLANO; enviar um arquivo; o `POST` responde 422
  `{"type":"about:blank","title":"Dados inválidos","status":422,"detail":"Linha 3: a conta 11001 não tem conta superior no arquivo. Corrija essa linha e envie o arquivo de novo."}`.
- **Saída:** `alert` com exatamente o `detail`; nenhum `status`; nenhuma lista de linhas de fora
  ou de avisos; a tabela continua com as 4 linhas; nenhum GET novo depois do `POST`;
  "Carregar plano" volta a ficar habilitado.
- **Entrada:** o `fetch` do `POST` lança `TypeError`.
- **Saída:** `alert` "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.".

### c5: a conta transitória é escolhida entre as analíticas e salva

- **Entrada:** painel aberto com PLANO e `{"account":null}`.
- **Saída:** "Nenhuma conta transitória escolhida." e "Salvar conta transitória" desabilitado.
- **Entrada:** escolher o valor `11001` e clicar em "Salvar conta transitória"; o `PUT` responde
  200 `{"id":"acc-3","classification":"11001","name":"CAIXA SINTETICO"}`.
- **Saída:** `PUT` com corpo exatamente `{"classification":"11001"}`; `status` "Conta
  transitória salva."; "Conta atual: 11001 CAIXA SINTETICO"; botão desabilitado de novo; nenhum
  GET novo.
- **Entrada (recusa):** o `PUT` responde 422 com `detail` "A conta 11001 é um grupo. Escolha uma
  conta analítica.".
- **Saída:** `alert` com esse texto; nenhum `status`; o texto da conta atual não muda.

### c6: o servidor decide o acesso

- **Entrada (chefe sem atribuição):** `GET /clients/client-1` e `GET .../bank-accounts`
  respondem 403 "Atribua este cliente a você para fazer isso.".
- **Saída:** a página mostra esse texto num `alert`; não há `region` "Plano de contas" nem pedido
  a `chart-of-accounts`.
- **Entrada (acesso perdido com a página aberta):** o cliente carrega e o GET do plano responde
  403 com o mesmo `detail`.
- **Saída:** `alert` no painel com o texto; nenhum campo de arquivo, tabela nem `combobox` no
  painel; nenhum pedido a `transitory-account`.
- **Entrada (sessão vencida):** o GET do plano (ou o `POST`) responde 401 "Sua sessão terminou.
  Entre de novo.".
- **Saída:** a rota vai a `/entrar` e mostra esse texto.

## 4. Chaves de `copy`

Arquivo novo `web/src/copy/chart.json`, exposto como `copy.chart` em `copy/index.ts`.

| Chave | Texto |
|---|---|
| `title` | Plano de contas |
| `show` | Mostrar plano de contas |
| `hide` | Ocultar plano de contas |
| `loading` | Carregando o plano de contas… |
| `empty` | Este cliente ainda não tem plano de contas. Carregue o arquivo .txt para começar. |
| `fileLabel` | Arquivo do plano de contas (.txt) |
| `fileHint` | Envie o plano de contas exportado do programa contábil. |
| `replaceHint` | Um novo arquivo substitui o plano atual. Confira a conta transitória depois de carregar. |
| `upload` | Carregar plano |
| `loaded` | Plano de contas carregado. |
| `previousCount` | Contas antes: |
| `currentCount` | Contas agora: |
| `skippedLines` | Linhas deixadas de fora |
| `warnings` | Avisos |
| `total` | Contas no plano: |
| `tableName` | Contas do plano |
| `classification` | Classificação |
| `account` | Conta |
| `kind` | Tipo |
| `reducedCode` | Código reduzido |
| `group` | Grupo |
| `analytic` | Analítica |
| `noReducedCode` | Sem código |
| `transitoryTitle` | Conta transitória |
| `transitoryHint` | As movimentações sem conta definida saem nesta conta. |
| `transitoryCurrent` | Conta atual: |
| `transitoryNone` | Nenhuma conta transitória escolhida. |
| `transitorySave` | Salvar conta transitória |
| `transitorySaved` | Conta transitória salva. |

Reaproveitadas, sem mudar: `copy.accountant.ledgerAccount` ("Conta contábil") e
`copy.accountant.chooseLedgerAccount` (dentro do `AccountPicker`), `copy.general.networkError`.
Repetir as chaves novas em `docs/design/microcopy.md`, numa subseção de "Contador".

## 5. Testes que já existem

Conferido por leitura (nada foi rodado). Se o painel chamasse o plano ao abrir a página:

| Teste | O que aconteceria |
|---|---|
| `web03_link` c7 | A API falsa responde o objeto do link a qualquer pedido: o painel receberia um objeto no lugar da lista e quebraria |
| `web03_link` c9 (403, 422 e rede) | Todo pedido extra é recusado: dois `alert` na tela e `findByRole("alert")` falha |
| `web03_link` c8, `web02_contador` c4, `web02_manager_clients` ("back from the client page") | O pedido extra lança "Unexpected request"; viraria erro no painel |
| `tests/web/test_web02_telas_do_contador.py` | Roda os arquivos acima pelo Vitest: falharia junto |
| `web05_revisao` c1 (WEB-05, fora da branch) | A API falsa também recusa pedido desconhecido |

Com D1 não há pedido novo ao abrir a página, e nada precisa ser editado. Os textos novos não
repetem nomes que esses testes procuram ("Competência do link", "Gerar link do mês", "Copiar",
"Invalidar", "Voltar à carteira").

## 6. Riscos

| Risco | O que fazer |
|---|---|
| Conflito com a WEB-05 (PR #146; o `gh` a mostra mesclada na `developer`) | `ClientDetails.tsx` ganha só um `import` e uma linha antes de `</AppShell>` (a WEB-05 mexe no cabeçalho). `router.tsx` e `accountant.json` não mudam. Conflito possível e simples em `microcopy.md` e `web.md` |
| Plano grande (centenas de contas) numa lista só | Aceito no MVP; o painel é fechado por padrão |
| Tipo do corpo multipart no `schema.d.ts` é `{file?: string}` | Mesmo contorno do `ClientUpload.tsx` (`tech-spec.md`) |
| `AccountPicker` tem `id` fixo `ledger-account` | Só um por página hoje; não renderizar um segundo |
| O `hx check-clean` ler reduzido e classificação juntos como CPF ou CNPJ | Exemplos com os campos separados |

## Decisões

| # | Decisão | Motivo |
|---|---|---|
| D1 | O painel começa fechado e só chama a API ao clicar em "Mostrar plano de contas" | Testes existentes recusam pedido desconhecido (seção 5) e não podem ser editados |
| D2 | O painel só aparece quando o cliente carregou | Sem acesso, a página já mostra o texto da P-09; um segundo botão levaria à mesma recusa |
| D3 | Ocultar descarta o estado; reabrir busca de novo | Mais simples e nunca mostra lista velha |
| D4 | "Carregar plano" desabilitado sem arquivo; nenhuma validação no front | Igual à D11 da onda 1; as regras do TXT ficam no back |
| D5 | Carga sem diálogo de confirmação; uma frase avisa que o arquivo substitui o plano | O back guarda a versão anterior e recusa o arquivo ruim sem gravar |
| D6 | Depois da carga, busca o plano e a transitória de novo | A carga pode limpar a transitória (CAD-05, regra 4) |
| D7 | Hierarquia por recuo (`data-depth`, calculado por `parent_classification`); ordem da API | A API já ordena pela classificação; sem árvore recolhível |
| D8 | Tipo por extenso ("Grupo", "Analítica"); reduzido ausente mostra "Sem código" | Não depende de cor; a API permite `null` |
| D9 | Conta transitória entra na onda, reaproveitando o `AccountPicker` | Custa uma lista de escolha e um botão; ele já filtra as analíticas |
| D10 | A transitória só aparece quando há plano | Sem plano não há o que escolher |
| D11 | "Salvar conta transitória" é secundário e fica desabilitado sem mudança | A ação principal do painel é "Carregar plano" |
| D12 | Textos em `copy/chart.json` novo | Evita conflito com a WEB-05 em `accountant.json` |
| D13 | Nenhuma biblioteca nova | Tudo se faz com o que existe |

## Fora desta onda / pendências

| Item | Motivo |
|---|---|
| Buscar, filtrar, paginar ou recolher a árvore | Não pedido; rever se o plano grande atrapalhar |
| Histórico de versões do plano, baixar o arquivo, excluir plano, editar conta | A API não oferece |
| Remover a conta transitória escolhida | A API não oferece |
| Contas das regras (imposto, sócios) | Sem rota; hoje é pelo terminal (CLA-01) |
| Contador esperando o chefe abrir o plano de outro responsável | P-09: só o responsável acessa |
| Barra de progresso no envio | O botão desabilitado basta para o MVP |
