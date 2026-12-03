# Plan — REV-01 · Revisar as movimentações do mês: quadro em grupos, aceitar, trocar a conta, deixar pendente e aceitar várias, ensinando o histórico

**Status:** aprovado (caio-nascime, 03/12/2026): sugestões das perguntas 1 e 2 aceitas e D1 a D10 confirmadas
**Branch:** feat/REV-01-revisar-as-movimentacoes-do-mes-quadro-e · **Data:** 03/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/REV-01/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 3 | D3, D4 e D6 do `DECISIONS.md` §16 continuam "proposta", e a REV-01 depende delas (código só com dígitos, confiança por origem, padrão sem dígitos) | ATENÇÃO | O líder confirma no PR; o código da CLA-01 já segue as três | camposs04 |

Mudanças sugeridas na ficha (o humano aplica em PR): c5, trocar "2 regras novas (tarifa e DARF)" por "2 regras ativas novas (tarifa e DARF)".

## 2. Decisões tomadas pelo agente
### D1 · "Última revisão" por `(revisada_em DESC, id)`, sem coluna nova
- **Alternativas:** A) coluna sequencial em `revisao` (exige migração; a D14 proíbe) · B) a ordem do contexto, e os testes avançam o relógio quando fazem duas ações na mesma linha · C) gravar `max(now, última + 1 µs)`
- **Escolhida:** B. **Motivo:** não muda o esquema nem altera a data registrada (RF-REV-02). Com o relógio fixo, duas ações no mesmo instante teriam ordem arbitrária. As ações de escrita pegam `registry.service.lock_client` antes de ler a última revisão, o que serializa as revisões do cliente. A limitação fica escrita em `docs/modulos/review.md`.
- **Impacto:** T2, T4; c2 a c4. · [x] confirmar
### D2 · Movimentação inexistente, malformada ou de outro cliente: `TransactionNotFoundError` em `review/contracts.py`
- **Alternativas:** A) o serviço levanta `registry.contracts.ClientNotFoundError` · B) erro próprio, mapeado em `review_routes.ERROR_HANDLERS` para o **mesmo** tratador de `ClientNotFoundError` (`routes.EXCEPTION_HANDLERS`) · C) corpo 404 escrito de novo
- **Escolhida:** B. **Motivo:** garante o mesmo corpo do 404 (P-01) sem dar ao `review` um erro de outro módulo e sem duplicar o texto.
- **Impacto:** T2, T4, T5; c7. · [x] confirmar
### D3 · As ações leem as linhas por `uploads.service.list_transactions(db, firm, client)` sem filtro
- **Alternativas:** A) sem filtro, todas as linhas do cliente, indexadas por id · B) função nova `find_transactions(ids)` em `uploads` (contrato novo num módulo da ENV-01)
- **Escolhida:** A. **Motivo:** o código aceita a chamada sem filtro (`uploads/service.py:196`). Ela entrega data, valor e descrição para a mensagem do lote e para o `learn`. Na demo são dezenas de linhas. Não lê `movimentacao` direto (I-7).
- **Impacto:** T4, T5. · [x] confirmar
### D4 · Ordem das checagens no lote: ids repetidos contam uma vez → 404 se algum não for do cliente → 422 com a primeira linha sem conta efetiva, na ordem do pedido → grava
- **Motivo:** segue a ordem da P-09 (404 antes de 422) e o "nada gravado" de c5 e c7. **Impacto:** T5; c5, c7. · [x] confirmar
### D5 · Conta efetiva: o `conta_para` da última revisão `aceitar` ou `trocar`, mesmo que depois venha um `pendente`; sem essa revisão, a conta da sugestão atual
- **Motivo:** "aceitar depois de trocar aceita a conta escolhida" (contexto §7), também depois de um pendente. O grupo continua sendo decidido pela **última** revisão. **Impacto:** T3, T4, T5. · [x] confirmar
### D6 · `source` e `confidence` do item vêm da sugestão atual, mesmo depois de trocar; linha sem sugestão gravada (extrato `aguardando`) sai com `nenhuma` e `baixa`; `account_name` é nulo quando o código saiu do plano atual (P-11)
- **Motivo:** a origem é o motivo da sugestão (RF-CLA-06); a D4 diz "sem conta baixa". **Impacto:** T3; c1, c3. · [x] confirmar
### D7 · Avisos, nesta ordem: contas das regras (imposto, tarifa bancária, IOF, aplicação, contados pelo `missing_rule_kind` das sugestões atuais do mês), IA desligada (uma vez, se algum extrato tiver `ai_enabled` falso), extrato `aguardando` e `falhou` (contexto §4.1)
- **Motivo:** é a ordem do exemplo do c8. Os dois avisos de extrato não estão na ficha: o teste do c8 os prova com uma asserção a mais, deixando o EMP-1-02 em `aguardando`.
- **Impacto:** T1, T3; c8. · [x] confirmar
### D8 · Entrada permissiva e erros em RFC 9457
- `period: str | None` → 422 "Informe a competência no formato MM/AAAA." (texto da ACE-05). Corpo com `action`, `account_code` e `transaction_ids` opcionais, validados no serviço. Assim o 422 sai em português e o acesso continua respondendo antes (costura, armadilha 3).
- **Impacto:** T3 a T6. · [x] confirmar
### D9 · Testes com apoio próprio `tests/review/rev01_support.py`
- **Alternativas:** A) importar `tests/uploads/env01_support.py` (não está no `sys.path` de `tests/review`) · B) cópia mínima de `app_at`, `issue_link`, `scope_for` e `run_in_db` · C) `INSERT` direto, como a CLA-01
- **Escolhida:** B. Estado inicial pelos serviços: `set_rule_account`, `receive_statement` (origem link), `classify_transactions` com IA falsa "não sei" e `set_classification_state('concluida', ai_enabled)`. O contexto §5 prefere os serviços.
- **Impacto:** T1. · [x] confirmar
### D10 · Modelos Pydantic da resposta em `api/review_routes.py`, com os nomes do contexto §4.3
- `statements[].bank_account_nickname` vem de `UploadSummary.nickname`; `accounts[].code` vem de `LedgerAccountSummary.classification`, só `kind == "A"`. **Impacto:** T3, T6. · [x] confirmar

