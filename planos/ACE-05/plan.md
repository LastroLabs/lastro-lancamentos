# Plan — ACE-05 · Gerar link do cliente com validade e permitir invalidar

**Status:** aprovado — riscos em resolução nesta branch (camposs04, 01/12/2026). D1 a D11 confirmadas; D12 confirmada em 02/12/2026. Testes de c9 a c11 (T8, T10, T11) só depois da aprovação dos critérios no [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101).
**Branch:** feat/ACE-05-gerar-link-do-cliente-com-validade-e-per · **Data:** 01/12/2026 · **Responsável:** camposs04
**Tasks:** planos/ACE-05/tasks.md

## 1. A decidir (humano)
Nenhuma pergunta aberta. Perguntas 1 a 8 fechadas (§5). Pendente só a aprovação, no [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101), do texto dos critérios c9 a c11.

Mudanças sugeridas na ficha (o humano aplica em PR): no c3, citar o título da recusa ("Link inválido"); no c8 (b), dizer que o "corpo" vai num `GET` (I-6).

## 2. Decisões tomadas pelo agente
### D1 · Código com `secrets.token_urlsafe(32)` (43 caracteres), guardado como SHA-256 hex — [x] confirmada
- I-6, c1 (≥ 43), CHECK `^[0-9a-f]{64}$` de `link_cliente.hash_token`; reaproveita `_hash_token` e o padrão de `INVITATION_CODE_BYTES`. **Impacto:** T4; c1, c6.

### D2 · Relógio do app injetável pela dependência `get_clock` do FastAPI — [x] confirmada
- Devolve `datetime` com fuso UTC; o teste sobrescreve por `app.dependency_overrides`. Serviços recebem `now` como argumento. Alternativas descartadas: `monkeypatch` de função de módulo; biblioteca de congelar o tempo (dependência nova). **Impacto:** T1, T2; c2, c3, c6, c7; D11.

### D3 · `criado_em`, `expira_em` e `revogado_em` pelo relógio do app — [x] confirmada
- ACE-05/N1: `expira_em = criado_em + LASTRO_LINK_DIAS`. Vencido = `agora > expira_em` (no segundo exato ainda vale). Diferença intencional do convite (ACE-02/F3). **Impacto:** T3 a T5; c2, c7.

### D4 · Rotas e nomes — [x] confirmada
- `POST /api/v1/clients/{client_id}/links` corpo `{period: "MM/AAAA"}` → 201 `{id, code, period, expires_at}`, sem `link_path` (resposta 6) · `DELETE /api/v1/clients/{client_id}/links/{link_id}` → 204 · `GET /api/v1/publico/{code}` sem login → 200 `{client_name, period, expires_at}` ou 404.
- Serviço: `issue_client_link`, `revoke_client_link`, `open_client_link`; contratos `IssuedClientLink`, `OpenedClientLink`, `InvalidClientLinkError`. Recusa do link: 404, título "Link inválido", detalhe "Este link não vale mais. Peça um novo ao seu contador.".
- Resposta 6: só sai o `link_path`; `id` (o `DELETE` precisa dele) e `period` ficam (leitura confirmada por camposs04 em 01/12).

### D5 · Acesso pela regra da NUC-02, ordem da P-09 (5) — [x] confirmada
- `decide_access(membership, Action.ACCESS, scope)` com `_client_scope`. `NOT_FOUND` → `ClientNotFoundError` (404); `NOT_ASSIGNED` → `ClientNotAssignedError` (403). 404/403 antes de validar `period`.

### D6 · Abertura: só a função do banco, escritório e escopo vindos dela — [x] confirmada
- `buscar_link_por_hash` → sem resultado ou vencido → `InvalidClientLinkError`. Senão `use_firm(db, escritorio_id)` e leitura só do cliente e da competência devolvidos; query e corpo ignorados (c8). c7 provado por captura do SQL (`before_cursor_execute`).

### D7 · Sem biblioteca nova — [x] confirmada

