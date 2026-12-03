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
Pedir nova revisão do PR #133 e atualizar o corpo dele. Confirmar a licença das fontes e obter autorização do líder para as edições de prova pós-commit `71e2b37`. A landing page segue no PR por decisão de quem pediu a revisão: falta justificar no PR ou mover para ficha própria.

## Bloqueios e perguntas
- As abas "Seus clientes" do chefe ampliam a ficha (nenhum critério c1–c9 as cobre). Decidir se entram como critério novo na ficha ou ficam registradas só no plan (adendo 4).
- Nenhum bloqueio conhecido. A responsável autorizou concluir a implementação e os ajustes necessários de prova, pediu as capturas antes do PR e apontou a diferença da entrada em relação à referência; a entrada foi revista e mostrada novamente.

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; responsável atualizado para RaissaOliveira19; branch isolada criada.
- 02/12 · S1 · Pacote visual inspecionado (DESIGN.md, MIV e HTML); plano e tarefas escritos.
- 02/12 · S1 · Testes c1–c9 escritos antes do código e isolados no commit `71e2b37`; falha inicial dos nove critérios confirmada.
- 02/12 · S1 · Entrada, carteira, cliente/contas, link, componentes de envio/revisão, tema e tipografia implementados. Texto de tela espelhado em microcopy.
- 02/12 · S2 · Dois testes c2 passaram a aguardar o formulário; a prova legada de microcopy passou a ler a AST TSX e tem autocontrole positivo para texto fixo.
- 02/12 · S2 · Entrada revista conforme o protótipo: composição, forma geométrica, retorno, mostrar senha e orientação de acesso. Capturas desktop e celular entregues à responsável antes do PR.
- 02/12 · S2 · Branch publicada e PR #133 aberto para `developer`, com critério → teste e alterações de prova explicadas.
- 02/12 · S3 · Revisão do PR: motivo de sessão vencida passou da URL (`?motivo=`) para o estado do roteador (`web/src/router-state.d.ts`), evitando mensagem forjada em `/entrar`.
- 02/12 · S3 · Plano ajustado com adendos (motivo fora da URL, registro do `@types/node`, nota das fontes) e aprovado pelo responsável da revisão.
- 02/12 · S3 · Refino visual das telas (marca, tema, entrada, base.css, Home de exemplo) e textos espelhados em `docs/design/microcopy.md`; base visual (DESIGN.md, MIV, protótipos) adicionada em `docs/design/base-visual/`.
- 03/12 · S4 · Revisão do PR: "Voltar à carteira" volta à lista de origem ou à área do papel; chefe ganhou as abas "Clientes do escritório" e "Seus clientes" (filtro pelo responsável em `/contador`); linha do quadro de revisão mostra a data em DD/MM/AAAA e a situação. Página inicial não alterada.

