# Tasks — ACE-04

**Plano:** `planos/ACE-04/plan.md` · **Ficha:** `features/ACE-04.json`

## T1 · Testes antes do código

- Escrever os nove testes de `features/ACE-04.json` em `tests/access/test_reatribuicao.py`, usando somente escritórios, pessoas, clientes e CNPJs sintéticos.
- Manter as sessões de chefe e contadores abertas durante as trocas; verificar resposta HTTP e estado de `atribuicao`, inclusive uma única linha ativa e preservação do cadastro.
- Verificar 404 idêntico para cliente de outro escritório e inexistente, 403 do contador e 404 idêntico para destino inexistente e de outro escritório.
- Executar os testes antes da implementação e registrar o resultado esperado de rota ausente. Fazer commit só de testes e guardar o hash.

## T2 · Troca atômica

- Adicionar no `access.repository` a leitura/trava e o encerramento da atribuição ativa, sempre filtrando por escritório e cliente.
- Adicionar `reassign_client` em `access.service`, com a mesma ordem de autorização do `assign_client` e transação única.
- Se o destino já for o atual, devolver sem nova linha histórica, conforme o plano aprovado.

## T3 · API e contrato

- Expor `PUT /api/v1/clients/{client_id}/assignment` com modelos e erros existentes.
- Regenerar `docs/api/openapi.json` e `web/src/api/schema.d.ts`.
- Atualizar `docs/modulos/access.md` com a rota, a regra de autorização e a preservação do histórico.

## T4 · Verificação e entrega

- Confirmar `git diff <hash-dos-testes> -- tests/` vazio.
- Rodar `hx verify`, `hx feature verify ACE-04` e `hx check-clean`.
- Atualizar `progress/ACE-04.md`, fazer commit e abrir PR pela branch da feature.
