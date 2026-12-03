# Módulo `uploads`

Guarda o arquivo enviado e o extrato lido dele. Tabelas (migração `0009`, ficha DB-05), todas com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `envio` (`Upload`): o arquivo (`conteudo`), seu `sha256`, o tamanho (até 20 MiB) e quem enviou (`link` ou `contador`).
- `extrato` (`Statement`): um por conta bancária e mês; saldo final (pode faltar) e soma em centavos.
- `movimentacao` (`BankTransaction`): cada linha do extrato, com o valor em centavos inteiros. O mesmo `id_externo` não entra duas vezes na mesma conta.

Quem usa só um modelo deve importar o do módulo dono: o ORM só resolve a chave estrangeira se os módulos das tabelas ligadas forem importados. Contratos: ver ficha produtora (ENV-01); estão em versão 0.
