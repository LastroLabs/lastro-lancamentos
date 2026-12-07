# #197 — PostgreSQL e migrações da homologação

**Status:** aceite do responsável registrado em 07/12/2026. A aprovação independente anterior aos testes segue pendente de confirmação. **Base conferida após o pull:** `origin/developer` em `f1f21fa`. **Branch:** `feat/197-postgres-homologacao`.

## Contexto

A coordenação aprovou PostgreSQL 17.12 no Supabase Free em São Paulo (`sa-east-1`) para homologação sintética, com teto de R$ 0. PostgreSQL 18 segue como versão oficial e de CI. A [#196](https://github.com/LastroLabs/lastro-lancamentos/issues/196#issuecomment-7483938161) comprovou migrações até `0010` com SQL do Alembic, RLS com papéis temporários e TLS do Fly.io (`gru`) até o pooler. A [#197](https://github.com/LastroLabs/lastro-lancamentos/issues/197) precisa comprovar o fluxo com logins próprios e autorização pela API. O plano usa o bootstrap existente na `developer`. O relatório da #196 serve de referência, sem dependência dos arquivos do seu PR.

## Alterações propostas

1. Adaptar `migrations/bootstrap/` ao PostgreSQL gerenciado. O bootstrap atual pressupõe um banco que pode ser transferido ao dono da aplicação. No Supabase, verificar os privilégios disponíveis e autorizar `lastro_owner` a gerir apenas os objetos Lastro necessários às migrações. Preservar o bootstrap local do Compose e evitar alterações em objetos gerenciados pelo provedor. Garantir reaplicação segura e manter senhas nos processos autorizados, fora de arquivos versionados, argumentos e logs.
2. Usar três logins separados. `lastro_owner` executa o Alembic. `lastro_app` atende a API com as permissões da aplicação e da NUC-03. Proposta para `lastro_worker`: login separado, sem herdar o papel da API, com permissões apenas para o trabalho previsto e verificável nesta entrega. O worker no código consultado contém só o pacote inicial. Se continuar assim na base atualizada, provisionar o login com conexão e sem acesso às tabelas e funções de negócio. As permissões de execução da fila ficam para quando houver operações definidas. Comprovar que os dois papéis de runtime não possuem nem assumem um papel dono, privilegiado ou com `BYPASSRLS`.
3. Documentar e executar o Alembic como etapa externa, com `MIGRATIONS_DATABASE_URL` disponível só para ela. Validar instalação limpa, upgrade da revisão anterior à ponta confirmada pelo Alembic, preservação de registro sintético e reaplicação. Usar ambientes descartáveis isolados para as duas provas. Verificar extensões e a revisão realmente aplicada. A publicação da API e as mudanças no proxy ficam na [#198](https://github.com/LastroLabs/lastro-lancamentos/issues/198).
4. Usar o Session Pooler já ensaiado, com `sslmode=verify-full` e CA do provedor. Confirmar identidade da sessão e consulta autenticada a partir do ambiente previsto para a API, dentro do teto aprovado. Verificar TLS nas duas pontas do pooler e testar o login do worker com os privilégios efetivamente atribuídos.
5. Propor Data API desativada na homologação, já que a aplicação acessa o Postgres por conexão de servidor. Verificar exposição por REST, GraphQL e RPC, ACLs reais e privilégios padrão sobre objetos Lastro. Para `SECURITY DEFINER`, conferir dono, `search_path`, retorno mínimo e `EXECUTE` concedido só aos papéis que precisam da função. Preservar a resolução de login, sessão, convite e link prevista na NUC-03. Referências: [Supabase Data API](https://supabase.com/docs/guides/database/secure-data), [TLS do Supabase](https://supabase.com/docs/guides/platform/ssl-enforcement) e [funções do PostgreSQL 17](https://www.postgresql.org/docs/17/sql-createfunction.html).

## Aceite

| Critério | Evidência esperada |
|---|---|
| Migrações | SHA atualizado, versão, extensões, revisão inicial e final, instalação limpa, upgrade, preservação de registro sintético e reaplicação sem nova migração. |
| Papéis e exposição | Conexões autenticadas com identidades distintas, privilégios efetivos, TLS, funções restritas e objetos Lastro inacessíveis pela Data API. |
| RLS entre escritórios | Com o login de runtime, acessar o próprio escritório, negar leitura e escrita cruzadas e verificar que uma transação sem escritório não herda o anterior. Reusar a mesma conexão física após commit e rollback e alternar os dois escritórios. |
| Autorização por carteira | Dois escritórios com dados sintéticos e duas carteiras distintas, incluindo dois contadores no mesmo escritório para provar a autorização por carteira. Pela API, verificar acesso ao cliente atribuído, recusa ao cliente de outro contador e recusa ao de outro escritório, com os status previstos no contrato existente. |

## Aprovação

O plano registra o aceite do responsável em 07/12/2026 para manter a Data API desativada na homologação e o login inicial do worker sem acesso às tabelas e funções de negócio. A revisão do [PR #210](https://github.com/LastroLabs/lastro-lancamentos/pull/210#issuecomment-7487923063) recomenda o aceite com 10/12. A confirmação de aprovação independente antes dos testes e da implementação ainda precisa ser registrada.
