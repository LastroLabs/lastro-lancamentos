# ORQ-TELAS: guardrails e ondas da orquestração das telas do chefe

Sessão autônoma, sem humano no meio, com quatro agentes: planejador, designer, desenvolvedor e
revisor. Este arquivo é a regra da sessão. Se ele divergir do `AGENTS.md`, vale este arquivo, mas
só nos pontos da seção 3 ("O que esta sessão pode relaxar"). Tudo o que a seção 2 proíbe continua
proibido.

- **Branch de trabalho (única):** `feat/orq-telas-do-chefe`, criada a partir da `developer` em
  `758fa05`.
- **Pasta da sessão:** `planos/ORQ-TELAS/`.
- **Fim:** quatro ondas fechadas, cada uma com um commit local. Sem push.

## 1. Escopo e permissões

| Onde | Permissão |
|---|---|
| Branch `feat/orq-telas-do-chefe` | Ler, editar, decidir e commitar |
| Qualquer outra branch, local ou remota (`developer`, `main`, `feat/WEB-05-…` etc.) | **Só leitura** (`git show`, `git diff`, `git log`). Nunca `checkout`/`switch` para editar, `merge`, `rebase`, `cherry-pick` ou `reset` de outra branch |
| `web/src/` | Editar (o código das telas) |
| `web/tests/orq_*.test.tsx` e `tests/web/test_orq_*.py` | Só o **revisor** cria e edita |
| `planos/ORQ-TELAS/` | Editar (planos, briefs, especificações, revisões, diário) |
| `docs/design/microcopy.md`, `docs/modulos/web.md` | Editar, só para registrar o que as telas novas fizeram |
| `src/`, `migrations/`, `tools/`, `.github/`, `features/`, `progress/` de outras fichas, `docs/decisoes/`, `docs/requisitos/`, `AGENTS.md`, `ARCHITECTURE.md`, `docs/SECURITY.md` | **Só leitura** |
| Testes que já existem (`web/tests/*.test.tsx` e `tests/**` que não começam com `orq_`) | **Só leitura**. Se um deles quebrar, quem errou é o código novo |
| `web/src/pages/Home.tsx` e `homeSample.ts` | **Não tocar** |
| `web/package.json` e `pnpm-lock.yaml` | Só com biblioteca nova justificada no `plan.md` da onda (compare 2 a 3 opções). A preferência é não adicionar nenhuma |

## 2. Inegociável (vale mesmo sem humano)

1. **Nenhum dado real.** Só dados sintéticos: `CLIENTE SINTETICO 1`, `Contador Teste A`,
   `contador_a`. CNPJ de exemplo sempre com DV inválido (ex.: `11.222.333/0001-00`). Nada de
   nome, CPF, CNPJ ou chave real em código, teste, commit ou documento.
2. **Nenhum segredo** em arquivo, commit ou log. Nada de `.env`.
3. **Sem push, sem PR, sem tag.** O resultado fica em commits locais na branch da sessão.
4. **Nada fora da branch da sessão** (seção 1). Antes de cada commit, rode `git branch --show-current`
   e confira que é `feat/orq-telas-do-chefe`.
5. **Sem comando destrutivo:** nada de `git reset --hard`, `git push --force`, `git clean -fdx`,
   `rm -rf` fora de `web/dist` e dos caches, nem apagar branch.
6. **Back intocado.** As telas usam só as rotas que já existem (tipos de `web/src/api/schema.d.ts`).
   Se faltar uma rota, registre em `pendencias.md` e siga sem ela. Nunca escreva tipo da API à mão.
7. **Quem decide o acesso é o servidor.** O front esconde ações por papel só por conveniência;
   nunca deixa de tratar 401, 403 e 404 que a API devolve.
8. **Dinheiro em centavos, inteiro**, se aparecer.
9. **Não afirme que algo passou sem ter rodado.** Todo "passou" vem com o comando e a saída real
   em `planos/ORQ-TELAS/onda-N/review.md`.
10. **Texto de tela só em `web/src/copy/*.json`**, repetido igual em `docs/design/microcopy.md`.
    Cores e medidas só pelas variáveis de `web/src/styles/base.css` (DESIGN.md §2.1).

## 3. O que esta sessão pode relaxar (decisão da branch, sem humano)

