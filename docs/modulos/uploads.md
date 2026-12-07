# Módulo `uploads`

Guarda o arquivo enviado e o extrato lido dele. Tabelas (migração `0009`, ficha DB-05), todas com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `envio` (`Upload`): o arquivo (`conteudo`), seu `sha256`, o tamanho (até 20 MiB) e quem enviou (`link` ou `contador`).
- `extrato` (`Statement`): um por conta bancária e mês; saldo final (pode faltar) e soma em centavos.
- `movimentacao` (`BankTransaction`): cada linha do extrato, com o valor em centavos inteiros. O mesmo `id_externo` não entra duas vezes na mesma conta.

Quem usa só um modelo deve importar o do módulo dono: o ORM só resolve a chave estrangeira se os módulos das tabelas ligadas forem importados. Contratos: ver ficha produtora (ENV-01); estão em versão 0.

## Recebimento pelo link (ENV-01)

`receive_statement(db, scope, bank_account_id, filename, data, now)` recebe um `UploadScope`
confiável, criado pela API a partir de `access.resolve_client_link`. A checagem segue a ordem:
tamanho (`LASTRO_ENVIO_MB`, 1 a 20 MiB), conta do cliente em uso no mês, leitura OFX, banco
quando identificado, mês de todas as movimentações, SHA-256 repetido na conta, extrato já
recebido na conta e mês, e FITIDs repetidos na conta. Cada FITID fica só na primeira ocorrência.
Se não restar movimentação nova, a recusa é `duplicate_file`. O arquivo, extrato e movimentos
entram na mesma transação; falha de inserção faz rollback. O saldo final do OFX é armazenado
como informação, sem conferência nesta ficha.

`StatementRefusedError(kind, message)` contém o motivo e um texto próprio para o cliente.
A API mapeia `too_large` para 413, `duplicate_file` e `already_received` para 409, e as
demais recusas para 422, sempre em `application/problem+json` com título "Arquivo não aceito".
Arquivo repetido informa o horário da primeira recepção em Brasília; mês ou banco errado
orientam a escolher ou exportar de novo. Recusa não cria registros nem invalida o link.

`list_transactions(db, firm_id, client_id, *, statement_id=None, month=None)` devolve
`StoredTransaction` em ordem do arquivo; a descrição não entra no `repr`.
`list_uploads(db, firm_id, client_id, month)` devolve `UploadSummary` com origem, apelido,
contagem e estado. `set_classification_state(db, firm_id, client_id, statement_id, state,
ai_enabled)` aceita `aguardando`, `concluida` ou `falhou`.

As rotas públicas são `GET /api/v1/publico/{code}/bank-accounts` e
`POST /api/v1/publico/{code}/statements` (multipart com `bank_account_id` e `file`). O link
é validado antes da leitura do corpo, e o limitador da ACE-05 conta só links recusados. A
resposta de sucesso traz mensagem, quantidade e `warnings` (lista, vazia sem aviso), sem
IDs internos. `api.statement_flow` contém o gancho de classificação para a INT-01.

Período (ENV-05): linha de outro mês recusa o arquivo, citando o mês mais comum entre as
linhas de fora e o período exato a exportar ("Exporte de 01/10/2026 a 31/10/2026."). Depois
dessa recusa, só o período declarado no OFX (`DTSTART`/`DTEND`), nunca as datas das linhas,
gera no máximo um aviso de cobertura, sem recusar. Início depois do dia 1 ou fim antes do
último dia aponta os dias que faltam; as duas lacunas juntas saem numa frase só. Período que
passa do mês avisa "mas o envio é para MM/AAAA" e, sem lacuna, indica o período certo. Lado
não declarado conta como coberto; sem `DTSTART` nem `DTEND`, não há aviso. Os avisos vão em
`warnings`, na ordem banco ausente, cobertura e FITIDs repetidos, e não são gravados.

Limites da demo: um OFX por envio; PDF e vários arquivos ficam para depois (RF-ENV-02).
Não há conferência de saldo (RF-AVI-01). FITID repetido não duplica a movimentação, mas
linhas idênticas sem FITID ainda não geram aviso ao contador (RF-LEI-05). Ver `planos/ENV-01/plan.md` §5.

## Período declarado no resumo (ENV-06)

`UploadSummary` (`contracts.py`) expõe `start_date: date | None = None` e
`end_date: date | None = None`, preenchidos por `list_uploads` a partir de `extrato.inicio` e
`extrato.fim` (já gravados na recepção, sem migração nova — D-O). A rota de situação mensal
(`api/situation_routes.py`) marca `coverage_partial = True` quando algum extrato do mês tem
`start_date > dia 1` ou `end_date < último dia`.
