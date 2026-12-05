# REV-02 · Perguntas nas telas: o cliente responde, o contador vê e cancela: contexto para implementação

**Dono:** Raissa · **Janela:** Dom 08h → seg 08h; merge assim que passar · **Prioridade:** must · **Módulo da ficha:** `review` · **Horas:** 10–15 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

O momento central da demo. O cliente responde as perguntas no celular; o contador vê a resposta na revisão, junto da linha, e pode cancelar uma pergunta que não faz sentido.

Ficha densa (F1): junta a WEB-07 e o cancelar. Os critérios das partes juntadas foram renumerados em sequência.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 6 | O cliente, no mesmo link, responde as perguntas (uma por contraparte) | Perguntas sem texto livre | PER-01, REV-02 |
| 7 | O contador revisa: Prontas, **Confirmadas pelo cliente** (com a resposta), Pendentes | Revisão e aprendizado | REV-02 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06, NUC-07.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** ENV-06 precisa de PER-01, EXP-01 e REV-02 no merge; PER-01 e REV-02 só mergeiam depois da NUC-06; REV-02 mergeia de preferência depois da PER-01 (não é regra do `hx`); WEB-06 monta a ClientQuestions, que a REV-02 preenche;
- **Sequência do dono (WIP=1):** NUC-07 → REV-02 → WEB-08.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `review.get_board` é pública e dá a conta efetiva e a situação de cada linha; `_group` monta os grupos ✔; `notices: tuple[str, ...]` e `test_review_transactions.py:140` exige `notices == []` ✔.
- `web/src/components/SourceBadge.tsx:9-14` só mapeia regra, histórico, IA e nenhuma ✔; `ReviewPage.tsx:199` filtra só `ia` e `nenhuma` ✔.
- A NUC-06 publica `answers_for`, `open_questions_for` e o stub `questions/cancel.py`; a NUC-07 cria a rota de cancelar (501), a `ClientQuestions` e o `ClientAnswerNote` vazios.
- Testes de front: padrão atual (Vitest chamado pelo pytest, como a WEB-01/WEB-05).

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `questions` | `cancel_question(db, firm_id, client_id, question_id, member_id, now)` | Em `questions/cancel.py`, reexportada pelo `service.py` | REV-02 (NUC-06: stub que levanta `NotImplementedError`; a rota responde 501) |
| `review` | `ReviewItem` | + `client_answer: ClientAnswer \| None`, `open_question_id: str \| None` | REV-02 |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| POST | `/clients/{id}/questions/{question_id}/cancel` | `api/question_routes.py` | REV-02 | responsável | — | 204 |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`review/{service,contracts}.py`; `questions/cancel.py`; `api/question_routes.py` (corpo do cancelar); `api/review_routes.py` (`ReviewItemResponse` ganha `client_answer` e `open_question_id`); `docs/api/openapi.json` e `web/src/api/schema.d.ts` (regerados); `pages/accountant/review/ClientAnswerNote.tsx`; `components/ReviewBoard.tsx` (monta a `ClientAnswerNote` em cada linha); `components/SourceBadge.tsx` ("Parecida" e "Cliente"); filtro de origem na `ReviewPage` [planejar: arquivo exato]; `pages/client/ClientQuestions.tsx`; `copy/client.json` e `copy/accountant.json` (suas seções)

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| PER-01 × REV-02 × CAD-09 | `questions/` | Dom → seg | Arquivos separados: PER-01 em `service.py`/`repository.py`, REV-02 em `cancel.py`, CAD-09 em `reapply.py` (stubs da NUC-06) |
| WEB-06 × REV-02 | `copy/client.json` | Sáb → dom | Seções próprias (R20); WEB-06 → REV-02 |
| REV-02 × ENV-06 | `review/service.py` | Dom → seg | REV-02 → ENV-06 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### REV-02 — Perguntas nas telas: o cliente responde, o contador vê e cancela (junta a WEB-07 e o cancelar)

