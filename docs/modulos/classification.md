# Módulo `classification`

Guarda a conta sugerida para cada movimentação e o que o escritório aprendeu. Tabelas (migração `0009`, ficha DB-05), todas com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `sugestao` (`SuggestionRow`): a conta sugerida, a origem (regra, histórico, parecidas, IA ou nenhuma) e a confiança. Só uma sugestão por movimentação é a atual.
- `regra_historico` (`HistoryRule`): padrão de descrição aprendido de um aceite ou de uma correção. Só uma regra ativa por padrão e cliente.

A tabela `conta_regra_cliente` (`RuleAccount`) é deste fluxo, mas o dono é o `registry`. Contratos: ver ficha produtora (CLA-01); estão em versão 0.

## Classificação de movimentações (CLA-01)

`classify_transactions` recebe movimentações já gravadas e as contas do plano atual de um
cliente autorizado. Tenta palavra-chave com conta configurada, histórico ativo do cliente e
IA, nessa ordem. Regras e histórico têm confiança alta. Uma resposta válida da IA tem
confiança média. Uma movimentação sem conta fica com confiança baixa. Se o tipo da regra
é reconhecido e não há uma conta analítica configurada, a sugestão guarda esse tipo.

O gateway de IA recebe apenas as movimentações restantes, com as descrições anonimizadas
e as contas analíticas como candidatas. Falha da IA preserva as sugestões obtidas pelas
camadas anteriores. O log registra só a classe do erro.

Cada reclassificação preserva a sugestão antiga e grava uma nova como atual.
`current_suggestions` consulta as atuais por movimentação. `learn` normaliza a descrição e
troca a regra ativa do cliente. A revisão controla o commit do aprendizado.
`current_suggestions` ignora ids malformados, como as leituras do `registry`.

`models.py` carrega `uploads.models`, porque `sugestao` aponta para `movimentacao`. Sem
isso, usar o módulo sozinho falha com `NoReferencedTableError` (amplia a exceção F4 do
`DECISIONS.md`). O travamento do cliente vem de `registry.service.lock_client`.