| Regra do harness | Nesta sessão |
|---|---|
| Ficha aprovada por humano antes de começar | Dispensada. O `plan.md` da onda faz o papel da ficha |
| `hx feature start`, `/planejar`, estado da ficha | Não use. Não crie nem edite `features/*.json` |
| Humano aprova o `plan.md` | O planejador aprova; o revisor confere |
| "Algo indefinido? Pare e pergunte" | **Decida**, registre a decisão e o motivo em `planos/ORQ-TELAS/decisoes.md` e siga. Na dúvida, escolha a opção mais simples, que siga o DESIGN.md e não exija mudar o back |
| Uma feature por sessão | Quatro ondas em sequência na mesma sessão |
| Testes antes do código | O revisor escreve os testes a partir do `plan.md`. O desenvolvedor não edita `orq_*` (a regra 3 do `AGENTS.md` continua, com outro dono) |

## 4. Papéis

| Agente | Recebe | Entrega | Não faz |
|---|---|---|---|
| **Planejador** | Objetivos da onda, back (`src/lastro/api/routes.py`, `docs/modulos/*.md`), `schema.d.ts`, front atual | `onda-N/plan.md`, `onda-N/design-brief.md`, `onda-N/tech-spec.md` | Não escreve código |
| **Designer** (2 passagens) | 1ª: `design-brief.md` + `docs/design/` (DESIGN.md, MIV, `Lastro_site.html`, microcopy). 2ª: o código funcional do desenvolvedor | 1ª: `onda-N/design.md` (estrutura, classes, textos, estados, 390 px, escuro). 2ª: só estilo em `base.css` e `className`/marcação de apresentação | Não muda lógica, chamada à API nem estado |
| **Desenvolvedor** | `tech-spec.md` + `design.md` | Telas funcionais em `web/src/`, textos em `copy/` | Não edita testes `orq_*` nem testes que já existem |
| **Revisor** | Os três documentos do planejador + o código | Testes `orq_*`, `onda-N/review.md` com os comandos e as saídas reais | Não corrige o código: devolve ao desenvolvedor |

### Ciclo de uma onda

1. **Planejador** → `plan.md`, `design-brief.md`, `tech-spec.md`.
2. **Designer (1ª)** → `design.md`.
3. **Desenvolvedor** → telas funcionais.
4. **Designer (2ª)** → estilo aplicado.
5. **Revisor** → testes e verificação. Se falhar, devolve ao desenvolvedor (ou ao designer, se
   for estilo) no formato abaixo. **No máximo 3 voltas por onda.** Na 4ª, o que falta vira item de
   `pendencias.md` e a onda fecha com o que passa.
6. **Commit da onda** (seção 6).

Formato da devolução do revisor:

```
ERRO: o que falhou (teste, critério ou arquivo:linha)
MOTIVO: por que falhou (o que o código faz e o que o plan.md pede)
CORREÇÃO: o que mudar, em uma ou duas frases
```

## 5. Ondas

Cada onda deixa o sistema funcionando, com tudo verde. A próxima só começa depois do commit da
anterior.

### Onda 1: clientes do escritório (cadastro e atribuição)

Base: o rascunho WEB-06 desta conversa (c1 a c5).

- Em `/chefe`, o chefe cadastra um cliente com nome e CNPJ (`POST /clients`). O cadastro **não**
  atribui; depois de salvar, oferece "Atribuir agora".
- A lista do chefe mostra cliente, CNPJ, responsável ou "Sem responsável" (ponto + texto) e a ação
  "Atribuir" ou "Trocar responsável".
- Atribuir (`POST /clients/{id}/assignment`) e trocar (`PUT`) escolhendo uma pessoa de
  `GET /accountants`, o próprio chefe incluído e marcado "(você)".
- Trocar pede confirmação e diz que o responsável anterior perde o acesso na hora. Só escreve o
  que a ACE-04 prova.
- O contador não vê nenhuma dessas ações. Estados carregando, vazio, erro, sucesso e sessão
  vencida. Erros mostram o `detail` da API.
- Os testes da WEB-01, WEB-02 e WEB-04 continuam verdes. Em especial, `web02_manager_clients`
  falha em chamada inesperada: busque `GET /accountants` só ao abrir o diálogo.

### Onda 2: equipe e convite de contador

- Aba "Equipe" do chefe (nova rota, por exemplo `/chefe/equipe`, e uma aba em `ManagerTabs`):
  lista de `GET /accountants` com nome, usuário, papel e situação (`ativo`, `convite_pendente`,
  `convite_vencido`, `sem_convite`, como ponto + texto por extenso).
