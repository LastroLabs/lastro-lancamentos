# Plan — DB-05 · Preparar a base da demo: tabelas do envio, da classificação e da revisão com RLS, dependências, roteadores novos e dinheiro formatado

**Status:** pronto para revisão
**Branch:** feat/DB-05-preparar-a-base-da-demo-tabelas-do-envio · **Data:** 02/12/2026 · **Responsável:** jvsauma
**Tasks:** planos/DB-05/tasks.md

## 1. A decidir (humano)
Nenhuma pergunta em aberto: as 4 foram respondidas em 02/12 (ver seção 5).
Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma obrigatória. Opcional: citar em c2 que cada tabela também tem a política `acesso_do_dono` (o teste não deve exigir "uma só política").

## 2. Decisões tomadas pelo agente
### D1 · Dependências: só acrescentar o que ainda não estiver no `pyproject.toml` na hora da T5 (regra 12)
- **Alternativas:** A) `python-multipart` e `httpx` direto no PR · B) esperar CAD-05 e IA-05 · C) acrescentar só o que faltar, conferindo com `grep` e `uv lock` sem `--upgrade`
- **Escolhida:** C — **motivo:** CAD-05 (PR #105, não mergeada) põe o `python-multipart` e IA-05 move o `httpx`; os dois PRs juntos duplicam a linha (alerta 3 do README). Hoje o `httpx>=0.28` está só no grupo `dev` e o `python-multipart` não existe.
- **Comparação (regra 12):** `python-multipart` é o que o FastAPI exige para `UploadFile` e `Form`; não há alternativa real. `httpx` já está no projeto (cliente do `TestClient`, transporte falso para teste); mudar de grupo não traz dependência nova. Licença e manutenção: **não verificadas na web**, sem pesquisa externa (a escolha é imposta pelo FastAPI); conferir no `uv.lock`.
- **Impacto:** T5, c9.
- [x] confirmar
### D2 · Nomes de restrição escritos por inteiro e curtos (≤ 63), espelhados nos modelos
- **Alternativas:** A) deixar a `naming_convention` gerar · B) nome explícito curto, como `fk_link_cliente_competencia` (DB-03/D4) · C) só nos nomes longos
- **Escolhida:** B — **motivo:** o PostgreSQL trunca em 63 e o nome truncado diverge do modelo; foi o que a DB-03/D4 e a DB-04/D5 resolveram.
- **Impacto:** T2, T3. · [x] confirmar
### D3 · Unicidade parcial com `create_index(unique=True, postgresql_where=...)`, e `Index(..., unique=True, postgresql_where=...)` no modelo
- **Alternativas:** A) `UniqueConstraint` (não aceita `WHERE`) · B) índice único parcial · C) trigger
- **Escolhida:** B — **motivo:** é o que expressa "uma sugestão atual" e "uma regra ativa" por linha. Impacto: T2, T3, c5. · [x] confirmar
### D4 · O c11 lê `module.router` e `module.ERROR_HANDLERS` na chamada do `create_app()`
- **Alternativas:** A) `from ... import router` · B) atributo do módulo na hora da chamada
- **Escolhida:** B — **motivo:** o teste troca os dois com `monkeypatch`; com A a troca não vale. Impacto: T6, c11. · [x] confirmar
### D5 · `_problem = problem` fica como alias no `routes.py`
- **Escolhida:** manter o alias — **motivo:** o diff do `routes.py` fica mínimo (≈20 chamadas) e o `Problem` do OpenAPI não muda de nome. Impacto: T6, c10. · [x] confirmar
### D6 · Teste do c7 usa banco próprio (`fresh_database`), não o modelo compartilhado
- **Motivo:** o downgrade altera o banco; o modelo compartilhado é clonado por teste e não pode mudar. Impacto: T1, c7. · [x] confirmar

