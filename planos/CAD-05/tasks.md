# Tasks — CAD-05 · Carregar o plano de contas do cliente por arquivo TXT

**Plan:** `planos/CAD-05/plan.md` · **Ficha:** `features/CAD-05.json`
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio (em linguagem simples):** o responsável pelo cliente carrega o plano de contas em TXT de 78 colunas e consulta o plano atual; linha analítica folha tolerável fica de fora com o número; arquivo recusado devolve 422 sem mudar nada; outra carteira/escritório recebe 404 idêntico ao inexistente; chefe não responsável recebe 403; nova carga substitui o plano atual mantendo ou limpando contas de configuração pela classificação.
- **Critérios de aceite:**
  - [ ] Os 7 nomes de teste de `verificacao` em `features/CAD-05.json` existem em `tests/registry/test_plano_de_contas.py`
  - [ ] Testes extras (fora da `verificacao`) cobrem 401 sem sessão, `client_id` malformado, ausência de arquivo (422) e remapeamento/limpeza de `conta_bancaria.conta_contabil_id`
  - [ ] Todos falham hoje pelo motivo certo (rotas ausentes: 404/405)
  - [ ] Só dados sintéticos (`synthetic_fixtures_dir`, CNPJs gerados em tempo de execução, nomes fictícios); seguro em paralelo (`pytest-xdist`)
- **Exemplos:** `POST .../chart-of-accounts` com `plano_txt` de `EMP-1` → `201` (`previous_count=0`, `current_count=23`, `errors=[]`, `warnings=[]`) e `GET` devolve 23 contas na ordem do cadastro com `parent_classification`; analítica `1104` sem nome → `201` com `errors=["Linha {n}: falta o nome da conta."]` e sem `1104`; grupo `11` sem nome ou `.xlsx` → `422` RFC 9457 sem alterar o plano; `contador_b`/`chefe_2` → `404` idêntico a cliente inexistente; `chefe_1` não atribuído → `403` idêntico no `GET` e `POST`; nova carga com `1, 11, 1101` → substitui e limpa transitória `9999`, mantendo `1101` no plano novo.
- **Arquivos:** `tests/registry/test_plano_de_contas.py`
- **Reaproveitar:** `migrated_database` (`tests/registry/conftest.py`), `synthetic_fixtures_dir` (`tests/conftest.py`), padrão de `tests/registry/test_socios.py` · **Não criar:** edição em testes `passing` ou leitura de `fixtures/` na raiz
- **Fora do escopo:** código em `src/`, `pyproject.toml`, `docs/`
- **Decisões relacionadas:** Pergunta 1 e D1–D6 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_plano_de_contas.py -q` mostra só falhas esperadas

## [ ] T2 · Adicionar `python-multipart` e reconstruir a imagem `dev`
- **Critérios da ficha:** suporte a c1–c5, c7
- **Regra de negócio (em linguagem simples):** habilitar o recebimento de arquivos via `multipart/form-data` (`UploadFile`) no FastAPI com lockfile reproduzível no ambiente Docker.
- **Critérios de aceite:**
  - [ ] `python-multipart>=0.0.20` adicionada às dependências de `pyproject.toml` com comentário citando a decisão
  - [ ] `uv.lock` atualizado dentro do contêiner (`uv 0.13.9`, preservando `revision = 5`)
  - [ ] Imagem `dev` reconstruída com `python-multipart` importável
- **Exemplos:** `python -c "import multipart"` dentro do contêiner `dev` retorna código 0.
- **Arquivos:** `pyproject.toml`, `uv.lock`
- **Reaproveitar:** padrão `uv lock` do `planos/CAD-02/plan.md` (D4) · **Não criar:** pacote `multipart` conflitante
- **Fora do escopo:** outras dependências, código de rotas
- **Decisões relacionadas:** Pergunta 2 e D1 (`plan.md`)
- **Pronto quando:** `docker compose build dev` e `docker compose run --rm dev python -c "import multipart"` terminam com código 0

## [ ] T3 · Contratos e repositório do plano de contas
- **Critérios da ficha:** c1, c2, c4, c5, c6
- **Regra de negócio (em linguagem simples):** ler as contas do plano atual do cliente (com a classificação da conta superior) e gravar uma nova versão do plano sem apagar a anterior: travar o cliente, criar nova versão `publicado` (`max + 1`), marcar a anterior como `substituido`, inserir pais antes dos filhos e, no mesmo `UPDATE` do cliente, trocar `plano_atual_id` e remapear (ou limpar) transitória, contas de sócio e contas bancárias pela classificação.
- **Critérios de aceite:**
  - [ ] `ChartLoadSummary` e `LedgerAccountSummary` (`@dataclass(frozen=True, slots=True)`) em `registry/contracts.py`, sem `firm_id`
  - [ ] `repository.py` filtra toda consulta por `(escritorio_id, cliente_id)` e nunca faz `commit()`
  - [ ] Inserção em `conta_contabil` gera `uuid7()`, ordena por `len(classification)` crescente e grava `codigo`, `codigo_reduzido`, `nome`, `tipo` e `pai_id`
  - [ ] Troca de `cliente.plano_atual_id` e remapeamento de `conta_transitoria_id`, `conta_entrada_socio_id` e `conta_saida_socio_id` acontecem em um único `UPDATE`; `conta_bancaria.conta_contabil_id` é remapeada (ou limpa) na mesma transação
  - [ ] Leitura do plano atual ordena por `conta_contabil.codigo` e devolve lista vazia quando `plano_atual_id` é nulo
- **Exemplos:** cliente sem plano → `previous_count=0`, `versao=1`, `situacao='publicado'`; nova carga com `1, 11, 1101` após plano de 23 contas com transitória `9999` e entrada de sócio `1101` → plano v1 vira `substituido`, v2 vira `publicado`, `conta_transitoria_id=NULL`, `conta_entrada_socio_id=<novo id de 1101>`.
- **Arquivos:** `src/lastro/registry/contracts.py`, `src/lastro/registry/repository.py`
- **Reaproveitar:** `lock_client` (`registry/repository.py`), `Client`, `ChartOfAccounts`, `LedgerAccount`, `BankAccount` (`registry/models.py`) · **Não criar:** migração, leitura de `usuario`/`atribuicao`
- **Fora do escopo:** regras de acesso HTTP, rotas
- **Decisões relacionadas:** Pergunta 3, D3, D4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev ruff check src/lastro/registry/` passa sem erros

