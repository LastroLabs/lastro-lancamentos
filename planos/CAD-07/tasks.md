# Tasks — CAD-07 · Cadastrar os sócios do cliente e mostrá-los na ficha

**Plan:** planos/CAD-07/plan.md · **Ficha:** features/CAD-07.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

> Nota: T1 só começa depois da resposta humana às perguntas do `plan.md` (em especial a pergunta 1, BLOQUEANTE). Os caminhos e campos abaixo seguem o padrão sugerido; ajuste antes de T1 se a decisão humana diferir.

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1, c2, c3, c4, c5
- **Regra de negócio (em linguagem simples):** o contador (ou chefe atribuído) cadastra os sócios de um cliente pelo nome para que apareçam na ficha do cliente; nome vazio ou só espaços é recusado com 422; cliente sem sócios retorna lista vazia; outra carteira ou outro escritório recebe 404 idêntico ao de cliente inexistente sem vazar nomes; chefe do mesmo escritório sem atribuição recebe 403 antes de qualquer validação do corpo.
- **Critérios de aceite:**
  - [ ] Existem os 5 testes exatos citados em `verificacao` de `features/CAD-07.json`: `test_contador_cadastra_socios_que_aparecem_na_ficha`, `test_socio_sem_nome_recusado`, `test_cliente_sem_socios_lista_vazia`, `test_socios_negados_a_outra_carteira_e_escritorio` e `test_socios_chefe_nao_atribuido_403_e_atribuido_cadastra`
  - [ ] c1 verifica `POST /api/v1/clients/{id}/partners` (201), `GET /api/v1/clients/{id}/partners` e `GET /api/v1/clients/{id}` listando os 2 sócios, além da persistência em `socio` (`nome` e `nome_normalizado`)
  - [ ] c2 verifica `""` e `"   "` → 422 RFC 9457 (`"Informe o nome do sócio."`), lista inalterada
  - [ ] c4 compara byte a byte o corpo 404 nos 5 casos (incluindo cliente inexistente) e garante ausência dos nomes dos sócios
  - [ ] c5 compara o corpo 403 nos 3 casos (incluindo nome vazio → 403, não 422) e verifica cadastro e leitura em EMP-4 atribuída a `chefe_1`
  - [ ] Testes adicionais (fora de `verificacao`) cobrem: pedido sem sessão → 401 (`"Entre para continuar."`); nome com espaços nas pontas aparado e limite de 255 caracteres → 422; `client_id` malformado → 404 idêntico; `GET /api/v1/clients` sem o campo `partners`
  - [ ] Todos os testes novos falham hoje pelo comportamento ausente; nenhum dado real e nenhum literal de CNPJ com DV válido
