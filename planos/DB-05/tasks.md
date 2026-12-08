# Tasks — DB-05 · Preparar a base da demo

**Plan:** planos/DB-05/plan.md · **Ficha:** features/DB-05.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sem editar `tests/`). Empurrar a branch e abrir PR em rascunho logo após a T2 e de novo após a T3: ENV-01 e CLA-01 empilham nela.

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c12
- **Regra de negócio (em linguagem simples):** a prova vem antes do código. Cada teste usa o nome que a ficha cita e deve falhar porque a tabela, a rota ou a função ainda não existe.
- **Critérios de aceite:**
  - [ ] Existem os 12 testes da `verificacao`: 8 em `tests/core/test_core_demo_schema.py` (`test_db05_...`), 3 em `tests/api/test_api_demo_base.py` (`test_nuc04_...`) e 1 em `tests/core/test_core_money.py`
  - [ ] Cinco `conftest.py` novos em `tests/api`, `parsing`, `uploads`, `classification` e `review`, cópias do `tests/registry/conftest.py` com `_MODULE_NAME` próprio
  - [ ] c3 e c6 também cobrem os casos da pergunta 3 do plan (FK com escopo de cliente e as restrições extras), se aprovada
  - [ ] Falham hoje pelo motivo certo (tabela ausente, módulo ausente), não por erro de import dos `conftest.py`
  - [ ] Só dados inventados: `ESC-1`, `ESC-2`, `EMP-1`, CNPJ sorteado na execução, `F220920030`, `PAGTO ALUGUEL`
  - [ ] Nenhum teste depende de outro (roda com `pytest-xdist`)