## [ ] T4 · Serviço de carga e leitura do plano de contas
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio (em linguagem simples):** verificar acesso do membro antes de ler ou validar o arquivo; validar o TXT com o leitor da `CAD-02`; se houver recusa, levantar `InvalidClientDataError` sem tocar no banco; se aceito, executar a carga atômica com `commit()` no sucesso e `rollback()` em qualquer falha.
- **Critérios de aceite:**
  - [ ] `load_chart_of_accounts(db, membership, client_id, find_responsibles, read_data)` e `list_chart_of_accounts(db, membership, client_id, find_responsibles)` em `registry/service.py`
  - [ ] Ambas chamam `_own_client` primeiro (404 para inexistente/outra carteira/outro escritório; 403 para chefe sem atribuição)
  - [ ] `read_chart_of_accounts(data)` com `refusal` preenchido levanta `InvalidClientDataError(result.refusal)` antes de qualquer escrita
  - [ ] `registry` continua sem importar `access`
- **Exemplos:** `chefe_1` não atribuído envia `.xlsx` para `EMP-1` → `ClientNotAssignedError` (403), nunca 422; `contador_a` envia grupo `11` sem nome → `InvalidClientDataError` com a mensagem do leitor e plano anterior intacto; `contador_a` envia TXT válido com `1104` sem nome → grava as válidas e retorna `ChartLoadSummary` com `errors` contendo `Linha {n}: falta o nome da conta.`.
- **Arquivos:** `src/lastro/registry/service.py`
- **Reaproveitar:** `_own_client`, `read_chart_of_accounts`, `InvalidClientDataError`, `ClientNotFoundError`, `ClientNotAssignedError` · **Não criar:** segundo validador de TXT ou de acesso
- **Fora do escopo:** rotas FastAPI, modelos Pydantic
- **Decisões relacionadas:** D2, D3, D4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev ruff check src/lastro/registry/` passa sem erros

## [ ] T5 · Rotas HTTP na API
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio (em linguagem simples):** expor `POST` e `GET` do plano de contas sob `/api/v1/clients/{client_id}/chart-of-accounts` com sessão obrigatória (401), leitura segura do upload até `MAX_CHART_BYTES + 1` bytes e respostas RFC 9457 nos erros.
- **Critérios de aceite:**
  - [ ] `POST /clients/{client_id}/chart-of-accounts` (`201`, `ChartLoadResponse`) e `GET /clients/{client_id}/chart-of-accounts` (`200`, `list[LedgerAccountResponse]`) em `src/lastro/api/routes.py`
  - [ ] `file: Annotated[UploadFile | None, File()] = None` para o acesso (404/403) rodar antes da validação do arquivo; ausência de arquivo devolve 422 RFC 9457 em português
  - [ ] Leitura limitada a `MAX_CHART_BYTES + 1` bytes antes de passar ao serviço
  - [ ] Todos os 7 testes da ficha e os testes extras passam
- **Exemplos:** sem cookie → `401` `"Entre para continuar."`; sem arquivo como responsável → `422` RFC 9457 `"Envie o plano de contas em arquivo .txt."`; TXT válido → `201` com `previous_count`, `current_count`, `errors`, `warnings`; `GET` sem plano → `200 []`.
- **Arquivos:** `src/lastro/api/routes.py`
- **Reaproveitar:** `require_signed_in_member`, `_membership`, `access.responsible_member_ids`, `ACCOUNT_RESPONSES`, `EXCEPTION_HANDLERS`, `MAX_CHART_BYTES` · **Não criar:** novos handlers para 403/404/422, divisão de `routes.py`
- **Fora do escopo:** telas de front, rotas de conta transitória (`CAD-06`)
- **Decisões relacionadas:** Pergunta 1, D1, D2, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_plano_de_contas.py -q` passa 100%

