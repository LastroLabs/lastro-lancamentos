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
Aguardar a nova rubrica do PR #105 e responder se houver ajuste; alguém com `LASTRO_NOMES_PROIBIDOS` definida roda `hx check-clean` para marcar a caixa do PR. Em seguida, CAD-06.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 02/12 · S1 · `POST` e `GET /api/v1/clients/{client_id}/chart-of-accounts`, serviço, repositório e contratos v0 no `registry`, `python-multipart` em `pyproject.toml` e `uv.lock`, OpenAPI e `schema.d.ts` regenerados, docs atualizadas (commit `302fa63`).
- 02/12 · S2 · revisão do PR #105 (Clareza e Segurança): `load_chart_of_accounts` passou a receber `read_data` (função assíncrona) e só lê o upload depois do `_own_client`; a rota passa o leitor em vez dos bytes. `registry.md` e `tasks.md` ajustados.
- 02/12 · S2 · este arquivo preenchido (a revisão apontou os marcadores do modelo, Documentação 0).
- 02/12 · S3 · 2ª rubrica do PR #105: teste da ordem 401/404/403 antes do erro de multipart e do limite do corpo em `tests/registry/test_plano_de_contas_ordem.py`, commit só de testes `b70bf19`.
- 02/12 · S3 · rota sem `File()`: recebe `Request`; `read_data` faz o parsing com `MultiPartParser` só depois do `_own_client`, sobre stream limitado a `MAX_CHART_BYTES` + 64 KiB; `CHART_TOO_LARGE_MESSAGE` no `registry`; corpo no OpenAPI via `openapi_extra`; `openapi.json` e `schema.d.ts` regenerados; `registry.md`, `ARCHITECTURE.md` §6 e plano (D7) atualizados (commit `734c184`).
- 02/12 · S3 · D7 e exceção à regra 3 aprovadas por caio-nascime (commit `f4acdbd`); push da branch e comentário de resposta à 2ª rubrica no PR #105.
- 02/12 · S4 · merge da `developer` (ACE-03, ACE-04, ACE-05, harness e fichas da demo): conflito no import de `datetime` em `api/routes.py` resolvido pela união; `openapi.json` e `schema.d.ts` regenerados com `gerar:api` (commit `0276677`).

## Rodei
- 02/12 · S1 · `hx feature verify CAD-05` → c1 a c7 ok, `passing`, no commit `302fa63`
- 02/12 · S2 · `hx verify` antes de reconstruir a imagem → falhou: `python-multipart` ausente na imagem `dev` (44 erros nos testes de rotas)
- 02/12 · S2 · `docker compose build dev` e `hx verify` → `ruff` OK; 589 passed, 1 failed (o de `CLA-02.json`, acima)
- 02/12 · S2 · `hx feature verify CAD-05` → c1 a c7 ok, no commit `e300370`
- 02/12 · S3 · `pytest tests/registry/test_plano_de_contas_ordem.py` antes do ajuste → 1 failed (400 `Missing boundary in multipart.` em vez de 401), 1 passed (o do limite, que já valia pelo leitor)
- 02/12 · S3 · depois do ajuste: `pytest tests/registry/test_plano_de_contas.py tests/registry/test_plano_de_contas_ordem.py` → 13 passed; `ruff check .` → OK
- 02/12 · S3 · `pnpm run gerar:api` (no container) → `openapi.json` e `schema.d.ts` regenerados
- 02/12 · S3 · `hx verify` (com os não rastreados guardados em `git stash -u`) → ruff OK, pytest OK
- 02/12 · S3 · `hx feature verify CAD-05` → c1 a c7 ok, no commit `734c184`
- 02/12 · S3 · `hx check-clean` → 0 achados (verificação de nomes pulada: `LASTRO_NOMES_PROIBIDOS` não definida)
- 02/12 · S3 · `git push` → `e4e0a9f..f4acdbd`; `gh pr comment 105` → comentário publicado
- 02/12 · S4 · depois do merge: `hx verify` → ruff OK, pytest OK; `hx feature verify CAD-05` → c1 a c7 ok, no commit `0276677`

## Falhou
- 02/12 · S2 · `hx verify` na primeira tentativa: imagem `dev` antiga, sem `python-multipart`; resolvido com `docker compose build dev` (previsto no plano, T2).
- 02/12 · S2 · `test_campo_extra_recusado`: falha pela ficha local `features/CLA-02.json`, não rastreada e não commitada por mim. Só local; a CI passou. Na S3, rodei com esses arquivos guardados.
- 02/12 · S3 · 2ª rubrica do PR #105 (6/12): o ajuste da S2 só adiou o `file.read()`. Com `File()`, o FastAPI faz o parsing do multipart antes das dependências: sem sessão e com multipart sem boundary, 400 em vez de 401; o upload ia para arquivo temporário antes do 404/403; o limite não valia para o corpo recebido.

## Decisões
- 02/12 · S1 · ver `planos/CAD-05/plan.md` (D1 a D5).
- 02/12 · S2 · `read_data` por parâmetro (e não checar o acesso na rota) porque o `api/` não consulta o `registry` fora do serviço; mantém 401 → 404/403 → leitura do TXT → 422, como a D2 do plano diz.
- 02/12 · S3 · D7 do plano (aprovada por caio-nascime em 02/12, com a exceção à regra 3 do teste extra): rota lê o corpo por `Request` depois do acesso, com limite no recebimento; margem de 64 KiB é técnica (enquadramento multipart). Corpo grande → 422 com a mesma mensagem do leitor; multipart malformado → 422 de arquivo ausente. `max_body_size` sozinho não corrigia a ordem.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações