# PostgreSQL da homologação

Procedimento da [#197](https://github.com/LastroLabs/lastro-lancamentos/issues/197). Use o projeto Supabase Free em São Paulo aprovado na [#196](https://github.com/LastroLabs/lastro-lancamentos/issues/196) e dados sintéticos. Para as duas provas de migração, reserve alvos descartáveis e isolados. Confirme no painel o projeto, a região e a versão. Guarde o SHA usado e anote as revisões retornadas pelo Alembic.

## Credenciais e bootstrap

| Papel | Onde a credencial é usada |
|---|---|
| `postgres` | Terminal administrativo da homologação, para o bootstrap. |
| `lastro_owner` | Etapa externa de migração, em `MIGRATIONS_DATABASE_URL`. |
| `lastro_app` | Processo da API, em `DATABASE_URL`. |
| `lastro_worker` | Processo do worker. Inicialmente pode se conectar, com acesso a objetos de negócio reservado às operações da fila quando definidas. |

No painel, desative a Data API. Habilite a exigência de TLS no projeto descartável e confirme a mudança antes de conectar os processos. Use o Session Pooler do painel com `sslmode=verify-full`, a CA oficial e o nome DNS do pooler. No pool compartilhado, informe o login no formato `<papel>.<referencia-do-projeto>` e confirme o papel efetivo por `current_user`. A confirmação de TLS deve cobrir o cliente até o pooler e o pooler até o PostgreSQL. [Conexões do Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Exigência de TLS](https://supabase.com/docs/guides/platform/ssl-enforcement).

No terminal já configurado para o projeto descartável, use `PGHOST`, `PGPORT`, `PGDATABASE`, `PGSSLMODE` e `PGSSLROOTCERT` para os parâmetros de conexão. Selecione o login administrativo em `PGUSER` e use os prompts do `psql` ou o gerenciador de segredos da execução.

```powershell
psql -X -v ON_ERROR_STOP=1 --single-transaction `
  -f migrations/bootstrap/create_homologation_roles.sql `
  -f migrations/bootstrap/create_homologation_worker.sql
```

Na sessão administrativa interativa, use `\password lastro_owner`, `\password lastro_app` e `\password lastro_worker` para definir senhas distintas. Esse passo ocorre no terminal autorizado. O bootstrap pode ser reaplicado sem trocar senhas nem transferir a propriedade do banco. Se o administrador gerenciado recusar o comando, registre a operação rejeitada e revise o grant exigido antes de continuar.

## Migração fora do startup

Abra uma conexão como `lastro_owner` e aplique o script abaixo antes e depois do Alembic. Indique `lastro_owner` no login do pooler. O script restringe as permissões padrão desse papel e os objetos dele no esquema `public`.

```powershell
psql -X -v ON_ERROR_STOP=1 --single-transaction `
  -f migrations/bootstrap/restrict_homologation_privileges.sql
```

Injete apenas `MIGRATIONS_DATABASE_URL` para o Alembic, com o driver `postgresql+psycopg` e TLS verificado. Rode `python -m alembic heads` e anote a ponta. No alvo vazio, rode `python -m alembic upgrade head` e `python -m alembic current`. Em outro alvo vazio, aplique a revisão anterior, inclua um registro sintético como dono, migre para `head` e confirme que o registro permaneceu. Reaplique `upgrade head` e confira a revisão. Rode novamente o script de privilégios nos dois alvos. Registre `SHOW server_version`, `SELECT extname, extversion FROM pg_extension ORDER BY extname` e os resultados por alvo. Use a imagem de runtime com o comando normal da API em um processo separado do job de migração. O Compose de desenvolvimento continua com seu próprio bootstrap.

## Aceite da homologação

- A partir da origem prevista para a API, conecte com as credenciais próprias de API e worker. Confira `session_user`, `current_user`, `SHOW server_version`, `SELECT 1` e `SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()`. Com `psql`, confira também o TLS da sessão cliente em `\conninfo`. Registre resultados e região, com credenciais omitidas.
- Confira efetivamente as permissões dos três logins. Verifique a propriedade das tabelas, ausência de associação dos papéis de runtime a papéis elevados, ausência de `BYPASSRLS`, ausência de `CREATE` em `public` no runtime e ausência de leitura de `public.alembic_version` pela API. Verifique RLS habilitada e forçada nas tabelas por escritório. Para as funções `SECURITY DEFINER`, inspecione dono, `search_path`, retornos e `EXECUTE`. Faça a checagem para `anon`, `authenticated`, `service_role` e `lastro_worker` com `has_function_privilege`; use `has_table_privilege` e `has_any_column_privilege` para tabelas de negócio. Confirme no painel e com o cliente normal que REST, GraphQL e RPC da Data API não expõem objetos Lastro.
- Crie dois escritórios sintéticos com o fluxo de cadastro do Lastro. Com a credencial `lastro_app`, use uma única sessão para abrir transações sucessivas, conferir o PID do backend e aplicar `set_config('app.firm_id', ..., true)` com o identificador sintético de cada escritório. Valide leitura do próprio escritório, recusa de escrita cruzada, ausência de linhas sem contexto após commit e rollback e leitura do segundo escritório na mesma conexão. Use os casos da `tests/core/test_isolamento_banco.py` como referência.
- Pela API configurada com `lastro_app`, use dois contadores com carteiras distintas dentro de um escritório e uma conta no outro escritório. No projeto descartável, execute `python tools/hosting-api-proof.py` no contêiner `dev`, com `MIGRATIONS_DATABASE_URL`, `DATABASE_URL` e a CA montada no contêiner. Use URLs sem senha e com `sslmode=verify-full`. O script pede as duas senhas e usa as rotas da API para verificar login, listagem, acesso a cliente atribuído e recusa aos clientes da outra carteira e do outro escritório. Os registros criados pela prova são removidos ao final. A matriz vem de `tests/access/test_carteira.py` e `tests/api/test_api_client_access.py`.
- Registre as evidências na #197. A etapa de publicação da API por digest e configuração do proxy pertence à [#198](https://github.com/LastroLabs/lastro-lancamentos/issues/198).
