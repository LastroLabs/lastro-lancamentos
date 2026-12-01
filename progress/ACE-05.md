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
Esperar a aprovação de c9 a c11 no PR #101; depois, T8 (log de acesso), T10 (cliente ou responsável inativo) e T11 (limite de tentativas), cada uma com testes → revisão humana → commit só de testes → código; T9 mede o c1 com `--durations`. No fim, repetir a T7 e rodar `hx feature verify ACE-05`.

## Bloqueios e perguntas
- T8, T10 e T11 dependem do PR #101 (critérios c9 a c11) aprovado e mergeado.

## Feito
- 01/12 · S2 · T2: `LASTRO_LINK_DIAS` (padrão 7, ≥ 1) em `core/config.py` e `.env.example`; `get_clock` em `api/routes.py`; contratos `IssuedClientLink`, `OpenedClientLink`, `InvalidClientLinkError`.
- 01/12 · S2 · T3: repositório da competência (cria ou reaproveita no conflito), do link e da busca por `buscar_link_por_hash`.
- 01/12 · S2 · T4 e T5: `issue_client_link`, `revoke_client_link`, `open_client_link` em `access/service.py`; `registry.service.client_name`.
- 01/12 · S2 · T6: três rotas, handler "Link inválido", OpenAPI e `schema.d.ts` gerados de novo, `ARCHITECTURE.md` §6, `docs/modulos/access.md` e `registry.md`.

## Rodei
- 01/12 · S2 · `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` → 10 passed em 33,5 s (o c1 ainda sem `--durations`; medir na T9).
- 01/12 · S2 · `docker compose run --rm dev pytest tests/core -q` (T2) → 30 passed.
- 01/12 · S2 · `git diff e5b6879 -- tests/` → vazio.
- 01/12 · S2 · `hx check-clean` com a lista de nomes carregada → 0 achados, OK.
- 01/12 · S2 · `hx verify` (1ª) → ruff OK; pytest 588 passed, 1 failed (`test_web01_front_instala_lint_testes_e_build_no_conteiner`).
- 01/12 · S2 · `hx verify` (2ª, depois de apagar `web/dist`) → ruff OK, pytest OK, RESULTADO: OK.

## Falhou
- 01/12 · S2 · 1º `hx verify`: o `vite build` não sobrescreveu `web/dist`, que pertencia ao root (sobra de uma execução anterior do container sem `--user`). Não era do código: `web/dist` está no `.gitignore` e foi apagado pelo container; a 2ª rodada passou.

## Decisões
- 01/12 · S2 · Competência inválida reaproveita `InvalidAccessDataError` (422 "Dados inválidos") com a mensagem "Informe a competência no formato MM/AAAA.", sem erro novo.
- 01/12 · S2 · Invalidar não muda link vencido (`expira_em >= agora` no `UPDATE`), conforme a resposta 5 ("já invalidado ou vencido → 204 sem mudança").
- 01/12 · S2 · `hx feature verify ACE-05` não rodou: com c9 a c11 a caminho (PR #101) e os riscos D8, D10 e D11 abertos, gravar `passing` agora seria cedo. Roda na T7 final.

## Riscos fora do escopo desta rodada
- O código do link vai no caminho e aparece no log de acesso do uvicorn (D8, T8, c9).
- A abertura não confere cliente ativo nem responsável ativo (D10, T10, c10).
- Sem limite de tentativas na rota pública (D11, T11, c11).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
