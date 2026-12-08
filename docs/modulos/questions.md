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
| `LinkScope` (PER-01) | `Protocol` com `firm_id`, `client_id`, `period_id`, `month`, `link_id`; `access.contracts.ClientLinkScope` o satisfaz, sem `questions` importar `access` |
| `QuestionNotFoundError` (PER-01) | pergunta inexistente, id malformado, de outro cliente ou de outra competência: a rota responde 404 "Pergunta não encontrada" (não conta no limitador do link) |
| `QuestionClosedError` (PER-01) | a pergunta não está aberta (já respondida, cancelada ou resolvida): 409 "Esta pergunta já foi respondida. Obrigado!" |
| `InvalidAnswerError` (PER-01) | opção que não é do sinal da pergunta: 422 "Escolha uma das opções da lista." |

## Serviço (`questions/service.py`)

| Função | Situação | Quem implementa |
|---|---|---|
| `create_questions(db, firm_id, client_id, statement_id, now, reviewed_ids) -> int` | real | PER-01 |
| `list_public_questions(db, scope, reviewed_ids) -> QuestionsView` | real | PER-01 |
| `answer_question(db, scope, question_id, kind, now, reviewed_ids) -> int` | real | PER-01 |
| `reapply_answers(db, firm_id, client_id, statement_id, now, reviewed_ids) -> int` | real, em `reapply.py` | CAD-09 |
| `cancel_question(db, firm_id, client_id, question_id, member_id, now)` | real em `cancel.py`; 404 para id fora do cliente, 409 para pergunta encerrada | REV-02 |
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
- `cancel.py` e `reapply.py` ficam fora do `service.py` para separar os donos de cada entrega;
  o `service.py` os reexporta.

## Criação das perguntas (`create_questions`, PER-01)

Roda no fim da classificação de um extrato (`statement_flow`), com `registry.lock_client` e um
`commit` só, no fim.

1. **Linhas resolvidas saem.** Linha viva de pergunta `aberta` da competência cuja sugestão
   atual deixou de ser `nenhuma` vira `viva = false`; pergunta aberta sem linha viva passa a
   `resolvida`.
2. **O que vira pergunta.** Linhas do extrato com sugestão `nenhuma`, valor diferente de zero,
   não revisadas, sem pergunta viva e nunca numa pergunta `cancelada`. Linha que só não tem a
   conta de uma regra de `RULE_KINDS_WITHOUT_QUESTION` (tarifa, imposto, IOF, aplicação) não
   vira pergunta: o contador vê o aviso da regra. Maquininha, receita e sócio sem conta geram
   pergunta (para a maquininha deixar de gerar, acrescente-a à constante).
3. **Agrupamento.** Grupo = (padrão de `normalize_pattern`, sinal). Valor > 0 é `entrada`,
   < 0 é `saida`. Padrão **sem nome** (nada além do prefixo de transferência e de CPF, CNPJ,
   AG, CC) é uma pergunta por linha, que nunca recebe outra linha.
4. **Grupo já perguntado.** Grupo com nome que já tem pergunta `aberta` na competência recebe
   as linhas novas (não conta no teto).
5. **Teto.** No máximo `MAX_OPEN_QUESTIONS` (30) abertas por competência, contando as que já
   existem. Ficam as de maior soma absoluta; empate pelo padrão em ordem alfabética e depois
   pela data da linha mais antiga. As de fora continuam `nenhuma`, sem pergunta. O log traz só
   contagens.

Linha de pergunta respondida continua viva; a reclassificação (`statement_flow`) não manda à
classificação a linha com sugestão `cliente` nem a de pergunta respondida, mesmo sem conta.

## O lado do cliente (PER-01)

- `list_public_questions`: perguntas `aberta` do escritório, cliente **e** competência do link;
  `classificando` enquanto algum extrato da competência estiver `aguardando`. Linha revisada
  pelo contador não aparece; pergunta sem linha restante também não. Linhas por data e ordem
  do arquivo; perguntas pela maior soma absoluta. Nunca o código de conta.
- `answer_question`: a opção tem de ser do sinal da pergunta. Grava a resposta (`UPDATE`
  condicional a `aberta`, com a data e o link); 0 linhas → `QuestionClosedError`. Se o tipo
  tem conta analítica no plano atual (regra do tipo por `registry.get_rule_accounts`; no
  sócio, a conta de entrada ou de saída pelo sinal, por `registry.get_partner_accounts`), as
  linhas vivas não revisadas ganham sugestão `cliente`/`media` por
  `classification.set_client_suggestion`. Senão, ou com "Não sei", ficam pendentes e
  `answers_for` mostra a resposta. Resposta e sugestões entram no mesmo `commit`; devolve
  quantas linhas viraram `cliente`. A resposta não ensina o histórico (D-N).

## Cancelamento pelo contador (REV-02)

`POST /clients/{client_id}/questions/{question_id}/cancel` autoriza o cliente pela P-09 antes
da operação. O serviço bloqueia o cliente, só muda uma pergunta `aberta` para `cancelada`, grava
`cancelada_por` e `cancelada_em` e marca as linhas como não vivas no mesmo commit. Repetir a
operação devolve 409; pergunta inexistente ou de outro cliente devolve 404. O quadro deixa de
mostrar `open_question_id` nas linhas canceladas, que continuam para a revisão do contador.