### D8 · Mascarar o código do link no log de acesso — [x] confirmada
- **Como o log sai hoje:** o uvicorn (0.54.0 na imagem `dev`, conferido em 01/12) grava no logger `uvicorn.access` a mensagem `'%s - "%s %s HTTP/%s" %d'` e põe o caminho com query em `record.args[2]`. Não há middleware nem configuração de log própria (`api/app.py`, `Dockerfile` e `docker-compose.yml` chamam `uvicorn … --factory` com o padrão).
- **Alternativas:** A) `logging.Filter` no logger `uvicorn.access`, instalado por `create_app`, que troca o segmento depois de `/api/v1/publico/` por `***` em `args[2]` · B) desligar o log de acesso (`--no-access-log`): perde o log inteiro · C) middleware ASGI próprio: não alcança o log, que o uvicorn monta antes de chamar o app.
- **Escolhida:** A — só esse ponto vê o caminho que vai ao log. Só o segmento do código é trocado: `/api/v1/publico/<código>/envio?x=1` → `/api/v1/publico/***/envio?x=1`. Instalar uma vez (sem duplicar o filtro a cada `create_app`).
- **Limitação:** depende do formato do uvicorn (`args[2]`); o teste trava isso. Proxy reverso na frente da API (hospedagem `[definir]`) tem o próprio log, fora do alcance.
- **Impacto:** T8; critério c9; `src/lastro/api/app.py`.

### D9 · Custo do c1 (1000 gerações) — [x] confirmada
- **Alternativas:** A) 1000 chamadas pela API com um só `TestClient` (sessão aberta uma vez), códigos guardados em memória e conferidos no fim · B) gerar pelo serviço sem HTTP: não prova a rota · C) reduzir para 100: muda o critério.
- **Escolhida:** A — cumpre o c1 como escrito. Nada de leitura do banco dentro do laço. Tempo medido com `pytest --durations` e registrado em `progress/ACE-05.md`; sem limite numérico (nenhum foi definido).
- **Impacto:** T1, T9; critério c1.
- **Revisão de 05/12/2026:** passa a valer a opção C (100 gerações) para acelerar o `hx verify`; ficha e teste atualizados (`DECISIONS.md` §17, W4).

### D10 · Abertura recusa cliente inativo ou sem responsável — [x] confirmada
- **Dados existentes:** `cliente.ativo` (`registry/models.py`, padrão `true`, coluna da DB-01) e atribuição aberta `atribuicao.fim IS NULL` (`access/repository.py: find_open_assignments`, via `responsible_member_ids`). Nada inventado.
- **Alternativas:** A) `client_name(db, firm_id, client_id)` devolve `None` para cliente inexistente ou inativo; o serviço de abertura também pede `responsible_member_ids`; `None` em qualquer um → `InvalidClientLinkError` (mesmo corpo do c3) · B) função separada `client_is_active` no `registry`: mais um contrato.
- **Escolhida:** A — um contrato a menos e a mesma recusa, sem dizer o motivo. Responsável com `membro.ativo = false` também recusa (pergunta 7). Ordem: função → vencido → `use_firm` → nome (ativo) → responsável com membro ativo → competência.
- **Impacto:** T10; critério c10; `registry/service.py`, `registry/repository.py` (ler `ativo`), `access/service.py`, `access/repository.py` (ler `membro.ativo` do responsável).

### D11 · Limite de tentativas na rota pública, em memória, por IP — [x] confirmada
- **Alternativas:** A) contador em memória no `app.state`, por `request.client.host`, que conta só as recusas do link numa janela fixa; no limite, responde 429 sem consultar o banco até a janela acabar · B) tabela de tentativas no banco: migração nova (proibida aqui) · C) limite no proxy reverso: hospedagem `[definir]`.
- **Escolhida:** A, sem dependência. Parâmetro `LASTRO_LINK_TENTATIVAS` em `core/config.py` (inteiro ≥ 1, padrão **20**); janela **fixa de 15 minutos**, por IP, contada da primeira recusa (constante, não configurável). Relógio pelo `get_clock` (D2). Resposta 429 RFC 9457, título "Muitas tentativas", detalhe "Acesso pausado por 15 minutos depois de muitas tentativas. Espere e tente de novo, ou peça um novo link ao seu contador.", cabeçalho `Retry-After`. Entradas vencidas são apagadas a cada chamada.
- **Limitações conhecidas:** vale só dentro de um processo (vários workers ou réplicas multiplicam o limite; reiniciar zera). Atrás de proxy, todos chegam com o IP do proxy e um atacante bloqueia todos; `X-Forwarded-For` não é lido até a hospedagem ser decidida (é falsificável). Contra o código de 256 bits o limite é defesa extra, não a principal.
- **Impacto:** T11; critério c11; `src/lastro/api/public_limit.py` (arquivo novo em `api/`), `api/routes.py`, `core/config.py`, `.env.example`.

