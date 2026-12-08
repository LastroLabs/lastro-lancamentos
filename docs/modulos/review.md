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

## Quadro e ações (REV-01)

Contratos em `contracts.py`: `ReviewAction`, `ReviewState`, `ReviewGroup`, `ReviewItem`, `ReviewBoard`, `ReviewRefusedError` (422, `.message`) e `TransactionNotFoundError` (404). Serviço: `get_board`, `review_transaction` e `accept_many`. Repositório: `add_review` e `latest_reviews`, ao lado da função da costura.

**Rotas** (`api/review_routes.py`, todas com `AuthorizedClient`: 401, 404 e 403 antes do corpo):

| Rota | Corpo | Resposta |
|---|---|---|
| `GET /clients/{client_id}/review?period=MM/AAAA` | — | `{period, statements, groups: {ready, client_confirmed, pending}, accounts, reviewed_count, total_count, notices}`; cada grupo é `{count, items}` |
| `POST /clients/{client_id}/transactions/{transaction_id}/review` | `{action, account_code?}` | o item, no formato do quadro |
| `POST /clients/{client_id}/review/accept` | `{transaction_ids}` | `{accepted: n}` |

**Regras do quadro**
- **Situação** de uma linha: a **última** revisão, por `(revisada_em DESC, id)`. Sem revisão: `a_revisar`; depois `aceita`, `trocada` ou `pendente`.
- **Conta efetiva:** o `conta_para` da última revisão `aceitar` ou `trocar`, mesmo que depois venha um `pendente`; sem ela, a conta da sugestão atual; senão, nenhuma.
- **Grupo**, cada linha em exatamente um: `pending` se a última revisão é `pendente` ou se não há conta efetiva; `ready` se a última revisão foi `aceitar` ou `trocar` com conta; sem revisão, resposta do cliente com conta vai para `client_confirmed`; sem resposta, conta efetiva vai para `ready`.
- **Origem e confiança** vêm da sugestão atual, mesmo depois de trocar. Linha sem sugestão gravada sai com `nenhuma` e `baixa`. O `account_name` é nulo quando o código saiu do plano atual (P-11).
- **Ordem:** extratos na ordem do `list_uploads` e, dentro de cada um, a ordem do arquivo.
- **`accounts`:** só as analíticas do plano atual (`code` é a classificação), para o seletor da troca.
- **`notices`, nesta ordem:** contas das regras que faltam (imposto, tarifa bancária, IOF, aplicação e, desde a CAD-09, maquininha, transferência, receita, despesa e empréstimo, nesta ordem; contadas pelo `missing_rule_kind` das sugestões do mês e escritas com os rótulos de `_RULE_LABELS`, "Falta indicar a conta de vendas na maquininha de cartão deste cliente: 2 movimentações seguiram para as outras camadas."); IA desligada; classificação em andamento (`aguardando`); classificação que não terminou (`falhou`). Cada aviso de extrato sai uma vez.
- Nada de "saldo confere" (D-G): o `closing_balance_cents` é só o saldo final segundo o banco.

**Ações**
- `aceitar` exige conta efetiva e grava `revisao(aceitar, efetiva, efetiva)`; ensina com origem `aceite`.
- `trocar` exige conta analítica do plano atual e grava `revisao(trocar, efetiva ou NULL, nova)`; ensina com origem `correcao`.
- `pendente` grava `revisao(pendente, efetiva ou NULL, NULL)` e não ensina.
- **Transação única:** `lock_client`, depois a revisão, depois o `learn` (que não faz commit), e só então o commit. Em qualquer erro há rollback e nada é gravado.
- **Ordem das checagens:** acesso ao cliente (P-09) → movimentação do cliente (404, mesmo corpo do cliente não encontrado, P-01) → corpo (422).
- **Aceitar várias** é tudo ou nada. Ids repetidos contam uma vez; qualquer id malformado, desconhecido ou de outro cliente → 404; depois, a primeira linha sem conta efetiva, na ordem do pedido → 422 com a data e o valor (`format_brl`). Lista vazia ou ausente → 422.
- **Mensagens 422:** "Escolha aceitar, trocar ou pendente."; "Escolha a conta para a troca."; "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."; "A conta 7777 não está no plano do cliente."; "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente."; "Escolha ao menos uma movimentação para aceitar."; competência inválida: "Informe a competência no formato MM/AAAA.".
- **Log:** nenhuma descrição de movimentação vai para log (R9).

**Limitação conhecida (plan REV-01, D1):** não há coluna de sequência em `revisao`. Duas revisões da mesma linha com o mesmo `revisada_em` ficam com ordem arbitrária. O `lock_client` serializa as revisões de um cliente, e o relógio real avança entre elas; nos testes, com relógio fixo, a segunda ação na mesma linha avança o relógio.

**Dependências:** `uploads` (`list_transactions`, `list_uploads`), `classification` (`current_suggestions`, `learn`), `registry` (`list_ledger_accounts`, `lock_client`, `find_client_bank_account`) e `core.money.format_brl`. Não lê `sugestao`, `movimentacao` nem `conta_contabil` direto (I-7).

## Resposta e pergunta aberta (REV-02, issue `contrato:` #188)

`get_board` usa `questions.service.answers_for` e `open_questions_for`, sempre com os ids das
linhas do cliente já autorizado. Cada `ReviewItem`/`ReviewItemResponse` traz `client_answer`
opcional (`kind`, `label`, `answered_at`) e `open_question_id` opcional. A resposta permanece
visível depois de o contador aceitar ou trocar; o id da pergunta só existe enquanto ela está
aberta e a linha está viva. `review_transaction` devolve o mesmo formato do quadro.

O contador pode cancelar uma pergunta aberta por `POST /clients/{client_id}/questions/{question_id}/cancel`:
204 sem corpo; 404 para pergunta fora do cliente; 409 para pergunta encerrada. A rota aplica
`AuthorizedClient` antes do serviço e usa erros RFC 9457. O cancelamento não revisa a linha nem
aprende regra: ela continua no quadro, sem `open_question_id`.

## Progresso mensal na carteira (ENV-06)

`ReviewProgress(reviewed, total)` (`contracts.py`) e
`review_progress(db, firm_id, client_id, month) -> ReviewProgress` (`service.py`) contam quantas
movimentações do mês já têm alguma linha em `revisao` (inclusive `pendente`), reutilizando
`uploads.list_transactions` e `reviewed_transaction_ids` sem repetir consulta a `revisao`. Ids
malformados retornam `ReviewProgress(0, 0)`. Só lê e não faz `commit`. Consumido por
`api/situation_routes.py`.
