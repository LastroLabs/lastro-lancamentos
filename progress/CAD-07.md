# CAD-07 · Cadastrar os sócios do cliente e mostrá-los na ficha

- Responsável: marrathomaz · Branch: `feat/CAD-07-cadastrar-os-socios-do-cliente-e-mostra` · Início: 28/11/2026
- Ficha: `features/CAD-07.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O responsável ativo pelo cliente (contador ou chefe atribuído) cadastra e lista sócios pela API (`POST`/`GET /api/v1/clients/{client_id}/partners`) e visualiza os sócios na ficha do cliente (`GET /api/v1/clients/{client_id}`), com checagem de acesso antes da validação do nome e sem expor sócios na listagem geral (`GET /api/v1/clients`).

## Próxima ação
Atualizar no corpo do PR #96 o item `git diff 6ff0669 -- tests/` explicando os 2 arquivos da CAD-04 (+710 linhas) trazidos pelo merge `875a1d6` e restringindo a afirmação de "vazio" a `tests/registry/test_socios.py`, dar push nesta branch, comentar no PR #96 pedindo o aval de `@camposs04` para a exceção escrita ao `docs/SECURITY.md` §3 (CNPJs sintéticos com DV válido calculados em execução em `tests/registry/test_socios.py`) e solicitar reavaliação de `@RaissaOliveira19` nos itens abaixo de 2 (Verificação, Segurança e Documentação).

## Bloqueios e perguntas
- Exceção escrita ao `docs/SECURITY.md` §3 pendente de aval da responsável pelo documento (`@camposs04`) para os CNPJs sintéticos com DV válido calculados em tempo de execução em `tests/registry/test_socios.py` (nenhum literal válido commitado; arquivo mantido sem alterações para preservar a Regra 3 do `AGENTS.md` e `git diff 6ff0669 -- tests/registry/test_socios.py` vazio).
- `hx check-clean` roda localmente sem `LASTRO_NOMES_PROIBIDOS` definida (verificação local de nomes pulada; coberta pela CI `check-clean` no PR #96).

## Feito
- 28/11 · S1 · Feature iniciada (`da4a326`); plano e tarefas criados e confirmados em `planos/CAD-07/plan.md` e `planos/CAD-07/tasks.md` (`cc8a74d`).
- 29/11 · S2 · T1: escritos os 5 testes dos critérios c1–c5 e 5 testes adicionais em `tests/registry/test_socios.py`, commitados antes do código (`6ff0669`).
- 29/11 · S2 · T2–T5: implementados `PartnerSummary` e `ClientDetail` em `src/lastro/registry/contracts.py`; `insert_partner` e `list_partners` em `src/lastro/registry/repository.py`; `_require_client_access`, `list_partners`, `register_partner` e `get_client` (retornando `ClientDetail`) em `src/lastro/registry/service.py`; rotas `POST`/`GET /api/v1/clients/{client_id}/partners` e resposta da ficha em `src/lastro/api/routes.py`; regenerados `docs/api/openapi.json` e `web/src/api/schema.d.ts`; atualizados `docs/modulos/registry.md` e `ARCHITECTURE.md` §6 (`7b3cf25`).
- 29/11 · S2 · T6: evidência gravada em `features/CAD-07.json` por `hx feature verify CAD-07` (`1301a26`).
- 29/11 · S2 · Merge com `origin/developer` (`e5b7585`, CAD-04) no commit `875a1d6`, resolvendo conflitos em 8 arquivos: `ARCHITECTURE.md` (entradas da CAD-04 e da CAD-07 preservadas na §6); `docs/modulos/registry.md` (título e seções de contas bancárias e sócios unificados); `src/lastro/registry/contracts.py` (mantidos `PartnerSummary`/`ClientDetail` junto aos contratos da CAD-04); `src/lastro/registry/repository.py` (combinados imports e funções de sócios e contas bancárias); `src/lastro/registry/service.py` (combinados serviços e adaptado `_own_client` da CAD-04 para chamar `_require_client_access` em vez de `get_client`, preservando P-01/P-09 sem consultar `socio`); `src/lastro/api/routes.py` (combinados modelos Pydantic, handlers e rotas de sócios e contas bancárias); `docs/api/openapi.json` e `web/src/api/schema.d.ts` (unificados com rotas e tipos de CAD-04 e CAD-07).
- 30/11 · S3 · Ajustes da revisão do PR #96: detalhada em `planos/CAD-07/plan.md` (D4) a justificativa de reaproveitamento de `InvalidClientDataError` no 422 de `register_partner` e atualizada a nota de `_require_client_access` na seção da CAD-04 em `docs/modulos/registry.md` (`095f920`); reexecutada a verificação pós-merge e gravada a nova evidência em `features/CAD-07.json` (`30493b7`).
- 01/12 · S4 · Atualizado `progress/CAD-07.md` após a rubrica do PR #96 (HEAD `92a677e`): removida a pendência já resolvida da issue `contrato:` #99 (`contrato: registry.service.get_client (ClientSummary -> ClientDetail) e contratos de sócios (CAD-07)`) e da resposta anterior à revisão; reescritas `Próxima ação` e `Bloqueios e perguntas` refletindo a decisão de manter `tests/registry/test_socios.py` intacto e solicitar aval de `@camposs04` para exceção escrita ao `docs/SECURITY.md` §3.

## Rodei
- 29/11 · S2 · `hx feature verify CAD-07` (sobre o commit `7b3cf255d8eb`) → 5/5 critérios ok, evidência gravada em `features/CAD-07.json` (`1301a26`).
- 29/11 · S2 · `hx verify` (executado localmente pelo responsável) → ok.
- 29/11 · S2 · `git diff 6ff066956812 -- tests/` → vazio.
- 29/11 · S2 · `./tools/hx check-clean` (sem `LASTRO_NOMES_PROIBIDOS`) → 0 achado(s), `RESULTADO: OK` (verificação de nomes pulada).
- 30/11 · S3 · `docker compose run --rm -T dev pytest tests/registry/test_contas_bancarias.py tests/registry/test_contas_bancarias_corrida.py -q` (sobre `095f920`, pós-merge `875a1d6`) → `12 passed` em 53.99s.
- 30/11 · S3 · `./tools/hx verify` (sobre `095f920`, pós-merge `875a1d6`) → `[1/2] ruff check . OK`, `[2/2] pytest -q OK`, `RESULTADO: OK`.
- 30/11 · S3 · `./tools/hx feature verify CAD-07` (sobre `095f920ae3e8`, pós-merge `875a1d6`) → 5/5 critérios (`c1`–`c5`) ok, evidência atualizada em `features/CAD-07.json` (`30493b7`).
- 30/11 · S3 · `git diff 6ff0669 -- tests/registry/test_socios.py` → vazio.
- 30/11 · S3 · `./tools/hx check-clean` (sem `LASTRO_NOMES_PROIBIDOS`) → 0 achado(s), `RESULTADO: OK` (verificação de nomes pulada).
- 01/12 · S4 · `./tools/hx check-clean` (sem `LASTRO_NOMES_PROIBIDOS`) → 0 achado(s), `RESULTADO: OK` (verificação de nomes pulada).
- 01/12 · S4 · `git diff 6ff0669 -- tests/registry/test_socios.py` → vazio; `git diff --stat 6ff0669 -- tests/` → 2 arquivos da CAD-04 (`test_contas_bancarias.py` e `test_contas_bancarias_corrida.py`, +710 linhas vindas do merge `875a1d6`).
- 01/12 · S4 · `git diff --stat 095f920` → apenas `features/CAD-07.json` e `progress/CAD-07.md` alterados desde o último `hx verify` verde (`095f920`). `./tools/hx verify` não pôde ser reexecutado nesta sessão por indisponibilidade de Docker no ambiente.

## Falhou
- 29/11 · S2 · (nenhuma falha pendente na branch)
- 30/11 · S3 · (nenhuma falha pendente na branch)
- 01/12 · S4 · `./tools/hx verify` retornou `ERRO: Docker indisponível` no ambiente da sessão (sem alteração de código ou testes desde `095f920`).

## Decisões
- 28/11 · S1 · Rotas e campos em inglês sob `/api/v1/clients/{client_id}/partners` (`POST` 201, `GET` 200) e `partners` incluído em `GET /api/v1/clients/{client_id}`, mantendo `POST`/`GET /api/v1/clients` só com `id`, `name` e `cnpj` (`planos/CAD-07/plan.md`, pergunta 1 e D5).
- 28/11 · S1 · Sem restrição de unicidade para nome de sócio no mesmo cliente; homônimos são aceitos (`planos/CAD-07/plan.md`, pergunta 2).
- 28/11 · S1 · Nome aparado com `strip()` e limite máximo de 255 caracteres (422); `socio.nome_normalizado` gravado em maiúsculas, sem diacríticos (NFKD) e com espaços internos colapsados, sem importar `lastro.ai` (`planos/CAD-07/plan.md`, pergunta 3 e D3).
- 28/11 · S1 · Tela de front-end fora do escopo desta ficha; entregues API, `docs/api/openapi.json` e `web/src/api/schema.d.ts` (`planos/CAD-07/plan.md`, pergunta 4).
- 28/11 · S1 · Checagem de acesso (`_require_client_access` via `decide_access`) executada antes da validação do nome, com `PartnerRequest.name` sem `min_length` no Pydantic para garantir 403 antes de 422 (P-09, D2), reaproveitando os handlers RFC 9457 existentes (D4) e sem importar `lastro.access` no `registry` (D1).
- 30/11 · S3 · Mantido o reaproveitamento de `InvalidClientDataError` no 422 de `register_partner` (sem alterar código nem contratos) com a justificativa detalhada em `planos/CAD-07/plan.md` (D4): sócios integram o cadastro do cliente no `registry` e o handler RFC 9457 de 422 usa o título genérico `"Dados inválidos"` com `error.message` específico do sócio.
- 30/11 · S3 · Registrada a resolução do merge `875a1d6` em que `_own_client` (CAD-04) passou a chamar `_require_client_access` diretamente para manter a mesma regra de acesso P-01/P-09 sem a consulta extra em `socio` adicionada a `get_client`.
- 01/12 · S4 · Por decisão do responsável (`marrathomaz`), `tests/registry/test_socios.py` permanece sem alterações após `6ff0669` (Regra 3 do `AGENTS.md`, preservando `git diff 6ff0669 -- tests/registry/test_socios.py` vazio); o item de Segurança sobre CNPJs sintéticos com DV válido calculados em execução segue condicionado ao aval de `@camposs04` para exceção escrita ao `docs/SECURITY.md` §3.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
