# WEB-02 · Telas do contador: entrar, carteira, cliente com contas, gerar e invalidar o link do mês, e os componentes do envio e da revisão

- Responsável: RaissaOliveira19 · Branch: `feat/WEB-02-telas-do-contador` · Início: 02/12/2026
- Ficha: `features/WEB-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Entregar a entrada, carteira, cliente com contas e link do mês, além dos componentes de envio e revisão, com a identidade visual fornecida no Pacote_Design.zip.

## Próxima ação
Corrigir os dois testes c2 que leem o DOM antes do carregamento inicial assíncrono do TanStack Router, com autorização humana para editar a prova já congelada em commit. Depois rodar os nove critérios, verificar visualmente, executar o harness e abrir PR.

## Bloqueios e perguntas
- Os dois testes c2 usam `screen.getByLabelText` imediatamente após `render(<RouterProvider>)`. O RouterProvider ainda não montou a rota nesse instante; o DOM está vazio. `AGENTS.md` linha 31 manda parar e avisar se o teste parece errado e proíbe editar `tests/` durante a implementação. É preciso decisão humana sobre essa prova.

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; responsável atualizado para RaissaOliveira19; branch isolada criada.
- 02/12 · S1 · Pacote visual inspecionado (DESIGN.md, MIV e HTML); plano e tarefas escritos.
- 02/12 · S1 · Testes c1–c9 escritos antes do código e isolados no commit `02e2936`; falha inicial dos nove critérios confirmada.
- 02/12 · S1 · Entrada, carteira, cliente/contas, link, componentes de envio/revisão, tema e tipografia implementados. Texto de tela espelhado em microcopy.

## Rodei
- 02/12 · S1 · `python tools/harness.py feature start WEB-02` → ficha in_progress e progress criado; a confirmação interativa recusou a branch sugerida.
- 02/12 · S1 · `git switch -c feat/WEB-02-telas-do-contador` → branch criada.
- 02/12 · S1 · `pnpm run build` → TypeScript e Vite passaram; Biome de `src` e `vite.config.ts` passou.
- 02/12 · S1 · Vitest dos componentes e link → 12/12 passaram; conjunto completo → 27/30 passaram antes do ajuste do formulário.

## Falhou
- 02/12 · S1 · O primeiro `feature start` não criou a branch porque a confirmação interativa recebeu a resposta padrão não; a branch foi criada em seguida, antes dos testes.
- 02/12 · S1 · Dois testes c2 falharam antes de qualquer interação porque o DOM inicial do TanStack Router ainda está vazio. A implementação não deve forçar renderização síncrona artificial para satisfazer essa temporização do teste.

## Decisões
- 02/12 · S1 · O pacote define aparência; os dados e o fluxo antigo do protótipo não substituem a ficha nem a API atual.
- 02/12 · S1 · Uma única conta bancária é selecionada inicialmente no componente de envio; múltiplas contas exigem escolha explícita.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
