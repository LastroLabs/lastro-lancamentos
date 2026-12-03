# Módulo `classification`

Guarda a conta sugerida para cada movimentação e o que o escritório aprendeu. Tabelas (migração `0009`, ficha DB-05), todas com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `sugestao` (`SuggestionRow`): a conta sugerida, a origem (regra, histórico, parecidas, IA ou nenhuma) e a confiança. Só uma sugestão por movimentação é a atual.
- `regra_historico` (`HistoryRule`): padrão de descrição aprendido de um aceite ou de uma correção. Só uma regra ativa por padrão e cliente.

A tabela `conta_regra_cliente` (`RuleAccount`) é deste fluxo, mas o dono é o `registry`. Contratos: ver ficha produtora (CLA-01); estão em versão 0.