- Cadastrar contador (`POST /accountants`, nome e usuário). A resposta traz o endereço do convite
  **uma única vez**: mostrar `{origin}/convite/{código}`, a validade, "Copiar" e o aviso de que o
  link não aparece de novo.
- Gerar novo convite (`POST /accountants/{id}/invitation`) e cancelar (`DELETE`, com
  confirmação). Recusas: 409 "Este usuário já existe. Escolha outro.", 409 "Este contador já criou
  a senha." e 422 de nome ou usuário vazio.
- Tela pública `/convite/$token` (hoje é só um título): usuário e senha, depois
  `POST /invitations/accept`. Mostra "Senha criada. Agora é só entrar." e leva a `/entrar`. O 404
  do convite mostra o `detail` e esconde o formulário. Sem sessão.

### Onda 3: plano de contas do cliente

- Na página do cliente (`/contador/clientes/$clientId`, a do responsável), um painel "Plano de
  contas":
  - Enviar o TXT (`POST /clients/{id}/chart-of-accounts`, multipart, campo `file`).
  - Mostrar a contagem antes e depois, as linhas toleradas (`errors`) e os avisos (`warnings`).
  - Na recusa (422), mostrar a mensagem única, como veio.
- Listar as contas do plano atual (`GET /clients/{id}/chart-of-accounts`), com a hierarquia pela
  classificação, o tipo (grupo ou analítica) e o código reduzido. Estado vazio "sem plano".
- **Se couber:** conta transitória (`GET` e `PUT /clients/{id}/transitory-account`), escolhendo
  só uma analítica.
- O chefe sem atribuição recebe 403 da API: mostrar o texto da P-09.
- Conflito previsto: a WEB-05 (PR #146, fora desta branch) também mexe em `ClientDetails.tsx` e
  em `router.tsx`. Mantenha as mudanças pequenas e em componente próprio
  (ex.: `components/ChartOfAccountsPanel.tsx`), para o merge futuro ser simples. Não traga código
  da WEB-05.

### Onda 4: fechamento

- Passada completa nas telas das ondas 1 a 3: desktop e 390 px, claro e escuro, teclado (Tab, Esc
  nos diálogos, foco que volta), contraste pelos tokens.
- Fechar brechas achadas pelo revisor que ficaram em `pendencias.md`, se couberem sem mexer no
  back.
- Atualizar `docs/modulos/web.md` (rotas e telas novas), `docs/design/microcopy.md` (seção Chefe
  e as demais) e `planos/ORQ-TELAS/diario.md` (resumo final, o que ficou de fora e por quê).
- Verificação final completa (seção 6) e o commit de fechamento.

### Fora de todas as ondas

Edição e exclusão de cliente, contas bancárias e sócios pelo chefe, inativar contador,
reatribuição em lote, histórico de atribuições, visão geral com a situação do mês, recuperar
senha, qualquer mudança no back, `Home.tsx`.

## 6. Verificação e commit (fim de cada onda)

Rode e cole a saída real em `onda-N/review.md`:

1. No contêiner `dev` (ver `docs/modulos/web.md`):
   `cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build`.
2. `pytest tests/web -q`. Os testes da WEB-01, WEB-02 e WEB-04 têm de continuar verdes.
3. `hx verify` e `hx check-clean`, pelo PowerShell no Windows (`. .\tools\hx.ps1`). Se não
   rodarem, registre o erro; não diga que passaram.
4. Navegador (se houver ferramenta): as telas da onda em desktop e 390 px, claro e escuro. Sem
   ferramenta, registre "não conferido no navegador".

Commit, só com os arquivos da onda (`git add` por caminho, nunca `git add -A` às cegas):

```
feat(ORQ-TELAS): onda N, <objetivo curto>

<o que entrou, decisões principais, pendências>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

## 7. Arquivos da sessão

```
planos/ORQ-TELAS/
  guardrails.md        este arquivo
  decisoes.md          decisões tomadas sem humano (data, onda, decisão, motivo)
  pendencias.md        o que ficou de fora e por quê
  diario.md            uma linha por passo do ciclo (quem, o quê, resultado)
  onda-N/plan.md       objetivos, telas, rotas, entradas e saídas, critérios verificáveis
  onda-N/design-brief.md   para o designer: o que a tela faz, campos, estados, textos
  onda-N/tech-spec.md      para o desenvolvedor: chamadas, request, response, erros, tratamento
  onda-N/design.md         do designer: estrutura visual, classes, tokens, responsivo
  onda-N/review.md         do revisor: testes, comandos, saídas, devoluções
```
