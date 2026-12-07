# #198 — Publicar a FastAPI da homologação

**Status:** aprovado em 07/12/2026 na conversa da #198. **Base local:** `developer` em `a32eeecaa880b95edc6621eaddfc6960f8a59800`, com o PR #210. A #197 foi fechada como concluída no GitHub. A #198 segue o escopo da issue e ainda não tem ficha própria no harness.

## Contexto

A homologação usa dados sintéticos, Fly.io em São Paulo (`gru`) e Supabase PostgreSQL 17.12 com Session Pooler e TLS verificado. A ADR da #196 limita a despesa a R$ 0. A #197 separou os papéis de migração, API e worker. A publicação da SPA e a topologia de acesso pelo navegador ficam na #199. O plano atende ao limite de tentativas da ACE-05/R3, à recepção do ENV-01 e ao fluxo de integração do INT-01. Referências: [#198](https://github.com/LastroLabs/lastro-lancamentos/issues/198), [ADR](../../docs/decisoes/DECISIONS.md), [procedimento do banco](../../docs/decisoes/hosting-postgres-runbook.md).

## Alterações propostas

1. **Publicação.** Aproveitar a imagem da API e fixar o digest no deploy. Configurar HTTPS, verificação de `/api/v1/health` e segredos da homologação em escopo separado. Rodar Alembic como etapa externa com `lastro_owner` e manter a API com `lastro_app`. Provar o envio multipart pelo host da API com `LASTRO_ENVIO_MB=20`. O código atual reserva 64 KiB para o envelope. Validar o arquivo de 20 MiB e a resposta 413 ao exceder o limite, inclusive quando o total ainda cabe no envelope.
2. **Identificação do IP.** Provar no ambiente Fly.io qual ingresso pode ser autenticado como proxy autorizado e se ele sobrescreve `Fly-Client-IP`. Usar apenas um endereço válido e canônico vindo desse ingresso. Ignorar cabeçalhos encaminhados de conexões não confiáveis e desabilitar a reescrita automática do endereço pelo Uvicorn no perfil hospedado até que a cadeia de confiança seja explícita. Sem um ingresso autorizado comprovado, registrar o bloqueio da publicação. A [documentação do Fly Proxy](https://fly.io/docs/networking/request-headers/) é a referência para o comportamento a verificar.
3. **Contagem compartilhada.** Unificar a checagem das rotas públicas que resolvem o link, incluindo abertura, contas, upload e perguntas. Propor uma migração nova para registrar recusas atomicamente no PostgreSQL, com chave derivada do IP canônico por HMAC e segredo compartilhado entre réplicas, expiração e remoção de registros vencidos. Preservar o padrão de 20 recusas em 15 minutos desde a primeira recusa, sem contar aberturas válidas. No bloqueio, devolver 429 com `Retry-After` antes de consultar o link. Garantir que uma recusa seja gravada mesmo quando a transação da rota for revertida. Revalidar o `check` da ACE-05, manter o comportamento local atual e atualizar a ACE-05/R3 com o comportamento hospedado. Conceder à API somente os privilégios exigidos para o contador. Manter os códigos de link e os IPs fora das evidências, dos logs de prova e dos artefatos.
4. **Conexões e notificações.** Medir o pico de conexões com as instâncias da API e registrar o tamanho dos pools, a margem do provedor e a identidade de cada papel. Usar inicialmente o modo sessão já ensaiado, com `verify-full`. Validar `LISTEN`/`NOTIFY` em uma conexão dedicada como `lastro_worker`, separada do pool da API, por uma prova sintética. A árvore atual do worker contém apenas o pacote inicial. Registrar o resultado da conexão sem declarar que existe um consumidor operacional. Se o modo transação entrar em avaliação, testar explicitamente a configuração e o comportamento dos prepared statements do psycopg. Referências: [conexões no Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres), [prepared statements](https://supabase.com/kb/troubleshooting/disabling-prepared-statements-qL8lEL).

## Decisões propostas para aceite

| Tema | Proposta |
|---|---|
| Contador hospedado indisponível | Retornar 503 no formato `application/problem+json` para as rotas públicas que dependem da contagem. Liberar novamente quando o PostgreSQL estiver acessível. Preservar a política local da ACE-05. |
| Expiração e limpeza | A janela vale por 15 minutos a partir da primeira recusa. Uma janela expirada deixa de bloquear imediatamente. Apagar entradas vencidas em lotes limitados durante o uso e prever uma limpeza registrada ao encerrar o ambiente para retirar entradas restantes após períodos de inatividade. |

## Aceite

| Critério | Evidência esperada |
|---|---|
| Publicação e orçamento | SHA, digest em execução, HTTPS, health com banco conectado, migração externa registrada e verificação do painel da Fly.io dentro do teto aprovado. |
| Upload | Extrato sintético aceito pela URL publicada, arquivo de 20 MiB chegando à aplicação e 413 para um arquivo acima do limite. |
| Proxy e limite | Dois clientes de origens distintas, duas instâncias comprovadas e cabeçalho não confiável ignorado. Contagem combinada entre instâncias, recusas concorrentes sem perda, 429 com `Retry-After`, retomada após expiração e acesso válido sem incrementar o contador. |
| Banco | Pool e conexões medidos, modo selecionado registrado, notificações comprovadas com a conexão do worker e papéis sem elevação de privilégios. |

## Aprovação

O responsável aprovou o plano e as decisões na conversa da #198, antes da escrita dos testes. Antes da publicação, confirmar no painel da Fly.io que há cobertura para a prova com duas instâncias dentro do teto de R$ 0. [Condições do plano Free da Fly.io](https://fly.io/docs/about/free-plan/).