- **Exemplos:** `POST /api/v1/clients/{emp1}/partners {"name": "SOCIO TESTE A"}` → 201 `{"id": "<uuid>", "name": "SOCIO TESTE A"}`; `{"name": "   "}` → 422 `"Informe o nome do sócio."`; `contador_b` em EMP-1 → 404 `"Você não tem acesso a este cliente."`; `chefe_1` não atribuído com `{"name": ""}` → 403 `"Atribua este cliente a você para fazer isso."`
- **Arquivos:** `tests/registry/test_socios.py`
- **Reaproveitar:** `migrated_database` (`tests/registry/conftest.py`), padrão de fixtures e CNPJ sintético de `tests/registry/test_cliente.py` · **Não criar:** alterações em `tests/registry/test_cliente.py` ou `conftest.py`
- **Fora do escopo:** código de produção
- **Decisões relacionadas:** D6 e perguntas 1–3 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_socios.py -q` mostra só as falhas esperadas de rotas/campos ausentes

## [ ] T2 · Contratos e repositório de sócios no `registry`
- **Critérios da ficha:** c1, c3
- **Regra de negócio (em linguagem simples):** o módulo de cadastro precisa gravar e consultar os sócios ativos de um cliente sempre restritos ao escritório da sessão e ao cliente informado, devolvendo contratos imutáveis sem expor o identificador do escritório.
- **Critérios de aceite:**
  - [ ] `PartnerSummary(partner_id, name)` e `ClientDetail(client_id, name, cnpj, partners)` criados em `registry/contracts.py` como dataclasses congeladas com slots, mantendo `ClientSummary` intacto
  - [ ] `PartnerRow`, `insert_partner(db, firm_id, client_id, name, normalized_name)` e `list_partners(db, firm_id, client_id)` criados em `registry/repository.py`
  - [ ] Toda consulta em `socio` filtra por `Partner.escritorio_id == firm_id` e `Partner.cliente_id == client_id`; leitura filtra `Partner.ativo.is_(True)` e ordena por `(Partner.nome, Partner.id)`
  - [ ] Nenhuma função de repositório faz `commit()`
- **Exemplos:** inserir `"SOCIO TESTE B"` e `"SOCIO TESTE A"` em EMP-1 → `list_partners` devolve `[SOCIO TESTE A, SOCIO TESTE B]`; cliente sem sócios → `[]`; busca com outro `firm_id` → `[]`
- **Arquivos:** `src/lastro/registry/contracts.py`, `src/lastro/registry/repository.py`
- **Reaproveitar:** modelo `Partner` (`src/lastro/registry/models.py`) e estilo de `ClientRow`/`insert_client`/`list_clients` · **Não criar:** migração, consulta fora de `repository.py`, campo `escritorio_id` nos contratos
- **Fora do escopo:** rotas HTTP, regras de permissão
- **Decisões relacionadas:** D1, D3, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev ruff check src/lastro/registry/contracts.py src/lastro/registry/repository.py && docker compose run --rm dev pytest tests/registry/test_cliente.py -q` passa

## [ ] T3 · Regras de sócios e ficha do cliente em `registry/service.py`
- **Critérios da ficha:** c1, c2, c3, c4, c5
- **Regra de negócio (em linguagem simples):** só o responsável ativo do cliente (contador ou chefe atribuído) pode ler ou cadastrar sócios; o sistema checa essa permissão antes de validar o nome, recusa nome vazio ou longo demais sem gravar nada e normaliza o nome para buscas futuras.
- **Critérios de aceite:**
  - [ ] Helper privado `_require_client_access` valida `UUID(client_id)`, busca o cliente no escritório da sessão, consulta `find_responsibles` e aplica `decide_access(membership, Action.ACCESS, scope)`, levantando `ClientNotAssignedError` (chefe sem atribuição) ou `ClientNotFoundError` (demais recusas)
  - [ ] `register_partner(db, membership, client_id, name, find_responsibles) -> PartnerSummary` executa `_require_client_access` **antes** de validar `name`
  - [ ] Validação de nome: `strip()`; vazio → `InvalidClientDataError("Informe o nome do sócio.")`; acima de 255 caracteres → `InvalidClientDataError("O nome do sócio deve ter no máximo 255 caracteres.")`
  - [ ] `nome_normalizado` gravado em maiúsculas sem acentos (NFKD) e com espaços internos reduzidos a um; `commit()` só no sucesso e `rollback()` em falha
  - [ ] `list_partners(db, membership, client_id, find_responsibles) -> list[PartnerSummary]` exige acesso e devolve lista vazia quando não há sócios
  - [ ] `get_client` passa a devolver `ClientDetail` com os sócios do cliente; `list_clients` e `register_client` continuam devolvendo `ClientSummary`
