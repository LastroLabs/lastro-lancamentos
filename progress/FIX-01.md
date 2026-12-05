# FIX-01 · Correções herdadas

- Responsável: jvsauma · Branch: `feat/FIX-01-correcoes-herdadas` · Início: 05/12/2026
- Ficha: `features/FIX-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Corrigir três pendências herdadas: leituras do `registry` que devolvem vazio quando o id não é texto (c1), três variáveis do `.env` que chegam ao contêiner `api` (c2) e WEB-05 estável no mesmo processo (c3).

## Próxima ação
Commitar `features/FIX-01.json` (estado `passing` gravado pelo `hx feature verify`) e atualizar este arquivo; dar push de `ae438bd`; rodar `hx check-clean`; abrir o PR com o template de `.github/`. Se der tempo, fechar a T4 com 3 `hx verify` completos (como usuário, não root).

## Bloqueios e perguntas
- (nenhum). Pendência de prova do c3: as 20 execuções de `pytest tests/web -q` não foram feitas como o `hx verify` roda (ver Falhou).

## Feito
- 05/12 · S1 · c1: cherry-pick de `c16e44c` (`9b4d4f6`), só `registry/service.py`, 4 linhas.
- 05/12 · S1 · c2: três variáveis no `environment` do `api` em `docker-compose.yml` (`ae438bd`), com padrões 7, 20 e 20.
- 05/12 · S1 · `d6ccd83`: lint e formatação do teste do c2 (RUF100, PERF102, `ruff format`), só forma, autorizado pelo responsável.
- 05/12 · S1 · c3: nenhuma mudança de código; sem falha da WEB-05 reproduzida.

## Rodei
- 05/12 · S1 · testes do c1, c2 e `test_ambiente.py` → 7 passed.
- 05/12 · S1 · `pytest tests/web -q` ×9 (como root) → 9 de 9 verdes, 26 testes cada.
- 05/12 · S1 · `pytest -q` completo ×10 (como root) → 806 passed em todas, 2min20 a 2min52.
- 05/12 · S1 · `pytest -q` e `ruff check .` com `--user`, após `git pull origin developer` (já atualizada) → 806 passed, ruff limpo.
- 05/12 · S1 · `hx feature verify FIX-01` (rodado pelo dev) → gravou `passing` na ficha, commit `ae438bd`.

## Falhou
- 05/12 · S1 · `hx verify` (2×, rodado pelo dev): `test_web01_front_instala_lint_testes_e_build_no_conteiner` com `pnpm run build` exit 1. Causa: `web/dist` ficou com dono root porque eu rodei `docker compose run` sem `--user`; o `hx verify` roda como o usuário e o `rmtree(ignore_errors=True)` do teste não apaga. Removi `web/dist` (ignorado pelo git). Não é a instabilidade da WEB-05.
- 05/12 · S1 · por isso as execuções como root não provam o c3. Falta repetir como usuário (`--user "$(id -u):$(id -g)"`).

## Decisões
- 05/12 · S1 · editar `tests/harness/test_compose_env.py` só para lint e formatação, por pedido explícito do responsável (exceção pontual à regra 3), em commit separado.
- 05/12 · S1 · rodar o contêiner sempre com `--user uid:gid` (como o `hx`) para não criar arquivos de root em `web/`.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações