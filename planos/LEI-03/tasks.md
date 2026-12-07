# LEI-03 — tarefas

- [x] T1. Confirmar a aprovação humana de `plan.md` e destas tarefas antes de escrever testes.
- [x] T2. Escrever os testes c1–c7 em `tests/parsing/test_parsing_santander_pdf.py` com PDF e gabarito sintéticos; cobrir o formato PJ, integridade e recusas.
- [x] T3. Escrever o teste c8 de envio pelo link para conta `033`, com fixture sintética e prova de persistência.
- [x] T4. Rodar os testes novos contra o stub; confirmar falhas esperadas; commitar só testes e registrar o hash. Não editar `tests/` depois desse commit na implementação.
- [x] T5. Implementar `src/lastro/parsing/santander_pdf.py`: cabeçalho, competência, resumo, seção da conta corrente, data herdada e complementos.
- [x] T6. Interpretar valores em centavos, documento opcional e conferir saldos, totais e ausência de linhas puladas; aplicar `PDF_UNKNOWN`/`PDF_INCOMPLETE` conforme o plano.
- [x] T7. Atualizar `docs/modulos/parsing.md` e registrar apenas a estrutura sintética em `docs/bancos/santander.md`.
- [ ] T8. Rodar testes de parsing e uploads, `hx verify`, `hx feature verify LEI-03` e `hx check-clean`; atualizar progress, commitar e abrir PR com tabela critério → teste.
