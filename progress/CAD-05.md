# CAD-05 · Carregar o plano de contas do cliente por arquivo TXT

- Responsável: marrathomaz · Branch: `feat/CAD-05-carregar-o-plano-de-contas-do-cliente-po` · Início: 02/12/2026
- Ficha: `features/CAD-05.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O contador (ou o chefe atribuído a si) carrega o plano de contas do cliente em TXT de 78 colunas e o consulta. Cada carga publica nova versão, sem apagar o histórico, e remapeia ou limpa as contas de configuração e bancárias do cliente (P-11).

## Próxima ação
Commitar os ajustes da revisão do PR #105, rodar `hx feature verify CAD-05` (a ficha aponta para o commit `302fa63`) e pedir nova rubrica à revisora. Depois, CAD-06.

## Bloqueios e perguntas
- `hx verify` falha só em `tests/harness/test_validacao_lote.py::test_campo_extra_recusado`, por causa de `features/CLA-02.json` não rastreado no meu diretório (depende de `CLA-01`, que não existe). Não é desta feature.

## Feito
- 02/12 · S1 · `POST` e `GET /api/v1/clients/{client_id}/chart-of-accounts`, serviço, repositório e contratos v0 no `registry`, `python-multipart` em `pyproject.toml` e `uv.lock`, OpenAPI e `schema.d.ts` regenerados, docs atualizadas (commit `302fa63`).
- 02/12 · S2 · revisão do PR #105 (Clareza e Segurança): `load_chart_of_accounts` passou a receber `read_data` (função assíncrona) e só lê o upload depois do `_own_client`; a rota passa o leitor em vez dos bytes. `registry.md` e `tasks.md` ajustados.
- 02/12 · S2 · este arquivo preenchido (a revisão apontou os marcadores do modelo, Documentação 0).

## Rodei
- 02/12 · S1 · `hx feature verify CAD-05` → c1 a c7 ok, `passing`, no commit `302fa63`
- 02/12 · S2 · `hx verify` antes de reconstruir a imagem → falhou: `python-multipart` ausente na imagem `dev` (44 erros nos testes de rotas)
- 02/12 · S2 · `docker compose build dev` e `hx verify` → `ruff` OK; 589 passed, 1 failed (o de `CLA-02.json`, acima)

## Falhou
- 02/12 · S2 · `hx verify` na primeira tentativa: imagem `dev` antiga, sem `python-multipart`; resolvido com `docker compose build dev` (previsto no plano, T2).
- 02/12 · S2 · `test_campo_extra_recusado`: falha pela ficha local `features/CLA-02.json`, não rastreada e não commitada por mim.

## Decisões
- 02/12 · S1 · ver `planos/CAD-05/plan.md` (D1 a D5).
- 02/12 · S2 · `read_data` por parâmetro (e não checar o acesso na rota) porque o `api/` não consulta o `registry` fora do serviço; mantém 401 → 404/403 → leitura do TXT → 422, como a D2 do plano diz.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações