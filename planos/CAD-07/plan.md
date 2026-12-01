# Plan — CAD-07 · Cadastrar os sócios do cliente e mostrá-los na ficha

**Status:** rascunho (aguardando respostas)
**Branch:** `feat/CAD-07-cadastrar-os-socios-do-cliente-e-mostra` · **Data:** 28/11/2026 · **Responsável:** marrathomaz
**Tasks:** planos/CAD-07/tasks.md

## 1. A decidir (humano)
Tudo que bloqueia ou depende de uma pessoa. Resolvida → mova para "5. Decisões".

| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | A ficha não nomeia as rotas nem o corpo JSON ("cadastrar sócios", "ler os sócios" e "abre a ficha de EMP-1"). Qual desenho adotar? | BLOQUEANTE | Inglês (CODING_STANDARDS §1, CAD-03, ACE-02/F5): `POST /api/v1/clients/{client_id}/partners` (`{"name"}` → 201 `{"id", "name"}`), `GET /api/v1/clients/{client_id}/partners` (→ 200 lista de `{"id", "name"}`) e `GET /api/v1/clients/{client_id}` ("ficha") incluindo `partners: [{"id", "name"}]` (`[]` quando vazio), mantendo `POST/GET /api/v1/clients` só com `id`, `name`, `cnpj` (P-09, ACE-03 c6). | marrathomaz |
| 2 | Sócio com nome repetido no mesmo cliente deve ser aceito ou recusado? A tabela `socio` (DB-02) não tem `UNIQUE` e a ficha não prevê recusa. | ATENÇÃO | Aceitar sem restrição de unicidade (homônimos possíveis; sem migração nem erro novo fora da ficha). | marrathomaz |
| 3 | Há tamanho máximo para o nome do sócio e qual forma gravar em `socio.nome_normalizado` (`NOT NULL`)? | ATENÇÃO | `strip()` e máximo de **255 caracteres** (igual `CAD-03`: 422 `"O nome do sócio deve ter no máximo 255 caracteres."`); `nome_normalizado` em maiúsculas, sem acentos (NFKD) e espaços internos reduzidos a um (mesma regra de `ai/anonymization.py`, pronta para `RF-CLA-02c`). | marrathomaz |
| 4 | A tela da ficha do cliente fica fora desta ficha (como em `CAD-03` e `ACE-02`)? | ATENÇÃO | Sim: só API + regeneração de `docs/api/openapi.json` e `web/src/api/schema.d.ts` (exigida pela WEB-01). | marrathomaz |

Mudanças sugeridas na ficha (o humano aplica em PR): trocar `[definir P-13]` por `422 (P-13)` em c2 (já aprovado em `DECISIONS.md` em 25/11); incluir `DB-02` em `depende_de` (como `CAD-04`); registrar os caminhos das rotas confirmados na pergunta 1.

## 2. Decisões tomadas pelo agente
Cada uma precisa de confirmação humana.

### D1 · Camadas no `registry` sem migração e sem importar `access`
- **Alternativas:** A) contratos em `registry/contracts.py`, SQL em `socio` no `registry/repository.py`, regras em `registry/service.py` (recebendo `find_responsibles` da `api/`) e rotas finas em `api/routes.py` · B) criar migração nova ou importar `access` no `registry` · C) consultar tabela na rota
- **Escolhida:** A — **motivo:** a tabela `socio` (`0003`) e a RLS forçada (`0005`) já existem; `registry` não importa `access` para não formar ciclo com a `ACE-02` (`ARCHITECTURE.md` §3, §4, I-4 e I-7). Toda consulta filtra por `escritorio_id` da sessão e `cliente_id` (RLS é a segunda barreira).
- **Fontes:** `ARCHITECTURE.md` §3–§7 · `migrations/versions/0003_create_registry_tables.py` · `migrations/versions/0005_enable_row_level_security.py`
- **Impacto:** T2–T4; c1–c5.
- [x] confirmar