## Rodei
- 02/12 · S1 · `python tools/harness.py feature start WEB-02` → ficha in_progress e progress criado; a confirmação interativa recusou a branch sugerida.
- 02/12 · S1 · `git switch -c feat/WEB-02-telas-do-contador` → branch criada.
- 02/12 · S1 · `pnpm run build` → TypeScript e Vite passaram; Biome de `src` e `vite.config.ts` passou.
- 02/12 · S1 · Vitest dos componentes e link → 12/12 passaram; conjunto completo → 27/30 passaram antes do ajuste do formulário.
- 02/12 · S2 · `pnpm run lint`, `pnpm run test`, `pnpm run build` → passaram; 30 testes Vitest.
- 02/12 · S2 · `pytest tests/web/test_web02_telas_do_contador.py -q -n 0 --tb=short` → 9/9 critérios passaram.
- 02/12 · S2 · Capturas com viewport real de 390 px: `innerWidth=scrollWidth=390` na entrada, carteira e cliente; tema escuro inspecionado.
- 02/12 · S2 · `hx verify` → ruff e pytest OK após correção do verificador de microcopy.
- 02/12 · S2 · `hx feature verify WEB-02` → c1–c9 OK; ficha atualizada pelo harness.
- 02/12 · S2 · `hx verify` na branch alinhada com `origin/developer` → ruff e pytest OK.
- 02/12 · S2 · `hx check-clean` → 0 achados; variável local `LASTRO_NOMES_PROIBIDOS` não definida, então a varredura por nomes foi pulada.
- 02/12 · S2 · `hx feature verify WEB-02` repetido após o último ajuste de código → c1–c9 OK; evidência atualizada pelo harness.
- 02/12 · S2 · `git push -u origin feat/WEB-02-telas-do-contador` e `gh pr create --base developer` → PR #133.
- 02/12 · S3 · `tsc --noEmit` → sem erros; Vitest completo → 5 arquivos, 30 testes passaram; `check-copy` → sem achados.
- 02/12 · S3 · Biome `src` → 3 avisos de especificidade de CSS (sem erro).
- 03/12 · S4 · Vitest de `web02_manager_clients.test.tsx` antes do código → 5 falharam (os defeitos), 3 passaram (caminhos do contador já corretos).
- 03/12 · S4 · No contêiner `dev`: `pnpm run test` → 6 arquivos, 38 testes passaram; `pnpm run lint` → os mesmos 3 avisos de especificidade de CSS de antes; `pnpm run build` → passou.
- 03/12 · S4 · `hx verify` → 1ª rodada: 699 passaram, 1 falhou; 2ª rodada: ruff e pytest OK.
- 03/12 · S4 · Commits `b1be4fc` (só testes) e `cc69b61` (código e docs); `hx feature verify WEB-02` → c1–c9 OK; `hx check-clean` → 0 achados, varredura por nomes pulada (variável não definida).

## Falhou
- 02/12 · S1 · O primeiro `feature start` não criou a branch porque a confirmação interativa recebeu a resposta padrão não; a branch foi criada em seguida, antes dos testes.
- 02/12 · S1 · Dois testes c2 falharam antes de qualquer interação porque o DOM inicial do TanStack Router ainda está vazio. A implementação não deve forçar renderização síncrona artificial para satisfazer essa temporização do teste.
- 02/12 · S2 · Primeira execução de `hx verify`: 686 passaram, 1 falhou pela regex legada de microcopy que confundia TypeScript com JSX. AST TSX substituiu a regex e a segunda execução passou.
- 02/12 · S2 · Primeiro `hx check-clean` sinalizou o rótulo dinâmico de mostrar senha como possível segredo; a expressão foi reformulada sem dado sensível e a segunda execução retornou 0 achados.
- 03/12 · S4 · Na 1ª rodada do `hx verify`, `test_web01_front_instala_lint_testes_e_build_no_conteiner` falhou; passou sozinho e na 2ª rodada. Causa não identificada (saída não guardada).

## Decisões
- 02/12 · S1 · O pacote define aparência; os dados e o fluxo antigo do protótipo não substituem a ficha nem a API atual.
- 02/12 · S1 · Uma única conta bancária é selecionada inicialmente no componente de envio; múltiplas contas exigem escolha explícita.
- 02/12 · S2 · A entrada usa `username`, não e-mail, conforme a API; não mostra ações de recuperação/cadastro sem fluxo implementado. O link de retorno leva à rota inicial existente.
- 02/12 · S2 · A verificação de texto visível lê a AST TSX com o TypeScript já instalado, preservando a regra de centralizar microcopy sem falsos positivos de sintaxe.
- 02/12 · S3 · Estado do histórico do roteador, não query string, carrega o motivo do 401 até a entrada.
- 02/12 · S3 · `@types/node` registrado no plan (MIT, só tipos). Licença das fontes fica a confirmar.
- 03/12 · S4 · A lista "Seus clientes" do chefe é filtrada no front, pelo `responsible.username` igual ao usuário de `GET /session`; o back-end não muda. A falha do `GET /session` é silenciosa: a chamada principal da página já mostra o erro e trata o 401.
- 03/12 · S4 · A origem da página do cliente vai no estado do histórico (`voltar`), aceito só se for `/chefe` ou `/contador`.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
