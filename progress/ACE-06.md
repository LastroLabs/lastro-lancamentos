# ACE-06 · Aceitar pedidos simultâneos da mesma sessão sem encerrá-la por engano

- Responsável: camposs04 · Branch: `feat/ACE-06-aceitar-pedidos-simultaneos-da-mesma-ses` · Início: 03/12/2026
- Ficha: `features/ACE-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Pedidos simultâneos com a mesma sessão válida são todos aceitos: nenhum 401 "Sua sessão terminou" por engano e nenhum cookie apagado. Sessão vencida ou encerrada continua recusada, e a renovação continua.

## Próxima ação
Revisão humana e push da branch (`git push -u origin feat/ACE-06-aceitar-pedidos-simultaneos-da-mesma-ses`), depois abrir o PR para a `developer` com o template de `.github/`.

## Bloqueios e perguntas
- A correção definitiva, sem trava, seria a função `buscar_sessao_por_hash` devolver o `id` da sessão, o que exige migração nova e mudança no c6 da NUC-03. Não foi feito (fora do escopo, e migração pede aprovação). Decidir se vira ficha própria.

## Causa
- `src/lastro/access/repository.py`, `find_session` (na `developer` d9c5452, linhas 140–187): primeiro a função `buscar_sessao_por_hash` devolve escritório, membro, `expira_em` e `encerrada_em`. Depois, sob RLS, a linha é relida filtrando por membro e por essas mesmas datas, porque a função não devolve o `id` e o teste da NUC-03 c7 proíbe `WHERE hash_token` direto.
- `service.identify` renova `expira_em` a **cada** pedido aceito (agora + 2 h, no máximo criada_em + 12 h), na mesma transação, com commit no fim. O banco está em READ COMMITTED (`show default_transaction_isolation`), e cada comando vê os commits mais recentes.
- Com dois pedidos da mesma sessão: o pedido B renova e faz commit entre a 1ª e a 2ª leitura do pedido A. A releitura de A procura o `expira_em` antigo, acha 0 linhas e `find_session` devolve `None`. `_open_session` levanta `SessionEndedError`, e o handler `_session_ended` (`src/lastro/api/routes.py:395`) responde 401 e chama `delete_cookie`. O cookie é apagado em **qualquer** `SessionEndedError`: token desconhecido, sessão encerrada, vencida, com mais de 12 h, membro ou papel inativo, ou ambígua.
- Confirmado de forma determinística, intercalando à mão duas conexões ao banco com o papel da aplicação: a 2ª leitura de A achou 0 linhas, e a mesma sessão continuou respondendo 200 depois.

## Correção
- No começo de `find_session`: `SELECT pg_advisory_xact_lock(hashtextextended(:token_hash, 0))`. É uma trava de transação com chave no hash do token: as validações da **mesma** sessão entram em fila até o commit da renovação (ou até o fim da transação, se recusada). As outras sessões não esperam. Sem migração; rotas, cookie, prazos e a busca pelo hash só pela função (NUC-03 c7) ficam iguais.

## Feito
- 03/12 · S1 · Ficha ACE-06 criada (a ACE-01, dona da sessão, já está `passing`); branch criada à mão a partir da `origin/developer`, com o nome que o `hx` gera; `hx feature start ACE-06 --sem-branch`.
- 03/12 · S1 · Corrida reproduzida na API local e causa confirmada (ver "Causa").
- 03/12 · S1 · Testes c1–c4 em `tests/access/test_sessao_concorrente.py`, só testes no commit `e809b22`.
- 03/12 · S1 · Correção em `src/lastro/access/repository.py` (commit `3fba8ad`); evidência gravada pelo harness (`bb5f4c4`).

## Rodei
- 03/12 · S1 · Antes, API local reconstruída na `developer`: 3 × (30 rodadas de 8 pedidos paralelos, `GET /session` e `GET /clients`, usuário sintético) → 93, 84 e 87 de 240 com 401, todos apagando o cookie; a sessão seguia válida (200) depois.
- 03/12 · S1 · Intercalação manual (duas conexões `psycopg`, papel `lastro_app`) → 2ª leitura com 0 linhas depois da renovação concorrente.
- 03/12 · S1 · `pytest tests/access/test_sessao_concorrente.py -n 0`, antes da correção, 4 vezes → c1 falhou com 46, 49, 63 e 47 de 160 recusados (20 rodadas bastaram); c4 falhou pela mesma corrida; c2 e c3 passaram.
- 03/12 · S1 · O mesmo arquivo depois da correção, 5 vezes → 4 passed em todas.
- 03/12 · S1 · `pytest tests/access tests/core/test_isolamento_banco.py tests/api` → 185 passed.
- 03/12 · S1 · `hx verify` → ruff e pytest OK. `hx check-clean` (lista de nomes carregada) → 0 achados. `hx feature verify ACE-06` → c1–c4 OK.
- 03/12 · S1 · Depois, API reconstruída com `--build`: 3 × 240 pedidos (8 paralelos) e 1 × 480 (16 paralelos) → 0 com 401.
- 03/12 · S1 · Navegador headless no Vite do host, 3 vezes: entrar → `/contador` → cliente → gerar, copiar e invalidar link → sair → chefe. Só os 401 esperados (senha errada; identificação depois de sair); ninguém deslogado.

## Falhou
- 03/12 · S1 · `ruff format --check` acusa `src/lastro/access/repository.py`, mas o arquivo já vinha assim na `developer` (conferido); o `hx verify` roda só `ruff check`. Não reformatei, para não sair do escopo.

## Decisões
- 03/12 · S1 · Trava consultiva de transação em vez de (a) buscar pelo hash: um `WHERE hash_token` direto é reprovado pelo teste da NUC-03 c7, e fazer a função devolver o `id` exige migração. Em vez de (b) renovar menos: só diminui a janela, a corrida volta sempre que a renovação vence. Em vez de (c) `FOR UPDATE`: a linha só é visível depois que o escritório é conhecido, então a trava tem de vir antes, com chave no token.
- 03/12 · S1 · Os testes usam um app e um `TestClient` por worker (motor e conexões próprios, como processos separados da API), com o cookie no cabeçalho e uma barreira por rodada, sem plugin assíncrono novo.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
