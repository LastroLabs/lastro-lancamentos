# Tasks — PER-01 · Perguntas ao cliente (back)

**Plan:** planos/PER-01/plan.md · **Ficha:** features/PER-01.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [x] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c14
- **Regra de negócio (em linguagem simples):** o que nenhuma camada classificou vira uma pergunta por grupo (mesma competência, mesmo padrão sem números, mesmo sinal). O cliente vê só as abertas, com as opções do sinal, e responde uma vez. A resposta com conta vira sugestão "cliente"; sem conta ou "não sei", a linha continua pendente. Reclassificar não duplica pergunta, não desfaz resposta e tira da pergunta a linha que outra camada resolveu.
- **Critérios de aceite:**
  - [x] `tests/questions/test_questions_flow.py` com as 14 funções de `verificacao`, nomes exatos (`test_per01_c1_sobrou_vira_pergunta_agrupada` … `test_per01_c14_teto`)
  - [x] Todas falham hoje pelo motivo certo (501 nas rotas, `create_questions` devolve 0, função ausente)
  - [x] Só dados inventados: `demo_world`, EMP-1-01 de `synthetic_fixtures_dir`, descrições criadas no teste
  - [x] `receita`, `despesa` e conta do sócio configuradas **depois** de as perguntas existirem (achado 3: a CLA-04 não pode mudar o resultado)
- **Exemplos:** EMP-1-01 com tarifa `4101` e imposto `2102` configurados e `FakeAI` que devolve `None` → N calculado das sugestões `nenhuma` gravadas (o agente conta 9; o teste calcula, não fixa, e exclui linhas com `tipo_regra_sem_conta` dos quatro tipos); `PIX RECEBIDO CONTRAPARTE 90/59/58` → um grupo de 3 créditos (c5). c12: duas linhas `TED ENVIADA CPF 111.222.333-00 CNPJ … AG 0001 CC 12345-0` com números diferentes → 2 perguntas. c14: 35 descrições com nomes só de letras diferentes (`FORNECEDOR ALFA`, `… BRAVO`…) e valores distintos via `seed_statement` → 30 perguntas, as 5 de menor soma sem pergunta. extra no c1: com a tarifa sem conta configurada, as linhas de tarifa ficam sem pergunta. c4: `seed_statement` (fica `aguardando`) e link de 12/2026 → `status` "classificando". c3: pergunta `cancelada` semeada como superusuário (`cancelada_por`, `viva = false`).
- **Arquivos:** `tests/questions/test_questions_flow.py`
- **Reaproveitar:** `tests/nuc06_support.py`; copiar (não importar) `FakeAI`, `_issue_link`, `_send`, `_write_reviews` de `tests/api/test_api_demo_flow.py`
- **Fora do escopo:** código de produção; testes de outra ficha (não há R16)
- **Pronto quando:** `docker compose run --rm dev pytest tests/questions/test_questions_flow.py -q` mostra só as 14 falhas esperadas

## [x] T2 · Contratos e `set_client_suggestion`
- **Critérios da ficha:** c5, c8 (base)
- **Regra de negócio:** a resposta do cliente vira uma sugestão nova "cliente", confiança média, para cada linha; a anterior fica guardada (não é apagada). Erros do domínio têm nome próprio para a rota responder certo.
- **Critérios de aceite:**
  - [x] Issue `contrato:` aberta antes do código, citando REV-02, CAD-09, ENV-06 e EXP-01 (D1 a D3)
  - [x] `questions/contracts.py`: `LinkScope` (`Protocol`), `QuestionNotFoundError`, `QuestionClosedError`, `InvalidAnswerError`
  - [x] `set_client_suggestion(db, firm_id, client_id, transaction_ids, account_code, now)` no **fim** de `classification/service.py`, com `lock_client` e `replace_suggestions`, **sem** `commit` (D4); exportada em `__all__`
- **Exemplos:** 3 linhas, `3101` → 3 sugestões atuais `3101`/`cliente`/`media`, as antigas com `atual = false`; lista vazia → nada gravado
- **Arquivos:** `src/lastro/questions/contracts.py`, `src/lastro/classification/service.py`
- **Reaproveitar:** `repository.replace_suggestions`, `registry.lock_client` · **Não criar:** histórico (D-N: a resposta não ensina)
- **Fora do escopo:** `cancel.py`, `reapply.py`
- **Decisões relacionadas:** D1, D2, D3, D4
- **Pronto quando:** `ruff check src/lastro/questions src/lastro/classification` limpo e `pytest tests/classification tests/questions/test_questions_reads.py -q` verde