### D12 · Memória do limitador: varredura 1x por minuto e teto de 10.000 IPs — [x] confirmada (camposs04, 02/12/2026; proposta pelo agente na revisão do PR #104, comentário 1)
- **Antes:** sem teto. `_forget_old` reconstruía o dicionário a cada chamada (O(n) por requisição no event loop), e quem troca de IP a cada tentativa o fazia crescer por 15 minutos.
- **Varredura:** `_forget_old` só reconstrói o dicionário se passou 1 minuto (`SWEEP_EVERY`) da última. Entre duas varreduras, `seconds_paused` e `register_refusal` conferem a janela do próprio IP. Substitui a frase "Entradas vencidas são apagadas a cada chamada" da D11; o resto da D11 não muda.
- **Alternativas para o teto** (`MAX_TRACKED_IPS = 10_000`): A) cheio, um IP novo não é contado; quem já está guardado mantém a contagem · B) descartar o IP tocado há mais tempo (sugestão do comentário): pode liberar um IP pausado antes da hora · C) descartar o mais antigo que ainda não está pausado: varre o dicionário quando está cheio · D) cheio, tratar todo IP novo como pausado: bloqueia clientes legítimos.
- **Escolhida:** A, a mais simples que não libera o IP pausado (O(1), sem varrer). **Custo aceito:** com o dicionário cheio, um IP novo pode errar sem ser contado até a próxima varredura abrir espaço. Para chegar lá, o atacante precisa de 10.000 IPs dentro de 15 minutos; contra o código de 256 bits isso continua irrelevante (D11).
- **Impacto:** T12; `src/lastro/api/public_limit.py`, `docs/modulos/access.md`. Interface do `PublicLinkLimiter` sem mudança; c11 sem mudança.

## 3. Resumo e abordagem
O responsável ativo pelo cliente gera um link de 43 caracteres para uma competência, com validade de `LASTRO_LINK_DIAS` (7), e pode invalidá-lo. O cliente abre o link sem login e vê só aquele cliente e competência; link invalidado, vencido ou inexistente recebe a mesma recusa.
Ordem: T1 testes c1–c8 → revisão → commit só de testes → T2 a T7. Riscos: T8 a T11 (D8 a D11 confirmadas; c9 a c11 no [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101)), cada uma com seus testes, revisão e commit só de testes antes do código, e nova rodada da T7. Sem migração, função SQL nem política RLS.

## 4. Contexto encontrado
- **Planos lidos (`depende_de`):** `NUC-02` (aprovado), `NUC-03` (decisões valem pelo `DECISIONS.md` R1–R4), `ACE-02` (não aprovado; vale ACE-02/F1–F5 e o código). Fora: `planos/DB-03/plan.md` (tabelas do link; A6).
- **`DECISIONS.md`:** D-06, D-07, P-01, P-03, P-09, P-13, NUC-03/R1–R4, ACE-05/Q1, Q2 (decididas em 01/12) e N1, ACE-02/F3 e F5, DB-03/B1–B2.
- **Conferência com o código:** **confere** — `buscar_link_por_hash` (`0006`), RLS (`0005`), `use_firm` (`core/db.py:48`), `decide_access` (`core/service.py:12`), `_client_scope`/`_hash_token` (`access/service.py:485`, `:565`), `client_exists` (`registry/service.py:281`), textos de c4–c6 (`api/routes.py:84-86`), `Period`/`ClientLink` (`access/models.py:213`, `:244`), `Settings.invitation_hours` (`core/config.py:28`), `cliente.ativo` (`registry/models.py`), `find_open_assignments` (`access/repository.py:232`), logger `uvicorn.access` (uvicorn 0.54.0). **Divergente:** nenhuma. `registry.repository.find_client` não lê `ativo` hoje (D10 acrescenta a leitura numa função nova, sem mudar a existente).
- **Reaproveitar:** `_hash_token`, `_client_scope`, `decide_access`, `use_firm`, `responsible_member_ids`, `_problem`, handlers de cliente, `require_signed_in_member`, `_membership`; padrão de `tests/registry/test_cliente.py`.
- **Não criar:** migração, função SQL, política RLS, `SELECT` em `link_cliente` por `hash_token`, leitura de `usuario` inteiro (R4), `utils.py`, dependência nova.
- **Pesquisa externa:** sem pesquisa externa necessária (formato do log conferido no código do uvicorn instalado na imagem).

