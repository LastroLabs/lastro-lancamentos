# PER-01 · Perguntas ao cliente (back)

- Responsável: caio-nascime · Branch: `feat/PER-01-perguntas-ao-cliente-back` · Início: 06/12/2026
- Ficha: `features/PER-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O que nenhuma camada classificou vira pergunta agrupada ao cliente (teto de 30 por competência). O cliente responde pelo link com uma opção do sinal; a resposta com conta vira sugestão `cliente`. Reclassificar não duplica nem desfaz a resposta.

## Próxima ação
Revisão humana do PR da PER-01 e do `plan.md` (falta o "revisados por ____" da seção 8). Depois do merge: REV-02 (cancelar pergunta, tela `ClientQuestions.tsx`) e CAD-09 (`reapply_answers`).

## Bloqueios e perguntas
- `test_nuc06_c10_contratos_publicados` passa ao `create_questions` um `reviewed_ids` síncrono (`lambda *_: set()`); o real é assíncrono. Passa hoje porque o código só consulta as revisões quando sobra linha sem classificação. Pedir à NUC-06 que corrija o teste.
- 2 testes de front (`test_web01_front_instala_lint_testes_e_build_no_conteiner`, `test_cad10_c1_socios`) falharam uma vez na suíte inteira e passaram isolados e no `hx verify`.

## Feito
- 06/12 · S3 · Correção da revisão do PR #186: link antes do corpo, 422 em RFC 9457; `openapi.json` e `schema.d.ts` regerados; tarefas T1 a T8 marcadas no `tasks.md`.
- 06/12 · S2 · Issue `contrato:` #183 (LinkScope, erros do domínio, `reviewed_ids` no `answer_question`, `set_client_suggestion`).
- 06/12 · S2 · `questions/contracts.py`, `questions/repository.py`, `questions/service.py` (`create_questions`, `list_public_questions`, `answer_question`, `RULE_KINDS_WITHOUT_QUESTION`), `classification.set_client_suggestion`, `statement_flow` (fora da reclassificação: sugestão `cliente` e pergunta respondida), rotas públicas GET e POST com 404, 409 e 422.
- 06/12 · S2 · `openapi.json` e `schema.d.ts` regerados; `docs/modulos/questions.md` e setas do `ARCHITECTURE.md` atualizados.

## Rodei
- 06/12 · S3 · depois do lock: `hx verify` OK; `pytest tests/questions tests/api tests/classification` → 56 passaram; `hx feature verify PER-01` → c1 a c14 OK
- 06/12 · S3 · `pytest` completo (container) → 881 passaram, 0 falhas
- 06/12 · S3 · `hx feature verify PER-01` → c1 a c14 OK; `hx check-clean` → 0 achados
- 06/12 · S2 · `pytest tests/questions -q` (container) → 16 passaram
- 06/12 · S2 · `ruff check .` → sem achados
- 06/12 · S2 · `hx check-clean` → 0 achados (verificação de nomes pulada: variável não definida)
- 06/12 · S2 · `hx feature verify PER-01` → c1 a c14 OK, ficha `passing`
- 06/12 · S2 · `hx verify` → OK (arquitetura e E2E pulados: não implementados)

## Falhou
- 06/12 · S3 · Revisão complementar do PR #186 (P1): `answer_question` travava a pergunta (`record_answer`) antes do cliente (`set_client_suggestion`), ordem oposta à de `create_questions`; risco de deadlock. Corrigido, sem teste de concorrência (não consegui provocar o deadlock de forma determinística).
- 06/12 · S3 · Revisão do PR #186 (rubrica 8/12): o POST de resposta validava o corpo antes do link, e o 422 vinha do FastAPI, em inglês. Corrigido; testes novos em `tests/questions/test_questions_answer_body.py` falhavam antes e passam agora.
- 06/12 · S3 · A branch local foi trocada para a da WEB-08 entre sessões e o commit só de testes caiu nela (sem push). Movido para a branch da PER-01 com cherry-pick; a WEB-08 voltou a igualar o remoto.
- 06/12 · S2 · `pytest` completo: `test_nuc06_c10_contratos_publicados` falhou com `'set' object can't be awaited`; corrigido no código (revisões só lidas se sobra linha `nenhuma`), sem editar o teste.
- 06/12 · S2 · `pytest` completo: `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` falhou porque o `openapi.json` regerado não estava no stage; passou depois do `git add`.
- 06/12 · S2 · `pytest` completo: 2 testes de front falharam uma vez e passaram isolados.

## Decisões
- 06/12 · S3 · Ordem única de bloqueios nas operações que gravam perguntas: cliente (`registry.lock_client`) e depois pergunta. `answer_question` trava o cliente antes de `find_question`/`record_answer`; o `UPDATE` condicional continua e as recusas fazem `rollback`. Registrado em `docs/modulos/questions.md`.
- 06/12 · S3 · O corpo do POST de resposta é lido à mão depois do `live_scope` (padrão da rota de upload: `Request` e `openapi_extra`); qualquer corpo inválido vira `problem(422, "Opção inválida", ...)`. O 404 da pergunta continua à frente do 422 da opção.
- 06/12 · S3 · Regra 3: não editei testes existentes; o pedido da revisão virou arquivo novo, em commit só de testes anterior à correção.
- 06/12 · S2 · Contrato sem import de `access`: `LinkScope` por `Protocol` (plano D2).
- 06/12 · S2 · 422 da rota de resposta documentado como `Problem`, como as outras rotas do projeto; um `kind` fora da lista ainda recebe o 422 padrão do FastAPI.
- 06/12 · S2 · `ruff format` não aplicado: 14 arquivos de outras fichas já estavam fora do formato.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações