# Plano — ACE-04 · Revogar acesso ao reatribuir cliente

**Estado:** aprovado pelo usuário em 02/12/2026
**Branch:** `feat/ACE-04-revogar-acesso-do-contador-anterior`  
**Responsável:** RaissaOliveira19 · **Data:** 02/12/2026  
**Tasks:** `planos/ACE-04/tasks.md`

## Objetivo e prova

O chefe troca o responsável de um cliente do próprio escritório. A atribuição anterior é encerrada e a nova é criada na mesma transação. As sessões já abertas passam a refletir a troca nas próximas requisições. A ficha `features/ACE-04.json` fixa nove critérios e nove comandos de teste, que serão implementados antes do código.

## Decisões para aprovação humana

1. **Rota:** `PUT /api/v1/clients/{client_id}/assignment`, com o mesmo corpo `{"member_id": "..."}` e a mesma resposta `{"responsible": {"id", "name", "username"}}` usados no `POST` da ACE-02. `POST` continua exclusivo da primeira atribuição.
2. **Mesmo responsável:** o `PUT` devolve o responsável atual sem criar outra linha histórica. O requisito não define esse caso; esta é a proposta para tornar a repetição segura.
3. **Cliente sem atribuição:** usar o `POST` existente; o `PUT` exige atribuição ativa e retorna 409 com orientação para fazer a primeira atribuição. O usuário delegou esta escolha em 02/12/2026; o caso não integra os nove critérios da ficha.

## Implementação proposta

- `access.service.reassign_client`: valida cliente/escritório antes do papel, depois o membro de destino; usa `Action.MANAGE_ASSIGNMENT` e as exceções existentes. O serviço não lê tabela de outro módulo.
- `access.repository`: trava a atribuição ativa, encerra seu `fim` e insere a nova com o mesmo instante do banco. Faz a mudança em uma transação, preserva o histórico e mantém uma só atribuição aberta. A consulta sempre filtra `escritorio_id` e `cliente_id`.
- `api/routes.py`: rota fina que chama o serviço e obtém o responsável atualizado pelo serviço da ACE-02. Reutiliza os modelos e handlers existentes.
- Regenerar `docs/api/openapi.json` e `web/src/api/schema.d.ts`; registrar o contrato e a armadilha em `docs/modulos/access.md`.

## Ordem

1. Aprovação humana deste plano.
2. Criar `tests/access/test_reatribuicao.py` com os nove testes nomeados na ficha e testes de regressão necessários; executar antes do código e registrar o commit só de testes.
3. Implementar repositório, serviço e rota, sem alterar `tests/`.
4. Regenerar o contrato da API e atualizar a documentação.
5. Rodar `hx verify`, `hx feature verify ACE-04`, `hx check-clean`; atualizar `progress/ACE-04.md` e abrir PR pelo template.

## Riscos e limites

- A autorização precisa ser conferida com o escritório da sessão. O 404 de cliente alheio e o 404 de cliente inexistente devem ter corpo idêntico.
- A troca deve terminar o vínculo anterior antes de abrir o novo, para respeitar o índice único de atribuição ativa, e fazer `commit` apenas ao concluir ambas as operações.
- A lista e o detalhe do cliente já consultam a atribuição no banco a cada requisição (ACE-03 e CAD-03); os testes provarão a revogação sem novo login.
- O RF-AUT-05, que pede a consulta do histórico, é outra feature; este plano conserva as linhas históricas sem criar rota de histórico.

## Aprovação

- [x] Responsável humano aprovou as decisões 1 e 2 e a ordem de implementação em 02/12/2026.
- [x] Usuário delegou a decisão do `PUT` sem atribuição em 02/12/2026; definido 409.
