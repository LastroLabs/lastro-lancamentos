# Módulo `web`: front-end SPA

React 19 + TypeScript strict + Vite, em `web/`. Gerenciador de pacotes: pnpm (lockfile versionado).
Tudo roda no contêiner `dev`; não é preciso instalar Node na máquina.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `web/src/api/` | `client.ts` (cliente `openapi-fetch`), `session.ts` (quem entrou), `problem.ts` (mensagem de recusa), `review.ts` (quadro da revisão) e `schema.d.ts` (gerado; não edite) |
| `web/src/copy/` | todo texto de tela, em JSON: `general`, `manager`, `accountant`, `client`, `chart`; `index.ts` os reúne |
| `web/src/pages/` | `SignIn`, `Invitation`, `NotFound`, `Home`, `PortfolioPage` (carteira do chefe e do contador); por papel: `manager/`, `accountant/`, `client/` |
| `web/src/components/` | navegação, tema, diálogos, clientes e equipe do chefe, plano de contas, envio e revisão |
| `web/src/format/` | CNPJ, datas, dinheiro, nome de pessoa e URL pública (`publicUrl.ts`) |
| `web/src/styles/` | tokens e layout claro/noturno do Pacote_Design |
| `web/src/router.tsx` | TanStack Router em código; `createAppRouter({ history, apiClient, now })` |
| `web/tests/` | testes de componente (Vitest + Testing Library) |

Rotas: `/`, `/entrar`, `/convite/$token`, `/chefe`, `/chefe/equipe`, `/contador`,
`/contador/clientes/$clientId`, `/contador/clientes/$clientId/revisao/$period`,
`/enviar/$token`; o resto cai em `NotFound`.
Entrada, áreas do chefe e do contador, página do cliente e revisão mensal usam a sessão da API;
`/convite/$token` e `/enviar/$token` não usam. `UploadForm`, `UploadResult` e `ReviewBoard` só
recebem props e não chamam a API: o envio é feito pela tela do link e a revisão pela página da
revisão mensal (ver abaixo).

**Chefe com clientes próprios.** O chefe tem três abas: "Clientes do escritório" (`/chefe`),
"Seus clientes" (`/contador`) e "Equipe" (`/chefe/equipe`). A API devolve ao chefe todos os
clientes do escritório, então em
`/contador` o front filtra pelo responsável igual ao usuário de `GET /session`. Isso é só exibição:
quem decide o acesso é o servidor. "Voltar à carteira" volta à lista de origem (estado `voltar` do
histórico) ou, com a página aberta pelo endereço, à área do papel.

**Clientes do escritório (ORQ-TELAS, onda 1).** `/chefe` (`components/OfficeClients.tsx`) mostra
cliente, CNPJ e responsável (ou "Sem responsável") a partir de `GET /api/v1/clients`. Só para o
chefe aparecem "Cadastrar cliente" (`NewClientDialog.tsx`, `POST /api/v1/clients`) e "Atribuir" ou
"Trocar responsável" (`AssignDialog.tsx`). Cadastrar não atribui: o aviso de sucesso oferece
"Atribuir agora". `GET /api/v1/accountants` só é chamado ao abrir o diálogo de atribuição; atribuir
usa `POST` e trocar usa `PUT .../clients/{client_id}/assignment`, a troca com um segundo passo de
confirmação. Com a carteira vazia, o convite a cadastrar (`emptyPortfolio`) é só do chefe; para os
demais, e enquanto o papel não é conhecido, vale `emptyOffice`. Esconder ações por papel é só
conveniência: a recusa da API continua tratada.

**Diálogos.** Todos usam `components/Dialog.tsx` (`<dialog>` nativo): foco no primeiro campo (ou no
próprio diálogo), Esc e clique fora fecham, menos durante o envio, e o foco volta a quem abriu.

**Equipe e convite de contador (ORQ-TELAS, onda 2).** `/chefe/equipe` (`pages/manager/Team.tsx`)
lista `GET /api/v1/accountants`, cadastra contador, gera novo convite e cancela convite (com
confirmação). O endereço do convite só vem na resposta da criação: ele vive apenas no estado da
página (`components/InvitationPanel.tsx`) e some ao ocultar ou sair da aba. Não grave o código em
storage, estado do histórico, URL, log ou cache.