## 3. Resumo e abordagem
Primeira ficha da demo: cria a migração `0009` com 7 tabelas com RLS forçada, os modelos ORM, o esqueleto dos módulos, três roteadores vazios, `api/problems.py`, `core/money.py` e as duas dependências. Sem regra de negócio: é estrutura para as outras fichas empilharem.
Ordem: (1) testes e os 5 `conftest.py` das pastas novas, commit só de testes; (2) `0009` e downgrade, e empurrar a branch (as fichas ENV-01 e CLA-01 empilham nela); (3) modelos e esqueletos; (4) `format_brl`; (5) dependências; (6) API; (7) docs; (8) verificação. Como a ACE-05 já está na `developer` (#104), a T6 não espera mais.

## 4. Contexto encontrado
- **Planos lidos (`depende_de`):** `planos/NUC-01`, `NUC-03` (aguarda aprovação da §8, mas D1 a D6 valem pelo `DECISIONS.md` §10), `DB-03` e `DB-04` (aprovados). Nenhum fora de `depende_de`. `progress/DB-04.md` lido.
- **Dependências:** NUC-01, NUC-03, DB-03 e DB-04 estão `passing`.
- **DECISIONS lidas:** `NUC-03/R4` (não lê `usuario` inteiro; não afeta, só `membro`), `DB-03/B2`, `DB-04/T6`, `T12` (lista fechada de testes antigos editáveis; nenhum da DB-05), `D-G`, `D3`, `D8`, `D10`, `D14`, `F1` e `F2` (§16). F1 e F2: ficha grande e mexe em vários módulos não é achado.
- **Contexto (`docs/contexto/DB-05.md`, README) conferido com o código:**
  - **Confere:** helpers `_uuid`, `_id`, `_fk`, `_pk` em `migrations/versions/0004`; laço de RLS e `CURRENT_FIRM` em `0005`; última revisão `0008`; `Base` em `core/models.py`; `use_firm` e `Database` em `core/db.py`; `PROBLEM_JSON` (routes.py:70), `Problem` (:140), `_problem` (:342); `ALTER DEFAULT PRIVILEGES` da `0001` dá os privilégios ao `lastro_app` (sem `GRANT`); `tests/registry/conftest.py` como molde; PK de `conta_bancaria`, `link_cliente`, `competencia` e `membro` como o contexto descreve; `parsing/__init__.py` já existe.
  - **Divergente (benigno):** o contexto manda esperar o merge da ACE-05 para mover o `_problem`. O `git log` mostra a ACE-05 (#104) já na `developer` e `get_clock` no `routes.py`. Vale o código: T6 pode andar já.
  - **Divergente (a conferir):** `tests/api`, `classification`, `parsing`, `review` e `uploads` existem sem `conftest.py`; só `access`, `core` e `registry` têm.
  - **Não verificável:** `python-multipart` e `httpx` nos PRs #105 e da IA-05 (branches remotas, não lidas).
- **Reaproveitar:** `migrations/versions/0004` (helpers) e `0005` (laço RLS); `tests/core/conftest.py` (`fresh_database`, `migrated_database`, `run_alembic_upgrade`); `tests/core/test_isolamento_banco.py` (como testar RLS); `api/export_openapi.py::render_openapi`.
- **Não criar:** repositório ou serviço de tabela nova; arquivo em `parsing/` (é da LEI-01); `pg_trgm`, `tarefa`, `pergunta`, `exportacao`, saldo inicial (D-G); migração além da `0009` (D14); `GRANT` (já vem por padrão); FK de `conta_codigo` para `conta_contabil` (D3).
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 02/12 · Perguntas 1 a 4 e decisões D1 a D6: **aceitas como sugeridas, por jvsauma**, com a condição de que nada delas empurre trabalho para outras features. Conferido:
  - P1 (confirmar D3, D8, D10, D14 e F1): é ato humano no PR, não trabalho de outra ficha.
  - P2 (revisão dos testes): feita no turno, dentro da própria DB-05.
  - P3 (casos extras de teste): ficam em c3 e c6, em `tests/` desta ficha.
  - P4 (linhas no `ARCHITECTURE.md` §6 e em `docs/modulos/`): só dos contratos que a DB-05 cria (`format_brl`, `problem`). Não escrever contrato de ENV-01, CLA-01 e outras; o `parsing.md` continua da LEI-01.
  - D1: a DB-05 acrescenta só o que falta. Se mergear depois da CAD-05 ou da IA-05, apaga a linha duplicada no próprio PR. Não mexe no PR delas; o `docker compose build dev` é só um aviso, não tarefa.
  - D2 a D6: tudo dentro dos arquivos da DB-05.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Decisões D3, D8, D10, D14 e F1 ainda "proposta" (pergunta 1) | ATENÇÃO | c1, c4, c5 |
| 2 | Restrições do contexto sem teste na ficha (pergunta 3) | ATENÇÃO | c3, c6 |
| 3 | Revisão dos testes × prazo da `0009` (pergunta 2) | ATENÇÃO | todos |
| 4 | Contratos `format_brl` e `problem` sem linha no §6 (pergunta 4) | ATENÇÃO | c10, c12 |
| 5 | Contexto desatualizado sobre a ACE-05 (§4) | ATENÇÃO | c10, c11 |
| 6 | c9 depende de PRs de outras fichas (#105, IA-05); com a D1 não bloqueia | ATENÇÃO | c9 |
| 7 | c2 diz "cada uma com a política `isolamento_escritorio`"; existe também `acesso_do_dono` | ATENÇÃO | c2 |
Tamanho e vários módulos: coberto por F1, não é achado. Sem dado real nas fichas e exemplos (nomes `ESC-1`, `EMP-1`, id `F220920030` inventado).

## 7. Riscos
- **Downgrade da `0009` quebra testes antigos** (`downgrade 0003`, `0002` e `0001` a partir do `head`) → a T2 roda `downgrade -1` e `upgrade head` à mão e a T8 roda a suíte inteira; falha em teste antigo é erro da implementação, não autorização para editar (T12 é lista fechada).
- **Modelo de um módulo aponta por nome para tabela de outro** (`"movimentacao.escritorio_id"`): o ORM só resolve se os dois módulos forem importados → `access` já faz o mesmo com `cliente`; o c8 importa as 7 classes; avisar no `docs/modulos/` que quem usa só um modelo importa o do módulo dono.
- **FK sem `cliente_id`** deixaria ligar linha ao extrato de outro cliente → toda FK usa o escopo `(escritorio_id, cliente_id, ...)`; pergunta 3 prova isso.
- **Conflito com CAD-05 e IA-05** em `pyproject.toml` e `uv.lock` → D1; depois do merge, `grep -n multipart pyproject.toml` e `uv lock` sem `--upgrade`.
- **`openapi.json` muda** ao mover `Problem` → T6 roda `cd web && pnpm run gerar:api`; qualquer diferença é sinal de erro.
- **Dado real:** as colunas `descricao` e `nome_arquivo` guardam dado real em produção, nunca no repositório → testes só com texto inventado; logs sem esses campos (R9).

## 8. Aprovação
- [x] Perguntas respondidas (sem BLOQUEANTE)
- [x] Decisões do agente confirmadas (D1 a D6)
- [x] Plan e tasks revisados por <João> em 02/12