### D2 · Checagem de acesso sempre antes da validação do corpo (P-09 e c5)
- **Alternativas:** A) extrair helper privado `_require_client_access` em `registry/service.py` (reaproveitado por `get_client`, `list_partners` e `register_partner`) que valida UUID, busca o cliente e chama `decide_access(..., Action.ACCESS, ...)` antes de validar `name`; `PartnerRequest` com `name: str` sem `min_length` no Pydantic · B) validar nome no Pydantic antes do serviço
- **Escolhida:** A — **motivo:** c5 (c) e P-09 (5) exigem que chefe não responsável receba 403 mesmo enviando nome vazio, e não 422; segue o padrão de `ClientRequest` (`api/routes.py:135`).
- **Fontes:** `features/CAD-07.json` (c5) · `docs/decisoes/DECISIONS.md` (P-09) · `src/lastro/api/routes.py`
- **Impacto:** T3, T4; c2, c4, c5.
- [x] confirmar

### D3 · Normalização interna de `nome_normalizado`, filtro `ativo` e ordenação determinística
- **Alternativas:** A) helper privado em `registry/service.py` com `unicodedata.normalize("NFKD", ...)` (maiúsculas, sem diacríticos, espaços colapsados), leitura filtrando `ativo IS TRUE` e ordenada por `(Partner.nome, Partner.id)` · B) importar função privada de `ai/anonymization.py` · C) listar sem ordem fixa nem filtro `ativo`
- **Escolhida:** A — **motivo:** evita acoplar `registry` a internals de `ai/`, mantém paridade com o reconhecimento de sócios da IA (`ai/anonymization.py:278`) para o futuro `RF-CLA-02c`, e segue a ordenação de `repository.list_clients` (a tabela `socio` não tem `criado_em`).
- **Fontes:** `src/lastro/ai/anonymization.py` · `src/lastro/registry/repository.py` · `src/lastro/registry/models.py`
- **Impacto:** T2, T3; c1, c3.
- [x] confirmar

### D4 · Reaproveitar exceções e handlers RFC 9457 existentes
- **Alternativas:** A) reaproveitar `ClientNotFoundError` (404), `ClientNotAssignedError` (403) e `InvalidClientDataError(message)` (422) já registrados em `EXCEPTION_HANDLERS` · B) criar exceções paralelas para sócios (ex.: `InvalidPartnerDataError`)
- **Escolhida:** A — **motivo:** garante corpo 404 e 403 byte a byte idêntico entre ficha, leitura e cadastro de sócio e cliente inexistente (c4, c5, P-01, P-09, I-14), sem duplicar handlers. Para o 422 do nome de sócio (`register_partner`), `InvalidClientDataError` é reaproveitada deliberadamente porque sócios fazem parte do domínio de cadastro do cliente no `registry` e o handler HTTP de `InvalidClientDataError` em `api/routes.py` usa o título genérico `"Dados inválidos"` (`INVALID_DATA_TITLE`) e repassa `error.message` diretamente (`"Informe o nome do sócio."` / `"O nome do sócio deve ter no máximo 255 caracteres."`); criar uma exceção paralela 422 apenas duplicaria classe e handler idênticos sem diferença de comportamento na borda HTTP.
- **Fontes:** `src/lastro/api/routes.py` · `src/lastro/registry/contracts.py`
- **Impacto:** T3, T4; c2, c4, c5.
- [x] confirmar

### D5 · `ClientDetail` separado de `ClientSummary` para preservar lista e cadastro de cliente
- **Alternativas:** A) manter `ClientSummary(client_id, name, cnpj)` em `register_client`/`list_clients` e criar `PartnerSummary(partner_id, name)` + `ClientDetail(client_id, name, cnpj, partners)` em `get_client` (se a pergunta 1 confirmar `partners` na ficha) · B) adicionar `partners` em `ClientSummary`
- **Escolhida:** A — **motivo:** `test_cliente.py:215` exige exatamente `{id, name, cnpj}` em `POST /clients`, e P-09 / `ACE-03` c6 proíbem sócios em `GET /clients`. Contrato v0 novo/estendido documentado em `ARCHITECTURE.md` §6 e `docs/modulos/registry.md`, avisando os donos de `ACE-03` e `CAD-06` no PR.
- **Fontes:** `tests/registry/test_cliente.py` · `features/ACE-03.json` (c6) · `docs/decisoes/DECISIONS.md` (P-09)
- **Impacto:** T2–T5; c1, c3, c5.
- [x] confirmar

