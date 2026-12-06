# Plan — PER-01 · Perguntas ao cliente (back)

**Status:** pronto para revisão
**Branch:** feat/PER-01-perguntas-ao-cliente-back · **Data:** 06/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/PER-01/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | (resolvida, seção 5) Texto do 404 de pergunta inexistente, de outro cliente ou de outra competência (c8). O plano dá o 409 e o 422, mas não este | ATENÇÃO | Título "Pergunta não encontrada"; detalhe "Esta pergunta não está mais disponível. Abra o link de novo para ver as que faltam." Títulos dos outros: 409 "Pergunta já respondida", 422 "Opção inválida" (detalhes do plano 9.9) | caio-nascime |
| 2 | (resolvida, seção 5: B com ressalva da maquininha) Linha `nenhuma` só porque falta a conta da regra (`tipo_regra_sem_conta`: tarifa, imposto, maquininha sem conta) também vira pergunta ao cliente? O plano diz "todas as `nenhuma`" | ATENÇÃO | Sim, como está no plano (o c1 conta todas). O teste do c1 configura tarifa e imposto, como o INT-01, e o caso não aparece na demo | caio-nascime |
| 3 | (resolvida, seção 5: opção A) Responder uma pergunta aberta cujas linhas já foram todas revisadas (some da lista, mas o POST direto ainda chega) | ATENÇÃO | Aceita, grava a resposta e devolve `{updated: 0}` (o 409 fica só para "não está aberta") | caio-nascime |

Mudanças na ficha (aplicadas em 06/12 com autorização de caio-nascime, só `criterios[c1, c14]` e `requisitos`; `estado` intocado; vão no commit de testes):
- c1 e c14: acrescentar "linha sem conta de tarifa, imposto, IOF ou aplicação (`tipo_regra_sem_conta`) não gera pergunta; maquininha, receita e sócio geram" (pergunta 2, B com ressalva); no c1, o N a contar exclui essas linhas. O texto atual do c1 já fala "sem contas de receita, maquininha e sócio", então só a exclusão dos quatro tipos é nova.
- c1: "calculado no teste a partir do gabarito" → "calculado no teste a partir das sugestões `nenhuma` gravadas, uma por linha nos padrões sem nome (c12)". O gabarito não diz quais linhas ficam `nenhuma`; é a classificação que diz.
- `requisitos`: acrescentar RF-PER-05 (o c5 transforma a resposta em conta "confirmada pelo cliente").

## 2. Decisões tomadas pelo agente
### D1 · `reviewed_ids` também no `answer_question` (no lugar de `is_reviewed`)
- **Alternativas:** A) um só parâmetro `reviewed_ids`, recebendo `review.reviewed_transaction_ids` · B) criar `review.is_reviewed` · C) manter o nome `is_reviewed` com a função de conjunto.
- **Escolhida:** A — `is_reviewed` não existe no `review` (só `reviewed_transaction_ids`, `review/service.py:50`); B mexe num módulo de outra ficha; C engana quem lê. A função ainda não existe no código, então o custo é só o plano 6.
- **Impacto:** T2, T6; issue `contrato:` (com D2 e D3). [x] confirmar (caio-nascime, 06/12)

### D2 · Escopo do link por `Protocol` em `questions/contracts.py`, sem importar `access`
- **Alternativas:** A) `LinkScope(Protocol)` com `firm_id`, `client_id`, `period_id`, `month`, `link_id` · B) importar `ClientLinkScope` de `access.contracts` · C) passar os 5 campos soltos.
- **Escolhida:** A — não há seta `questions → access` (`ARCHITECTURE.md` §6, R17); `ClientLinkScope` (`access/contracts.py:228`) já satisfaz o protocolo; mantém a assinatura do plano 6.
- **Impacto:** T2, T5, T6. [x] confirmar (caio-nascime, 06/12)