## [x] T3 · `create_questions`: resolver, agrupar, acrescentar, teto
- **Critérios da ficha:** c1, c11 (parte da pergunta), c12, c14
- **Regra de negócio:** primeiro, a linha de pergunta aberta que deixou de ser `nenhuma` sai dela; pergunta sem linha passa a "resolvida". Depois, as linhas do extrato ainda `nenhuma`, não revisadas, sem pergunta viva, sem `tipo_regra_sem_conta` de tarifa, imposto, IOF ou aplicação (falta de conta dessas regras é do contador, não do cliente; maquininha sem conta continua gerando pergunta) e nunca canceladas pelo contador entram em grupos (competência, padrão, sinal). Grupo que já tem pergunta aberta na competência recebe as linhas; padrão vazio ou "sem nome" (sobra nada depois do prefixo e de CPF, CNPJ, AG, CC) gera uma pergunta por linha, que nunca recebe outras. No máximo 30 abertas por competência, as de maior soma absoluta.
- **Critérios de aceite:**
  - [x] Devolve quantas perguntas criou; nenhuma pergunta repetida ao rodar duas vezes
  - [x] Pergunta "sem nome" nunca recebe linha nova, nem de outro extrato
  - [x] Teto conta as abertas que já existem; o resto fica `nenhuma`, sem pergunta; log só com contagens
  - [x] Linha de pergunta `cancelada` nunca volta a ser pergunta
  - [x] Linha `nenhuma` com `tipo_regra_sem_conta` de tarifa, imposto, IOF ou aplicação não vira pergunta (teste próprio no T1: tarifa sem conta configurada)
  - [x] Os quatro tipos ficam numa constante `RULE_KINDS_WITHOUT_QUESTION` em `questions/service.py`, com comentário: acrescentar `maquininha` aqui se um dia ela também não deve gerar pergunta
- **Exemplos:** `PIX RECEBIDO CONTRAPARTE 90` e `… 59`, ambos créditos → um grupo; `PIX RECEBIDO CONTRAPARTE 90` crédito e `PIX ENVIADO CONTRAPARTE 90` débito → dois; linha de valor 0 → sem pergunta (D5); 2 linhas de pergunta aberta viram `ia` → `viva = false`, pergunta `resolvida`
- **Arquivos:** `src/lastro/questions/service.py`, `src/lastro/questions/repository.py`
- **Reaproveitar:** `uploads.statement_period`, `uploads.list_transactions`, `classification.current_suggestions`, `normalize_pattern`, `TRANSFER_PREFIXES`, `registry.lock_client`, o `reviewed_ids` recebido · **Não criar:** outra normalização
- **Fora do escopo:** `statement_flow` (T4); cancelar (REV-02)
- **Decisões relacionadas:** D5; pergunta 2 (B só para os quatro tipos)
- **Pronto quando:** `pytest tests/questions/test_questions_flow.py -q -k "c1_ or c12 or c14"` passa

## [x] T4 · `statement_flow`: o que o cliente resolveu não volta à classificação
- **Critérios da ficha:** c2, c10, c11
- **Regra de negócio:** linha com sugestão atual "cliente" ou com pergunta respondida (mesmo sem conta) fica fora da classificação, também no "Classificar de novo". O resto segue como hoje; depois, `create_questions` com `reviewed_ids`.
- **Critérios de aceite:**
  - [x] `to_classify` sem as linhas `cliente` e sem as de `answers_for`
  - [x] A ordem e o `try` com `rollback` da NUC-06 continuam iguais (`tests/api/test_api_flow_order.py` verde)
- **Exemplos:** depois do c5, IA falsa que sugere `4101` → as 3 continuam `3101`/`cliente`; a linha do c6 não aparece nos pedidos da IA; grupo aberto de 2 linhas e IA que sugere `3101` → as 2 `ia` e a pergunta `resolvida`
- **Arquivos:** `src/lastro/api/statement_flow.py`
- **Reaproveitar:** `classification.current_suggestions`, `questions.answers_for` · **Não criar:** leitura nova em `questions`
- **Fora do escopo:** `reapply_answers` (CAD-09)
- **Pronto quando:** `pytest tests/questions/test_questions_flow.py -q -k "c2_ or c10 or c11"` e `pytest tests/api -q` passam