### D6 · Testes integrados locais em `tests/registry/test_socios.py`, sem tocar testes `passing`
- **Alternativas:** A) montar `ESC-1`/`ESC-2`, membros, clientes e atribuições em helpers locais de `tests/registry/test_socios.py` usando `migrated_database` (`tests/registry/conftest.py`) · B) refatorar `test_cliente.py` para extrair fixture compartilhada
- **Escolhida:** A — **motivo:** respeita a regra 3 do `AGENTS.md` (não editar `tests/` de fichas `passing`). Só dados sintéticos (`SOCIO TESTE A..D`, CNPJs gerados em tempo de execução).
- **Fontes:** `tests/registry/test_cliente.py` · `tests/registry/conftest.py` · `docs/SECURITY.md` §3
- **Impacto:** T1; c1–c5.
- [x] confirmar

## 3. Resumo e abordagem
O responsável ativo pelo cliente (contador ou chefe atribuído) cadastra sócios pelo nome e vê a lista na ficha do cliente e na rota de sócios; outra carteira, outro escritório e chefe sem atribuição são recusados antes de validar o corpo.
Ordem: (1) testes dos 5 critérios e casos adicionais em `tests/registry/test_socios.py`; (2) contratos `PartnerSummary`/`ClientDetail` e consultas em `socio` no `registry/repository.py`; (3) acesso compartilhado, normalização e regras em `registry/service.py`; (4) rotas `/clients/{client_id}/partners` e resposta da ficha em `api/routes.py`; (5) OpenAPI, `web/src/api/schema.d.ts` e docs (`docs/modulos/registry.md`, `ARCHITECTURE.md` §6); (6) verificação final (`hx check-clean`, `hx verify`, `hx feature verify CAD-07`).

