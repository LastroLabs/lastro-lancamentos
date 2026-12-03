# CLA-01 · Classificar as movimentações por palavra-chave, histórico e IA, só com conta do plano, e gravar as contas das regras do cliente

- Responsável: guin409 · Branch: `feat/CLA-01-classificar-as-movimentacoes-por-palavra` · Início: 02/12/2026
- Ficha: `features/CLA-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Classificar movimentações por palavras-chave, histórico e IA, e configurar contas analíticas para as regras do cliente.

## Próxima ação
Registrar o commit da ficha e deste progresso, confirmar o resultado de `hx check-clean` e encaminhar a branch para revisão.

## Bloqueios e perguntas
- A suíte geral registrou falhas em testes de reatribuição da ACE-04. O resultado de `hx check-clean` ainda precisa ser confirmado.

## Feito
- 02/12 · S1 · Fixados os testes dos critérios restantes no commit `56dd6c3`.
- 02/12 · S2 · Implementados classificação, histórico, integração com a IA e configuração de contas de regras em `99929e7`. O commit `8c09b4d` removeu uma linha em branco após os imports do teste, sem alterar seu conteúdo.
- DD/MM · S1 ·

## Rodei
- 02/12 · S2 · Pytest focado da CLA-01: 13 testes passaram com PostgreSQL.
- 02/12 · S2 · `hx verify`: Ruff OK. Pytest da suíte geral com 689 testes aprovados e 2 falhas da ACE-04.
- 02/12 · S2 · Reexecução isolada de c13: 1 teste passou. `hx feature verify CLA-01`: c1 a c13 OK, com evidência em `8c09b4d67093`.
- DD/MM · S1 · `comando` → resultado resumido

## Falhou
- 02/12 · S2 · Primeira verificação da ficha: c13 parou na inicialização do PostgreSQL descartável. A reexecução passou.
- 02/12 · S2 · Suíte geral: falharam `test_reatribuicao_revoga_sessao_aberta` e `test_dados_cadastrais_permanecem_com_cliente` em `tests/access/test_reatribuicao.py`.
- DD/MM · S1 · o que falhou e a causa, se souber

## Decisões
- DD/MM · S1 · decisão e o porquê (se for D-xx, registre também em `docs/decisoes/DECISIONS.md`)

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