`/convite/$token` (`pages/Invitation.tsx`) não usa sessão e não chama nada ao abrir; só
`POST /api/v1/invitations/accept`. No sucesso, vai a `/entrar` com a mensagem da API no estado
`aviso`. O 404 esconde o formulário (é o mesmo para convite que não vale e usuário errado).

**Plano de contas do cliente (ORQ-TELAS, onda 3).** Em `/contador/clientes/$clientId`,
`components/ChartOfAccountsPanel.tsx` começa fechado e não chama nada ao abrir a página; só aparece
quando o cliente carregou. Aberto (`ChartOfAccountsBody.tsx`), busca `GET .../chart-of-accounts` e,
se houver contas, `GET .../transitory-account`, nessa ordem. Envia o TXT (`POST`, multipart, campo
`file`), mostra contagem, linhas deixadas de fora e avisos, e lê tudo de novo. A lista
(`ChartTable.tsx`) calcula o recuo por `parent_classification`. A conta transitória (`PUT`) só
oferece analíticas. Ocultar descarta o estado. Recusas aparecem como vieram da API; se a releitura
depois de uma carga aceita falhar, o resultado da carga fica e a lista antiga sai.

**Revisão mensal (WEB-05).** A ficha do cliente abre
`/contador/clientes/$clientId/revisao/$period`, com competência `AAAA-MM` no caminho. A página
converte para `MM/AAAA` ao pedir `GET /api/v1/clients/{id}/review` e mostra os três grupos,
progresso, avisos e os extratos do mês. Cada saldo é identificado como informado pelo banco;
a interface não afirma que o extrato foi conferido. Em Prontas, o filtro por origem limita os
itens visíveis e o lote `POST /review/accept` envia somente os IDs selecionados que continuam
visíveis. A caixa de seleção aparece apenas em Prontas; os títulos dos grupos usam o `count`
enviado pela API. Por linha, `POST /transactions/{id}/review` aceita, troca para uma conta analítica
oferecida pelo próprio quadro ou deixa pendente. Cada extrato oferece `POST /statements/{id}/classify`
para classificar de novo. Toda ação recarrega o quadro. O tratamento das recusas da API usa o
`detail` quando apropriado; a falha de conexão tem mensagem própria.

**Tela do cliente pelo link (WEB-04 e WEB-06).** `/enviar/$token` (`pages/client/ClientUpload.tsx`) não usa
sessão e só chama rotas `/api/v1/publico/{code}`. A página usa coluna única fluida (320 a 1280 px, sem moldura
de celular) e mantém `ClientQuestions` montada abaixo do conteúdo quando o link é válido. O fluxo é sequencial:

1. Abre o link: `GET /api/v1/publico/{code}` (cliente, competência e validade).
2. Só se o link abriu, busca as contas: `GET /api/v1/publico/{code}/bank-accounts`.
3. O cliente escolhe a conta e envia o extrato em OFX ou PDF: `POST /api/v1/publico/{code}/statements` (multipart
   com `bank_account_id` e `file`).
4. Mostra a confirmação do servidor seguida dos `warnings` devolvidos (na ordem) e oferece enviar outro extrato.

Na seção de perguntas (REV-02), `ClientQuestions` consulta `GET /publico/{code}/questions` após
o link abrir. `classificando` repete a consulta após 3 segundos, sem recarregar a página; o
temporizador é cancelado quando o componente desmonta. Em `pronto`, mostra cada linha com data,
descrição e valor e as cinco opções do sinal. O toque chama `POST …/answer` com `{kind}` uma vez;
depois do sucesso, consulta as perguntas restantes e mostra “Respondido. Obrigado!”. 409 mostra
o `detail` da API; lista vazia mostra “Nenhuma pergunta por enquanto. Obrigado!”.

Na revisão do contador, o item exibe a resposta do cliente e os selos “Parecida” e “Cliente”.
Linha com `open_question_id` oferece “Cancelar pergunta”; o 204 recarrega o quadro.

Um 404 em qualquer passo mostra a mensagem de link inválido do servidor e esconde o formulário.
Outras recusas no envio mostram a mensagem como veio e mantêm a conta escolhida.

