# WEB-08 · Tela de exportação

- Responsável: RaissaOliveira19 · Branch: `feat/WEB-08-tela-de-exportacao` · Início: 06/12/2026
- Ficha: `features/WEB-08.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Ligar a revisão mensal à exportação do mês. Mostrar faltas, configurar a conta contábil
dos bancos, gerar e baixar a planilha com resumo e histórico.

## Próxima ação
Revisar o PR #185; depois do merge da EXP-01, atualizar a branch pela `developer`
e conferir o fluxo com a API real.

## Bloqueios e perguntas
- A EXP-01 ainda responde 501 nas rotas de exportação; os testes desta tela usam API falsa,
  conforme o plano da onda final.
- `hx check-clean` não recebeu `LASTRO_NOMES_PROIBIDOS`; a varredura de nomes foi pulada.

## Feito
- 06/12 · S1 · Plano e tarefas aprovados pela responsável no chat; testes c1–c4 em commit
  separado antes do código.
- 06/12 · S1 · Tela ligada às rotas tipadas; navegação pela revisão, faltas,
  conta do banco, geração, resumo, histórico e download.
- 06/12 · S1 · Copy e microcopy da exportação alinhados.
- 06/12 · S1 · Branch publicada e PR #185 aberto em rascunho para `developer`.

## Rodei
- 06/12 · S1 · `pnpm run test tests/web08_export.test.tsx` antes do código → 4 falhas esperadas.
- 06/12 · S1 · `pnpm run test tests/web08_export.test.tsx --reporter=dot` → 4 passaram.
- 06/12 · S1 · `pnpm run build` → TypeScript e Vite passaram.
- 06/12 · S1 · `pnpm run lint` → passou, com 15 avisos preexistentes.
- 06/12 · S1 · `hx verify` em clone comum → ruff e pytest passaram.
- 06/12 · S1 · `hx feature verify WEB-08` → c1–c4 OK; ficha `passing` pelo harness.
- 06/12 · S1 · `hx check-clean` → 0 achados; varredura de nomes pulada por variável ausente.

## Falhou
- 06/12 · S1 · `pytest tests/web/test_web_export.py -q` no Python 3.13 local → pytest
  antigo sem `_pytest.nodeid`; o projeto usa Python 3.14 e pytest 9.2.
- 06/12 · S1 · `uv run --locked pytest tests/web/test_web_export.py -q` no Windows →
  o harness não encontrou `pnpm` como executável para `subprocess`; no Linux do Docker passou.
- 06/12 · S1 · Primeiro `hx verify` → imagem Docker antiga sem `pytest-xdist`;
  reconstruída antes da nova execução.
- 06/12 · S1 · `hx verify` no worktree → 2 testes de fundação falharam porque o
  `.git` aponta para fora do volume Docker; 866 testes passaram. Refeito em clone comum.

## Decisões
- 06/12 · S1 · Usar as rotas e os tipos já publicados pela NUC-07, sem alterar
  o contrato da EXP-01; a tela fica útil quando o backend for integrado.
- 06/12 · S1 · Reusar `formatMoney` e os componentes do front; as faltas são exibidas
  conforme a resposta da API, sem criar regra de exportação no navegador.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