## 5. Decisões (já resolvidas)
- 01/12 · 1 (Q1): gerar o link cria a competência do mês; conflito no índice único → usa a existente e devolve o `id` dela, sem erro (camposs04; `DECISIONS.md` §10).
- 01/12 · 2 (Q2): `LASTRO_LINK_DIAS` em `core/config.py`, padrão 7, inteiro ≥ 1, como `LASTRO_CONVITE_HORAS`; inválido → a API não sobe (camposs04; `DECISIONS.md` §10).
- 01/12 · 3: abertura válida → `{client_name, period: "MM/AAAA", expires_at}`; nome por `registry.client_name(db, firm_id, client_id)`, passada pela `api/` como `client_exists`; sem CNPJ (camposs04).
- 01/12 · 4: links da mesma competência coexistem; invalidar é sempre explícito (camposs04).
- 01/12 · 5: link do próprio cliente já invalidado ou vencido → 204 sem mudança; inexistente, malformado ou de outro cliente → o mesmo 404 "Você não tem acesso a este cliente." (camposs04).
- 01/12 · 6: competência `"MM/AAAA"` na entrada e na saída; inválida → 422 "Informe a competência no formato MM/AAAA."; sem `link_path` (camposs04).
- 01/12 · D1 a D7 confirmadas (camposs04).
- 01/12 · 7: responsável atribuído com `membro.ativo = false` → a abertura recusa com o mesmo corpo do c3 (camposs04; D10, c10).
- 01/12 · 8: os testes dos riscos entram na ficha como critérios novos c9 (log, T8), c10 (cliente inativo ou sem responsável ativo, T10) e c11 (limite de tentativas, T11), com as verificações deles. Opção A (critérios e `verificacao` no mesmo PR), escolhida entre A, B (ligar a c3) e C (testes fora da ficha), porque só mudar `verificacao` quebraria a validação das fichas na CI. [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101), contra a `developer`, aguarda aprovação do texto (camposs04).
- 01/12 · D8 a D11 confirmadas. D11: 20 recusas por janela fixa de 15 minutos, por IP; 429 com título "Muitas tentativas" e o texto da alternativa B (camposs04).
- 02/12 · D12 confirmada: varredura no máximo 1x por minuto e teto de 10.000 IPs; cheio, recusas de IP novo não são contadas até uma varredura abrir espaço, e o IP pausado nunca é liberado antes da hora. Comportamento fora dos critérios c1 a c11, aceito como proteção de memória (camposs04, revisão do PR #104).
- 01/12 · Resposta 6 confirmada: a resposta de gerar o link mantém `id` e `period`; só sai o `link_path` (camposs04). · 18/11 · D-06, P-01, P-09. · 26/11 · NUC-03/R3.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| A1 | Q1 e Q2 decididas em 01/12 | resolvido | c1, c2 |
| A2 | Ficha grande (8 critérios + 4 riscos; `access`, `api`, `core/config`, `registry`); 3 sessões ou mais | ATENÇÃO | todos |
| A3 | c3 sem título; c8 (b) com corpo num `GET` (sugestões acima) | ATENÇÃO | c3, c8 |
| A4 | c7 "nenhuma consulta direta" só vira teste por captura de SQL | ATENÇÃO | c7 |
| A5 | D8, D10 e D11 mudavam o comportamento além da ficha; viram c9 a c11 no [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101) (pergunta 8) | resolvido ao aprovar o PR | c9–c11 |
| A6 | Dependências ACE-02, NUC-02, NUC-03 `passing` | — | — |

## 7. Riscos
- Código do link no log de acesso → D8, T8, c9.
- c1 pesa no `hx verify` → D9, T9.
- Abertura sem conferir cliente ativo e responsável ativo → D10, T10, c10.
- Força bruta no código → D11, T11, c11 (limitações escritas em D11).
- Formato do log do uvicorn pode mudar numa atualização → o teste da T8 falha e acusa.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (1 e 2) e registradas em `DECISIONS.md` §10 (01/12)
- [x] Decisões D1 a D7 confirmadas (camposs04, 01/12)
- [x] Decisões D8 a D11 confirmadas; perguntas 7 e 8 respondidas (camposs04, 01/12)
- [x] Decisão D12 confirmada (camposs04, 02/12)
- [x] Critérios c9 a c11 aprovados e [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101) mergeado na `developer` (9c6beff; marcado a pedido de camposs04 em 02/12)
- [x] Plan e tasks revisados por camposs04 em 01/12 (itens 1 a 6)