## 3. Resumo e abordagem
API da revisão: o quadro do mês em três grupos e as ações aceitar, trocar, pendente e aceitar várias. Aceitar e trocar ensinam o histórico na mesma transação da revisão. Não há migração nova (a `0009` já tem `revisao`).
Ordem: (1) testes c1 a c8, num commit só de testes; (2) contratos e repositório (inserir revisão, última revisão por linha), empurrados cedo para a WEB-05; (3) quadro e rota GET; (4) ação única e rota; (5) lote e rota; (6) acesso c7 e `gerar:api`; (7) docs; (8) verificação. Todo critério é provado pela rota HTTP, por isso cada task de serviço já entrega a sua rota.

## 4. Contexto encontrado
- **Planos lidos:** `planos/DB-05/plan.md` (o Status diz "pronto para revisão", mas o §5 e o §8 registram o aceite de jvsauma; o código está mergeado e `passing`) e `planos/HAR-06/plan.md` (aprovado). Progressos de DB-05, HAR-06 e CLA-01. A CLA-01 não tem plan. O plan da ENV-01 não foi lido: os contratos dela foram conferidos direto no código.
- **Contexto:** `docs/contexto/REV-01.md`, `README.md` e `costura-INT-01-REV-01.md` (o argumento citava `costura-INT-REV-01.md`, que não existe; li o `costura-INT-01-REV-01.md`).
- **DECISIONS lidas:** P-01 (404 igual), P-09 (ordem 401 → 404 → 403 antes do corpo), P-11 (nova carga do plano → `account_name` nulo), NUC-03/R1 (`use_firm`), NUC-03/R4 (não ler `usuario`; a REV-01 não lê), ACE-02/F5 (rotas e campos em inglês), D-G (sem "saldo confere"), D3, D4, D6 (pergunta 3), D14 (sem migração), F1 e F2 (ficha grande não é achado), F4 (ampliada em 03/12 para `review/models.py` → `uploads.models`; resolve a pendência §8 da costura).
- **Conferência com o código:**
  - **Confere:** `review/service.py::reviewed_transaction_ids` e `repository.py::list_reviewed_transaction_ids`; `models.py::Review` com CHECK `acao` e `conta_para`; `api/client_access.py::AuthorizedClient` e `ClientAccess(firm_id, client_id, member_id)`; `api/review_routes.py` vazio, já ligado no `app.py:87`; `uploads.service.list_transactions(..., statement_id=, month=)` com ids `str(UUID)`; `list_uploads` → `UploadSummary(nickname, origin, closing_balance_cents, transaction_count, classification, ai_enabled)`; `set_classification_state`; `classification.service.learn` (sem commit, chama `lock_client`) e `current_suggestions` → `Suggestion(account_code, source, confidence, missing_rule_kind)`; `normalize_pattern("PIX RECEBIDO CONTRAPARTE 90") == "PIX RECEBIDO CONTRAPARTE"`; `registry.service.list_ledger_accounts`, `set_rule_account`, `lock_client`; `regra_historico.origem IN ('aceite','correcao')`; `format_brl(-48626) == "R$ -486,26"`; `routes.get_clock`; o plano do EMP-1 tem `41` como grupo (S) e não tem `7777`; o `placar` do HAR-06 lê `groups.*.items` com `posted_on`, `amount_cents`, `description`, `account_code` e `source`.
  - **Divergente (benigno):** o contexto §4.1 ordena os itens "na ordem do `list_uploads`" (`Upload.recebido_em`); o `list_transactions` ordena por `Statement.criado_em`. O quadro reordena pela ordem do `list_uploads`. "Empilhada sobre ENV-01, CLA-01, costura, CAD-05" já não vale: as quatro estão na branch (#136, #137, #138, CAD-05 `passing`), sem merge de branch alheia.
  - **Não verificável:** o tipo do quadro da WEB-02 só existe na branch remota (`web/src/components/ReviewBoard.tsx`, camelCase, grupos como listas); quem adapta `{count, items}` é a WEB-05.
- **Reaproveitar:** as funções acima, mais `api/problems.py::problem` e o padrão de `tests/uploads/env01_support.py` e `tests/classification/test_classification_layers.py` (IA falsa).
- **Não criar:** migração; outra consulta de "revisada"; leitura direta de `sugestao`, `movimentacao` ou `conta_contabil` (I-7); `_membership` nem cópia dele; tratador de 404/403; conferência de saldo (D-G).
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 03/12 · Textos (resposta à pergunta 1, por caio-nascime): "Escolha a conta para a troca." · "Escolha ao menos uma movimentação para aceitar." · aviso no singular: "Falta indicar a conta de imposto deste cliente: 1 movimentação seguiu para as outras camadas."
- 03/12 · c5 (resposta à pergunta 2, por caio-nascime): o teste conta as regras **ativas** por padrão (2); as inativas ficam como histórico.
- 03/12 · Decisões D1 a D10 confirmadas por caio-nascime.
- 03/12 · Pergunta 3 segue aberta, sem bloquear: quem confirma D3, D4 e D6 do `DECISIONS.md` é o líder, no PR.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | "2 regras novas" é ambíguo (resolvido, §5) | ATENÇÃO | c5 |
| 2 | Textos de três casos sem exemplo (resolvido, §5) | ATENÇÃO | c5, c6, c8 |
| 3 | `reviewed_count 1` (c2) e "passa para ready" (c3) não estão na resposta da ação: o teste lê o quadro depois | ATENÇÃO | c2, c3 |
| 4 | Em produção, quem marca o extrato `concluida` é a INT-01 (`statement_flow.py` ainda vazio). Sem ela, o quadro real mostra tudo pendente; o teste marca pelo serviço | ATENÇÃO | c1, c8 |
| 5 | RF-REV-02: "aceitar grupo afeta apenas o grupo visível". A API recebe ids; garantir o "visível" é da WEB-05 | ATENÇÃO | c5 |
| 6 | Decisões D3, D4 e D6 ainda "proposta" (pergunta 3) | ATENÇÃO | c1 a c5 |
| 7 | O passo 7 do smoke (`hx demo smoke`) depende do merge da INT-01; não faz parte do `feature verify` | ATENÇÃO | — |
Dependências DB-05 e HAR-06 estão `passing`. O tamanho (8 critérios, `review` e `api`) está coberto pela F1 e não conta como achado. Sem dado real: EMP-1 e os textos do gabarito são sintéticos.

## 7. Riscos
- **Empate de horário na última revisão** → D1: o lock serializa as escritas, os testes avançam o relógio e a limitação fica documentada.
- **`learn` falha depois de gravar a revisão** → tudo numa transação; em erro, rollback e nada gravado (contexto §7).
- **Conflito em `openapi.json` e `schema.d.ts` com a INT-01** → quem mergear por último roda `cd web && pnpm run gerar:api` no contêiner; nunca à mão.
- **Quebrar os 25 testes da costura** → só acrescentar abaixo, em `service.py` e `repository.py`; a T8 roda `tests/review` e `tests/api` inteiros.
- **Nome de campo mudar depois da WEB-05 gerar os tipos** → os contratos vão na T2 e são empurrados cedo; mudança só com aviso ao Arthur (WEB-05) e ao João (WEB-02) e issue `contrato:`.
- **Descrição em log** (R9) → nenhum log com descrição; só contagens.

## 8. Aprovação
- [x] Perguntas respondidas (nenhuma BLOQUEANTE; a 3 fica para o líder no PR)
- [x] Decisões do agente confirmadas (D1 a D10)
- [x] Plan e tasks revisados por caio-nascime em 03/12
