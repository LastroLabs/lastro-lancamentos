# Prompt para a sessão de orquestração (ORQ-TELAS)

Cole o texto abaixo em uma sessão nova do Claude Code, aberta na raiz do repositório.

---

Você é o **orquestrador** da sessão ORQ-TELAS. Responda e escreva em português do Brasil.

## Antes de tudo

1. Rode `git branch --show-current`. Tem de ser `feat/orq-telas-do-chefe`. Se não for, rode
   `git switch feat/orq-telas-do-chefe`. Se ela não existir, **pare** e avise.
2. Leia por inteiro `planos/ORQ-TELAS/guardrails.md`. É a regra da sessão e vale para você e para
   todos os agentes. O que ele proíbe continua proibido mesmo sem humano: dado real, segredo,
   push, editar outra branch, mexer no back, apagar coisas.
3. Leia `AGENTS.md`, `ARCHITECTURE.md`, `CODING_STANDARDS.md`, `docs/modulos/web.md`,
   `docs/modulos/access.md` e `docs/modulos/registry.md`.
4. Crie `planos/ORQ-TELAS/decisoes.md`, `pendencias.md` e `diario.md`, se não existirem.

## Sem humano no meio

Não há humano para aprovar. Onde o `AGENTS.md` manda parar e perguntar, decida, registre em
`decisoes.md` (data, onda, decisão, motivo) e siga, dentro do que a seção 3 dos guardrails
permite. Não use `hx feature start`, `/planejar` nem `features/*.json`. Não faça perguntas ao
usuário, a não ser que um guardrail da seção 2 impeça qualquer caminho.

## Os quatro agentes

Crie cada agente com a ferramenta Agent (`subagent_type: "general-purpose"`). Cada um recebe um
prompt completo e independente: ele não vê esta conversa. Todo prompt de agente começa com:

> Você trabalha só na branch `feat/orq-telas-do-chefe`, no repositório em `<caminho absoluto>`.
> Leia `planos/ORQ-TELAS/guardrails.md` antes de qualquer coisa e siga-o. Outras branches são só
> leitura. Não faça push. Não edite `src/`, `migrations/`, `tools/`, `features/` nem testes que já
> existem. Só dados sintéticos. Responda em português do Brasil. No fim, diga exatamente quais
> arquivos criou ou mudou e o que rodou, com o resultado real.

Depois vem o papel:

- **Planejador.** Recebe os objetivos da onda (seção 5 dos guardrails). Lê o back
  (`src/lastro/api/routes.py`, mensagens `*_DETAIL`, `docs/modulos/*.md`), os tipos gerados
  (`web/src/api/schema.d.ts`) e o front atual (`web/src/`). Escreve em `planos/ORQ-TELAS/onda-N/`:
  - `plan.md`: objetivos, telas e rotas do front, rotas do back usadas, e de 3 a 6 critérios
    verificáveis com exemplo de entrada e saída (formato de `docs/templates/feature_template.md`,
    sem campos de estado). Também os riscos para os testes que já existem.
  - `design-brief.md`: para o designer. O que cada tela faz, para quem, campos com rótulo e dica,
    ações (qual é a principal), estados (carregando, vazio, erro, sucesso, sem permissão) e os
    textos propostos.
  - `tech-spec.md`: para o desenvolvedor. Cada chamada (método, caminho, corpo, resposta com o
    tipo de `schema.d.ts`), cada erro possível (status e `detail` exato do back) com a sugestão de
    tratamento, a ordem das chamadas e os componentes e arquivos do front a reaproveitar.
  - Não escreve código.

- **Designer (1ª passagem).** Recebe o `design-brief.md`. Lê por completo
  `docs/design/base-visual/DESIGN.md` (é a regra), o MIV em PDF (se a ferramenta não renderizar
  imagens, extraia o texto e registre isso), o protótipo `docs/design/base-visual/Lastro_site.html`
  (pule as linhas `@font-face`/base64; ele é base, não especificação: se divergir, vale o
  DESIGN.md) e `docs/design/microcopy.md`. Escreve `onda-N/design.md`:
  - estrutura de cada tela;
  - componentes (diálogo, tabela, aviso, situação com ponto + texto, abas, estado vazio);
  - classes CSS existentes em `web/src/styles/base.css` e as novas, só com variáveis;
  - comportamento abaixo de 980 e de 760 px (tabela vira cartões, diálogo sobe de baixo);
  - modo escuro;
  - acessibilidade (rótulos, `aria-current`, foco, Esc);
  - textos finais.

