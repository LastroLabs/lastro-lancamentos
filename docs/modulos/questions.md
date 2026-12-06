# Módulo `questions`

Perguntas ao cliente sobre as linhas que nenhuma camada classificou (RF-PER-01). Tabelas
(migração `0010`, NUC-05), com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `pergunta` (`Question`): o grupo (competência, padrão normalizado, sinal), a situação
  (`aberta`, `respondida`, `cancelada`, `resolvida`) e a resposta.
- `pergunta_movimentacao` (`QuestionLine`): as linhas do grupo; `viva` fica falso quando a
  linha sai da pergunta. Uma pergunta viva por linha.

Contratos em versão 0, publicados pela NUC-06 (plano da onda final, seções 4.3 e 6). Mudou
algo? Issue `contrato:` antes, avisando PER-01, REV-02, CAD-09, ENV-06 e EXP-01.

## Contratos (`questions/contracts.py`)

| Contrato | Campos |
|---|---|
| `AnswerKind` | `receita`, `despesa`, `socio`, `transferencia`, `emprestimo`, `nao_sei` |
| `QuestionState` | `aberta`, `respondida`, `cancelada`, `resolvida` |
| `AnswerOption` | `kind`, `label` |
| `ANSWER_OPTIONS` | opções por sinal (`"entrada"`, `"saida"`), 5 cada, com os textos da seção 4.3 |
| `PublicQuestionLine` | `posted_on`, `amount_cents`, `description` (da própria linha), `bank_account_nickname` |
| `PublicQuestion` | `question_id`, `description` (da linha mais recente), `total_cents`, `lines`, `options` |
| `QuestionsView` | `status` (`classificando` ou `pronto`), `questions` (só as abertas) |
| `ClientAnswer` | `transaction_id`, `kind`, `label` (texto da opção, pelo tipo e pelo sinal), `answered_at` |

## Serviço (`questions/service.py`)

| Função | Situação | Quem implementa |
|---|---|---|
| `create_questions(db, firm_id, client_id, statement_id, now, reviewed_ids) -> int` | devolve `0` | PER-01 |
| `reapply_answers(db, firm_id, client_id, statement_id, now, reviewed_ids) -> int` | em `reapply.py`, devolve `0` | CAD-09 |
| `cancel_question(db, firm_id, client_id, question_id, member_id, now)` | em `cancel.py`, levanta `NotImplementedError` (a rota responde 501) | REV-02 |
| `open_questions_for(db, firm_id, client_id, transaction_ids) -> dict[str, str]` | real | NUC-06 |
| `answers_for(db, firm_id, client_id, transaction_ids) -> dict[str, ClientAnswer]` | real | NUC-06 |
| `count_open(db, firm_id, client_id, month) -> int` | real | NUC-06 |

- `open_questions_for`: linha → id da pergunta **aberta** em que a linha ainda está viva.
- `answers_for`: linhas de pergunta `respondida`, viva ou não (a linha resolvida depois
  continua com a resposta, para a revisão mostrar o que o cliente disse).
- `count_open`: perguntas `aberta` da competência do mês; a competência vem de
  `uploads.service.month_period` (mês sem extrato → `0`).
- As leituras são para quem já autorizou o cliente: id malformado fica de fora (firma ou
  cliente malformado → resposta vazia) e nada é gravado.
- `cancel.py` e `reapply.py` ficam fora do `service.py` para a REV-02 e a CAD-09 não
  editarem o arquivo da PER-01 (R11); o `service.py` os reexporta.

## Dependências

`questions` chama `uploads` e, a partir da PER-01, `classification` e `registry`, sempre pelo
`service.py`. **Nunca importa `review`** (R17): `reviewed_ids` é
`review.service.reviewed_transaction_ids`, passado pela `api/` (`statement_flow`).
