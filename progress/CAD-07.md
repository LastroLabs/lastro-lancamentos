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
Abrir a issue `contrato:` para a mudança de retorno de `registry.service.get_client` (`ClientSummary` → `ClientDetail`), commitar este arquivo e abrir o PR para `developer` (confirmando `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida localmente ou na CI).

## Bloqueios e perguntas
- Issue `contrato:` pendente de abertura para avisar os donos de `ACE-03` (`@arthurlleite`) e `CAD-06` (`@RaissaOliveira19`) sobre a alteração do contrato v0 de `get_client`.
- `hx check-clean` rodou localmente sem `LASTRO_NOMES_PROIBIDOS` definida; a conferência de nomes fica para execução com a variável definida ou na CI.

## Feito
- 28/11 · S1 · Feature iniciada (`da4a326`); plano e tarefas criados e confirmados em `planos/CAD-07/plan.md` e `planos/CAD-07/tasks.md` (`cc8a74d`).
- 29/11 · S2 · T1: escritos os 5 testes dos critérios c1–c5 e 5 testes adicionais em `tests/registry/test_socios.py`, commitados antes do código (`6ff0669`).
- 29/11 · S2 · T2–T5: implementados `PartnerSummary` e `ClientDetail` em `src/lastro/registry/contracts.py`; `insert_partner` e `list_partners` em `src/lastro/registry/repository.py`; `_require_client_access`, `list_partners`, `register_partner` e `get_client` (retornando `ClientDetail`) em `src/lastro/registry/service.py`; rotas `POST`/`GET /api/v1/clients/{client_id}/partners` e resposta da ficha em `src/lastro/api/routes.py`; regenerados `docs/api/openapi.json` e `web/src/api/schema.d.ts`; atualizados `docs/modulos/registry.md` e `ARCHITECTURE.md` §6 (`7b3cf25`).
- 29/11 · S2 · T6: evidência gravada em `features/CAD-07.json` por `hx feature verify CAD-07` (`1301a26`).

## Rodei
- 29/11 · S2 · `hx feature verify CAD-07` (sobre o commit `7b3cf255d8eb`) → 5/5 critérios ok, evidência gravada em `features/CAD-07.json` (`1301a26`).
- 29/11 · S2 · `hx verify` (executado localmente pelo responsável) → ok.
- 29/11 · S2 · `git diff 6ff066956812 -- tests/` → vazio.
- 29/11 · S2 · `./tools/hx check-clean` (sem `LASTRO_NOMES_PROIBIDOS`) → 0 achado(s), `RESULTADO: OK` (verificação de nomes pulada).

## Falhou
- 29/11 · S2 · (nenhuma falha pendente na branch)

## Decisões
- 28/11 · S1 · Rotas e campos em inglês sob `/api/v1/clients/{client_id}/partners` (`POST` 201, `GET` 200) e `partners` incluído em `GET /api/v1/clients/{client_id}`, mantendo `POST`/`GET /api/v1/clients` só com `id`, `name` e `cnpj` (`planos/CAD-07/plan.md`, pergunta 1 e D5).
- 28/11 · S1 · Sem restrição de unicidade para nome de sócio no mesmo cliente; homônimos são aceitos (`planos/CAD-07/plan.md`, pergunta 2).
- 28/11 · S1 · Nome aparado com `strip()` e limite máximo de 255 caracteres (422); `socio.nome_normalizado` gravado em maiúsculas, sem diacríticos (NFKD) e com espaços internos colapsados, sem importar `lastro.ai` (`planos/CAD-07/plan.md`, pergunta 3 e D3).
- 28/11 · S1 · Tela de front-end fora do escopo desta ficha; entregues API, `docs/api/openapi.json` e `web/src/api/schema.d.ts` (`planos/CAD-07/plan.md`, pergunta 4).
- 28/11 · S1 · Checagem de acesso (`_require_client_access` via `decide_access`) executada antes da validação do nome, com `PartnerRequest.name` sem `min_length` no Pydantic para garantir 403 antes de 422 (P-09, D2), reaproveitando os handlers RFC 9457 existentes (D4) e sem importar `lastro.access` no `registry` (D1).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
