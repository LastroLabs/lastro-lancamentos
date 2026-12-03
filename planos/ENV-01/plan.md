# Plan — ENV-01 · Receber o extrato que o cliente envia pelo link: conferir o arquivo, gravar as movimentações e responder em português

**Status:** aprovado (camposs04, 02/12/2026): perguntas 1 a 3 respondidas e D1 a D8 confirmadas
**Branch:** feat/ENV-01-receber-o-extrato-que-o-cliente-envia-pe · **Data:** 02/12/2026 · **Responsável:** camposs04
**Tasks:** planos/ENV-01/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| — | (nenhuma em aberto: as perguntas 1 a 3 foram respondidas em 02/12/2026 e estão na §5) | — | — | — |

Mudanças sugeridas na ficha (o humano aplica em PR):
- c2: dizer a conta do segundo caso ("na Conta movimento do EMP-2"), porque o primeiro já ocupa EMP-1 · Conta movimento · 10/2026 (ver D6).
- c9: acrescentar "conta com último mês 09/2026 não aparece", porque no cadastro sintético nenhuma conta tem meses e o filtro "em uso no mês" fica sem prova (D7).
- Novo critério para o FITID repetido (resposta 1), se o líder quiser que ele valha como prova da ficha.

## 2. Decisões tomadas pelo agente
### D1 · O POST lê o multipart à mão, depois de conferir o link e com limite de corpo (padrão da CAD-05)
- **Alternativas:** A) `MultiPartParser` sobre o corpo limitado, como `api/routes.py::_read_chart_upload` · B) `Form` + `UploadFile` (contexto §4.5) · C) B + middleware de tamanho
- **Escolhida:** A — **motivo:** com B, o FastAPI lê o corpo inteiro **antes** da rota, ou seja, antes de conferir o link: um link inválido com 21 MiB seria lido. Campo ausente cairia no 422 padrão do FastAPI, em inglês: não há tratador de `RequestValidationError` em `src/` (fere RF-AVI-02). A CAD-05 já decidiu isso (comentário em `api/routes.py:885`). O corpo pode ter até `limite + 64 KiB` (margem do multipart, como `CHART_MULTIPART_MARGIN_BYTES`); acima disso, `too_large`. O schema vai por `openapi_extra`, para a WEB-04 ter o corpo no `schema.d.ts`. Helper próprio em `public_routes.py`; não mexer no código da CAD-05.
- **Fontes:** código (`api/routes.py:881-950`, CAD-05 D7). **Impacto:** T6; c10, c11, c12, c13.
- [x] confirmada (camposs04, 02/12/2026)
### D2 · `resolve_client_link(db, code, now, client_name)` recebe a função `registry.client_name`
- **Alternativas:** A) parâmetro `client_name`, igual ao `open_client_link` · B) `(db, code, now)` do contexto §4.4 · C) a rota confere o cliente depois
- **Escolhida:** A — **motivo:** o c10 da ACE-05 (ACE-05/R1: cliente inativo ou sem responsável ativo) **já está** em `open_client_link`, e o `access` não lê `cliente`. Com B, as rotas novas aceitariam o link de cliente inativo. Um auxiliar comum devolve o escopo e o nome; `open_client_link` passa a usá-lo, e o contrato muda só por acréscimo.
- **Impacto:** T5; os testes de `tests/access/test_link_cliente.py` continuam verdes sem edição. [x] confirmada (camposs04, 02/12/2026)
### D3 · As duas rotas novas passam pelo limitador da ACE-05
- 429 antes de ler o banco; só a recusa de **link** conta. Recusa de arquivo (`StatementRefusedError`) não conta. Reusa `request.app.state.link_limiter` e `TOO_MANY_TITLE`/`TOO_MANY_DETAIL` de `api/routes.py`, sem mudar `routes.py` (R8). **Impacto:** T6. [x] confirmada (camposs04, 02/12/2026)
### D4 · `InvalidClientLinkError` fica fora do `ERROR_HANDLERS` de `public_routes.py`
- O `create_app` já registra `_dead_link` para esse erro, globalmente, por `routes.EXCEPTION_HANDLERS`. Registrar de novo duplicaria o tratador (o contexto §4.5 manda registrar: divergência menor). **Impacto:** T6, c12. [x] confirmada (camposs04, 02/12/2026)
### D5 · Limite em `Settings.upload_max_mb` (`LASTRO_ENVIO_MB`, padrão 20, entre 1 e 20)
- **Alternativas:** A) variável, como no contexto, no molde de `LASTRO_LINK_DIAS` · B) constante em `uploads/`
- **Escolhida:** A — o teto 20 casa com o CHECK `tamanho_bytes BETWEEN 1 AND 20971520` da `0009`. A mensagem usa o valor configurado ("passa de 20 MB"). Documentar no `.env.example`. **Impacto:** T3. [x] confirmada (camposs04, 02/12/2026)
### D6 · c2: o segundo caso usa a Conta movimento do EMP-2 (banco 001, link criado por `contador_b`)
- `demo_world` é um por teste e o primeiro caso já grava EMP-1 · Conta movimento · 10/2026: o segundo seria `already_received`. Alternativa (apagar linhas entre os casos como superusuário) é mais frágil. **Impacto:** T1. [x] confirmada (camposs04, 02/12/2026)
### D7 · Testes extras na T1, fora da `verificacao`
- No teste do c9: depois do PATCH da CAD-04 com `last_month` `2026-09` na Conta reserva, o GET devolve só a Conta movimento. Novo teste do FITID repetido, com repetição parcial e com todas as linhas repetidas (resposta 1), e testes dos POSTs incompletos (resposta 2). Todos ficam no commit só de testes. **Impacto:** T1, T2, T3. [x] confirmada (camposs04, 02/12/2026)
### D8 · Ordem das etapas do núcleo, corrida e horário
- Ordem do contexto §4.2: tamanho → conta → leitura → banco → período → duplicado (6a) → já recebido (6b) → FITID repetido (6c, resposta 1) → grava. A 6a vem antes da 6b porque, no c3, o arquivo idêntico tem de dar `duplicate_file`. A 6c (acréscimo pedido pela resposta 1, sem mudar a ordem anterior) descarta as linhas cujo FITID a conta já tem ou que se repetem no arquivo; se não sobrar nenhuma, recusa `duplicate_file`. Conta e banco são comparados pelo `BankAccountRow`, com meses em `date` (o `BankAccountSummary` traz `"AAAA-MM"` em texto) e banco em texto de 3 dígitos. `IntegrityError` de `uq_extrato_conta_bancaria_mes` → rollback e `already_received`.
- Horário de Brasília por `zoneinfo.ZoneInfo("America/Sao_Paulo")`, **conferido** no contêiner `dev` (Python 3.14.10, 02/12/2026). `set_classification_state` recusa estado fora de `aguardando|concluida|falhou` com `ValueError`. **Impacto:** T3, T4. [x] confirmada (camposs04, 02/12/2026)