### D3 · Erros do domínio em `questions/contracts.py`, a rota traduz para RFC 9457
- `QuestionNotFoundError` (404), `QuestionClosedError` (409), `InvalidAnswerError` (422), no molde de `InvalidClientLinkError`. A rota usa `problem()` (`api/problems.py`). O 404 de pergunta **não** conta no limitador do link (só `InvalidClientLinkError` conta; o id é UUID imprevisível).
- `questions/contracts.py` não está na lista da 8.3 para a PER-01: nenhuma outra ficha de hoje o edita (REV-02 usa `cancel.py`, CAD-09 `reapply.py`). Issue `contrato:` antes do código (regra 11).
- **Impacto:** T2, T6. [x] confirmar (caio-nascime, 06/12)

### D4 · Resposta e sugestão na mesma transação; corrida decidida pelo banco
- `set_client_suggestion` **não** faz `commit` (como `classification.learn`): usa `lock_client` + `repository.replace_suggestions` com `cliente`/`media`. `answer_question` grava a resposta por `UPDATE … WHERE situacao = 'aberta'`; 0 linhas → 409; depois as sugestões e **um** `commit`. Dois toques ao mesmo tempo: o segundo recebe 409 (molde da ACE-02/F4).
- **Impacto:** T2, T6 (c5, c8, c9). [x] confirmar (caio-nascime, 06/12)

### D5 · Regras do agrupamento que o plano não fixa
- `create_questions` começa com `registry.lock_client` (dois extratos da mesma competência classificando juntos não duplicam grupo).
- Sinal: valor > 0 → `entrada`, < 0 → `saida`; valor 0 não vira pergunta (`movimentacao` não tem CHECK contra 0).
- Linhas de pergunta **respondida** continuam `viva` (o índice único as tira de nova pergunta; `answers_for` já lê viva ou não).
- Teto: as abertas que já existem na competência contam nos 30; acrescentar linha a grupo aberto não conta; empate na soma → padrão em ordem alfabética, depois data da linha mais antiga (determinístico).
- Ordem na tela: maior soma absoluta primeiro; linhas por data e ordem do arquivo; `description` da pergunta = a da linha mais recente (contrato).
- **Impacto:** T3, T5 (c1, c12, c14). [x] confirmar (caio-nascime, 06/12)

### D6 · Leituras públicas reaproveitam `uploads` e `registry`, sem função nova
- Linhas do grupo: `uploads.list_transactions(month=scope.month)` filtrada pelos ids; apelido da conta e "classificando": `uploads.list_uploads(month)` (`classification == 'aguardando'`). Contas: `registry.get_rule_accounts` (já só analíticas do plano atual) e `registry.get_partner_accounts` (entrada/saída pelo sinal).
- **Impacto:** T5, T6. [x] confirmar (caio-nascime, 06/12)

