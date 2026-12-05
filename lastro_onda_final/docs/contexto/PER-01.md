# PER-01 · Perguntas ao cliente (back): contexto para implementação

**Dono:** Caio · **Janela:** Dom 12h → 24h · **Prioridade:** must · **Módulo da ficha:** `questions` · **Horas:** 12–15 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Perguntas ao cliente (back).

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 6 | O cliente, no mesmo link, responde as perguntas (uma por contraparte) | Perguntas sem texto livre | PER-01, REV-02 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06, NUC-07.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start; ENV-06 precisa de PER-01, EXP-01 e REV-02 no merge; PER-01 e REV-02 só mergeiam depois da NUC-06; REV-02 mergeia de preferência depois da PER-01 (não é regra do `hx`); CAD-09 só mergeia depois da PER-01 (a reapply_answers usa o que a PER-01 grava). O revisor do PR confere essas dependências (seção 12).
- **Sequência do dono (WIP=1):** NUC-05 → NUC-06 → PER-01.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `statement_flow.classify_statement` reclassifica tudo que não foi revisado (`statement_flow.py:66-76`) ✔.
- `normalize_pattern` mantém só letras: o nome da contraparte fica no padrão; os dígitos somem (por isso `TED ENVIADA CPF CNPJ AG CC` junta contrapartes) ✔.
- `ReviewGroup.CLIENT_CONFIRMED` existe ✔; `live_scope` é exposto pela NUC-07.
- A NUC-06 publica `TRANSFER_PREFIXES`, `answers_for`, `open_questions_for`, `count_open` e os stubs `cancel.py`/`reapply.py`.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `classification` | `set_client_suggestion(db, firm_id, client_id, transaction_ids, account_code, now)` | Uma sugestão atual `cliente`/média por linha | PER-01 |
| `questions` | `create_questions(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | Também tira das perguntas abertas as linhas resolvidas (4.3, item 5) | PER-01 (NUC-06: devolve 0) |
| `questions` | `list_public_questions(db, scope, reviewed_ids: Callable) -> QuestionsView` |  | PER-01 |
| `questions` | `answer_question(db, scope, question_id, kind, now, is_reviewed: Callable) -> int` | Devolve quantas linhas mudaram; chama `classification.service.set_client_suggestion` direto (R17) | PER-01 |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| GET | `/publico/{code}/questions` | `api/public_question_routes.py` | PER-01 | link válido (`live_scope`) | — | 200 `QuestionsView` |
| POST | `/publico/{code}/questions/{question_id}/answer` | `api/public_question_routes.py` | PER-01 | link válido | `{kind}` | 200 `{updated}` |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`questions/{service,repository}.py` (inclui o teto); `api/public_question_routes.py` (corpo); `api/statement_flow.py` (filtro da reclassificação e chamada com `reviewed_ids`); `classification/service.py::set_client_suggestion` (função nova no fim)

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| NUC-06 × PER-01 | `api/statement_flow.py`, `classification/service.py` | Sáb → dom | NUC-06 → PER-01 |
| PER-01 × REV-02 × CAD-09 | `questions/` | Dom → seg | Arquivos separados: PER-01 em `service.py`/`repository.py`, REV-02 em `cancel.py`, CAD-09 em `reapply.py` (stubs da NUC-06) |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### PER-01 — Perguntas ao cliente (back)

- **Módulos:** questions, api. **Requisitos:** RF-PER-01, RF-PER-02 (restrito, D-J), RF-PER-03, RF-PER-04 ("não sei" mantém a linha pendente, 4.3), RF-PER-06, RF-AVI-02, RF-SEG-01. **Depende de:** NUC-06, NUC-07. **Esforço:** 12–15 h. **Dono:** caio-nascime. **Janela:** domingo 12h → 24h. **Prioridade:** must.

**Passo a passo:**
1. **`create_questions(…, reviewed_ids)`:** pega as linhas do extrato com sugestão atual `nenhuma`, sem revisão (`reviewed_ids`), sem linha viva em `pergunta_movimentacao` **e sem linha em pergunta `cancelada`** (o cancelamento do contador não volta no "Classificar de novo"); agrupa por (competência, padrão, sinal) (seção 4.3); se já existe pergunta **aberta** do mesmo grupo na competência (outro extrato), acrescenta as linhas a ela; senão cria. Padrão sem nome ou vazio → uma pergunta por linha (4.3), e essa pergunta **nunca** recebe linhas depois (nem de outro extrato). **Antes de agrupar**, tira das perguntas abertas as linhas que deixaram de ser `nenhuma` (`viva = false`); pergunta aberta sem linha viva passa a `resolvida` (4.3, item 5). **Teto (D22):** no máximo 30 grupos abertos por competência, os de maior soma absoluta primeiro; o resto fica sem pergunta, com sugestão `nenhuma`, contado no log; essas linhas são "a revisar" para a exportação (9.15).
2. **`statement_flow`** (8.3): (a) as linhas com sugestão atual `cliente` **ou** com pergunta respondida ficam fora de `to_classify` (vale também para o "Classificar de novo", que usa a mesma função); (b) passa `reviewed_ids` a `create_questions`.
3. **`list_public_questions(db, scope, reviewed_ids)`:** só perguntas **abertas** da competência e do cliente do link (R18); linhas já revisadas pelo contador não aparecem, e pergunta sem linha restante não aparece (a rota passa `review.reviewed_transaction_ids`, R17); `status` 'classificando' enquanto algum extrato da competência estiver `aguardando`; cada pergunta com descrição, total, linhas (data, valor, **descrição da linha**, conta; RF-PER-03) e as opções do sinal. Nunca código de conta.
4. **`answer_question(scope, question_id, kind, …, is_reviewed)`:**
   - Pergunta fora do escopo do link → 404 igual ao de inexistente.
   - Pergunta não aberta → 409 "Esta pergunta já foi respondida. Obrigado!"
   - Opção que não vale para o sinal → 422 "Escolha uma das opções da lista."
   - Grava a resposta, `respondida_em` e `link_id`.
   - Resolve a conta (seção 4.3; contas por `registry.service`) e chama `classification.service.set_client_suggestion` (import direto, R17) para as linhas do grupo ainda não revisadas (`is_reviewed`). Devolve quantas linhas mudaram.
5. **Cancelar** é da REV-02 (o contador cancela na tela da revisão).
6. **`set_client_suggestion`** em `classification/service.py` (função nova no fim).
7. Rotas (corpo dos stubs da NUC-07). Logs só com contagens.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O que sobrou vira pergunta agrupada | EMP-1-01, IA falsa "não sei", **sem contas de receita, maquininha e sócio configuradas** → N perguntas abertas, N = número de pares (padrão, sinal) distintos entre as linhas `nenhuma` (calculado no teste a partir do gabarito); `PIX RECEBIDO CONTRAPARTE 90` e `… 59` no mesmo grupo |
| c2 | Reclassificar não duplica | `POST …/classify` → continuam N |
| c3 | O cliente vê só as abertas, com as opções do sinal | `GET /publico/{code}/questions` → `status` 'pronto', N itens; crédito com "Venda ou recebimento de cliente", débito com "Pagamento de fornecedor…"; "Não sei" nos dois; sem código de conta no corpo; uma pergunta `cancelada` pelo contador, semeada direto no banco, não aparece |
| c4 | Enquanto classifica | Extrato `aguardando` → 'classificando' |
| c5 | Resposta com conta | Regra `receita` → `3101`; responder `receita` num grupo de 3 créditos → 200 `{updated: 3}`; as 3 com sugestão `3101`/`cliente`/média |
| c6 | Resposta sem conta | Sem regra `despesa`; responder `despesa` → `{updated: 0}`; `answers_for` devolve a resposta das linhas; as linhas continuam `nenhuma` (Pendentes, REV-02) |
| c7 | Sócio pela direção | Conta de saída do sócio `4104`; `socio` num grupo de débito → `4104` |
| c8 | Recusas | Opção de saída num crédito → 422; pergunta de outro cliente ou de outra competência → 404 igual ao de inexistente; já respondida → 409; link vencido → 404 do link |
| c9 | Linha revisada fica de fora | Grupo de 2 linhas, uma já aceita pelo contador → `{updated: 1}` |
| c10 | Reclassificar preserva a resposta | Depois de c5, `POST …/classify` com IA falsa que sugere `4101` → as 3 continuam `3101`/`cliente`; a linha de c6 (respondida, sem conta) não vai à IA |
| c11 | Linha resolvida sai da pergunta | Pergunta aberta de 2 linhas; `POST …/classify` com IA falsa que agora sugere `3101` → as 2 linhas `ia`; a pergunta fica `resolvida` e some de `GET /publico/{code}/questions` |
| c12 | Padrão sem nome | Duas linhas `TED ENVIADA CPF … CNPJ … AG … CC …` de contrapartes diferentes → duas perguntas |
| c13 | Descrição por linha | `GET …/questions` traz a descrição de cada linha do grupo |
| c14 | Teto | 35 grupos possíveis → 30 perguntas, os de maior soma absoluta; as 5 de fora continuam `nenhuma` e sem pergunta |

**Prova:** `tests/questions/test_questions_flow.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/PER-01.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/questions/test_questions_flow.py::test_per01_c1_sobrou_vira_pergunta_agrupada -q`
- **c2:** `pytest tests/questions/test_questions_flow.py::test_per01_c2_reclassificar_nao_duplica -q`
- **c3:** `pytest tests/questions/test_questions_flow.py::test_per01_c3_cliente_ve_so_abertas_opcoes_sinal -q`
- **c4:** `pytest tests/questions/test_questions_flow.py::test_per01_c4_enquanto_classifica -q`
- **c5:** `pytest tests/questions/test_questions_flow.py::test_per01_c5_resposta_conta -q`
- **c6:** `pytest tests/questions/test_questions_flow.py::test_per01_c6_resposta_sem_conta -q`
- **c7:** `pytest tests/questions/test_questions_flow.py::test_per01_c7_socio_pela_direcao -q`
- **c8:** `pytest tests/questions/test_questions_flow.py::test_per01_c8_recusas -q`
- **c9:** `pytest tests/questions/test_questions_flow.py::test_per01_c9_linha_revisada_fica_fora -q`
- **c10:** `pytest tests/questions/test_questions_flow.py::test_per01_c10_reclassificar_preserva_resposta -q`
- **c11:** `pytest tests/questions/test_questions_flow.py::test_per01_c11_linha_resolvida_sai_pergunta -q`
- **c12:** `pytest tests/questions/test_questions_flow.py::test_per01_c12_padrao_sem_nome -q`
- **c13:** `pytest tests/questions/test_questions_flow.py::test_per01_c13_descricao_linha -q`
- **c14:** `pytest tests/questions/test_questions_flow.py::test_per01_c14_teto -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- R18: toda consulta pública filtra por escritório, cliente **e** competência do link; ID de outra competência ou cliente recebe o **mesmo** 404 de inexistente.
- Uma linha só pode estar em uma pergunta viva (índice único parcial em `pergunta_movimentacao`).
- Pergunta sem linha viva vira `resolvida` (sem membro), não `cancelada`.
- A resposta **não** ensina o histórico; só a revisão do contador ensina.
- `cancel.py` e `reapply.py` não são seus (REV-02 e CAD-09): não edite.
- Logs só com contagens.
- O c3 semeia a pergunta `cancelada` direto no banco (com `cancelada_por` e `viva = false`): a PER-01 não depende da REV-02.

## 10. Ponto de corte

Domingo 24h; teto no Corte C (segunda 06h). A REV-02 não espera: é `passing` sem a PER-01, e a integração é conferida no ensaio.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='caio-nascime'; hx feature start PER-01`.
2. `/planejar PER-01` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
