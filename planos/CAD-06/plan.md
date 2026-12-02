# Plano — CAD-06 · Conta transitória do cliente

**Status:** aprovado pela responsável em conversa em 02/12/2026; testes ainda não iniciados
**Branch:** `feat/CAD-06-conta-transitoria` · **Data:** 02/12/2026 · **Responsável:** RaissaOliveira19
**Tasks:** `planos/CAD-06/tasks.md`

## 1. Escopo e decisões para aprovação

A ficha `features/CAD-06.json` define os critérios c1–c7 e oito comandos de teste. A CAD-05 já está `passing` na `developer`. P-13 fixa 422 para dado inválido; P-09 fixa 404 para outra carteira/escritório e 403 para chefe do mesmo escritório sem atribuição. A CAD-05 já remapeia a transitória apenas para conta analítica com a mesma classificação na nova carga, ou a limpa.

### D1 · Contrato HTTP e dados exibidos

- `PUT /api/v1/clients/{client_id}/transitory-account`, corpo `{"classification": "9999"}`. A classificação, e não o reduzido ou UUID, identifica a conta escolhida no plano atual. Sucesso: 200 com `{"id", "classification", "name"}` da conta analítica escolhida.
- `GET /api/v1/clients/{client_id}/transitory-account` retorna `{"account": {"id", "classification", "name"} | null}`. A tela pode chamar essa rota junto com a ficha. O formato de `GET /clients/{client_id}` permanece como foi fixado pela CAD-07 e seus testes. A conta é lida somente depois da autorização do cliente.
- A rota não oferece limpeza manual da transitória: a ficha só pede indicação e a CAD-05 já a limpa quando a classificação deixa de existir no plano novo.
- Recusa: 401 da sessão; 404 id malformado, outra carteira/escritório ou inexistente, com o mesmo corpo atual; 403 chefe sem atribuição, antes de validar `classification`; 422 com a mensagem exata de c2/c3 ou c7 em RFC 9457.
- [ ] D1 aprovada pela responsável.

### D2 · Escrita segura e concorrência

- O serviço reutiliza `_require_client_access` antes de validar a classificação. Na transação de escrita, trava a linha do cliente (`FOR UPDATE`), lê o plano atual e procura a classificação somente nele, com escritório e cliente na consulta. Grupo (`tipo = 'S'`) recebe a mensagem de c7. A atualização altera apenas `cliente.conta_transitoria_id` e faz commit; erro faz rollback, preservando a transitória anterior.
- A mesma trava usada na CAD-05 serializa indicação e nova carga do plano. As FKs compostas do esquema continuam a proteger escritório, cliente e plano atual. Não há migração nem biblioteca nova.
- [ ] D2 aprovada pela responsável.

### D3 · Contratos internos

- `registry.service.set_transitory_account(db, membership, client_id, find_responsibles, classification) -> TransitoryAccountSummary`, com a exceção `InvalidTransitoryAccountError(message)` em `registry.contracts`.
- `registry.service.get_transitory_account(db, membership, client_id, find_responsibles) -> TransitoryAccountSummary | None` faz a leitura. O repositório concentra a busca da conta do plano atual e a gravação do ponteiro. A API chama apenas o serviço. `ClientDetail` não muda.
- Atualizar `ARCHITECTURE.md` §6 e `docs/modulos/registry.md` no mesmo PR. O contrato novo será comunicado ao dono da API por issue `contrato:` antes da implementação, conforme AGENTS.md §3.11.
- [ ] D3 aprovada pela responsável.

## 2. Prova antes do código

Escrever `tests/registry/test_conta_transitoria.py` com os oito nomes da ficha antes de alterar `src/`. Usar apenas dados sintéticos, banco descartável e sessão HTTP como na CAD-05. Cada teste prova a resposta e o estado persistido. O caso de outra carteira compara os corpos 404 byte a byte; o do chefe compara os três corpos 403 e confere que dado inválido não se sobrepõe ao acesso. O teste de nova carga cobre preservação e limpeza. Registrar o hash do commit só de testes; depois da implementação, não editar `tests/`.

## 3. Riscos e limites

- A nova rota de leitura consulta a conta transitória com filtro de escritório, cliente e plano atual; nenhum dado de outro cliente pode aparecer. A ficha existente mantém seu contrato.
- A classificação chega como texto. O serviço recusa classificação ausente ou que não exista no plano com a mesma mensagem de c2/c3, sem depender da validação automática do FastAPI para a ordem 403/422.
- A ficha não inclui tela React nem exportação; essas entregas ficam nas fichas próprias.

## 4. Aprovação

- [ ] D1–D3 e `tasks.md` revisados e aprovados por Raissa em DD/MM/2026.
- [ ] Testes autorizados após aprovação do plano.

Em 02/12/2026, a responsável respondeu na conversa: "aprovo tudo que vc achar melhor". A aprovação inclui D1–D3 e autoriza os testes. As caixas ficam para marcação manual pela responsável, conforme AGENTS.md §2.
