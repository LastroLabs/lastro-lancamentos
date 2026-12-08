# Plan — ACE-03 · Mostrar a cada contador só os clientes da sua carteira

**Status:** aprovado
**Branch:** feat/ACE-03-mostrar-a-cada-contador-so-os-clientes-d · **Data:** 30/11/2026 · **Responsável:** arthurlleite
**Tasks:** planos/ACE-03/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | A lista do **contador** também traz `responsible` (que é ele mesmo)? A c6 só fala da lista do chefe. | ATENÇÃO | Sim: a mesma forma para os dois papéis. Um modelo de resposta só; o front não precisa tratar dois formatos. | arthurlleite |
| 2 | Cliente com atribuição aberta para um membro **inativado** (P-10 em aberto): o que a lista mostra em `responsible`? | ATENÇÃO | `null`, como já faz `GET /clients/{id}/assignment` (ACE-02, `get_responsible`). A regra de acesso da P-09 continua decidindo quem abre. | arthurlleite |
| 3 | `GET /clients/{id}` (abrir cliente) também ganha `responsible`? | ATENÇÃO | Não. A c8 pede só nome e CNPJ no detalhe, e o `POST` e o detalhe seguem com `{id, name, cnpj}` (CAD-03 testa as chaves exatas do `POST`). | arthurlleite |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma obrigatória. Opcional, pela nota (b) de `planos/CAD-03/plan.md`: dizer na descrição que c1–c5, c7 e c8 só provam por teste o que a CAD-03 já entregou, e que o código novo é a c6.

## 2. Decisões tomadas pelo agente
### D1 · Novo modelo de item da lista, sem mexer em `ClientResponse`
- **Alternativas:** A) `ClientListItem(id, name, cnpj, responsible)` só na lista · B) acrescentar `responsible` em `ClientResponse` (lista, detalhe e `POST`)
- **Escolhida:** A — **motivo:** B muda a resposta do `POST`, que `test_chefe_cadastra_cliente_que_aparece_na_lista` (CAD-03, `passing`) confere com `set(body) == {"id", "name", "cnpj"}`; a regra 3 proíbe mexer nesse teste.
- **Fontes:** `tests/registry/test_cliente.py:215` (repo)
- **Impacto:** T3; c6, c8
- [x] confirmar

### D2 · O responsável vem do `access`, por uma função nova que lê só colunas
- **Alternativas:** A) `access.service.responsibles_of(db, firm_id, client_ids) -> dict[str, Responsible | None]`, que junta `responsible_member_ids` com `repository.list_people` · B) mudar o contrato `FindResponsibles` do `registry` para devolver nome e usuário · C) consulta nova em `registry` que lê `usuario`
- **Escolhida:** A — **motivo:** não muda contrato v0 (`ClientSummary`, `responsible_member_ids`, `FindResponsibles`), o `registry` continua sem ler `atribuicao` nem `usuario` (plan CAD-03, D3) e `list_people` já segue a NUC-03/R4 (`select` de colunas). São duas consultas por lista (atribuições abertas e pessoas ativas), sem N+1.
- **Fontes:** `src/lastro/access/repository.py` (`_active_people`, `list_people`), `DECISIONS.md` ACE-03/A1 (repo)
- **Impacto:** T2, T3; c6, c8
- [x] confirmar

### D3 · Testes montam o estado com a rota da ACE-02 para atribuir
- **Alternativas:** A) escritórios, pessoas e clientes por SQL como superusuário (como `test_cliente.py`) e atribuição por `POST /api/v1/clients/{id}/assignment` · B) tudo por SQL
- **Escolhida:** A — **motivo:** a atribuição passa pelo caminho real (regras da ACE-02) e o teste não depende das colunas de `atribuicao`. Senhas geradas na hora; CNPJ com DV calculado no teste (SECURITY §3).
- **Fontes:** `tests/registry/test_cliente.py` (`_add_firm`, `_insert_client`), `docs/modulos/access.md` (rotas da ACE-02)
- **Impacto:** T1
- [x] confirmar

## 3. Resumo e abordagem
A CAD-03 já filtra a lista pela regra da P-09 e já devolve o 404 igual e o 403 do chefe não atribuído. A ACE-03 prova esse comportamento com os 8 testes da ficha e entrega o que falta: o responsável ativo (id, nome e usuário, ou `null`) em cada item da lista.
Ordem: T1 testes (só c6 e a parte da lista de c8 devem falhar hoje) → commit só de testes → T2 função `responsibles_of` no `access` → T3 modelo `ClientListItem` e rota `GET /clients` → T4 OpenAPI e cliente do front regenerados → T5 docs → T6 verificação.

## 4. Contexto encontrado
- **Planos lidos:** `planos/ACE-02/plan.md` (aprovado), `planos/NUC-02/plan.md` (aprovado), `planos/CAD-03/plan.md` (aprovado; fora de `depende_de`, lido porque mexe nas mesmas rotas `/clients`), `planos/NUC-03/plan.md` (só pela R4).
- **DECISIONS.md:** P-09 (lista do chefe com id, nome, CNPJ e responsável; 403 "Atribua este cliente a você para fazer isso."), D-07, D-09, P-03, NUC-03/R4 e ACE-03/A1 (ler `usuario` só por colunas), ACE-02/F5 (rotas e campos em inglês; `responsible` com `id`, `name`, `username`).
- **Conferência com o código:** `registry.service.list_clients` filtra com `filter_visible_clients` e ordena por nome — **confere**. `registry.service.get_client` dá `ClientNotAssignedError` (403) e `ClientNotFoundError` (404) — **confere**. `api.routes.ResponsibleResponse(id, name, username)` existe (ACE-02) — **confere**, será reaproveitado.
- **Dependências:** ACE-02 `passing` (atribuição e `Responsible`), NUC-02 `passing` (`decide_access`, `filter_visible_clients`).
- **Reaproveitar:** `responsible_member_ids`, `repository.list_people`, `Responsible`, `ResponsibleResponse`, `require_signed_in_member`, `_membership`.
- **Não criar:** regra de acesso nova, migração, consulta a `usuario` fora do `access`, rota nova.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 30/11 · Pergunta 1: a lista do contador também traz `responsible`, na mesma forma da do chefe (arthurlleite).
- 30/11 · Pergunta 2: responsável inativado aparece como `null` na lista (arthurlleite).
- 30/11 · Pergunta 3: `GET /clients/{id}` e `POST /clients` continuam com `{id, name, cnpj}` (arthurlleite).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | c1–c5, c7 e c8 (parte do detalhe) já passam pelo código da CAD-03; a verificação prova, mas não há código novo para eles | ATENÇÃO | c1–c5, c7, c8 |
| 2 | 8 critérios: acima de 4, mas só um módulo de código novo e uma rota; cabe numa sessão de implementação | ATENÇÃO | — |
| 3 | A ficha diz "nome" e "usuário"; a API usa `name` e `username` (ACE-02/F5) | ATENÇÃO | c6, c8 |

## 7. Riscos
- Ler `User` inteiro pelo ORM dá erro de permissão (500) com a RLS → só `list_people`/colunas (ACE-03/A1).
- Mudar a rota sem regenerar `docs/api/openapi.json` e `web/src/api/schema.d.ts` quebra `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` → T4.
- Responsável de outro escritório na resposta → `responsibles_of` recebe o escritório da sessão e `list_people` filtra por ele.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Decisões do agente confirmadas
- [x] Plan e tasks revisados por arthurlleite em 30/11
