# REV-02 — tarefas

- [ ] T1. Integrar versões corrigidas de PER-01 (#186) e WEB-06 (#184); verificar contratos e conflitos; abrir issue `contrato:` para `ReviewItem`/API.
- [ ] T2. Escrever testes de backend c1–c5 em `tests/review/test_review_client_answers.py`, inclusive os testes existentes da REV-01 sem edição.
- [ ] T3. Escrever teste c11 em `tests/questions/test_questions_cancel.py`: 204, persistência, linhas não vivas, leitura sem pergunta, repetição 409 e isolamento 404/403.
- [ ] T4. Escrever testes de tela c6 e c12 em `tests/web/test_web_review_client_answer.py`.
- [ ] T5. Escrever testes de tela c7–c10 em `tests/web/test_web_client_questions.py`, com API falsa e relógio controlado.
- [ ] T6. Confirmar testes falhando pelo motivo esperado; commitar apenas testes e registrar hash. A partir desse commit, não editar `tests/` na implementação.
- [ ] T7. Estender `review/contracts.py`, `review/service.py`, `api/review_routes.py` com resposta e pergunta aberta; preservar grupos da REV-01 e aceitação em lote.
- [ ] T8. Implementar `questions/cancel.py`, repositório próprio e `api/question_routes.py` com autorização, atualização atômica e erros RFC 9457.
- [ ] T9. Integrar `ClientQuestions` ao link público; grupos, opções, resposta, consulta durante classificação e estados de erro/vazio.
- [ ] T10. Mostrar resposta, selos e cancelamento no quadro do contador; recarregar após 204.
- [ ] T11. Atualizar `web/src/copy/`, documentação dos módulos e contrato; regerar OpenAPI e tipos da API.
- [ ] T12. Rodar `hx verify`, `hx feature verify REV-02`, `hx check-clean`; atualizar progress, commitar e abrir PR com tabela critério → teste.