## 3. Resumo e abordagem
O que nenhuma camada classificou vira pergunta agrupada ao cliente, que responde pelo link com uma das opções do sinal; a resposta vira sugestão `cliente` quando o tipo tem conta, e a reclassificação não desfaz nem duplica nada.
Ordem: (1) commit só de testes; (2) contratos (D1 a D3) com issue `contrato:` e `set_client_suggestion` no fim de `classification/service.py`; (3) `create_questions` e o repositório (tirar linhas resolvidas → `resolvida`, agrupar, acrescentar a grupo aberto, sem nome por linha, teto); (4) `statement_flow`: fora de `to_classify` as linhas `cliente` ou de pergunta respondida; (5) `list_public_questions` e o GET; (6) `answer_question` e o POST; (7) `docs/modulos/questions.md`, `pnpm run gerar:api`; (8) `hx verify`.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/PER-01.md` e `README.md`; plano v1.4 §2, 4–7, 8 (8.1–8.3), 9.9, 17 (e 9.1.1 para conferir a NUC-06); `onda_final_para_colar.md`. Todos existem; o conteúdo está colado no `DECISIONS.md` §17 (confere, só os títulos ganharam o prefixo "Onda final ·").
- **DECISIONS lidas:** D-J e D21 (opções fixas por sinal, sem texto livre, resposta única, "não sei" pendente → `ANSWER_OPTIONS`, 409, c6) · D22 (agrupamento automático e teto 30 → c14) · D-N (resposta não ensina o histórico) · D-L (transitória: nada aqui) · D28 (demo configura `despesa` e `receita`) · F3 (ficha densa: não é achado) · exceção F4 (`questions/models.py` importa modelos) · NUC-03/R1–R3 (RLS por escritório; cliente e competência do link filtrados no código → R18) · ACE-05/Q1 e R3 (link reusa a competência; limitador) · NUC-05: só D-O (sem migração nova).
- **Planos das dependências:** `planos/NUC-06/plan.md` (**aprovado**) e `progress/NUC-06.md`; `planos/NUC-07/plan.md` (**pronto para revisão**: decisões = intenção, não decidida; o progress diz "aprovado no chat").
- **Conferência com o código (base `e3d9553`, NUC-06 mergeada):**
  - confere: `create_questions` neutra devolvendo 0 (`questions/service.py:31`); `statement_flow` chama `create_questions` e `reapply_answers` com `reviewed_ids`, `try` com `rollback` (`api/statement_flow.py:118`); import como módulo (NUC-06 D2); `ANSWER_OPTIONS` com os textos da 4.3 (`questions/contracts.py:45`); `answers_for`, `open_questions_for`, `count_open` reais; stubs `cancel.py`/`reapply.py`; `TRANSFER_PREFIXES` (18) e `normalize_pattern` reexportados (`classification/service.py`); `live_scope = _live_scope` (`api/public_routes.py:108`, NUC-07 D2); rotas 501 (`api/public_question_routes.py`); modelos `Question`/`QuestionLine` com o índice único parcial e os CHECKs da 5; `ReviewGroup.CLIENT_CONFIRMED` (`review/contracts.py:36`); `RuleKind.INCOME/EXPENSE/OWN_TRANSFER/LOAN` com os mesmos valores de `AnswerKind`.
  - divergente: (a) contexto §3 cita `statement_flow.py:66-76`; hoje é `:75-84` (só a linha; o comportamento confere). (b) contrato `answer_question(…, is_reviewed)`: `is_reviewed` não existe (D1). (c) `list_public_questions(db, scope, …)`: o tipo do `scope` é de `access`, sem seta (D2). (d) `set_client_suggestion`, `list_public_questions` e `answer_question` ainda não existem (esperado).
  - não verificável: "4 ou 5 perguntas por conta nas fixtures" (auditoria fora do repo). Conta do agente para EMP-1-01 com tarifa e imposto configurados: 17 linhas `nenhuma` em **9** grupos (8 com nome + a TED sem nome); conferir no T1.
- **Reaproveitar:** `classification.current_suggestions`, `normalize_pattern`, `TRANSFER_PREFIXES`, `repository.replace_suggestions`; `registry.lock_client`, `get_rule_accounts`, `get_partner_accounts`; `uploads.statement_period`, `list_transactions`, `list_uploads`; `questions.answers_for`, `ANSWER_OPTIONS`; `api.problems.problem`; testes: `tests/nuc06_support.py` (`seed_statement`, `client_session`, `superuser`) e o padrão de `tests/api/test_api_demo_flow.py` (`FakeAI`, link, envio, `_write_reviews`; copiar, não importar).
- **Não criar:** outra normalização; leitura nova em `uploads`/`registry`; migração (D-O); nada em `cancel.py`/`reapply.py` (REV-02, CAD-09); histórico a partir da resposta (D-N).
- **Base visual:** sem tela, base visual não aplicável.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 06/12 · Pergunta 1 aceita no padrão: 404 "Pergunta não encontrada" / "Esta pergunta não está mais disponível. Abra o link de novo para ver as que faltam."; 409 "Pergunta já respondida"; 422 "Opção inválida" (por caio-nascime)
- 06/12 · Pergunta 2: **opção B, só para tarifa, imposto, IOF e aplicação** (por caio-nascime). Linha `nenhuma` com `tipo_regra_sem_conta` desses quatro tipos não vira pergunta; o contador vê o aviso da regra. `maquininha` (e receita, sócio) sem conta **continua gerando pergunta**, como pede o c1. Sem mudança em código existente: filtro no `create_questions` novo, lendo `Suggestion.missing_rule_kind` de `current_suggestions`, com os quatro tipos numa constante (`RULE_KINDS_WITHOUT_QUESTION`) e comentário dizendo onde acrescentar a maquininha se um dia se quiser
- 06/12 · Pergunta 3: **opção A**. Responder pergunta com todas as linhas revisadas grava a resposta e devolve `{updated: 0}` (por caio-nascime)
- 06/12 · D1 a D6 aceitas (por caio-nascime)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | (resolvida, seção 5) Texto do 404 de pergunta não definido (pergunta 1) | ATENÇÃO | c8 |
| 2 | N "a partir do gabarito": o gabarito não diz o que fica `nenhuma` (sugestão na seção 1) | ATENÇÃO | c1, c2, c3 |
| 3 | c1, c5, c7 e c9 mudam quando a CLA-04 (receita, maquininha, sócio) e a CLA-02 entrarem: o teste configura `receita`, `despesa` e a conta do sócio **depois** de as perguntas existirem | ATENÇÃO | c1, c5, c7, c9 |
| 4 | Contrato muda (D1 a D3) e arquivos fora da 8.3: `questions/contracts.py`, `docs/modulos/questions.md`, `openapi.json`/`schema.d.ts` (409 e 422 nas rotas; regerar, R11) | ATENÇÃO | c5–c9 |
| 5 | Só tarifa, imposto, IOF e aplicação sem conta ficam fora das perguntas. Para a maquininha virar regra faltam CLA-04 (palavra-chave), CAD-09 (tela da conta), `_RULE_LABELS` de `review/service.py` (aviso "falta a conta" ignora os tipos novos) e HAR-07 (D28 não configura `maquininha`); nenhum é desta ficha | ATENÇÃO | c1, c14 |
| 6 | RF-PER-05 coberto pelo c5 e ausente de `requisitos` | ATENÇÃO | c5 |
| 7 | Plano da NUC-07 sem "aprovado" no arquivo; a decisão usada (D2, `live_scope`) confere com o código | ATENÇÃO | c8 |
| 8 | Sem R16: `test_api_final_stubs.py` só fixa o 404 do link recusado nas rotas públicas, que continua | — | — |
| 9 | Ficha densa (F3); dependências NUC-06 e NUC-07 `passing`; dados só sintéticos (EMP-1-01, descrições inventadas) | — | — |

## 7. Riscos
- Prazo: janela até domingo 24h (Corte C seg 06h), 14 critérios → T3 e T6 primeiro; T7 curta.
- Ciclo de import → só `questions → classification/registry/uploads` pelo `service`; o teste de fronteira de `classification` já lista `questions`.
- Corrida (dois extratos, dois toques) → `lock_client` e `UPDATE` condicional (D4, D5).
- Log com dado do cliente → só contagens (grupos criados, linhas resolvidas, fora do teto).
- Conflito com REV-02 nos gerados e no `statement_flow` → gerados regerados; REV-02 não edita `statement_flow`.

## 8. Aprovação
- [x] Perguntas 1 a 3 respondidas (caio-nascime, 06/12)
- [x] Decisões do agente D1 a D6 confirmadas (caio-nascime, 06/12)
- [ ] Plan e tasks revisados por ____ em __/12
