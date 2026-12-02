# Tarefas — CAD-06

## T1 · Aprovar o plano

- [ ] Responsável decide D1–D3, ajusta o plano se necessário e marca a aprovação humana.
- [ ] Registrar a decisão do contrato novo e avisar o dono da API pela issue `contrato:`.

## T2 · Testes antes do código

- [ ] Escrever os oito testes nomeados em `features/CAD-06.json`, cobrindo c1–c7 via HTTP e estado persistido.
- [ ] Rodar os testes contra a implementação atual, registrar falhas esperadas e fazer commit só de testes.

## T3 · Implementação

- [ ] Criar contratos da transitória e ampliar `ClientDetail` em `registry/contracts.py`.
- [ ] Implementar busca e atualização no `registry/repository.py`, com filtro de escritório/cliente/plano e trava do cliente.
- [ ] Implementar serviço de indicação e incluir a transitória na consulta da ficha em `registry/service.py`.
- [ ] Adicionar rota `PUT` e campo de resposta da ficha em `api/routes.py`, com erros RFC 9457.
- [ ] Atualizar `docs/modulos/registry.md` e `ARCHITECTURE.md`.

## T4 · Verificação e entrega

- [ ] Rodar `./tools/hx verify` e `./tools/hx feature verify CAD-06`; registrar o que realmente passou.
- [ ] Rodar `./tools/hx check-clean`, atualizar `progress/CAD-06.md`, revisar o diff e abrir PR para `developer` com o template de `.github/`.
