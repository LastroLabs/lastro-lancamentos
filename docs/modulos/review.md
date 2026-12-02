# Módulo `review`

Guarda as decisões do contador sobre cada movimentação. Tabela (migração `0009`, ficha DB-05), com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `revisao` (`Review`): a ação (`aceitar`, `trocar` ou `pendente`), a conta de origem e a de destino e quem decidiu. `trocar` e `aceitar` exigem a conta de destino.

Contratos: ver ficha produtora (REV-01); estão em versão 0.
