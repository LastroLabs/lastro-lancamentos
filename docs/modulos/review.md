# Módulo `review`

Guarda as decisões do contador sobre cada movimentação. Tabela (migração `0009`, ficha DB-05), com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `revisao` (`Review`): a ação (`aceitar`, `trocar` ou `pendente`), a conta de origem e a de destino e quem decidiu. `trocar` e `aceitar` exigem a conta de destino.

Contratos em versão 0. O quadro e as ações vêm da REV-01; a função abaixo vem da costura da INT-01 com a REV-01.

## Revisadas: `reviewed_transaction_ids` (costura da INT-01 e da REV-01)

`reviewed_transaction_ids(db, firm_id, client_id, transaction_ids) -> set[str]` (`service.py`), com `list_reviewed_transaction_ids` no `repository.py`.

- **Revisada** é a movimentação com **alguma** linha em `revisao`, qualquer que seja a ação, **inclusive `pendente`**. A INT-01 não classifica de novo essas linhas (c5); a REV-01 as conta em `reviewed_count` (c1). É a única definição: as duas fichas chamam esta função, nenhuma repete a consulta.
- **Entrada:** ids em texto ou `UUID`, em qualquer grafia que `uuid.UUID` leia, numa sequência qualquer. Repetidos contam uma vez. Malformados, desconhecidos, de outro cliente ou de outro escritório ficam de fora, sem erro. `firm_id` ou `client_id` malformado → conjunto vazio.
- **Saída:** os ids revisados em texto canônico (minúsculas, com hífens), só entre os pedidos.
- **Transação:** só lê e não faz commit. Enxerga a revisão que quem chama gravou e ainda não confirmou.
- **Quem chama** já autorizou o acesso (R1) e já usou `use_firm`. Sem `use_firm`, a RLS esconde tudo e a resposta é vazia, sem erro.
- **Modelo:** `models.py` carrega `uploads.models`, porque `revisao` aponta para `movimentacao` (exceção F4 do `DECISIONS.md`, ampliada pela costura).

Mudar o que é "revisada" muda as duas fichas: abra issue `contrato:` antes.