- **Exemplos:** `name="  Sócio  Teste A  "` → salvo `nome="Sócio  Teste A"` e `nome_normalizado="SOCIO TESTE A"`; `chefe_1` não atribuído com `name=""` → `ClientNotAssignedError` (não `InvalidClientDataError`)
- **Arquivos:** `src/lastro/registry/service.py`
- **Reaproveitar:** `decide_access`, `FindResponsibles`, `ClientNotFoundError`, `ClientNotAssignedError`, `InvalidClientDataError` · **Não criar:** import de `lastro.access` ou `lastro.ai`, exceções duplicadas
- **Fora do escopo:** edição/remoção de sócios, duplicidade de nome, camada HTTP
- **Decisões relacionadas:** D1, D2, D3, D4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev ruff check src/lastro/registry/service.py && docker compose run --rm dev pytest tests/registry/test_cliente.py -q` passa

## [ ] T4 · Rotas HTTP de sócios e ficha do cliente em `api/routes.py`
- **Critérios da ficha:** c1, c2, c3, c4, c5
- **Regra de negócio (em linguagem simples):** expor cadastro e leitura de sócios do cliente e mostrar os sócios ao abrir a ficha do cliente, mantendo todos os erros em RFC 9457 (`application/problem+json`) e sem expor sócios na listagem geral de clientes.
- **Critérios de aceite:**
  - [ ] Modelos `PartnerRequest(name: str)` (sem `min_length`), `PartnerResponse(id: str, name: str)` e `ClientDetailResponse(ClientResponse)` com `partners: list[PartnerResponse]` criados em `api/routes.py`
  - [ ] `POST /api/v1/clients/{client_id}/partners` → 201 com `PartnerResponse`; `GET /api/v1/clients/{client_id}/partners` → 200 com `list[PartnerResponse]`
  - [ ] `GET /api/v1/clients/{client_id}` → 200 com `ClientDetailResponse`; `POST /api/v1/clients` e `GET /api/v1/clients` seguem usando `ClientResponse`
  - [ ] Todas as rotas exigem `require_signed_in_member` (401 sem sessão) e passam `access.responsible_member_ids` ao `registry`
  - [ ] Recusas 401, 403, 404 e 422 saem pelos `EXCEPTION_HANDLERS` existentes em `application/problem+json`
- **Exemplos:** `POST /api/v1/clients/{emp1}/partners {"name": "SOCIO TESTE A"}` → 201 `{"id": "...", "name": "SOCIO TESTE A"}`; `GET /api/v1/clients/{emp3}` → 200 `{"id": "...", "name": "...", "cnpj": "...", "partners": []}`
- **Arquivos:** `src/lastro/api/routes.py`
- **Reaproveitar:** `require_signed_in_member`, `_membership`, `access.responsible_member_ids`, `EXCEPTION_HANDLERS`, `UNAUTHORIZED_RESPONSES` · **Não criar:** acesso a banco na rota, novo handler duplicado, refatoração de rotas de outras features
- **Fora do escopo:** telas de front-end, divisão de `api/routes.py`
- **Decisões relacionadas:** D1, D2, D4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_socios.py tests/registry/test_cliente.py -q` passa

## [ ] T5 · OpenAPI, schema do front e documentação do módulo
- **Critérios da ficha:** suporte a c1–c5 e estabilidade da suíte WEB-01
- **Regra de negócio (em linguagem simples):** manter o contrato OpenAPI, os tipos gerados do front-end e a documentação técnica do módulo `registry` sincronizados com as rotas e contratos novos.
- **Critérios de aceite:**
  - [ ] `docs/api/openapi.json` e `web/src/api/schema.d.ts` regenerados com `pnpm run gerar:api` (determinísticos)
  - [ ] `docs/modulos/registry.md` documenta contratos (`PartnerSummary`, `ClientDetail`), regras (`list_partners`, `register_partner`, normalização) e rotas de sócios
  - [ ] `ARCHITECTURE.md` (§6) registra os contratos v0 novos/atualizados de `registry → api` para `CAD-07`
- **Exemplos:** `docs/api/openapi.json` contém `/api/v1/clients/{client_id}/partners` (`post` e `get`) e `ClientDetailResponse` em `/api/v1/clients/{client_id}`
- **Arquivos:** `docs/api/openapi.json`, `web/src/api/schema.d.ts`, `docs/modulos/registry.md`, `ARCHITECTURE.md`
- **Reaproveitar:** `python -m lastro.api.export_openapi` via `pnpm run gerar:api` · **Não criar:** tipos TypeScript escritos à mão
- **Fora do escopo:** componentes ou páginas React
- **Decisões relacionadas:** D5 e pergunta 4 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/web/test_web_foundation.py::test_web01_cliente_da_api_gerado_do_openapi_e_estavel -q` passa

## [ ] T6 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio (testes de T1 intactos)
  - [ ] `ruff check .` e `ruff format --check` limpos nos arquivos tocados
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify CAD-07` grava `passing` com os 5 testes verdes
  - [ ] `progress/CAD-07.md` atualizado e sem dado real
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify CAD-07` terminam com código 0
