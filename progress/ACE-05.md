# ACE-05 · Gerar link do cliente com validade e permitir invalidar

- Responsável: camposs04 · Branch: `feat/ACE-05-gerar-link-do-cliente-com-validade-e-per` · Início: 01/12/2026
- Ficha: `features/ACE-05.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O responsável ativo gera um link de 43 caracteres para uma competência, com validade de `LASTRO_LINK_DIAS`, e pode invalidá-lo; o cliente abre sem login e vê só o próprio cliente e a competência.

## Próxima ação
Nova revisão do PR #104 pela rubrica, depois da D12 confirmada e do corpo do PR atualizado. Responder a ACE-05/Q3 (faixa da competência) com o produto.

## Bloqueios e perguntas
- ACE-05/Q3 (`DECISIONS.md`): faixa de competência aceita ao gerar o link, `[definir]` pelo produto. Até lá, a faixa é livre (ACE-05/R5).
- A revisão humana dos testes de c9 a c11 aconteceu depois do código (`e46cd08` antes de `1e11974`); isso não se corrige mais e está explicado no PR.

## Feito
- 01/12 · S2 · T2: `LASTRO_LINK_DIAS` (padrão 7, ≥ 1) em `core/config.py` e `.env.example`; `get_clock` em `api/routes.py`; contratos `IssuedClientLink`, `OpenedClientLink`, `InvalidClientLinkError`.
- 01/12 · S2 · T3: repositório da competência (cria ou reaproveita no conflito), do link e da busca por `buscar_link_por_hash`.
- 01/12 · S2 · T4 e T5: `issue_client_link`, `revoke_client_link`, `open_client_link` em `access/service.py`; `registry.service.client_name`.
- 01/12 · S2 · T6: três rotas, handler "Link inválido", OpenAPI e `schema.d.ts` gerados de novo, `ARCHITECTURE.md` §6, `docs/modulos/access.md` e `registry.md`.
- 02/12 · S3 · T8: `_MaskLinkCode` (`logging.Filter`) em `api/app.py`, instalado uma vez por `create_app` no logger `uvicorn.access`; troca o segmento depois de `/api/v1/publico/` por `***`.
- 02/12 · S3 · T10: `registry.client_name` só devolve cliente ativo (`find_active_client_name`); `access.repository.has_active_responsible` (atribuição aberta, `membro.ativo` e `usuario.ativo`); `open_client_link` recusa nos três casos com o mesmo `InvalidClientLinkError`.
- 02/12 · S3 · T11: `api/public_limit.py` (`PublicLinkLimiter`), `LASTRO_LINK_TENTATIVAS` em `core/config.py` e `.env.example`, 429 com `Retry-After` na rota pública; OpenAPI e `schema.d.ts` gerados de novo; `docs/modulos/access.md` e `ARCHITECTURE.md` atualizados.
- 02/12 · S3 · T9: custo do c1 medido (ver "Rodei").
- 02/12 · S4 · T12: testes extras no fim de `tests/access/test_link_cliente.py` (`eec44a0`); varredura 1x por minuto e teto de 10.000 IPs no `PublicLinkLimiter` (`c6de729`); docs dos comentários 2, 4 e 5 (`81ddd14`, `1625c8d`, `d4edc33`); D12 e T12 (`288d71d`); issue `contrato:` #119 para a revisão da Raissa.

## Rodei
- 01/12 · S2 · `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` → 10 passed em 33,5 s (o c1 ainda sem `--durations`; medir na T9).
- 01/12 · S2 · `docker compose run --rm dev pytest tests/core -q` (T2) → 30 passed.
- 01/12 · S2 · `git diff e5b6879 -- tests/` → vazio.
- 01/12 · S2 · `hx check-clean` com a lista de nomes carregada → 0 achados, OK.
- 01/12 · S2 · `hx verify` (1ª) → ruff OK; pytest 588 passed, 1 failed (`test_web01_front_instala_lint_testes_e_build_no_conteiner`).
- 01/12 · S2 · `hx verify` (2ª, depois de apagar `web/dist`) → ruff OK, pytest OK, RESULTADO: OK.
- 02/12 · S3 · testes novos de c9, c10 e c11 antes do código → 3 failed pelo motivo esperado (código no log, cliente inativo abre, sem limite de tentativas). Commit só de testes: `e46cd08`.
- 02/12 · S3 · `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` depois do código → 13 passed em 102,8 s.
- 02/12 · S3 · `docker compose run --rm dev pytest tests/access/test_link_cliente.py::test_link_gerado_tem_codigo_imprevisivel -q --durations=1` (T9) → 1 passed; o teste do c1 leva 79 s sozinho (1000 gerações pela API).
- 02/12 · S3 · `hx verify` na branch antes da rodada (só c1 a c8, depois do merge da `developer`) → RESULTADO: OK.
- 02/12 · S3 · `hx verify` depois do código → ruff OK, pytest OK, RESULTADO: OK.
- 02/12 · S3 · `hx check-clean` → 0 achados, mas a verificação de nomes foi pulada (`LASTRO_NOMES_PROIBIDOS` não definida nesta máquina).

- 02/12 · S4 · `hx verify` depois do `pull` (HEAD 97cf7e8), antes das mudanças → RESULTADO: OK.
- 02/12 · S4 · testes extras antes do código → 2 failed, 8 passed. Falharam os dois do limitador: a varredura rodava a cada chamada (2 IPs em vez de 3) e não havia teto (10.052 IPs). Os 8 dos caminhos de erro já passavam.
- 02/12 · S4 · `pytest tests/access/test_link_cliente.py -k "limitador or bloqueia_ip"` depois do código → 3 passed.
- 02/12 · S4 · `hx verify` → ruff OK, pytest OK, RESULTADO: OK.
- 02/12 · S4 · `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` carregada → 0 achados, OK.
- 02/12 · S4 · `hx feature verify ACE-05` → c1 a c11 OK, RESULTADO: OK; estado continua `passing`.

## Falhou
- 01/12 · S2 · 1º `hx verify`: o `vite build` não sobrescreveu `web/dist`, que pertencia ao root (sobra de uma execução anterior do container sem `--user`). Não era do código: `web/dist` está no `.gitignore` e foi apagado pelo container; a 2ª rodada passou.
- 02/12 · S3 · 1º `hx verify` depois do código: `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` falhou porque o `docs/api/openapi.json` regenerado ainda não estava commitado (o teste compara com o versionado). Passou depois do commit do código.

## Decisões
- 01/12 · S2 · Competência inválida reaproveita `InvalidAccessDataError` (422 "Dados inválidos") com a mensagem "Informe a competência no formato MM/AAAA.", sem erro novo.
- 01/12 · S2 · Invalidar não muda link vencido (`expira_em >= agora` no `UPDATE`), conforme a resposta 5 ("já invalidado ou vencido → 204 sem mudança").
- 01/12 · S2 · `hx feature verify ACE-05` não rodou: com c9 a c11 a caminho (PR #101) e os riscos D8, D10 e D11 abertos, gravar `passing` agora seria cedo. Roda na T7 final.
- 02/12 · S3 · O IP do limite é `request.client.host`; `X-Forwarded-For` não é lido (falsificável; hospedagem `[definir]`). A janela termina em `início + 15 min` (`agora >= fim` libera).
- 02/12 · S3 · Responsável inativo conta `membro.ativo` falso ou `usuario.ativo` falso, igual ao login. Nova função só no `repository` de cada módulo; nenhuma segunda função no `registry.service`.
- 02/12 · S3 · O teste do c9 sobe o uvicorn real num socket local com `log_config=None`, para o handler do teste não ser removido; o log de acesso fica ligado.
- 02/12 · S4 · D12: com o teto atingido, um IP novo não é contado; o IP já guardado mantém a contagem (nunca libera o pausado). Substitui a frase "apagadas a cada chamada" da D11.
- 02/12 · S4 · Faixa da competência livre de propósito (ACE-05/R5); a pergunta ao produto ficou como ACE-05/Q3 `[definir]` (comentário 2, decisão de camposs04).
- 02/12 · S5 · D12 confirmada por camposs04, inclusive o efeito do teto (recusas de IP novo não contadas com 10.000 IPs guardados); citada na ACE-05/R3 (`d0b7aad`).
- 02/12 · S5 · camposs04 responde pelos módulos `access` e `registry` na issue de contrato #119.
- 05/12 · O c1 passou de 1000 para 100 gerações (`DECISIONS.md` §17, W4). O teste do c1 rodou e passou; `hx feature verify ACE-05` não rodou de novo (rodar depois do commit).

## Riscos que eram de c9 a c11 (resolvidos em 02/12)
- O código do link vai no caminho e aparece no log de acesso do uvicorn (D8, T8, c9).
- A abertura não confere cliente ativo nem responsável ativo (D10, T10, c10).
- Sem limite de tentativas na rota pública (D11, T11, c11).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
