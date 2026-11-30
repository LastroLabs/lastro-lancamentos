# Tasks — ACE-03 · Mostrar a cada contador só os clientes da sua carteira

**Plan:** planos/ACE-03/plan.md · **Ficha:** features/ACE-03.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c8
- **Regra de negócio (em linguagem simples):** cada contador só enxerga os clientes que o chefe atribuiu a ele. O chefe enxerga a lista do escritório inteiro, com quem é o responsável de cada um, mas só abre um cliente se for o responsável. Ninguém descobre cliente de outro escritório, nem pelo endereço direto.
- **Critérios de aceite:**
  - [ ] `tests/access/test_carteira.py` com os 8 nomes citados em `verificacao`
  - [ ] Estado de c1: ESC-1 (chefe_1, contador_a, contador_b), EMP-1 → contador_a, EMP-2 → contador_b, EMP-3 sem responsável; ESC-2 (chefe_2, contador_x), EMP-9 → contador_x. c5 acrescenta contador_c; c8 acrescenta EMP-4 → chefe_1
  - [ ] Atribuição por `POST /api/v1/clients/{id}/assignment` do chefe (D3); escritórios, pessoas e clientes por SQL
  - [ ] c2, c4 e c7 comparam o corpo inteiro dos casos e procuram o nome dos clientes na resposta
  - [ ] c6 confere o conjunto de chaves de cada item (`{"id", "name", "cnpj", "responsible"}`) e do responsável (`{"id", "name", "username"}`)
  - [ ] Falham hoje só c6 e a parte da lista de c8 (falta `responsible`); os demais já passam pelo código da CAD-03
  - [ ] Só dados inventados; CNPJ com DV calculado no teste; senhas geradas na hora
- **Exemplos:** contador_a pede a lista → `[EMP-1]`; contador_a abre EMP-9 → 404 "Você não tem acesso a este cliente."; chefe_1 abre EMP-3 → 403 "Atribua este cliente a você para fazer isso."
- **Arquivos:** `tests/access/test_carteira.py`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/access/test_carteira.py -q` mostra só as falhas esperadas

## [ ] T2 · Responsável ativo com nome e usuário, por lote
- **Critérios da ficha:** c6, c8
- **Regra de negócio:** para cada cliente da lista, dizer quem é o responsável agora (atribuição aberta) com id do membro, nome e login; sem responsável, ou responsável inativo, fica vazio.
- **Critérios de aceite:**
  - [ ] `access.service.responsibles_of(db, firm_id, client_ids) -> dict[str, Responsible | None]`, uma chave por id pedido
  - [ ] Usa `responsible_member_ids` e `repository.list_people`; nenhuma leitura de `User` inteiro (ACE-03/A1)
  - [ ] Membro de outro escritório ou inativo → `None`
- **Arquivos:** `src/lastro/access/service.py`
- **Reaproveitar:** `responsible_member_ids`, `list_people`, `Responsible` · **Não criar:** consulta nova a `usuario`
- **Decisões relacionadas:** D2, pergunta 2
- **Pronto quando:** o teste de c6 chega à comparação dos campos (falha só pela rota)

## [ ] T3 · Item da lista com `responsible`
- **Critérios da ficha:** c6, c8 (lista)
- **Regra de negócio:** a lista mostra id, nome, CNPJ e responsável; nada de contas, plano, sócios, links ou extratos.
- **Critérios de aceite:**
  - [ ] `ClientListItem(id, name, cnpj, responsible: ResponsibleResponse | None)` em `api/routes.py`
  - [ ] `GET /api/v1/clients` usa o novo modelo para os dois papéis (pergunta 1); `POST` e `GET /clients/{id}` continuam com `ClientResponse` (D1)
  - [ ] Mesma ordem de hoje (por nome)
- **Arquivos:** `src/lastro/api/routes.py`
- **Reaproveitar:** `ResponsibleResponse`, `_membership`, `registry.list_clients` · **Não criar:** rota nova
- **Pronto quando:** `pytest tests/access/test_carteira.py tests/registry -q` passa

## [ ] T4 · Contrato da API e cliente do front
- **Critérios de aceite:**
  - [ ] `pnpm run gerar:api` (em `web/`) regenera `docs/api/openapi.json` e `web/src/api/schema.d.ts`; os dois entram no commit
  - [ ] Segunda execução não muda nada
- **Arquivos:** `docs/api/openapi.json`, `web/src/api/schema.d.ts`
- **Pronto quando:** `pytest tests/web/test_web_foundation.py -q` passa

## [ ] T5 · Documentação do módulo
- **Critérios de aceite:**
  - [ ] `docs/modulos/access.md`: seção "Carteira (ACE-03)" com a forma da lista e `responsibles_of` (contrato v0)
  - [ ] `docs/modulos/registry.md`: a linha "O campo do responsável na lista fica para a ACE-03" aponta para a seção nova
- **Arquivos:** `docs/modulos/access.md`, `docs/modulos/registry.md`
- **Pronto quando:** as duas páginas citam `responsible` e `responsibles_of`

## [ ] T6 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify ACE-03` grava `passing`
- **Pronto quando:** os três comandos do `hx` terminam com código 0
