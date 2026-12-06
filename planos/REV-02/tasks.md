# REV-02 — tarefas

- [x] T1. Integrar versões corrigidas de PER-01 (#186) e WEB-06 (#184); verificar contratos e conflitos; abrir issue `contrato:` para `ReviewItem`/API.
- [x] T2. Escrever testes de backend c1–c5 em `tests/review/test_review_client_answers.py`, inclusive os testes existentes da REV-01 sem edição.
- [x] T3. Escrever teste c11 em `tests/questions/test_questions_cancel.py`: 204, persistência, linhas não vivas, leitura sem pergunta, repetição 409 e isolamento 404/403.
- [x] T4. Escrever testes de tela c6 e c12 em `tests/web/test_web_review_client_answer.py`.
- [x] T5. Escrever testes de tela c7–c10 em `tests/web/test_web_client_questions.py`, com API falsa e relógio controlado.
- [x] T6. Confirmar testes falhando pelo motivo esperado; commitar apenas testes e registrar hash. A partir desse commit, não editar `tests/` na implementação.
- [x] T7. Estender `review/contracts.py`, `review/service.py`, `api/review_routes.py` com resposta e pergunta aberta; preservar grupos da REV-01 e aceitação em lote.
- [x] T8. Implementar `questions/cancel.py`, repositório próprio e `api/question_routes.py` com autorização, atualização atômica e erros RFC 9457.
- [x] T9. Integrar `ClientQuestions` ao link público; grupos, opções, resposta, consulta durante classificação e estados de erro/vazio.
- [x] T10. Mostrar resposta, selos e cancelamento no quadro do contador; recarregar após 204.
- [x] T11. Atualizar `web/src/copy/`, documentação dos módulos e contrato; regerar OpenAPI e tipos da API.
- [ ] T12. Rodar `hx verify`, `hx feature verify REV-02`, `hx check-clean`; atualizar progress, commitar e abrir PR com tabela critério → teste.
