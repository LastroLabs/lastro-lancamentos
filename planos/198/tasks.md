# #198 — Tarefas e evidências

- [x] **Dependência #197.** PR #210 incorporado à `developer` e issue fechada como concluída no GitHub.
- [x] **T1 — Aprovação do plano.** Aceite humano registrado na conversa em 07/12/2026.
- [x] **T2 — Testes antes da implementação.** Cobrir resolução de IP, cabeçalhos não confiáveis, IPs distintos, contagem concorrente no PostgreSQL, compartilhamento entre duas instâncias, separação dos papéis, expiração, `Retry-After`, persistência após recusa e regressão do ENV-01 nos tamanhos de fronteira. Rodar os testes e registrar o commit que contém apenas os testes.
- [x] **T3 — Implementação local.** Fazer a migração nova, ligar as rotas públicas à mesma política de contagem e configurar a imagem da homologação. Conferir a separação entre startup e Alembic e registrar a atualização da ACE-05/R3. Preservar os testes específicos do commit da T2.
- [ ] **T4 - Prova hospedada parcial em relação ao plano original.** A API publicada por digest respondeu ao health por HTTPS após a migração externa para `0011`. Uma origem demonstrou o limite em duas réplicas e um OFX sintético chegou à revisão pelo preview da #199. A #201 ficou com conexões e notificações do worker. A #202 ficou com a fronteira de upload, HTTP 413, segunda origem e ingresso no caminho final.
- [ ] **T5 - Revisão do PR aberto.** O revisor informou `hx verify` e `hx check-clean` com verificação de nomes e zero achados em `78760af`. Falta repetir as verificações no commit revisado e vincular a issue de contrato no PR.

## Evidências de execução

- Commits só de testes: `7c7ebd9` na implementação inicial e `4405319` na rodada de ajustes. `6ffa6fa` fixou o preparo dos testes históricos em `0010`. A rodada de ajustes exige o head exato `0011` e preserva a verificação da revisão preparada `0010`.
- Implementação da API, migração `0011` e configuração Fly.io na branch da #198. A suíte completa passou no PowerShell do responsável com 952 testes aprovados. A prova hospedada cobre o escopo reduzido da issue. As validações adicionais estão na T4.
- Checagens e bloqueios registrados em [progresso](../../progress/198.md).
