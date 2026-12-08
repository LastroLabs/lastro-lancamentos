# CAD-09 · Contas das regras e dos sócios, e a resposta reaplicada

- Responsável: caio-nascime · Branch: `feat/CAD-09-contas-das-regras-e-dos-socios-e-a-respo` · Início: 07/12/2026
- Ficha: `features/CAD-09.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O contador indica, na página do cliente, a conta de cada um dos 9 tipos de regra e das 2 direções do sócio (só analíticas do plano atual, só no cliente de que é responsável). Em "Classificar de novo", as respostas do cliente que estavam sem conta viram sugestão "cliente"; "Não sei" e linha já revisada nunca mudam. A revisão avisa quando falta conta para os 5 tipos novos.

## Próxima ação
1. Aguardar a CI do PR e a nova revisão de camposs04 (ajustes de 08/12 aplicados).
2. Decidir se o foco volta ao seletor da linha depois de "Salvar" (ver Decisões).

## Bloqueios e perguntas
- Pergunta de acessibilidade: depois de salvar, o botão da linha fica desabilitado e o foco cai no `body`. Devolver o foco ao seletor da linha é mudança de lógica; fica para decisão humana.

## Feito
- 07/12 · S2 · T2: corpo das 3 rotas em `src/lastro/api/rule_account_routes.py` (P-09 por `AuthorizedClient`; 422 em português; `missing_code`); gerados regerados com `pnpm run gerar:api` no contêiner.
- 07/12 · S2 · T3: `reapply_answers` em `src/lastro/questions/reapply.py` (só sugestão `nenhuma`, resposta ≠ `nao_sei`, conta analítica do plano atual, linha não revisada).
- 07/12 · S2 · T4: 5 rótulos no fim de `_RULE_LABELS` em `src/lastro/review/service.py`.
- 07/12 · S2 · T5: `RuleAccountsSection.tsx` (recolhida, busca ao abrir, 11 linhas, "Salvar" por linha) e props em `ClientDetails.tsx`.
- 07/12 · S2 · T6: 23 chaves novas em `web/src/copy/accountant.json`, seção da CAD-09 no `microcopy.md`, `docs/modulos/{registry,questions,review,web}.md`.
- 07/12 · S2 · Acabamento visual: bloco CAD-09 no fim de `web/src/styles/base.css` e `className` no `RuleAccountsSection.tsx`; `planos/CAD-09/plano_visual.md` com status "aplicado" e seção "Desvios".

## Rodei
- 08/12 · S4 · `hx feature verify CAD-09` com os 12 comandos da ficha (c9 e c10 com 2 cada) → todos OK; ficha regravada pelo script.
- 08/12 · S3 · `ruff check .` → OK. Os 3 arquivos de teste tocados → 11 passed.
- 08/12 · S3 · `hx feature verify CAD-09` no commit dos ajustes → c1 a c10 OK; ficha regravada pelo script.
- 08/12 · S3 · `pytest -q` completo no contêiner → 989 passed, 0 failed. `pnpm run lint`, `pnpm run test` (234 passed) e `pnpm run build` no contêiner → OK.
- 07/12 · S2 · `pytest` dos 5 arquivos do critério de parada → 13 passed.
- 07/12 · S2 · os 10 comandos da ficha (c1 a c10) → 10 passed.
- 07/12 · S2 · `git diff 9a411c9 -- tests/ web/tests/` → vazio.
- 07/12 · S2 · `ruff check .` → All checks passed.
- 07/12 · S2 · `biome check` do CSS e do `.tsx` → 0 erros; 14 avisos de especificidade já existentes na base, nenhum novo.
- 07/12 · S2 · `hx check-clean` → 0 achados, OK (verificação de nomes pulada: variável `LASTRO_NOMES_PROIBIDOS` não definida).
- 07/12 · S2 · `pytest -q` completo no contêiner, com os 2 gerados temporariamente no índice (depois desfeito) → 938 passed, 0 failed.
- 07/12 · S2 · Merge da `developer` (CLA-04, ENV-06, EXP-02) na branch, com conflitos resolvidos em `accountant.json` (ficam as chaves das duas) e em `review/service.py` (rótulo da maquininha).

## Falhou
- 08/12 · S3 · CI do PR (evento `pull_request`, commit `b7d2704`) → falhou em `test_rev02_c8_cliente_responde@web` e `test_web01_front_instala_lint_testes_e_build_no_conteiner@web`; o run de `push` do mesmo commit passou. Isolados e em `pytest tests/web` passam. Uma rodada do `hx verify` aqui caiu só no `web01` (988 passed); a seguinte, de `pytest -q` completo, deu 989 passed. Instabilidade sob carga, causa não confirmada (log do CI só traz as últimas 40 linhas).
- 07/12 · S2 · `hx verify` com a árvore suja → falha em `test_web01_cliente_da_api_gerado_do_openapi_e_estavel`: o teste faz `git diff` dos gerados e só passa com eles commitados (ou no índice). Esperado até o commit.
- 07/12 · S2 · `hx verify` com os gerados no índice, em 2 rodadas → 3 falhas `@web` (`test_web04_exige_conta_e_arquivo_e_mostra_recusa`, `test_nuc07_c4_telas_atuais_inalteradas`, `test_web01_front_instala_lint_testes_e_build_no_conteiner`). Os testes que falham mudam de uma rodada completa para outra e passam isolados e em `pytest tests/web`; a rodada seguinte de `pytest -q` completo deu 938 passed. Parece instabilidade sob carga (Vitest e o `web01_front` rodam no mesmo contêiner); causa não confirmada. Reavaliar na rodada final, com os gerados commitados.
- 07/12 · S2 · `hx feature verify CAD-09` na árvore suja → recusado ("alterações não commitadas"). Repetido depois dos commits → c1 a c10 OK; a ficha foi gravada como `passing` pelo script.
- 07/12 · S2 · `hx verify` completo não foi repetido depois dos commits; fica para a CI do PR (decisão do dev).

## Decisões
- 08/12 · S4 · A `verificacao` da ficha ganhou `test_cad09_c9_revisada_pendente_fica_fora` (c9) e `test_cad09_c10_avisos_antigos_nao_mudam` (c10), para o `hx feature verify` provar "deixada pendente" e "os avisos antigos não mudam". Só `verificacao` mudou, com autorização de caio-nascime; o `estado` não foi tocado.
- 08/12 · S4 · CNPJ de zeros dos testes web: o dígito verificador de `00000000000000` dá `00`, que é válido; o `check-clean` o aceita porque ignora números com todos os dígitos iguais (`tools/harness.py`). O corpo do PR foi corrigido.
- 08/12 · S3 · Revisão de camposs04: o merge `03f2480` tinha perdido a seção "Conta contábil das contas bancárias (EXP-01)" de `docs/modulos/registry.md`; restaurada como está na `developer`, logo depois da seção da CAD-09 (fim do arquivo).
- 08/12 · S3 · Direção de sócio inválida passa a dizer "Escolha entrada ou saída." (antes usava o texto do tipo de regra). Formato ERRO / MOTIVO / CORREÇÃO não aplicado às recusas 422: o `CODING_STANDARDS.md` o define para mensagens do `hx`.
- 08/12 · S3 · `tests/` mudou depois de `9a411c9` (pedido da revisão, com autorização do dev): testes novos `test_cad09_c9_revisada_pendente_fica_fora` e `test_cad09_c10_avisos_antigos_nao_mudam`, e uma asserção a mais em `test_cad09_c4_so_analitica` (texto da direção inválida). Nenhum teste existente foi enfraquecido.
- 07/12 · S2 · Na tela, só o seletor e o "Salvar" da linha em salvamento ficam desabilitados (os testes salvam os dois sócios em sequência).
- 07/12 · S2 · A opção vazia do `<select>` reaproveita a chave `chooseLedgerAccount`; o teste exige exatamente 9 elementos com "Não indicada".
- 07/12 · S2 · Em `reapply_answers`, a leitura das sugestões atuais e das linhas revisadas acontece depois do `lock_client`, para não ler estado velho numa corrida.
- 07/12 · S2 · Acabamento visual: o ponto de situação ficou na célula "Conta atual" (a tela tem 4 colunas, sem chip abaixo do seletor); `ListSkeleton` mantido em 4 linhas. Fora do acabamento: `aria-busy`, `aria-describedby` e devolução de foco, por serem nome acessível e lógica.
- 07/12 · S2 · `.picker:disabled` foi escrito como regra global (vale para outros seletores desabilitados do site).
- 07/12 · S2 · Aviso da maquininha: vale "vendas na maquininha de cartão" (D7, c10), e não "maquininha" da CLA-04. Com autorização de caio-nascime, mudou 1 asserção em `test_cla04_aviso_maquininha_sem_conta_no_quadro`; por isso `git diff 9a411c9 -- tests/` deixa de ser vazio (a diferença também inclui o que veio da `developer`). Avisar camposs04, responsável pela CLA-04.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou" (08/12: 1 falha `@web` intermitente descrita; `pytest -q` completo 989 passed)
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