## 4. Contexto encontrado
- **Planos lidos (dependências diretas):** `planos/NUC-02/plan.md` (**aprovado**, 22/11) e `planos/ACE-02/plan.md` (cabeçalho `pronto para revisão`, §8 revisada em 26/11 e ficha `passing`; decisões F5 oficializadas em `DECISIONS.md`).
- **Planos lidos (fora de `depende_de`, por mexerem no mesmo código/tabela):** `planos/CAD-03/plan.md` (**aprovado**, 25/11 — mesmos arquivos de `registry/` e `api/routes.py`) e `planos/DB-02/plan.md` (cabeçalho `pronto para revisão`, aprovado em `DECISIONS.md` §6 em 23/11 e ficha `passing` — tabela `socio` e modelo `Partner`).
- **`DECISIONS.md` lido:** `P-01` (401/403/404 idêntico ao inexistente, inclusive escrita), `P-03` (dependências diretas), `P-09` (só responsável acessa; chefe não atribuído recebe 403 antes da validação), `P-13` (422 para dado inválido), `D-07`/`D-09` (carteira individual, um responsável), `NUC-03/R1` (RLS forçada em `socio` via `use_firm`), `ACE-02/F5` (rotas/campos em inglês sob `/clients/{id}/...`).
- **Conferência com o código:** **confere** — `decide_access`/`Action.ACCESS`/`Membership`/`ClientScope` (`core/`); `Partner` em `registry/models.py` e tabela `socio` (`0003`, RLS forçada em `0005`); `get_client`, `FindResponsibles` e erros em `registry/`; `require_signed_in_member`, `_membership`, `access.responsible_member_ids`, `EXCEPTION_HANDLERS` e `GET /clients/{client_id}` em `api/routes.py`; checagem de OpenAPI/`schema.d.ts` em `tests/web/test_web_foundation.py`. **Divergente (ATENÇÃO):** cabeçalhos de `planos/ACE-02/plan.md` e `planos/DB-02/plan.md` seguem `pronto para revisão`; ficha CAD-07 ainda cita `[definir P-13]` e omite `DB-02` em `depende_de`. **Não verificável:** tela de front da ficha ainda não existe.
- **Dependências:** `ACE-02` (`passing`), `NUC-02` (`passing`), além das transitivas/estruturais `ACE-01`, `CAD-03`, `DB-01`, `DB-02`, `NUC-03` (todas `passing`).
- **Reaproveitar:** `Partner` (`registry/models.py`), `decide_access` (`core/service.py`), `access.responsible_member_ids`, `require_signed_in_member`, `_membership`, `_problem`, `EXCEPTION_HANDLERS` (`api/routes.py`), `migrated_database` (`tests/registry/conftest.py`), `lastro.api.export_openapi`.
- **Não criar:** migração nova, biblioteca nova, import de `access` ou `ai` no `registry`, rota de editar/excluir sócio, tela de front, `utils.py`.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 18/11 · `P-01`, `P-03`, `D-07`, `D-09` (`DECISIONS.md`).
- 22/11 · `P-09`: só responsável acessa; chefe do mesmo escritório sem atribuição recebe 403 `"Atribua este cliente a você para fazer isso."` antes de validar o corpo (`DECISIONS.md`).
- 25/11 · `P-13`: dado inválido é **422** em RFC 9457 (`DECISIONS.md`, por caio-nascime).
- 26/11 · `NUC-03/R1` (RLS forçada em `socio`) e `ACE-02/F5` (rotas em inglês sob `/api/v1/clients/{id}/...`).
- 28/11 . Inglês (CODING_STANDARDS §1, CAD-03, ACE-02/F5): `POST /api/v1/clients/{client_id}/partners` (`{"name"}` → 201 `{"id", "name"}`), `GET /api/v1/clients/{client_id}/partners` (→ 200 lista de `{"id", "name"}`) e `GET /api/v1/clients/{client_id}` ("ficha") incluindo `partners: [{"id", "name"}]` (`[]` quando vazio), mantendo `POST/GET /api/v1/clients` só com `id`, `name`, `cnpj` (P-09, ACE-03 c6) (pergunta 1, Thomaz).
- 28/11 . Aceitar sem restrição de unicidade (homônimos possíveis; sem migração nem erro novo fora da ficha) (pergunta 2, Thomaz).
- 28/11 .`strip()` e máximo de **255 caracteres** (igual `CAD-03`: 422 `"O nome do sócio deve ter no máximo 255 caracteres."`); `nome_normalizado` em maiúsculas, sem acentos (NFKD) e espaços internos reduzidos a um (mesma regra de `ai/anonymization.py`, pronta para `RF-CLA-02c`) (pergunta 3, Thomaz).
- 28/11 . Sim: só API + regeneração de `docs/api/openapi.json` e `web/src/api/schema.d.ts` (exigida pela WEB-01) (pergunta 4, Thomaz).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Caminhos das rotas HTTP e formato de resposta ("ficha" vs "ler os sócios") não definidos na ficha (pergunta 1) | BLOQUEANTE | c1, c3, c4, c5 |
| 2 | `[definir P-13]` em c2 já foi decidido como 422 (`DECISIONS.md`) | ATENÇÃO | c2 |
| 3 | Sem regra para nome duplicado no mesmo cliente (pergunta 2) nem limite de tamanho / normalização (pergunta 3) | ATENÇÃO | c1, c2 |
| 4 | Sem critério explícito para pedido sem sessão (401) ou `client_id` malformado; cobrir em testes adicionais | ATENÇÃO | c4 |
| 5 | `DB-02` (cria tabela `socio`) está `passing`, mas não consta em `depende_de` | ATENÇÃO | todos |
| 6 | 5 critérios (> 4), mas um só módulo, sem migração, cabe em 2 sessões (não dividir); front fora do escopo (pergunta 4) | ATENÇÃO | todos |
| 7 | Dependências `ACE-02` e `NUC-02` `passing`; exemplos claros e dados sintéticos (`SOCIO TESTE A..D`) | OK | todos |

## 7. Riscos
- Validar `name` no Pydantic antes de checar acesso quebraria c5 (c) → manter `name: str` sem `min_length` e rodar `_require_client_access` primeiro (D2).
- Vazar nomes de sócios em respostas 403/404 ou na lista `GET /clients` → reusar handlers de `ClientNotFoundError`/`ClientNotAssignedError` (D4), separar `ClientDetail` de `ClientSummary` (D5) e conferir corpo byte a byte nos testes.
- `tests/web` falhar por `docs/api/openapi.json` ou `web/src/api/schema.d.ts` desatualizados após criar rotas → regenerar com `pnpm run gerar:api` na T5.
- `api/routes.py` já tem 693 linhas e passará de ~740 → manter a alteração mínima nesta ficha; divisão do arquivo fica para PR próprio.
- Mudança de retorno de `get_client` (`ClientSummary` → `ClientDetail`, D5) → avisar os donos de `ACE-03` (`arthurlleite`) e `CAD-06` (`RaissaOliveira19`) no PR.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas
- [x] Decisões do agente confirmadas (D1–D6)
- [ ] Plan e tasks revisados por marrathomaz em 28/11