- **Exemplos:** c4: duas movimentações da mesma conta com `F220920030` → a segunda dá `UniqueViolation`; em outra conta passa; duas com `id_externo` nulo passam. c12: `1021392` → `R$ 10.213,92`; `-5` → `R$ -0,05`; `True` → `TypeError`.
- **Arquivos:** `tests/core/test_core_demo_schema.py`, `tests/core/test_core_money.py`, `tests/api/test_api_demo_base.py`, os 5 `conftest.py`
- **Reaproveitar:** `tests/core/test_isolamento_banco.py` (RLS, `pg_class`, `pg_policies`), `tests/core/conftest.py` (`migrated_database`, `fresh_database`, `run_alembic_upgrade`) · **Não criar:** fixture nova no `tests/conftest.py`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/core/test_core_demo_schema.py tests/core/test_core_money.py tests/api/test_api_demo_base.py -q` mostra só falhas esperadas

## [ ] T2 · Migração `0009` com as 7 tabelas, RLS e downgrade
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio (em linguagem simples):** o banco guarda o arquivo enviado, o extrato, as linhas, as sugestões, o que o escritório aprendeu, as contas das regras automáticas e as decisões do contador. Cada linha pertence a um escritório e a um cliente; o banco, e não só o código, impede ver ou gravar linha de outro escritório, repetir a mesma transação bancária e gravar combinação inválida.
- **Critérios de aceite:**
  - [ ] `0009_create_demo_tables.py`, `down_revision = "0008"`; `alembic heads` mostra só `0009`
  - [ ] `envio`, `extrato`, `movimentacao`, `sugestao`, `regra_historico`, `conta_regra_cliente`, `revisao`, todas com PK `(escritorio_id, cliente_id, id)`, `id` com `gen_random_uuid()` e FK com escopo de escritório e cliente
  - [ ] `extrato.saldo_final_centavos` aceita nulo; `soma_centavos` e `valor_centavos` são `bigint`
  - [ ] `ENABLE` e `FORCE ROW LEVEL SECURITY` nas 7, com `isolamento_escritorio` (USING e WITH CHECK) e `acesso_do_dono`, pelo mesmo laço e `CURRENT_FIRM` da `0005`
  - [ ] Restrições da seção 4.1 do `docs/contexto/DB-05.md`, com nomes explícitos de até 63 caracteres (plan D2); índices únicos parciais (D3)
  - [ ] `downgrade()` apaga as 7 em ordem inversa de dependência; `downgrade -1` e `upgrade head` rodam à mão sem erro
  - [ ] Sem `GRANT`, sem `pg_trgm`, sem tabela fora das 7
- **Exemplos:** c5: segundo extrato da mesma conta em `10/2026` → recusado; regra inativa com o padrão `PAGTO ALUGUEL` ao lado de uma ativa → aceita. c6: `sha256` de 63 caracteres → `CheckViolation`; `tamanho_bytes` 20971521 → recusado; extrato sem saldo final → aceito.
- **Arquivos:** `migrations/versions/0009_create_demo_tables.py`
- **Reaproveitar:** helpers `_uuid`, `_id`, `_fk`, `_pk` da `0004`; laço da `0005` · **Não criar:** migração extra (D14); nenhuma mudança nas tabelas antigas
- **Fora do escopo:** modelos, repositórios, qualquer regra de negócio
- **Decisões relacionadas:** D2, D3 (plan.md)
- **Pronto quando:** `pytest tests/core/test_core_demo_schema.py -q` passa nos testes c1 a c7 (c8 só após a T3)

## [ ] T3 · Modelos ORM e esqueleto dos módulos
- **Critérios da ficha:** c8
- **Regra de negócio (em linguagem simples):** o código lê e grava as tabelas novas por classes Python, sempre em nome de um escritório; com outro escritório na sessão, nada aparece.
- **Critérios de aceite:**
  - [ ] `Upload`, `Statement`, `BankTransaction` em `uploads/models.py`; `SuggestionRow`, `HistoryRule` em `classification/models.py`; `RuleAccount` acrescentada em `registry/models.py`; `Review` em `review/models.py`
  - [ ] Os modelos espelham a migração (mesmos nomes de restrição e de índice); FK por nome de tabela, sem importar modelo de outro módulo
  - [ ] Dinheiro como inteiro (`BigInteger`), nunca `float`; `bytea` em `conteudo`
  - [ ] `contracts.py`, `service.py` e `repository.py` só com docstring em `uploads/`, `classification/` e `review/`; nada novo em `parsing/` nem em `validation/`
  - [ ] Teste do c8: uma linha de cada no EMP-1, lida de volta igual; com `use_firm` do ESC-2, nenhuma
- **Exemplos:** `BankTransaction(valor_centavos=-48626, descricao="CONTA ENERGIA", id_externo="F220920001")` volta igual; sessão do ESC-2 → `select` devolve 0 linhas.
- **Arquivos:** `src/lastro/uploads/{models,contracts,service,repository}.py`, `classification/{...}`, `review/{...}`, `src/lastro/registry/models.py`
- **Reaproveitar:** estilo de `registry/models.py` (`Mapped`, `mapped_column`, `ForeignKeyConstraint`), `Base` · **Não criar:** repositório ou serviço com lógica
- **Fora do escopo:** contratos de domínio (são das fichas consumidoras)
- **Pronto quando:** `pytest tests/core/test_core_demo_schema.py::test_db05_modelos_gravam_e_leem_sob_use_firm -q` passa

## [ ] T4 · Dinheiro formatado em reais
- **Critérios da ficha:** c12
- **Regra de negócio (em linguagem simples):** todo valor mostrado ao usuário sai de centavos inteiros como `R$ 10.213,92`, sem passar por número com vírgula (float), que erra arredondamento (regra 8).
- **Critérios de aceite:**
  - [ ] `format_brl(cents: int) -> str` em `core/money.py`, só com `divmod(abs(cents), 100)`
  - [ ] `type(cents) is not int` levanta `TypeError` (recusa `float` e `bool`)
  - [ ] Sinal antes do número: `R$ -0,05`; milhar com ponto, centavos com vírgula
- **Exemplos:** `1021392` → `R$ 10.213,92`; `-1000033` → `R$ -10.000,33`; `0` → `R$ 0,00`; `5` → `R$ 0,05`; `123456789012` → `R$ 1.234.567.890,12`; `1.5` e `True` → `TypeError`.
- **Arquivos:** `src/lastro/core/money.py` · **Não criar:** versão para o front (é da WEB-02)
- **Fora do escopo:** formatação de data, de porcentagem ou de outra moeda
- **Pronto quando:** `pytest tests/core/test_core_money.py::test_nuc04_dinheiro_formatado_so_com_inteiros -q` passa

## [ ] T5 · Dependências no grupo principal
- **Critérios da ficha:** c9
- **Regra de negócio (em linguagem simples):** a API precisa receber arquivo enviado (`python-multipart`) e o programa, não só os testes, passa a usar `httpx`; por isso os dois saem do grupo de desenvolvimento.
- **Critérios de aceite:**
  - [ ] `grep -n "multipart\|httpx" pyproject.toml`: cada um uma vez, em `[project].dependencies`; `httpx` não fica mais em `dev`; sem linha duplicada se CAD-05 ou IA-05 já tiverem entrado
  - [ ] `uv lock` (sem `--upgrade`) feito no contêiner; `uv.lock` lista os dois em `dependencies` do pacote `lastro`
  - [ ] `import multipart` e `import httpx` funcionam
  - [ ] Comparação da regra 12 no `plan.md` (D1) permanece correta
- **Exemplos:** `python-multipart>=0.0.20` e `httpx>=0.28`; o diff do `uv.lock` só acrescenta ou move esses pacotes.
- **Arquivos:** `pyproject.toml`, `uv.lock`
- **Fora do escopo:** atualizar outras versões; avisar o time para rodar `docker compose build dev`
- **Decisões relacionadas:** D1
- **Pronto quando:** `pytest tests/api/test_api_demo_base.py::test_nuc04_multipart_e_httpx_no_grupo_principal -q` passa

## [ ] T6 · API: `problems.py` e os três roteadores
- **Critérios da ficha:** c10, c11
- **Regra de negócio (em linguagem simples):** toda resposta de erro segue o mesmo formato (RFC 9457). O código dele sai do `routes.py` para um arquivo próprio e três roteadores vazios entram no app, para as outras fichas acrescentarem rotas sem editar o mesmo arquivo. Para quem usa a API nada muda.
- **Critérios de aceite:**
  - [ ] `api/problems.py` com `PROBLEM_JSON`, `Problem` e `problem(status_code, title, detail) -> JSONResponse`; `routes.py` importa de lá e mantém `_problem = problem` (D5)
  - [ ] `statement_routes.py`, `review_routes.py` e `public_routes.py`, cada um com `router = APIRouter()` e `ERROR_HANDLERS = {}`
  - [ ] `create_app()` registra os `ERROR_HANDLERS` e inclui o `router` dos três com `API_V1_PREFIX`, lendo os dois como atributo do módulo na chamada (D4)
  - [ ] `docs/api/openapi.json` e `web/src/api/schema.d.ts` sem mudança depois de `cd web && pnpm run gerar:api`
- **Exemplos:** `problem(422, 'Dados inválidos', 'Informe o nome.')` → 422, `application/problem+json`, `{type: 'about:blank', title, status: 422, detail}`; senha errada em `POST /api/v1/session` → 401 `Usuário ou senha incorretos.`; erro de teste registrado em `statement_routes.ERROR_HANDLERS` → 418.
- **Arquivos:** `src/lastro/api/{problems,statement_routes,review_routes,public_routes,routes,app}.py`
- **Reaproveitar:** `Problem`, `PROBLEM_JSON`, `_problem` do `routes.py`; `render_openapi()` · **Não criar:** rota de negócio; rota no `routes.py`
- **Fora do escopo:** rotas de envio, revisão e link público (ENV-01, REV-01)
- **Decisões relacionadas:** D4, D5
- **Pronto quando:** `pytest tests/api/test_api_demo_base.py -q` e `pytest tests/core/test_ambiente.py tests/web -q` passam

## [ ] T7 · Documentos
- **Critérios da ficha:** apoio a c1 a c12 (sem critério próprio)
- **Regra de negócio (em linguagem simples):** quem chega depois precisa achar, sem ler a migração, quais tabelas são de quem e quais contratos são v0.
- **Critérios de aceite:**
  - [ ] `docs/modulos/uploads.md`, `classification.md` e `review.md`: um parágrafo com as tabelas do módulo e "contratos: ver ficha produtora" (o `parsing.md` é da LEI-01)
  - [ ] `ARCHITECTURE.md` §8: linha com a exceção da DB-05 (modelos de quatro módulos, como a DB-01/A1), citando `DECISIONS.md` §16 F1; §6: uma linha por contrato (`format_brl`, `problem`), se a pergunta 4 for aprovada
  - [ ] Português do Brasil, sem dado real
- **Arquivos:** `docs/modulos/{uploads,classification,review}.md`, `ARCHITECTURE.md`
- **Fora do escopo:** editar `DECISIONS.md` ou `features/*.json`
- **Pronto quando:** `hx check-clean` sem achado

## [ ] T8 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK, suíte inteira (inclui `downgrade` dos testes antigos)
  - [ ] `hx feature verify DB-05` grava `passing`
  - [ ] `progress/DB-05.md` atualizado; PR fora do rascunho; RLS revisada por outra pessoa do turno
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify DB-05` terminam com código 0
