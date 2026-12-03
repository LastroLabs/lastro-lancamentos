# WEB-05 · Tela da revisão: quadro em grupos, aceitar selecionadas, trocar a conta, deixar pendente e classificar de novo

- Responsável: RaissaOliveira19 · Branch: `feat/WEB-05-tela-da-revisao-quadro-em-grupos-aceitar` · Início: 03/12/2026
- Ficha: `features/WEB-05.json` (estado e critérios ficam lá; não repita aqui)

## Objetivo
Entregar ao contador a revisão mensal pelo navegador, com quadro da REV-01 e reclassificação da INT-01.

## Próxima ação
Aguardar a reavaliação do PR #146 pela Julia; os ajustes pedidos estão publicados e a verificação completa passou.

## Bloqueios e perguntas
- Nenhum bloqueio de contrato; o PR #142 foi integrado à `developer`.

## Feito
- 03/12 · S1 · Responsabilidade transferida com `hx feature start WEB-05`; plano e tarefas criados na branch própria.
- 03/12 · S1 · Testes dos cinco critérios escritos e versionados antes do código; a primeira execução falhou nos oito casos por falta da rota.
- 03/12 · S1 · Rota mensal e navegação, quadro, extratos, avisos, filtro, aceite por linha e em lote, troca de conta, pendência e reclassificação implementados; textos e documentação atualizados.
- 03/12 · S1 · Branch alinhada à `developer` após o merge do PR #144; a dependência da INT-01 segue empilhada.
- 03/12 · S1 · Issue #118 atribuída à RaissaOliveira19 e PR #146 aberto como rascunho com a dependência do PR #142 explícita.
- 03/12 · S2 · Branch alinhada à `developer` em `758fa05` após o merge do PR #142; o diff ficou restrito à WEB-05.
- 03/12 · S2 · Revisão do PR #146 tratada: prova exata das contas do quadro, CNPJ sintético com DV inválido, critério Vitest isolado, espera pela conclusão da recarga, contagem vinda da API e seleção só em Prontas.

## Rodei
- 03/12 · S1 · `pnpm run lint`, `pnpm run test` e `pnpm run build` → OK (lint com três avisos de CSS já existentes).
- 03/12 · S1 · `hx feature verify WEB-05` → c1–c5 OK; `hx check-clean` → 0 achados.
- 03/12 · S1 · `hx verify` em clone Git comum → ruff e pytest OK; arquitetura e E2E ainda não implementados no harness.
- 03/12 · S1 · `docker compose up -d --build --wait`, `hx fixtures build`, `hx demo pdf`, `hx demo smoke` → sete passos OK em API local e cadastro sintético.
- 03/12 · S1 · Fluxo manual contra a API local, após novo smoke: quadro com 30 movimentações; aceite em lote das linhas por regra, troca para conta analítica, pendência e reclassificação → OK.
- 03/12 · S1 · `pnpm run gerar:api` → schema e OpenAPI estáveis; sem diff. `hx check-clean` → 0 achados, com verificação de nomes pulada por falta da variável privada.
- 03/12 · S2 · Três execuções dos cinco critérios WEB-05 em paralelo pelo pytest-xdist → 5/5 em cada. O `tests/conftest.py` agrupa todos os testes web no mesmo processo, então não houve instalação concorrente nesse grupo.
- 03/12 · S2 · Novo teste c1 de contagem/seleção falhou antes do ajuste da interface; depois, `pnpm run lint`, `pnpm run test` (72 testes) e `pnpm run build` → OK.
- 03/12 · S2 · `hx feature verify WEB-05` → c1–c5 OK; `hx check-clean` → 0 achados (lista privada de nomes não definida); `hx verify` no clone Git comum após os ajustes → ruff e pytest OK.

## Falhou
- 03/12 · S1 · `hx verify` no worktree: dois testes WEB-01 dependem de `git ls-files` dentro do contêiner; o `.git` do worktree aponta para um caminho Windows fora do volume. O mesmo comando passou no clone comum.
- 03/12 · S2 · A revisora obteve duas falhas WEB-05 no `hx verify` de `03e3512`, mas os critérios passaram isolados e a CI havia passado. A causa não foi confirmada. O teste c3 podia iniciar a segunda ação antes de a recarga terminar; a prova agora aguarda o botão voltar a habilitar.

## Decisões
- 03/12 · S1 · Empilhar o commit do PR #142 para integrar a rota de reclassificação tipada, enquanto ele aguarda merge; indicar a dependência no PR da WEB-05.
- 03/12 · S1 · Usar somente as contas analíticas devolvidas pelo quadro e recarregar o quadro após cada ação para refletir o estado do servidor.
- 03/12 · S2 · Corrigir os testes pedidos na revisão em commit exclusivo antes de ajustar a interface; explicar o diff de testes após `c568983` no corpo do PR, em vez de declarar que ele segue vazio.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