## [x] T5 · `list_public_questions` e `GET /publico/{code}/questions`
- **Critérios da ficha:** c3, c4, c11 (some da lista), c13
- **Regra de negócio:** pelo link, o cliente vê só as perguntas abertas do seu cliente e da sua competência, sem as linhas que o contador já revisou; cada uma com a descrição, o total, as linhas (data, valor, descrição da linha, apelido da conta) e as opções do sinal. Nunca o código de conta. Enquanto algum extrato da competência estiver "aguardando", mostra "classificando".
- **Critérios de aceite:**
  - [x] Filtra por escritório, cliente **e** competência do link (R18)
  - [x] Pergunta sem linha restante não aparece; `cancelada`, `respondida` e `resolvida` não aparecem
  - [x] Rota chama `live_scope` (limitador e link recusado → 404 do link) e passa `review.reviewed_transaction_ids` (R17)
- **Exemplos:** grupo de 3 créditos → item com 3 linhas e as 5 opções de entrada ("Venda ou recebimento de cliente" … "Não sei"); débito → "Pagamento de fornecedor ou despesa da empresa"…; extrato `aguardando` → `{"status": "classificando", …}`
- **Arquivos:** `src/lastro/questions/service.py`, `src/lastro/questions/repository.py`, `src/lastro/api/public_question_routes.py`
- **Reaproveitar:** `uploads.list_transactions(month=…)`, `uploads.list_uploads`, `ANSWER_OPTIONS`, modelos de resposta já criados pela NUC-07 · **Não criar:** novo `QuestionsView`
- **Fora do escopo:** tela (`ClientQuestions.tsx` é da REV-02)
- **Decisões relacionadas:** D2, D5, D6
- **Pronto quando:** `pytest tests/questions/test_questions_flow.py -q -k "c3_ or c4_ or c13"` e `pytest tests/api/test_api_final_stubs.py -q` passam

## [x] T6 · `answer_question` e `POST /publico/{code}/questions/{question_id}/answer`
- **Critérios da ficha:** c5, c6, c7, c8, c9
- **Regra de negócio:** o cliente responde uma vez. A opção tem de valer para o sinal. A resposta fica gravada com a data e o link. Se o tipo tem conta analítica no plano atual (regra do tipo; no sócio, a conta de entrada ou de saída pelo sinal), as linhas ainda não revisadas ganham sugestão "cliente"; senão continuam pendentes com a nota da resposta.
- **Critérios de aceite:**
  - [x] Fora do escopo do link ou id malformado → 404 igual ao de inexistente (pergunta 1); não aberta → 409 "Esta pergunta já foi respondida. Obrigado!"; opção fora do sinal → 422 "Escolha uma das opções da lista."; todos RFC 9457
  - [x] `UPDATE` condicional + uma transação (D4); devolve `{updated: n}`
  - [x] `responses` da rota com 409 e 422; `pnpm run gerar:api` regera os tipos
- **Exemplos:** regra `receita` → `3101`, grupo de 3 créditos → `{updated: 3}`; `despesa` sem regra → `{updated: 0}` e `answers_for` devolve a resposta; sócio saída `4104`, `socio` num débito → `4104`; `despesa` num crédito → 422; grupo de 2 com 1 aceita → `{updated: 1}`
- **Arquivos:** `src/lastro/questions/service.py`, `src/lastro/questions/repository.py`, `src/lastro/api/public_question_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts` (gerados)
- **Reaproveitar:** `registry.get_rule_accounts`, `registry.get_partner_accounts`, `set_client_suggestion` (T2), `problem()` · **Não criar:** histórico
- **Fora do escopo:** trocar resposta (D-J: única); reaplicar depois (CAD-09)
- **Decisões relacionadas:** D1, D3, D4, D6; perguntas 1 e 3
- **Pronto quando:** `pytest tests/questions/test_questions_flow.py -q -k "c5_ or c6_ or c7_ or c8_ or c9_"` e `pytest tests/web -q` passam

## [x] T7 · Documentação do módulo
- **Critérios de aceite:**
  - [x] `docs/modulos/questions.md`: funções da PER-01 "real", agrupamento, teto, erros e `LinkScope`
  - [x] `ARCHITECTURE.md` §6: tirar "(onda final)" das setas `questions → classification` e `questions → registry`
- **Arquivos:** `docs/modulos/questions.md`, `ARCHITECTURE.md`
- **Pronto quando:** `hx check-clean` sem achados

## [x] T8 · Verificação final
- **Critérios de aceite:**
  - [x] `git diff 0c2f894 -- tests/` só acrescenta `tests/questions/test_questions_answer_body.py` (arquivo novo pedido na revisão do PR #186, em commit só de testes); nenhum teste existente mudou
  - [x] `ruff check .` limpo
  - [x] `hx check-clean` e `hx verify` em OK
  - [x] `hx feature verify PER-01` grava `passing`
- **Pronto quando:** os três comandos do `hx` terminam com código 0