## 3. Resumo e abordagem
O arquivo que o cliente manda pelo link vira envio, extrato e movimentações numa transação só, ou é recusado sem gravar nada, com uma frase que diz o que fazer.
Ordem: contratos (`uploads/contracts.py` e as assinaturas, empurrados primeiro para a INT-01 e a REV-01) → testes c1 a c13 → `registry` (duas funções) e `uploads/repository.py` → núcleo `receive_statement` (etapas 1 a 7) → listagens e `set_classification_state` → `access.resolve_client_link` → rotas públicas, limitador e gancho `api/statement_flow.py` → docs, `gerar:api`, verificação. Sem migração (D14): as tabelas, os UNIQUEs e a RLS vêm da `0009`.

## 4. Contexto encontrado
- **Estado:** ficha `in_progress`; `depende_de` HAR-03 e CAD-04 `passing`. Empilhadas já **mergeadas** nesta branch: ACE-05 (#104), CAD-05 (#105), DB-05 (#120), LEI-01 (#122), HAR-06 (#123).
- **Planos lidos:** `planos/HAR-03/plan.md` (aprovado), `planos/CAD-04/plan.md` (aprovado). Fora de `depende_de`, por mexerem no mesmo código: `planos/ACE-05/plan.md` (aprovado; `open_client_link`, limitador), `planos/LEI-01/plan.md` (aprovado; `read_ofx`), `planos/DB-05/plan.md` (**pronto para revisão, não aprovado**: decisões são intenção, mas o código está mergeado e vale).
- **Conferência das decisões herdadas com o código:**
  - **Confere:** CAD-04 D6 (`BankAccountSummary`, `registry/contracts.py:109`) e P3 (campo `bank`; a ficha pede `bank_code`, então a rota mapeia). HAR-03 D4/D5 (`fixtures/ofx/EMP-1-01.ofx`: 30 linhas, soma -2021425, `BALAMT` -10000.33, `BANKID` 001, DTSTART 01/10 e DTEND 31/10, FITID `F220920001` a `F220920030`). ACE-05 D2 (`get_clock`, `api/routes.py:353`), D6 (`find_client_link` → `buscar_link_por_hash`), D8 (a regex de `api/app.py:26` mascara também `/publico/{code}/...`), D10 e D11 (`app.state.link_limiter`). LEI-01 D2 (`parsing/contracts.py`; `MSG_PDF` em `parsing/ofx.py:22` é o texto exato do c11). DB-05: modelos `Upload`/`Statement`/`BankTransaction` com os UNIQUEs citados, `api/problems.py::problem`, `public_routes.py` vazio, `python-multipart` (`pyproject.toml:18`), `core/money.py::format_brl`.
  - **Divergente do contexto do líder:** D1 (`Form`/`UploadFile`), D2 (assinatura sem `client_name`), D4 (tratador 404 já global). O contexto diz "se o limitador existir": ele existe.
- **DECISIONS lidas:** §16 D-B, D-G (c2, sem conferência de saldo), D7 (gancho em `BackgroundTasks`, da INT-01), D8 (`conteudo bytea`), D9 (413), D10 (409), D11 (recusa não é registrada), D14 (sem migração), F1/F2 (sem achado de tamanho nem de empilhamento), F4 (import entre modelos). NUC-03/R1: `use_firm` vale para as transações seguintes da sessão (`core/db.py:48`). NUC-03/R2/R3: link só pela função. ACE-05/R1 → D2; R2 → máscara; R3 → D3; Q2 → molde da D5. P-13 (422). ACE-02/F5 (rotas em inglês). NUC-03/R4 não se aplica (não lê `usuario`). DB-02/B1–B3, HAR-04, NUC-02: sem efeito direto.
- **Reaproveitar:** `access.service.open_client_link` e `_hash_token`, `access.repository.find_client_link`, `has_active_responsible`, `find_period_month`, `ClientLinkLookup`. `registry.repository.list_bank_accounts`/`find_bank_account` (`BankAccountRow`), `registry.banks.bank_name`, `registry.service._account_summary`, `registry.service.client_name`. `parsing.service.read_ofx`. `core.db.use_firm`, `get_session`. `api.problems.problem`, `api.routes.get_clock`, `TOO_MANY_*`, `_dead_link`. Nos testes: `demo_world`, `synthetic_fixtures_dir`, a troca de relógio de `tests/access/test_link_cliente.py`.
- **Não criar:** migração, outro leitor de OFX, outro tratador 404 ou relógio, outra lista de bancos, rota em `routes.py`, campo de saldo inicial (D-G), registro de recusa (D11).
- **Pesquisa externa:** sem pesquisa externa necessária (sem biblioteca nova; o fuso foi conferido no contêiner).

## 5. Decisões (já resolvidas)
- 02/12 · Resposta 1 (FITID já recebido em outro mês), por camposs04: grave só a 1ª ocorrência de cada FITID e avise: "N movimentações já tinham sido recebidas e foram ignoradas." Se TODAS as linhas do arquivo já existirem: recuse com `duplicate_file` e o texto "As movimentações deste arquivo já foram recebidas. Nada foi duplicado." Texto decidido. Teste extra na T1, fora da `verificacao`, cobrindo repetição parcial e arquivo com todas as linhas repetidas. Conferido: sem conflito com o c3 (a 6a, por sha256, vem antes e o arquivo idêntico sempre recebe o texto do c3), com o contrato (`StatementRefusedError` leva o texto em cada recusa) nem com o HTTP (`duplicate_file` já é 409).
- 02/12 · Resposta 2 (POST incompleto), por camposs04: sem `bank_account_id` ou com ele malformado → `wrong_account`, texto "Escolha uma das contas bancárias da lista." Sem arquivo ou com multipart quebrado → 422, título "Arquivo não aceito", detalhe "Escolha o arquivo do extrato e envie de novo."
- 02/12 · Resposta 3 (cobertura parcial dos RFs), por camposs04: fica fora por agora. RF-ENV-02, RF-AVI-01 e RF-LEI-05 entram como limitação da demo (README §9, D-G). Não implementar o resto; o PR tem de dizer que os três RFs ficam **parciais**.
- 02/12 · D1 a D8 confirmadas como estão, por camposs04. Único acréscimo: a etapa 6c na D8 e os testes extras na D7, ambos exigidos pelas respostas 1 e 2.

### Nota para o PR (copiar na descrição)
> **Requisitos parciais nesta ficha (limitação da demo, README §9 e D-G):**
> - **RF-ENV-02:** um arquivo OFX por envio; vários arquivos e PDF ficam para depois.
> - **RF-AVI-01:** sem conferência de saldo nem aviso de período faltando; o saldo do arquivo é só informação (volta na VAL-01).
> - **RF-LEI-05:** o reenvio não duplica linhas com identificador (FITID); o aviso ao contador para linhas idênticas sem identificador não foi feito.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | FITID repetido entre meses sem critério e sem texto aprovado (resolvido: resposta 1) | ATENÇÃO | c1–c8 |
| 2 | Campos ausentes no POST sem texto (resolvido: resposta 2) | ATENÇÃO | c10–c13 |
| 3 | Os dois casos do c2 colidem na mesma conta e mês (D6) | ATENÇÃO | c2 |
| 4 | O c9 não prova "em uso no mês": nenhuma conta sintética tem meses (D7) | ATENÇÃO | c9 |
| 5 | RF-ENV-02, RF-AVI-01 e RF-LEI-05 só parcialmente cobertos (resolvido: resposta 3, nota para o PR na §5) | ATENÇÃO | requisitos |
| 6 | O contexto do líder diverge do código em 3 pontos (D1, D2, D4) | ATENÇÃO | c9–c13 |
| 7 | Gancho `schedule_classification` e limitador nas rotas novas sem critério: entram pelo contexto, sem prova na ficha | ATENÇÃO | — |
| 8 | Texto "20 MB" com limite de 20 MiB (21 MiB recusa; 20 MB decimais passam): aceitável como texto simples | ATENÇÃO | c7, c13 |
| 9 | O plan da DB-05 não está marcado como aprovado; vale o código mergeado | ATENÇÃO | — |

## 7. Riscos
- INT-01 e REV-01 escrevem contra os contratos → `uploads/contracts.py` e as assinaturas no primeiro commit, empurrados e avisados no canal; mudança depois só com issue `contrato:`.
- A refatoração de `open_client_link` quebrar a ACE-05 → a T5 roda `tests/access/test_link_cliente.py` inteiro.
- `openapi.json` e `schema.d.ts` em conflito → regenerar com `cd web && pnpm run gerar:api` no contêiner, nunca à mão.
- Imagem `dev` sem `python-multipart` → `docker compose build dev` antes da T6.
- Vazar conteúdo em log (R9) → nada de nome de arquivo, descrição, código de link nem valor em log ou mensagem; `StoredTransaction.description` fora do `repr`.
- Janela 13h–22h → às 21h, se a T6 não tiver começado, empurrar e passar a T6 ao Caio com a nota de turno.

## 8. Aprovação
- [x] Perguntas respondidas (nenhuma BLOQUEANTE)
- [x] Decisões do agente D1 a D8 confirmadas
- [ ] Plan e tasks revisados por camposs04 em 02/12/2026
