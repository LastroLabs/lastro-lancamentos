# #198 — Tarefas e evidências

- [x] **Dependência #197.** PR #210 incorporado à `developer` e issue fechada como concluída no GitHub.
- [x] **T1 — Aprovação do plano.** Aceite humano registrado na conversa em 07/12/2026.
- [ ] **T2 — Testes antes da implementação.** Cobrir resolução de IP, cabeçalhos não confiáveis, IPs distintos, contagem concorrente no PostgreSQL, compartilhamento entre duas instâncias, separação dos papéis, expiração, `Retry-After`, persistência após recusa e regressão do ENV-01 nos tamanhos de fronteira. Rodar os testes e registrar o commit que contém apenas os testes.
- [ ] **T3 — Implementação local.** Fazer a migração nova, ligar as rotas públicas à mesma política de contagem e configurar a imagem da homologação. Conferir a separação entre startup e Alembic e registrar a atualização da ACE-05/R3. Preservar a árvore de testes do commit da T2.
- [ ] **T4 — Prova hospedada.** Conferir o orçamento, aplicar Alembic externamente, publicar por digest e coletar as evidências de HTTPS, health, upload, duas instâncias, duas origens, conexões e notificações. Registrar SHA, digest, revisão do banco e resultados sem dados reais ou segredos.
- [ ] **T5 — Revisão.** Rodar `hx verify` e `hx check-clean` pelo PowerShell. Conferir o diff dos testes a partir do commit da T2, atualizar o progresso e preparar o PR no template do projeto.

## Evidências de execução

- Commit só de testes: `7c7ebd9`. A coleta do pytest parou por falta de `argon2`.
- Implementação da API, migração `0011` e configuração Fly.io na branch da #198. A suíte e a prova hospedada seguem pendentes.
- Checagens e bloqueios registrados em [progresso](../../progress/198.md).