- **Módulos:** review, web, questions (`cancel.py`), api (`question_routes.py`). **Requisitos:** RF-REV-01, RF-PER-01, RF-PER-03, RF-PER-04, RF-PER-06, RF-AVI-02. **Depende de:** NUC-06, NUC-07. **Esforço:** 10–15 h. **Dono:** RaissaOliveira19. **Janela:** domingo 08h → segunda 08h. **Merge:** assim que passar; de preferência depois da PER-01 (não é regra do `hx`: a ficha é `passing` sem ela). **Prioridade:** must.
- **Objetivo:** o momento central da demo. O cliente responde as perguntas no celular; o contador vê a resposta na revisão, junto da linha, e pode cancelar uma pergunta que não faz sentido.
- **`start`:** a NUC-06 é revisada domingo de manhã e mergeada até 12h; até ela ser `passing`, o `hx` recusa o `start`. Trabalhe numa branch **sem** o nome `feat/REV-02-*` (uma branch remota com esse nome bloqueia o `start`, mesmo com `--sem-branch`) e rode o `start` depois do merge.
- **Ordem de trabalho:** Parte B primeiro (só front, contra a API falsa no formato da NUC-07), depois a Parte A e a C, com dados semeados direto nas tabelas: **nenhum critério precisa da PER-01** (a sugestão `cliente` é inserida no banco; `set_client_suggestion` é da PER-01). O fluxo completo (cliente responde → contador vê) é provado no ensaio e no cenário integrado.

**Parte A · Revisão.**

Grupos (atualiza a REV-01):
- **Confirmadas pelo cliente:** sem revisão do contador **e** com sugestão atual `cliente` (resposta com conta).
- **Prontas:** tem conta, não está acima, e a última revisão não é "pendente".
- **Pendentes:** o resto, **inclusive** as linhas com resposta sem conta ou "Não sei", que mostram a nota da resposta (RF-PER-04).
- Depois da revisão do contador, a linha segue a regra da REV-01. Aceitar uma linha com sugestão `cliente` ensina o histórico (`aceite`).

Passo a passo: `ReviewItem.client_answer` por `questions.answers_for` e `ReviewItem.open_question_id` por `questions.open_questions_for` (seta `review → questions`, R17); `_group` atualizado; `ClientAnswerNote` mostra "O cliente disse: Venda ou recebimento de cliente (05/12, 14:32)" em qualquer grupo (em Pendentes, por exemplo, "O cliente disse: Não sei"); linha com pergunta aberta mostra "Pergunta enviada ao cliente" e o botão "Cancelar pergunta"; filtro de origem ganha "Cliente"; `SourceBadge` ganha "Parecida" (`parecidas`) e "Cliente" (`cliente`), com a copy na seção da REV-02.

**Parte B · Perguntas na página do cliente** (`ClientQuestions.tsx`, montada pela WEB-06):
1. Ao abrir o link e depois de cada envio aceito, `GET /publico/{code}/questions`.
2. 'classificando' → "Estamos lendo seu extrato. As perguntas aparecem aqui em instantes." e nova consulta a cada 3 s por até 60 s; depois, "Volte a este link mais tarde para ver se há perguntas."
3. Cada pergunta: descrição, total, as linhas (data, valor com `formatMoney`, descrição da linha, conta) e as opções como botões de largura total. Ao tocar, envia; com 200, mostra "Respondido. Obrigado!" no lugar das opções (até recarregar; ao reabrir, a pergunta não aparece mais, RF-PER-06).
4. 409 → texto da API e a pergunta encerrada; 422 → texto; rede → "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo."; sem perguntas → "Nenhuma pergunta por enquanto. Obrigado!"
5. Responsiva (limites da WEB-06).