**Por que não em paralelo:** na API, todo 404 dessas rotas conta como tentativa recusada no
limitador por IP (ver "Limite de tentativas" em `docs/modulos/access.md`; padrão de 20 em 15
minutos). Abrir e listar em paralelo fazia um link inválido custar duas recusas, e atrás de um
proxy o IP é de todos. Além disso, a tela só mostrava o 404 da abertura depois que a lista de
contas respondia; se ela demorasse, ficava presa em "Abrindo o link…". Os testes de c2 em
`web/tests/web04_cliente.test.tsx` travam as duas coisas.

**Armadilha de datas.** Data de calendário da API (`AAAA-MM-DD`) se formata com `formatDay`, por
texto. `new Date("2026-10-01")` é meia-noite UTC e, no fuso de Brasília, vira 30/09.

## Como rodar

Na raiz do repositório, sempre com `--user` (o contêiner não pode criar arquivos do root na pasta):

```
docker compose run --rm --user $(id -u):$(id -g) dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build'
```

Servidor de desenvolvimento: acrescente `-p 5173:5173` e troque o último comando por
`pnpm exec vite --host`. Com `VITE_API_URL` vazio, as chamadas `/api/v1` usam a mesma origem;
o Vite encaminha `/api` para `http://localhost:8000` por padrão. Defina
`LASTRO_API_PROXY` se a API estiver em outro endereço acessível ao processo do Vite.

**Link público com túnel (`VITE_PUBLIC_APP_URL`, WEB-06).** Para compartilhar o link do cliente
(`/enviar/{code}`) e o convite de contador (`/convite/{code}`) fora de `localhost` (por exemplo,
em demonstração com `cloudflared`), defina `VITE_PUBLIC_APP_URL` com o endereço público do túnel
(ex.: `https://exemplo.trycloudflare.com`). `buildPublicUrl` em `web/src/format/publicUrl.ts`
remove espaços e barras finais para evitar barra dupla; com a variável vazia ou ausente, o link
mantém `window.location.origin`. A variável fica documentada vazia em `web/.env.example`.

## Página do cliente (CAD-10)

- **Cabeçalho** (`client/ClientHeader.tsx`): CNPJ com máscara (`formatCnpj`), sempre só leitura. "Editar nome"
  abre um campo na própria página e chama `PATCH /clients/{id}`; a recusa da API aparece como veio.
  "Inativar cliente" só aparece para o chefe (conveniência; o servidor decide, 403 para contador) e abre
  `DeactivateClientDialog.tsx`; confirmado, o cliente sai da carteira, o link do mês deixa de valer e a
  tela volta à carteira. Os dados ficam guardados.
- **Sócios** (`PartnersSection.tsx`): lista `client.partners` e adiciona por nome (`POST …/partners`).
  O formulário fica recolhido: o botão "Adicionar sócio" o abre logo abaixo da lista; "Salvar sócio" envia
  e fecha, "Cancelar" fecha e limpa o campo.
- **Contas** (`BankAccountsSection.tsx`): lista, adiciona por código do banco e edita apelido e meses
  (`PATCH …/bank-accounts/{id}` com só os campos mudados). O banco aparece na edição para o servidor
  recusar a troca; a tela mostra a mensagem dele. Como nos sócios, o formulário de nova conta fica
  recolhido atrás de "Adicionar conta bancária"; "Salvar conta" envia e fecha, "Cancelar" fecha e limpa.
- **Decisão de UX (06/12/2026):** formulário de cadastro não fica aberto o tempo todo na página; abre sob
  demanda, perto da lista. Motivo: telas com campos vazios expostos poluem e dificultam o entendimento, e
  "fácil de entender" é um princípio do produto. Vale para os próximos formulários de "adicionar" em lista.
- **Contas das regras e dos sócios** (`RuleAccountsSection.tsx`, CAD-09): seção recolhida; "Mostrar contas" busca
  `GET …/rule-accounts` e `GET …/chart-of-accounts` (nada é chamado antes) e "Ocultar contas" descarta a leitura.
  Mostra 11 linhas (9 tipos de regra e "Entrada de dinheiro do sócio" e "Retirada do sócio"), cada uma com a conta
  atual ("Não indicada" ou "Não indicada (a conta X saiu do plano)"), um `<select>` próprio (`id` por tipo, só contas
  analíticas) e um botão "Salvar" por linha, que envia `PUT …/rule-accounts/{kind}` ou `PUT …/partner-accounts/{direction}`.
  Sem plano de contas: aviso e seletores desabilitados. A recusa da API aparece como veio; o sucesso lembra de usar
  "Classificar de novo" para aplicar às respostas já dadas.
