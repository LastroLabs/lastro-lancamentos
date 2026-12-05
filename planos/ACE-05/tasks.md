# Tasks — ACE-05 · Gerar link do cliente com validade e permitir invalidar

**Plan:** planos/ACE-05/plan.md · **Ficha:** features/ACE-05.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)
**Antes da T1:** perguntas 1 a 8 respondidas e D1 a D11 confirmadas (01/12). **T8, T10 e T11** só depois da aprovação de c9 a c11 no [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101); cada uma repete o ciclo testes → revisão → commit só de testes → código, e a T7 roda de novo no fim.

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c8
- **Regra de negócio (em linguagem simples):** o contador responsável manda ao cliente um link secreto para enviar o extrato de um mês. O link é impossível de adivinhar, vale por um prazo e pode ser cancelado. Quem não cuida do cliente não mexe nos links dele, e quem abre o link só enxerga aquele cliente e aquele mês.
- **Critérios de aceite:**
  - [ ] `tests/access/test_link_cliente.py` tem os 10 testes citados em `verificacao`, com os nomes exatos
  - [ ] API por `create_app(settings=…)` contra o banco em `head`; um `TestClient` por pessoa; link aberto por um `TestClient` sem cookie
  - [ ] Relógio do app trocado por `app.dependency_overrides[get_clock]` (D2); relógio do banco intocado
  - [ ] c2 (2) cria o app com `Settings(…, LASTRO_LINK_DIAS=1)`
  - [ ] c7 captura o SQL (D6): chama `buscar_link_por_hash`, nenhum `SELECT` em `link_cliente` com `hash_token`, `app.firm_id` = escritório devolvido
  - [ ] c8 (b) manda os identificadores alheios na query e no corpo do `GET` (`client.request("GET", …, json=…)`)
  - [ ] Recusas comparadas pelo corpo inteiro (c3, c4, c5, c6)
  - [ ] Todos falham hoje pelo motivo certo (rota ausente: 404/405 do FastAPI ou `ImportError` de `get_clock`)
  - [ ] Só dados inventados: `ESC_TESTE_ACE05`, `EMP_TESTE_1`, CNPJ com DV inválido, senhas fictícias
