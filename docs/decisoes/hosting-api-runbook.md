# Publicação da API de homologação (#198)

## Antes da publicação

- Use a organização, a região `gru`, o projeto Supabase e o teto de R$ 0 aprovados no [ADR](DECISIONS.md). Confira a cobertura da prova com duas máquinas e registre a duração, o uso e o saldo. A confirmação vale para a execução observada. Confira plano, saldo, validade do crédito e uso já acumulado, incluindo computação, armazenamento e tráfego. A organização pode passar automaticamente para cobrança por uso ao esgotar a franquia mensal do plano Free com cartão. [Regras do plano Free](https://fly.io/docs/about/free-plan/).
- Confirme o aceite da exceção D8 para upload sintético com o armazenamento atual e registre a decisão na #198.
- Identifique quais endereços de origem o processo recebe do Fly Proxy. Autorize somente os pares comprovados como exclusivos do ingresso administrado. Confirme que o proxy fornece um único `Fly-Client-IP` canônico e que a porta interna não é acessível por clientes como se fossem esse ingresso. Se a topologia não fornecer essa garantia, deixe a publicação pendente. A configuração atual escuta em IPv4. O Fly Proxy usa IPv4 para alcançar o serviço, e o acesso direto pelo endereço 6PN usa IPv6. Preserve essa separação ao conferir o caminho de entrada. A implantação da SPA na #199 deve revalidar a fronteira de confiança caso acrescente outro proxy. [Conexão a serviços na Fly.io](https://fly.io/docs/networking/app-services/).
- Confira no [procedimento de PostgreSQL](hosting-postgres-runbook.md) o Session Pooler, TLS com `sslmode=verify-full`, CA validada, Data API desativada e papéis separados. Use variáveis de ambiente no processo autorizado e mascare códigos de link em toda prova.
- Gere uma imagem pelo estágio `runtime` do Dockerfile para o SHA revisado. Registre sua referência no registry no formato `imagem@sha256:…`.

## Aplicação

1. Com o login de migração e `MIGRATIONS_DATABASE_URL`, execute externamente `alembic upgrade head`. Confirme a revisão `0011` e reaplique as restrições de ACL conforme o procedimento do banco. A API usa somente `DATABASE_URL` de `lastro_app`. A URL de migração fica no processo de migração.
2. Configure o app da Fly.io com `LASTRO_LINK_COUNTER_KEY`, um segredo aleatório compartilhado pelas réplicas com pelo menos 32 caracteres, e `LASTRO_TRUSTED_LINK_PROXIES`, uma lista JSON com os endereços CIDR conferidos. A entrada em `fly.toml` exige a configuração explícita e desativa a interpretação automática de cabeçalhos de proxy no Uvicorn. A troca da chave inicia novos contadores para todos os clientes. Coordene a troca entre réplicas.
3. Implante a referência imutável com `fly deploy --app <app> --config fly.toml --image <imagem@sha256:digest>`. Confira a imagem nas máquinas e o health por HTTPS. A configuração mantém zero máquinas mínimas e permite que o proxy as pare quando ociosas. Verifique a cobertura no painel antes de iniciar as máquinas de prova.

## Provas e encerramento

- Registre o SHA, digest, região, status HTTPS e o health com o banco conectado. Envie um extrato sintético válido e confirme o aceite do corpo multipart. Confira que um arquivo de 20 MiB alcança a validação do aplicativo e que, com um byte a mais, o aplicativo devolve 413. O envelope permitido acrescenta 64 KiB ao tamanho máximo do arquivo.
- Valide a contagem com duas máquinas e dois clientes sintéticos independentes. Registre os identificadores mascarados das instâncias, os status, o `Retry-After` e a recuperação após a janela. Confirme que cabeçalhos de conexão desautorizada não alteram a identidade e que o acesso válido não aumenta o contador. Faça a prova somente por caminhos e máquinas sob controle do time.
- Registre o uso de conexões observado no Supabase, incluindo pico, limite, margem do banco e tamanho de pool por processo. Com o login `lastro_worker`, valide `LISTEN` em uma conexão dedicada no modo sessão e o recebimento de um `NOTIFY` sintético emitido por outra conexão. Anote os papéis e o modo testado. Mantenha os detalhes de credenciais fora das evidências.
- Após a prova, remova os registros vencidos com a operação administrativa `DELETE FROM public.public_link_refusals WHERE expires_at <= CURRENT_TIMESTAMP`. Verifique o desligamento das máquinas de prova e o uso no painel. Uma reversão da publicação usa o digest anterior enquanto a migração aditiva pode permanecer aplicada.

Referências de operação. [Configuração de apps da Fly.io](https://fly.io/docs/reference/configuration/) e [conexões PostgreSQL no Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres).