**Parte C · Cancelar** (`questions/cancel.py::cancel_question`, stub da NUC-06; corpo de `POST /clients/{id}/questions/{question_id}/cancel`): só pergunta aberta; linhas com `viva = false`; `situacao` `cancelada` com `cancelada_por` e `cancelada_em`; some do cliente. Pergunta não aberta → 409 "Esta pergunta não está mais aberta."; P-09.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Resposta com conta | Linha `3101`/`cliente` → `client_confirmed`, `client_answer.kind` 'receita' |
| c2 | Resposta sem conta fica pendente | Resposta `despesa` sem conta → `pending`, conta nula, `client_answer.kind` 'despesa'; "Não sei" → `pending`, `client_answer.kind` 'nao_sei' |
| c3 | Sai do grupo depois da revisão | Trocar a linha de c2 para `4102` → `ready`, `trocada` |
| c4 | Aceitar em lote | Linhas do grupo com conta → aceitas; linha sem conta no lote → 422 (regra da REV-01) |
| c5 | Testes da REV-01 | Verdes sem edição (sem respostas, os grupos não mudam) |
| c6 | Tela da revisão | Item com `client_answer` → "O cliente disse: Venda ou recebimento de cliente"; origem `parecidas` → selo "Parecida"; `cliente` → selo "Cliente" |
| c7 | Cliente vê o grupo e as opções | API falsa com um grupo de 2 créditos e um débito → "R$ 1.500,00" e "R$ 300,00" no grupo, com a descrição de cada linha; 5 opções em cada pergunta |
| c8 | Cliente responde | Tocar "Venda ou recebimento de cliente" → `POST …/answer` com `{kind: "receita"}`; "Respondido. Obrigado!" |
| c9 | Consulta enquanto classifica | 'classificando' e depois 'pronto' com 1 pergunta → aparece sem recarregar (relógio falso) |
| c10 | Erros e vazio na página do cliente | 409 → texto da API; lista vazia → "Nenhuma pergunta por enquanto. Obrigado!" |
| c11 | Cancelar pela API | Pergunta aberta semeada no banco → `POST …/questions/{id}/cancel` → 204; `situacao` = `cancelada`, `cancelada_por` e `cancelada_em` preenchidos; `viva` = false nas linhas; `questions.open_questions_for` não devolve mais a linha; `ReviewItem.open_question_id` nulo; de novo → 409; `contador_b` → 404; `chefe_1` não atribuído → 403 |
| c12 | Cancelar pela tela | Linha com `open_question_id` → "Pergunta enviada ao cliente" e "Cancelar pergunta"; clicar → `POST …/cancel`; o quadro recarrega |

**Prova:** `tests/review/test_review_client_answers.py` (c1 a c5), `tests/web/test_web_review_client_answer.py` (c6, c12), `tests/web/test_web_client_questions.py` (c7 a c10), `tests/questions/test_questions_cancel.py` (c11).

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/REV-02.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/review/test_review_client_answers.py::test_rev02_c1_resposta_conta -q`
- **c2:** `pytest tests/review/test_review_client_answers.py::test_rev02_c2_resposta_sem_conta_fica_pendente -q`
- **c3:** `pytest tests/review/test_review_client_answers.py::test_rev02_c3_sai_grupo_depois_revisao -q`
- **c4:** `pytest tests/review/test_review_client_answers.py::test_rev02_c4_aceitar_lote -q`
- **c5:** `pytest tests/review/test_review_client_answers.py::test_rev02_c5_testes_rev_01 -q`
- **c5:** `pytest tests/review -q`
- **c6:** `pytest tests/web/test_web_review_client_answer.py::test_rev02_c6_tela_revisao -q`
- **c7:** `pytest tests/web/test_web_client_questions.py::test_rev02_c7_cliente_ve_grupo_opcoes -q`
- **c8:** `pytest tests/web/test_web_client_questions.py::test_rev02_c8_cliente_responde -q`
- **c9:** `pytest tests/web/test_web_client_questions.py::test_rev02_c9_consulta_enquanto_classifica -q`
- **c10:** `pytest tests/web/test_web_client_questions.py::test_rev02_c10_erros_vazio_pagina_cliente -q`
- **c11:** `pytest tests/questions/test_questions_cancel.py::test_rev02_c11_cancelar_pela_api -q`
- **c12:** `pytest tests/web/test_web_review_client_answer.py::test_rev02_c12_cancelar_pela_tela -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Comece pela Parte B (tela do cliente) contra a API falsa; nas Partes A e C, semeie as tabelas. Nenhum critério chama rota pública real nem `set_client_suggestion` (é da PER-01).
- "Não sei" e resposta sem conta ficam em **Pendentes**, com a nota (RF-PER-04), não em "Confirmadas".
- O cancelar mora em `questions/cancel.py`; não edite `questions/service.py` (é da PER-01 no mesmo dia).
- `copy/client.json` é dividido com a WEB-06; `copy/accountant.json` com outras telas: cada uma na sua seção (R20).
- Mergeie assim que passar; de preferência depois da PER-01. O fluxo cliente → contador é conferido no ensaio.

## 10. Ponto de corte

Segunda 08h. A ficha é `passing` sem a PER-01: não espere por ela.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='RaissaOliveira19'; hx feature start REV-02`.
2. `/planejar REV-02` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