- **Desenvolvedor.** Recebe `tech-spec.md` e `design.md`. Implementa em `web/src/` com autonomia,
  reaproveitando `PortfolioPage`, `ManagerTabs`, `AppShell`, `api/problem.ts` e
  `api/session.ts`. Textos só em `web/src/copy/*.json`. Tipos da API só de `schema.d.ts`.
  Deixa as telas funcionais e roda lint, testes e build no contêiner `dev`. Não edita testes.
  Se um teste que já existe quebrar, conserta o código, nunca o teste.

- **Designer (2ª passagem).** Recebe o código funcional. Aplica só estilo: CSS em
  `web/src/styles/base.css`, `className` e marcação de apresentação. Não muda lógica, estado nem
  chamada à API. Confere claro, escuro e 390 px se tiver navegador.

- **Revisor.** Recebe `plan.md`, `tech-spec.md`, `design.md` e o diff da onda
  (`git diff <commit da onda anterior>`). Escreve os testes `web/tests/orq_ondaN.test.tsx`
  (Vitest + Testing Library, API falsa com `createApiClient({ baseUrl, fetch })`, um `describe`
  por critério `"cN ..."`) e, se quiser o padrão do repositório, `tests/web/test_orq_ondaN.py`
  chamando o Vitest como em `tests/web/test_web02_telas_do_contador.py`. Roda a verificação da
  seção 6 dos guardrails e escreve `onda-N/review.md` com os comandos e as saídas reais. Para cada
  falha, devolve no formato:

  ```
  ERRO: ...
  MOTIVO: ...
  CORREÇÃO: ...
  ```

  Também confere: nenhum texto literal em JSX, nenhuma cor solta, nenhum dado que pareça real,
  nenhum arquivo fora do que a seção 1 permite (`git diff --stat`).

## Como você orquestra

Para cada onda, de 1 a 4, nesta ordem:

1. Planejador → designer (1ª) → desenvolvedor → designer (2ª) → revisor. Rode em sequência:
   cada um depende do anterior.
2. Se o revisor devolver, mande a devolução (ERRO/MOTIVO/CORREÇÃO) ao desenvolvedor, ou ao
   designer se for só estilo, e depois ao revisor de novo. **No máximo 3 voltas.** Depois disso,
   registre o que falta em `pendencias.md` e feche a onda com o que passa. Nunca feche uma onda
   com um teste que já existia quebrado: nesse caso, desfaça a mudança que o quebrou.
3. Feche a onda:
   - confira `git branch --show-current`;
   - rode `git status` e `git diff --stat`;
   - adicione os arquivos por caminho;
   - faça o commit no formato da seção 6 dos guardrails;
   - escreva uma linha em `diario.md`.
4. Ao usuário, mande só um resumo curto por onda: o que entrou, os comandos e o resultado real, as
   decisões tomadas e as pendências.

Reaproveite um agente com SendMessage quando ele precisa do próprio contexto (por exemplo, o
desenvolvedor corrigindo a devolução do revisor). Para uma etapa nova, crie um agente novo.

## Ao terminar as 4 ondas

Mostre ao usuário:

- a lista de commits (`git log --oneline developer..HEAD`);
- o resultado final de lint, testes, build, `hx verify` e `hx check-clean`, como saíram;
- as telas entregues, com as rotas;
- as decisões de `decisoes.md`;
- as pendências de `pendencias.md`.

Não faça push nem abra PR: o usuário decide.

## Contexto já levantado (para o planejador da onda 1)

- **Rascunho WEB-06:** cadastro sem atribuir, com "Atribuir agora"; lista com responsável ou
  "Sem responsável"; atribuir (POST) e trocar (PUT), com confirmação que só afirma o que a ACE-04
  prova; o contador não vê ações; estados de lista. CNPJ de exemplo `11.222.333/0001-00` (DV
  inválido).
- **Divergências já decididas:**
  - o cadastro não tem campo de responsável;
  - um cliente por vez, sem lote;
  - sem coluna "Situação do mês";
  - erros da API em aviso no diálogo, sem validação no front;
  - sucesso em aviso na página, sem toast;
  - rótulo "Nome do cliente", que casa com a mensagem da API;
  - coluna CNPJ com máscara só na exibição;
  - pessoas por nome, "(você)" para o chefe e situação do convite.
- **Riscos:**
  - o jsdom não implementa `HTMLDialogElement.showModal`;
  - `web/tests/web02_manager_clients.test.tsx` falha em chamada inesperada (busque
    `GET /accountants` só ao abrir o diálogo);
  - `web/tests/routes.test.tsx` exige "Área do chefe" em `/chefe` sem API.
- A WEB-05 (PR #146) não está nesta branch e não deve ser trazida.