## [ ] T6 · OpenAPI, tipos do front e documentação do módulo
- **Critérios da ficha:** manutenção do contrato e consistência com `tests/web`
- **Regra de negócio (em linguagem simples):** manter o contrato OpenAPI, os tipos TypeScript consumidos pelo front e a documentação do módulo alinhados às novas rotas e contratos v0.
- **Critérios de aceite:**
  - [ ] `docs/api/openapi.json` e `web/src/api/schema.d.ts` regenerados via `pnpm run gerar:api` e passando em `tests/web/test_web_foundation.py`
  - [ ] `ARCHITECTURE.md` §6 e `docs/modulos/registry.md` atualizados com os contratos v0 e rotas da `CAD-05`
- **Exemplos:** `docs/api/openapi.json` lista `POST` e `GET /api/v1/clients/{client_id}/chart-of-accounts` com respostas `201`/`200`/`401`/`403`/`404`/`422`.
- **Arquivos:** `docs/api/openapi.json`, `web/src/api/schema.d.ts`, `ARCHITECTURE.md`, `docs/modulos/registry.md`
- **Reaproveitar:** `web/package.json` (`pnpm run gerar:api`) e `lastro.api.export_openapi` · **Não criar:** componentes de tela em `web/src/pages/`
- **Fora do escopo:** editar `features/*.json` ou código de UI
- **Decisões relacionadas:** Pergunta 4, D5 (`plan.md`)
- **Pronto quando:** `docker compose run --rm dev pytest tests/web/test_web_foundation.py -q` passa

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` e `ruff format --check src tests` limpos
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify CAD-05` grava `passing`
  - [ ] `progress/CAD-05.md` atualizado com o que foi feito, rodado e decidido
- **Pronto quando:** os três comandos do `hx` terminam com código 0
