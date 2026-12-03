# WEB-05 · Tela da revisão: quadro em grupos, aceitar selecionadas, trocar a conta, deixar pendente e classificar de novo

- Responsável: RaissaOliveira19 · Branch: `feat/WEB-05-tela-da-revisao-quadro-em-grupos-aceitar` · Início: 03/12/2026
- Ficha: `features/WEB-05.json` (estado e critérios ficam lá; não repita aqui)

## Objetivo
Entregar ao contador a revisão mensal pelo navegador, com quadro da REV-01 e reclassificação da INT-01.

## Próxima ação
Acompanhar a revisão do PR #146 e o merge do PR #142 (INT-01); depois alinhar a branch à `developer` e confirmar o diff sem a dependência empilhada.

## Bloqueios e perguntas
- O PR #142, que fornece a rota `POST .../classify`, ainda está aberto. A branch da WEB-05 contém esse commit até a integração da INT-01.

## Feito
- 03/12 · S1 · Responsabilidade transferida com `hx feature start WEB-05`; plano e tarefas criados na branch própria.
- 03/12 · S1 · Testes dos cinco critérios escritos e versionados antes do código; a primeira execução falhou nos oito casos por falta da rota.
- 03/12 · S1 · Rota mensal e navegação, quadro, extratos, avisos, filtro, aceite por linha e em lote, troca de conta, pendência e reclassificação implementados; textos e documentação atualizados.
- 03/12 · S1 · Branch alinhada à `developer` após o merge do PR #144; a dependência da INT-01 segue empilhada.
- 03/12 · S1 · Issue #118 atribuída à RaissaOliveira19 e PR #146 aberto como rascunho com a dependência do PR #142 explícita.

## Rodei
- 03/12 · S1 · `pnpm run lint`, `pnpm run test` e `pnpm run build` → OK (lint com três avisos de CSS já existentes).
- 03/12 · S1 · `hx feature verify WEB-05` → c1–c5 OK; `hx check-clean` → 0 achados.
- 03/12 · S1 · `hx verify` em clone Git comum → ruff e pytest OK; arquitetura e E2E ainda não implementados no harness.
- 03/12 · S1 · `docker compose up -d --build --wait`, `hx fixtures build`, `hx demo pdf`, `hx demo smoke` → sete passos OK em API local e cadastro sintético.
- 03/12 · S1 · Fluxo manual contra a API local, após novo smoke: quadro com 30 movimentações; aceite em lote das linhas por regra, troca para conta analítica, pendência e reclassificação → OK.
- 03/12 · S1 · `pnpm run gerar:api` → schema e OpenAPI estáveis; sem diff. `hx check-clean` → 0 achados, com verificação de nomes pulada por falta da variável privada.

## Falhou
- 03/12 · S1 · `hx verify` no worktree: dois testes WEB-01 dependem de `git ls-files` dentro do contêiner; o `.git` do worktree aponta para um caminho Windows fora do volume. O mesmo comando passou no clone comum.

## Decisões
- 03/12 · S1 · Empilhar o commit do PR #142 para integrar a rota de reclassificação tipada, enquanto ele aguarda merge; indicar a dependência no PR da WEB-05.
- 03/12 · S1 · Usar somente as contas analíticas devolvidas pelo quadro e recarregar o quadro após cada ação para refletir o estado do servidor.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