- **Exemplos:** relógio fixo em 01/10/2026 12:00:00 UTC, gera → abre em 08/10/2026 12:00:00 → 200 com `period: "10/2026"`; em 12:00:01 → 404 "Este link não vale mais. Peça um novo ao seu contador."
- **Arquivos:** `tests/access/test_link_cliente.py` (conftest só se faltar fixture; reaproveitar `tests/access/conftest.py`)
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` mostra só falhas esperadas

## [x] T2 · Configuração, relógio e contratos
- **Critérios da ficha:** c2 (validade), c7 (relógio do app)
- **Regra de negócio (em linguagem simples):** o prazo do link é ajustável sem mexer no código (D-06); o sistema usa um único relógio para dizer quando o link nasceu, quando vence e quando foi cancelado.
- **Critérios de aceite:**
  - [x] Validade lida de `LASTRO_LINK_DIAS` (padrão 7, inteiro ≥ 1; `DECISIONS.md` ACE-05/Q2); valor inválido impede a API de subir
  - [x] `.env.example` documenta a variável com o valor padrão
  - [x] Dependência `get_clock` devolve `datetime` com fuso UTC; sobrescrevível no teste
  - [x] Contratos `IssuedClientLink`, `OpenedClientLink`, `InvalidClientLinkError` em `access/contracts.py` (D4)
- **Exemplos:** sem variável → 7 dias; `LASTRO_LINK_DIAS=0` → a API não sobe; `=1` → 1 dia
- **Arquivos:** `src/lastro/core/config.py`, `src/lastro/access/contracts.py`, `src/lastro/api/routes.py` (só a dependência), `.env.example`
- **Reaproveitar:** padrão de `invitation_hours` · **Não criar:** segundo objeto de configuração, relógio global mutável
- **Fora do escopo:** validade por escritório
- **Decisões relacionadas:** ACE-05/Q2, D2, D4
- **Pronto quando:** `ruff check src` limpo e `pytest tests/core -q` segue verde

## [x] T3 · Repositório: competência, link e função do banco
- **Critérios da ficha:** c1, c3, c7, c8
- **Regra de negócio (em linguagem simples):** cada cliente tem no máximo uma competência por mês; o link guarda só o "resumo" (hash) do código; o link é achado sem saber o escritório só pela função do banco.
- **Critérios de aceite:**
  - [x] Obter ou criar a competência do mês (ACE-05/Q1): insere; conflito no índice único cliente + mês → usa a existente e devolve o `id` dela, sem erro; mês gravado no dia 1
  - [x] Inserir link com `criado_em` e `expira_em` do relógio do app (D3) e `criado_por` = membro da sessão
  - [x] Invalidar: `revogado_em = agora` só se ainda nulo, filtrando escritório, cliente e link
  - [x] Busca pelo hash só por `SELECT * FROM buscar_link_por_hash(:hash)`; nenhuma consulta a `link_cliente` por `hash_token`
  - [x] Leitura da competência por `(escritorio_id, cliente_id, id)` devolvidos pela função
  - [x] Só colunas, nunca `usuario` inteiro (NUC-03/R4)
- **Exemplos:** 2 gerações para 10/2026 → 1 competência, 2 links; invalidar 2 vezes → `revogado_em` não muda na segunda
- **Arquivos:** `src/lastro/access/repository.py`
- **Reaproveitar:** modelos `Period` e `ClientLink`; padrão "só colunas" do arquivo · **Não criar:** migração, função SQL
- **Fora do escopo:** regra de acesso (T4)
- **Decisões relacionadas:** ACE-05/Q1, D3, D6
- **Pronto quando:** `ruff check src/lastro/access` limpo

## [x] T4 · Gerar e invalidar link pelo responsável
- **Critérios da ficha:** c1, c4, c5, c6
- **Regra de negócio (em linguagem simples):** só quem responde pelo cliente gera ou cancela o link. Contador de outra carteira e gente de outro escritório recebem "não existe" (404), para não descobrir o cliente; o chefe do mesmo escritório não atribuído recebe 403 e sabe o que fazer (P-09).
- **Critérios de aceite:**
  - [x] `issue_client_link` e `revoke_client_link` checam acesso com `decide_access(…, Action.ACCESS, …)` antes de ler `period` (P-09 (5))
  - [x] `NOT_FOUND` → `ClientNotFoundError`; `NOT_ASSIGNED` → `ClientNotAssignedError`; nada gravado nesses casos
  - [x] Código: `secrets.token_urlsafe(32)` (D1); guarda só `_hash_token(código)`; o código sai uma única vez
  - [x] Competência fora de `"MM/AAAA"` → 422 "Informe a competência no formato MM/AAAA." (depois da checagem de acesso)
  - [x] Resposta `{id, code, period, expires_at}`, sem `link_path`
  - [x] Links da mesma competência coexistem; gerar não invalida o anterior
  - [x] Invalidar link do próprio cliente já invalidado ou vencido → 204 sem mudança; link inexistente, malformado ou de outro cliente → o mesmo 404 "Você não tem acesso a este cliente."
  - [x] Transação única com rollback em qualquer recusa
- **Exemplos:** contador_a gera EMP-1 10/2026 → 201, código de 43 caracteres; contador_b invalida o link de EMP-1 → 404 "Você não tem acesso a este cliente." e o link segue valendo; chefe_1 gera EMP-1 → 403 "Atribua este cliente a você para fazer isso."
- **Arquivos:** `src/lastro/access/service.py`
- **Reaproveitar:** `_client_scope`, `_firm_of`, `_hash_token`, `decide_access`, `ClientExists` · **Não criar:** regra de acesso própria, gerador de hash novo
- **Fora do escopo:** abrir o link (T5), rota (T6)
- **Decisões relacionadas:** D1, D3, D5, respostas 4, 5 e 6
- **Pronto quando:** T6 pronta e `pytest tests/access/test_link_cliente.py -q -k "imprevisivel or carteira or escritorio or chefe"` passa

## [x] T5 · Abrir o link sem login
- **Critérios da ficha:** c2, c3, c7, c8
- **Regra de negócio (em linguagem simples):** o cliente final abre o link sem senha. Se o link foi cancelado, venceu ou nunca existiu, a resposta é sempre a mesma e não mostra nada do cliente. Se vale, mostra só o cliente e o mês daquele link, mesmo que alguém tente pedir outro cliente na requisição.
- **Critérios de aceite:**
  - [x] `open_client_link(db, code, now, …)` chama a função do banco; sem resultado ou `now > expira_em` → `InvalidClientLinkError`
  - [x] Com resultado válido: `use_firm(db, escritorio_id devolvido)`; lê só a competência e o cliente devolvidos
  - [x] Nenhum identificador de cliente, escritório ou competência vem da requisição
  - [x] Resposta `{client_name, period: "MM/AAAA", expires_at}`, sem CNPJ; nome por `registry.service.client_name(db, firm_id, client_id)`, passada pela `api/` como `client_exists`
  - [x] No segundo exato do vencimento ainda vale; 1 s depois, não (D3)
- **Exemplos:** L1 aberto 1 dia depois → 200 `period: "10/2026"`; 7 dias e 1 s → 404; código `"x"*43` nunca gerado → 404 com o mesmo corpo
- **Arquivos:** `src/lastro/access/service.py`; `src/lastro/registry/service.py` e `repository.py` (`client_name`)
- **Reaproveitar:** `use_firm`, `_hash_token` · **Não criar:** `SELECT` em `link_cliente`, filtro de vencido no SQL
- **Fora do escopo:** envio do extrato (`/publico/{token}/…` de outras fichas), conferir responsável ativo na abertura
- **Decisões relacionadas:** D2, D3, D6, resposta 3
- **Pronto quando:** T6 pronta e `pytest tests/access/test_link_cliente.py -q -k "sete_dias or um_segundo or configurada or mesma_recusa or funcao_do_banco or proprio_cliente"` passa

## [x] T6 · Rotas, handlers, OpenAPI e docs
- **Critérios da ficha:** c1 a c8 (pela API)
- **Regra de negócio (em linguagem simples):** as três ações viram endereços da API; as recusas saem no padrão de erro do projeto (RFC 9457) com o texto da ficha.
- **Critérios de aceite:**
  - [x] `POST /api/v1/clients/{client_id}/links`, `DELETE /api/v1/clients/{client_id}/links/{link_id}`, `GET /api/v1/publico/{code}` (D4, I-6)
  - [x] Handler de `InvalidClientLinkError`: 404, título "Link inválido", detalhe "Este link não vale mais. Peça um novo ao seu contador."
  - [x] Rotas pegam membro e escritório da sessão, nunca do corpo; a pública não exige cookie
  - [x] OpenAPI exportado de novo se o front o consome (`api/export_openapi.py`, `tests/web/test_web_foundation.py`)
  - [x] `ARCHITECTURE.md` §6 (contratos access → api e `registry.client_name`), `docs/modulos/access.md` (seção do link; trocar "pendências" Q1/Q2 pelas decisões) e `docs/modulos/registry.md` (`client_name`); `.env.example` com `LASTRO_LINK_DIAS`
- **Arquivos:** `src/lastro/api/routes.py`, `src/lastro/api/app.py`, `ARCHITECTURE.md`, `docs/modulos/access.md`, `docs/modulos/registry.md`, OpenAPI gerado
- **Reaproveitar:** `_problem`, `_client_not_found`, `_client_not_assigned`, `require_signed_in_member`, `_membership` · **Não criar:** mensagem nova para 403/404 de cliente
- **Fora do escopo:** tela do cliente e do contador (front)
- **Decisões relacionadas:** D4, resposta 6
- **Pronto quando:** `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` passa inteiro

## [x] T7 · Verificação final
- **Critérios de aceite:**
  - [x] `git diff <hash-dos-testes> -- tests/` vazio
  - [x] `ruff check .` limpo
  - [x] `hx check-clean` e `hx verify` em OK
  - [x] `hx feature verify ACE-05` grava `passing` (rodado em 02/12 depois de T8 a T11; antes adiado para a T7 final, depois de T8 a T11; ver `progress/ACE-05.md`)
  - [x] `progress/ACE-05.md` atualizado; riscos fora do escopo (log do caminho, abertura sem conferir responsável) registrados
- **Pronto quando:** os três comandos do `hx` terminam com código 0

---
**Riscos (T8 a T11).** D8 a D11 confirmadas em 01/12. T8, T10 e T11 provam os critérios c9, c10 e c11, que entram na ficha pelo [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101); os testes delas só começam depois da aprovação desses critérios. Cada uma: testes → revisão humana → commit só de testes → código; no fim, repetir a T7.

## [x] T8 · Esconder o código do link no log de acesso
- **Critério da ficha:** c9 · **Risco:** o código vai no caminho (`/api/v1/publico/{code}`, I-6) e o uvicorn grava o caminho no log (SECURITY §8)
- **Regra de negócio (em linguagem simples):** o código do link é como uma senha do cliente. O registro de acessos do servidor pode mostrar que alguém abriu um link, mas nunca qual.
- **Critérios de aceite:**
  - [x] `create_app` instala, uma vez só, um filtro no logger `uvicorn.access` que troca o segmento depois de `/api/v1/publico/` por `***` em `record.args[2]` (D8)
  - [x] O resto do caminho e a query não mudam; outros caminhos não mudam
  - [x] Chamar `create_app` duas vezes não duplica o filtro
  - [x] Teste de ponta a ponta: sobe o uvicorn real num socket local, num thread, com um handler de captura em `uvicorn.access`; abre um código inventado; o texto do log tem `/api/v1/publico/***` e não tem o código
- **Exemplos:** `GET /api/v1/publico/AbC…43` → log `"GET /api/v1/publico/*** HTTP/1.1" 404`; `GET /api/v1/clients` → log igual ao de hoje
- **Arquivos:** `src/lastro/api/app.py`; teste em `tests/access/test_link_cliente.py`
- **Reaproveitar:** `logging` da biblioteca padrão · **Não criar:** middleware, configuração de log nova, dependência
- **Fora do escopo:** log do proxy reverso (hospedagem `[definir]`)
- **Teste que prova:** `pytest tests/access/test_link_cliente.py::test_log_de_acesso_nao_mostra_codigo_do_link -q`

## [x] T9 · Medir o custo do c1 no `hx verify`
- **Mudança de 05/12/2026:** o c1 passou de 1000 para 100 gerações (`DECISIONS.md` §17, W4); o texto abaixo registra a versão anterior.
- **Critério da ficha:** c1 · **Risco:** 1000 gerações com commit podem pesar no `hx verify`
- **Regra de negócio (em linguagem simples):** o teste prova que os códigos não se repetem nem se parecem, sem atrasar a verificação de todos além do necessário.
- **Critérios de aceite:**
  - [x] O teste do c1 usa um só `TestClient` com a sessão aberta uma vez; nada de leitura do banco dentro do laço (D9)
  - [x] Os 1000 códigos ficam em memória e são conferidos no fim (tamanho, repetição, 8 primeiros caracteres, ids)
  - [x] Tempo medido com `--durations` e registrado em "Rodei" de `progress/ACE-05.md`, com data
- **Arquivos:** `tests/access/test_link_cliente.py` (já escrito na T1; ajuste só com revisão humana), `progress/ACE-05.md`
- **Fora do escopo:** reduzir o número de gerações (mudaria o c1)
- **Teste que prova:** `docker compose run --rm dev pytest tests/access/test_link_cliente.py::test_link_gerado_tem_codigo_imprevisivel -q --durations=1`

## [x] T10 · Abertura recusa cliente inativo, sem responsável ou com responsável inativo
- **Critério da ficha:** c10 · **Risco:** um link ainda válido abriria para um cliente desativado ou sem ninguém que o atenda
- **Regra de negócio (em linguagem simples):** se o escritório desativou o cliente, ou ele ficou sem responsável, ou o responsável foi desativado, o link para de funcionar e o cliente vê a mesma mensagem de link vencido, sem saber o motivo.
- **Critérios de aceite:**
  - [x] `registry.service.client_name(db, firm_id, client_id)` devolve `None` para cliente inexistente, malformado ou com `cliente.ativo = false` (D10)
  - [x] A abertura pede o responsável por `responsible_member_ids`; sem atribuição aberta → recusa
  - [x] Responsável com `membro.ativo = false` → recusa (pergunta 7), lendo só `membro.ativo` pelo `access/repository.py`
  - [x] Nos três casos: `InvalidClientLinkError`, corpo idêntico ao do c3 e sem dado do cliente, nem o nome
- **Exemplos:** EMP-1 com link válido; o teste marca `cliente.ativo = false` (como superusuário) → 404 "Este link não vale mais. Peça um novo ao seu contador."; EMP-2 com link válido e atribuição encerrada (`fim` preenchido) → o mesmo 404; EMP-3 com link válido e contador_c desativado (`membro.ativo = false`) → o mesmo 404
- **Arquivos:** `src/lastro/registry/service.py`, `src/lastro/registry/repository.py`, `src/lastro/access/service.py`, `src/lastro/access/repository.py`; teste em `tests/access/test_link_cliente.py`
- **Reaproveitar:** `responsible_member_ids`, `find_client` (sem mudar a assinatura dela) · **Não criar:** coluna, migração, segunda função do `registry`
- **Fora do escopo:** desativar cliente pela API (nenhuma ficha faz isso hoje)
- **Teste que prova:** `pytest tests/access/test_link_cliente.py::test_abrir_link_de_cliente_inativo_ou_sem_responsavel_recusa -q`

## [x] T11 · Limite de tentativas na rota pública
- **Critério da ficha:** c11 · **Risco:** força bruta no código do link
- **Regra de negócio (em linguagem simples):** quem erra o link muitas vezes seguidas é barrado por um tempo. O cliente que abre o próprio link não é afetado.
- **Critérios de aceite:**
  - [x] `LASTRO_LINK_TENTATIVAS` em `core/config.py` (inteiro ≥ 1, padrão 20; janela fixa de 15 minutos por IP, contada da primeira recusa); inválido → a API não sobe; documentada no `.env.example`
  - [x] Limitador em `src/lastro/api/public_limit.py`, guardado em `app.state`, por `request.client.host`, com o relógio de `get_clock`
  - [x] Só recusas do link contam; abertura válida não conta
  - [x] No limite: 429 RFC 9457, título "Muitas tentativas", detalhe "Acesso pausado por 15 minutos depois de muitas tentativas. Espere e tente de novo, ou peça um novo link ao seu contador.", cabeçalho `Retry-After`, sem consultar o banco (nem para código válido)
  - [x] Passada a janela, volta a responder normalmente; entradas vencidas são apagadas
  - [x] Limitações (um processo só; IP do proxy) escritas em `docs/modulos/access.md`
- **Exemplos (c11):** IP-1 abre 20 códigos inventados → 20 × 404; IP-1 abre L1 → 429 sem chamar `buscar_link_por_hash`; IP-2 abre L1 no mesmo instante → 200; IP-1 abre L1 15 min e 1 s depois da primeira recusa → 200; IP-3 abre L1 30 vezes → 30 × 200
- **Arquivos:** `src/lastro/api/public_limit.py` (novo), `src/lastro/api/routes.py`, `src/lastro/core/config.py`, `.env.example`, `docs/modulos/access.md`; teste em `tests/access/test_link_cliente.py`
- **Reaproveitar:** `get_clock` (D2), `_problem` · **Não criar:** tabela, migração, dependência, leitura de `X-Forwarded-For`
- **Fora do escopo:** limite entre processos ou réplicas; limite no proxy
- **Teste que prova:** `pytest tests/access/test_link_cliente.py::test_abrir_link_bloqueia_ip_apos_muitas_tentativas -q`

## [x] T12 · Testes extras e memória do limitador (revisão do PR #104)
- **Origem:** revisão do PR #104, comentários 1 e 3 · **Risco:** a memória do limitador crescer sem limite; regressões nos caminhos de erro passarem verdes no `hx verify`
- **Regra de negócio (em linguagem simples):** o limite de tentativas não pode ocupar memória sem fim nem soltar antes da hora quem foi pausado. Os erros de gerar e invalidar o link continuam com as respostas combinadas.
- **Critérios de aceite:**
  - [x] Testes extras no fim de `tests/access/test_link_cliente.py`, fora do campo `verificacao` da ficha; nenhum teste existente alterado
  - [x] Varredura do limitador no máximo 1x por minuto, com o relógio avançado pelo `get_clock` (D12)
  - [x] Teto de 10.000 IPs; cheio, IP novo não é contado e o IP pausado continua pausado (D12)
  - [x] Competência inválida → 422 "Informe a competência no formato MM/AAAA.", sem gravar link; sem acesso e competência inválida → 404 (P-09 (5))
  - [x] `DELETE` com link malformado, inexistente ou de outro cliente → o mesmo 404 de cliente sem acesso (JSON inteiro)
  - [x] Invalidar duas vezes ou um link vencido → 204, sem mudar `revogado_em` (resposta 5)
- **Arquivos:** `tests/access/test_link_cliente.py`, `src/lastro/api/public_limit.py`, `docs/modulos/access.md`, `planos/ACE-05/plan.md` (D12)
- **Não criar:** dependência, critério novo na ficha, mudança na interface do `PublicLinkLimiter`
- **Teste que prova:** `pytest tests/access/test_link_cliente.py -q -k "limitador or competencia_invalida or invalidar_link_malformado or invalidar_de_novo"`
