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
Nova revisão do PR #137 por camposs04. Antes do squash, atualizar a branch com a `developer` (está atrás: merge-base `f6d0036`) e rodar de novo `hx verify` e `hx feature verify CLA-01`. Depois do merge, avisar a INT-01 e a REV-01 (issue #139).

## Bloqueios e perguntas
- Atualizar a branch com a `developer` espera o aval de quem conduz o PR (sem conflito em 03/12).
- Os commits `c32667c`, `683865b`, `fa5e1f2` e `6e59a9d` têm autor `sim <sim@local>`. Corrigir pede reescrever o histórico da branch (rebase e push forçado); espera decisão do revisor.
- Não há `planos/CLA-01/plan.md`: o plano não passou pelo `/planejar` nem por aprovação humana.

## Feito
- 02/12 · S1 · Fixados os testes dos critérios restantes no commit `56dd6c3`.
- 02/12 · S2 · Implementados classificação, histórico, integração com a IA e configuração de contas de regras em `99929e7`. O commit `8c09b4d` removeu uma linha em branco após os imports do teste, sem alterar seu conteúdo.
- 03/12 · S3 · Ajustes da revisão do PR #137: testes novos em `c32667c` e correção em `683865b`. `classification/models.py` carrega `uploads.models`; o travamento do cliente vem de `registry.service.lock_client`; `current_suggestions` ignora ids malformados. Issue `contrato:` #139 aberta.
- 02/12 · S1 · Merge da `developer` na branch em `fc592e7`, antes dos testes da feature.
- 03/12 · S3 · Ampliação da exceção F4 para `uploads.models` aprovada no PR e registrada no `DECISIONS.md` em `6e59a9d`.
- 03/12 · S4 · Revisão do PR #137: `list_ledger_accounts`, `partner_names`, `lock_client` e `get_rule_accounts` tratam `TypeError`, `ValueError` e `AttributeError` ao converter os ids, como `current_suggestions`. Teste em `2a10ae6`, correção em `c16e44c`.

## Rodei
- 02/12 · S2 · Pytest focado da CLA-01: 13 testes passaram com PostgreSQL.
- 02/12 · S2 · `hx verify`: Ruff OK. Pytest da suíte geral com 689 testes aprovados e 2 falhas da ACE-04.
- 02/12 · S2 · Reexecução isolada de c13: 1 teste passou. `hx feature verify CLA-01`: c1 a c13 OK, com evidência em `8c09b4d67093`.
- 03/12 · S3 · Testes novos de `tests/classification/test_classification_boundaries.py` antes da correção: 3 falharam (NoReferencedTableError, import de `registry.repository`, ValueError). Depois: 3 passaram.
- 03/12 · S3 · `pytest tests/classification tests/access/test_identity_schema.py -n 0`: antes, 1 falha e 78 aprovados; depois, 82 aprovados.
- 03/12 · S3 · `hx verify`: OK. `hx check-clean`: 0 achados, sem a verificação de nomes. `hx feature verify CLA-01`: c1 a c13 OK, evidência em `683865b`.
- 03/12 · S4 · Teste novo `test_cla01_leituras_ignoram_ids_de_tipo_errado` antes da correção: falhou com `TypeError`. Depois: `pytest tests/registry tests/classification -n 0` com 94 aprovados.
- 03/12 · S4 · `hx verify`: OK. `pytest -q` completo no container: 695 aprovados, 0 falhas. `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida: 0 achados. `hx feature verify CLA-01`: c1 a c13 OK, evidência em `c16e44c`.

## Falhou
- 02/12 · S2 · Primeira verificação da ficha: c13 parou na inicialização do PostgreSQL descartável. A reexecução passou.
- 02/12 · S2 · Suíte geral: falharam `test_reatribuicao_revoga_sessao_aberta` e `test_dados_cadastrais_permanecem_com_cliente` em `tests/access/test_reatribuicao.py`.
- 03/12 · S3 · Revisão do PR #137: `test_db01_models_share_metadata_and_match_migrated_catalog` falhava quando `tests/classification` rodava antes, porque `sugestao` aponta para `movimentacao` e `classification/models.py` não carregava `uploads.models`. A CI passava pela ordem dos testes.

## Decisões
- 03/12 · S3 · `lock_client` público no `registry/service.py`, para a `classification` não importar `registry/repository.py` (ARCHITECTURE §3/§4, I-7).
- 03/12 · S3 · `current_suggestions` devolve vazio para ids malformados, como `list_ledger_accounts`, `partner_names` e `get_rule_accounts`.
- 03/12 · S4 · As leituras do `registry` para outros módulos tratam os mesmos erros de conversão de id que `current_suggestions` (revisão do PR #137).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