- As seções avisam a página por `client/feedback.ts`; `ClientDetails` guarda as mensagens e recarrega os dados.
- **Fora do escopo:** remover sócio ou conta, reativar cliente, editar CNPJ, conta contábil do banco (EXP-01).

## Coluna de situação mensal na carteira (ENV-06)

Tanto a carteira do contador (`/contador`, `PortfolioPage.tsx`) quanto a lista do chefe (`/chefe`,
`OfficeClients.tsx`) exibem a coluna `"Situação de MM/AAAA"` para o mês anterior ao atual em
Brasília (`previousPeriod(now)`, com `now?: Date` opcional repassado por `router.tsx`). A carga de
`GET /api/v1/portfolio/situation?period={period}` é auxiliar e captura falhas silenciosamente (no
padrão de `useSessionIdentity`), mantendo a lista de clientes visível com fallback `"—"` e sem
adicionar `role="status"` extra durante a carga dos clientes. `SituationColumn.tsx` renderiza
`.state-chip` (ponto 8 px + `situation.text`), mapeando `data-state` aos tokens `--ok`
(`exportado`, `pronto_para_exportar`), `--cl` (`classificando`), `--pe` (`aguardando_extrato`,
`sem_link`), `--rv` (`em_revisao`) e `--er` (`falhou` quando `classification_failed` é verdadeiro).

## Textos de tela

- Todo texto vem de `web/src/copy/*.json`; nada de texto literal em JSX (nem em `aria-label`,
  `title`, `alt`, `placeholder`). O teste do c5 varre `pages/` e `components/`.
- Todo texto de `copy/` também entra em `docs/design/microcopy.md`, igual, na seção do papel.
- Mensagem ao usuário: o que aconteceu + o que fazer, em português simples (RF-AVI-02).

## Cliente da API

- Os tipos vêm do OpenAPI do backend. Depois de mudar uma rota da API, rode no contêiner:
  `cd web && pnpm run gerar:api`. Ele exporta `docs/api/openapi.json` (módulo
  `lastro.api.export_openapi`, sem subir servidor) e gera `web/src/api/schema.d.ts`. Versione os
  dois arquivos. Rodar de novo não muda nenhum byte.
- Os caminhos gerados já trazem `/api/v1`; por isso o endereço base do cliente é só `VITE_API_URL`.
- Nunca escreva à mão um tipo da API.

## Armadilhas

- **Foco e botão desabilitado:** um botão `disabled` durante o envio perde o foco, que vai para o
  `body`. A tela precisa devolvê-lo quando o envio termina (ver `Dialog.tsx` e `Invitation.tsx`).
  O jsdom não reproduz isso: confira no navegador.
- **Arquivos do root:** rodar `docker compose run` sem `--user` cria `web/dist/`, `.ruff_cache/` etc.
  como root, e o `hx verify` (que roda com o seu usuário) passa a falhar com "Permission denied".
  Conserto: `docker compose run --rm dev rm -rf web/dist .ruff_cache .pytest_cache`.
- **TypeScript na série 5:** o `openapi-typescript` não funciona com o TypeScript 7.
- **Versões:** Node em três lugares iguais (`Dockerfile`, `web/package.json` em `engines`,
  `web/.nvmrc`); o teste do c1 confere.
- **`git worktree`:** os testes de c1 e c3 usam `git ls-files` dentro do contêiner e falham em um
  worktree, porque o `.git` do worktree aponta para fora da pasta montada. Revise em um clone comum.
- **Aviso do pnpm** ("packages awaiting approval", `@tanstack/react-router`): um script de
  instalação do pacote não foi aprovado. Build e testes passam sem ele; não aprove sem ler o que faz.
- **Formatação:** o Biome usa largura de linha 120 (uma linha do teste `home.test.tsx` passa de 100).
