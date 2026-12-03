# INT-01 · Classificar o extrato logo depois do envio, completar o ambiente da demo e provar o fluxo de ponta a ponta

- Responsável: jvsauma · Branch: `feat/INT-01-classificar-o-extrato-logo-depois-do-env` · Início: 03/12/2026
- Ficha: `features/INT-01.json` (estado e critérios ficam lá; não repita aqui)

## Objetivo
Classificar o extrato em segundo plano logo depois do envio pelo link, dar ao contador as rotas de listar e reclassificar, completar o `hx demo setup` (plano e contas das regras) e entregar o `hx demo smoke`.

## Próxima ação
1. `hx verify` de novo (a última rodada foi antes do commit `b89cbc0`; o teste do OpenAPI deve passar agora).
2. T6: descrever setup completo e smoke em `docs/modulos/harness.md` (seção Demo); rodar o smoke real (`docker compose up -d --build --wait`, `hx fixtures build`, `hx demo pdf`, `hx demo setup`, `hx demo smoke`) e registrar o resultado aqui.
3. T7: `hx check-clean` e `hx verify` (o `feature verify` já gravou `passing`).

## Bloqueios e perguntas
- (nenhum)

## Feito
- 03/12 · S1 · T2: `api/statement_flow.py` (gancho agenda `classify_statement`; sessão própria, `use_firm`, tira revisadas, grava `concluida`/`falhou`, log só com tipo do erro e contagens).
- 03/12 · S1 · T3: `api/statement_routes.py` (`GET /clients/{id}/statements`, `POST .../statements/{sid}/classify`, `AuthorizedClient`); OpenAPI e `schema.d.ts` regenerados.
- 03/12 · S1 · T4 e T5: `tools/demo.py` (setup com plano e contas das regras, `multipart` à mão, `smoke`) e `tools/harness.py` (`hx demo smoke`).
- 03/12 · S1 · `api/app.py`: código do link mascarado também no log do `httpx` (c4).
- 03/12 · S1 · Commit `b89cbc0`. `tests/` não foi editado.

## Rodei
- 03/12 · S1 · `pytest tests/harness tests/api/test_api_demo_flow.py` → 229 passaram, 1 falhou (c4, antes da correção do log).
- 03/12 · S1 · `pytest` completo (após a correção) → 753 passaram; 4 falhas e 4 erros em `tests/web` (timeouts do `docker-proxy` e o teste do OpenAPI, que exige os arquivos gerados commitados).
- 03/12 · S1 · `ruff check .` → limpo.
- 03/12 · S1 · `hx verify` (rodado pelo dev, antes do commit) → 756 passaram, 1 falhou: `test_web01_cliente_da_api_gerado_do_openapi_e_estavel`, por os arquivos gerados ainda não estarem commitados.
- 03/12 · S1 · `hx feature verify INT-01` (rodado pelo dev no commit `b89cbc0`) → c1 a c9 `ok`; a ficha gravou `passing` com a evidência (feito pelo script, não à mão).
- Não rodei depois do commit: `hx verify`, `hx check-clean`, o smoke real.

## Falhou
- 03/12 · S1 · c4 falhava porque o log do `httpx` do `TestClient` trazia o código do link na URL. Corrigido mascarando o código no log do `httpx` (não editei o teste).
- 03/12 · S1 · `ruff format --check` acusa 56 arquivos (já era assim; o formatador não é exigido).

## Decisões
- 03/12 · S1 · Para o c4, mascarar no código em vez de editar o teste, porque `tests/` é proibido. Alternativa que o dev pode preferir em PR: filtrar só os loggers `lastro.*` no teste.
- 03/12 · S1 · Contas das regras gravadas no setup quando algum plano foi carregado ou o cadastro foi montado agora (o comando sobrescreve com o mesmo valor, então é idempotente).

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito (T6 e T7 pendentes)
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