As operações que alteram pergunta usam a ordem de bloqueio cliente → pergunta. A PER-01 ainda
precisa incorporar a mesma ordem em `answer_question` (revisão complementar do PR #186); a
branch da REV-02 inclui esse ajuste para evitar espera circular com cancelamento e classificação.

## Criação das perguntas (`create_questions`, PER-01)

Roda no fim da classificação de um extrato (`statement_flow`), com `registry.lock_client` e um
`commit` só, no fim.

1. **Linhas resolvidas saem.** Linha viva de pergunta `aberta` da competência cuja sugestão
   atual deixou de ser `nenhuma` vira `viva = false`; pergunta aberta sem linha viva passa a
   `resolvida`.
2. **O que vira pergunta.** Linhas do extrato com sugestão `nenhuma`, valor diferente de zero,
   não revisadas, sem pergunta viva e nunca numa pergunta `cancelada`. Linha que só não tem a
   conta de uma regra de `RULE_KINDS_WITHOUT_QUESTION` (tarifa, imposto, IOF, aplicação) não
   vira pergunta: o contador vê o aviso da regra. Maquininha, receita e sócio sem conta geram
   pergunta (para a maquininha deixar de gerar, acrescente-a à constante).
3. **Agrupamento.** Grupo = (padrão de `normalize_pattern`, sinal). Valor > 0 é `entrada`,
   < 0 é `saida`. Padrão **sem nome** (nada além do prefixo de transferência e de CPF, CNPJ,
   AG, CC) é uma pergunta por linha, que nunca recebe outra linha.
4. **Grupo já perguntado.** Grupo com nome que já tem pergunta `aberta` na competência recebe
   as linhas novas (não conta no teto).
5. **Teto.** No máximo `MAX_OPEN_QUESTIONS` (30) abertas por competência, contando as que já
   existem. Ficam as de maior soma absoluta; empate pelo padrão em ordem alfabética e depois
   pela data da linha mais antiga. As de fora continuam `nenhuma`, sem pergunta. O log traz só
   contagens.

**Ordem dos bloqueios (concorrência).** Toda operação que grava perguntas trava primeiro o
cliente (`registry.lock_client`) e só depois a pergunta: `create_questions`, `answer_question`
e o cancelamento da REV-02. Trocar a ordem pode causar deadlock entre uma resposta e uma
reclassificação ou cancelamento da mesma pergunta. `answer_question` mantém o `UPDATE`
condicional a `aberta` (duas respostas: a segunda recebe 409).

Linha de pergunta respondida continua viva; a reclassificação (`statement_flow`) não manda à
classificação a linha com sugestão `cliente` nem a de pergunta respondida, mesmo sem conta.

## O lado do cliente (PER-01)

- `list_public_questions`: perguntas `aberta` do escritório, cliente **e** competência do link;
  `classificando` enquanto algum extrato da competência estiver `aguardando`. Linha revisada
  pelo contador não aparece; pergunta sem linha restante também não. Linhas por data e ordem
  do arquivo; perguntas pela maior soma absoluta. Nunca o código de conta.
- `answer_question`: a opção tem de ser do sinal da pergunta. Grava a resposta (`UPDATE`
  condicional a `aberta`, com a data e o link); 0 linhas → `QuestionClosedError`. Se o tipo
  tem conta analítica no plano atual (regra do tipo por `registry.get_rule_accounts`; no
  sócio, a conta de entrada ou de saída pelo sinal, por `registry.get_partner_accounts`), as
  linhas vivas não revisadas ganham sugestão `cliente`/`media` por
  `classification.set_client_suggestion`. Senão, ou com "Não sei", ficam pendentes e
  `answers_for` mostra a resposta. Resposta e sugestões entram no mesmo `commit`; devolve
  quantas linhas viraram `cliente`. A resposta não ensina o histórico (D-N).

## Resposta reaplicada (`reapply_answers`, CAD-09)

Roda depois de `create_questions`, no `_questions_step` da classificação (`statement_flow`). Quando o
cliente respondeu antes de a conta existir (a linha ficou pendente com a resposta como nota) e o
contador indica a conta depois, "Classificar de novo" transforma a resposta em sugestão `cliente`/`media`.

- **Alvo:** linha do extrato, de pergunta `respondida`, com sugestão atual `nenhuma`, resposta
  diferente de `nao_sei`, conta analítica do plano atual para o tipo (e, no `socio`, para o sinal)
  e **não revisada** pelo contador. Linha já `cliente` ou resolvida por outra camada não entra.
- **Conta da resposta:** a mesma regra de `answer_question` (`registry.get_rule_accounts`; no
  `socio`, `get_partner_accounts` pelo sinal). A função é repetida em `reapply.py` porque o
  `service.py` importa este arquivo (sem ciclo).
- **Ordem:** sem resposta ou sem conta, devolve `0` sem trava. Com candidata, `registry.lock_client`,
  sugestões atuais, `reviewed_ids` (só se sobrar candidata), `classification.set_client_suggestion`
  (uma chamada por conta) e um `commit`. Erro: `rollback` e repassa o erro. Devolve quantas linhas viraram `cliente`.
- **Não faz:** não ensina o histórico (D-N), não toca em "Não sei" nem em linha revisada, e o log só
  traz contagens.

## Dependências

`questions` chama `uploads`, `classification` e `registry`, sempre pelo `service.py`. **Nunca importa `review`** (R17): `reviewed_ids` é
`review.service.reviewed_transaction_ids`, passado pela `api/` (`statement_flow`).
