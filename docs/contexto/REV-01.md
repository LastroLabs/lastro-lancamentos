# REV-01 · REVISÃO (API): contexto para implementação

**Dono:** caio-nascime (passou do João em 02/12) · **Janela:** madrugada de quinta → Qui 10h · **Módulo da ficha:** `review` (toca também `api/review_routes.py` e o OpenAPI) · **Regras comuns:** `docs/contexto/README.md`.

**Atualizado em 02/12:** a REV-01 **não espera a INT-01** e pode ser feita em paralelo, por outra pessoa. A função das linhas revisadas e a regra de acesso das rotas novas vieram na costura. Leia `docs/contexto/costura-INT-01-REV-01.md` antes de planejar.

## 0. Resumo

O contador vê o mês do cliente em três grupos (Prontas, Confirmadas pelo cliente, Pendentes) e, em cada linha, pode:
- **aceitar** a sugestão;
- **trocar** a conta;
- **deixar pendente**;
- **aceitar várias** de uma vez.

Aceitar e trocar ensinam o histórico do cliente (`classification.learn`); pendente não ensina. Toda ação fica registrada com data e usuário (RF-REV-02). É o último elo do back-end antes da tela (WEB-05).

## 1. Onde entra na demo

É o fecho da apresentação:
1. o contador aceita as 13 "regra" num clique;
2. troca a `PAGTO ALUGUEL` para Aluguel;
3. deixa os PIX de contraparte pendentes;
4. envia o segundo extrato (Conta reserva), e a `PAGTO ALUGUEL` já vem pelo histórico.

Sem a WEB-05, o plano B é esta API pelo `/docs`.

## 2. Dependências

- **`depende_de` (`passing`):** DB-05 (tabela `revisao`, modelo `Review`, `api/review_routes.py`, `format_brl`) e HAR-06 (`demo_world`).
- **Costura (já na `developer`):** `review.service.reviewed_transaction_ids`, `api/client_access.py` e o modelo `Review` pronto para gravar. A ficha começa a partir dela, sem esperar a INT-01 (`docs/contexto/costura-INT-01-REV-01.md`).
- **Empilhada sobre:**
  - ENV-01: `uploads.list_transactions`, `list_uploads`;
  - CLA-01: `current_suggestions`, `learn`, `list_ledger_accounts`, `Suggestion`, `RuleKind`;
  - Costura: `review/service.py` e `review/repository.py` já têm a função das revisadas; você **acrescenta abaixo**, sem alterar nem duplicar.
- **Desbloqueia:** WEB-05 e o passo 7 do smoke.
- **Primeiro commit:** `review/contracts.py` e o modelo de resposta da rota (seção 4.3). O Arthur gera os tipos da WEB-05 a partir da sua branch.

## 3. O que já existe

| Onde | O que importa |
|---|---|
| DB-05: `review/models.py::Review` (`revisao`: `movimentacao_id`, `acao`, `conta_de`, `conta_para`, `membro_id`, `revisada_em`) | O estado atual de uma linha é a **última** revisão (`ORDER BY revisada_em DESC, id`) |
| Costura: `review/service.py::reviewed_transaction_ids`, `review/repository.py::list_reviewed_transaction_ids` | Já existem. Use no `reviewed_count` e acrescente funções ao lado |
| Costura: `api/client_access.py::AuthorizedClient` | P-09 nas rotas novas: 401, 404 e 403 antes de validar o corpo; devolve `firm_id`, `client_id` e `member_id` |
| ENV-01: `uploads.service.list_transactions(db, firm_id, client_id, month=...)` e `list_uploads(db, firm_id, client_id, month)` | Linhas do mês e cabeçalho por extrato |
| CLA-01: `classification.service.current_suggestions(db, firm_id, client_id, ids) -> dict[str, Suggestion]`, `learn(db, ..., description, account_code, member_id, origin, now)` **sem commit** | O aprendizado vai na mesma transação da revisão |
| CLA-01: `registry.service.list_ledger_accounts(db, firm_id, client_id)` | Nome da conta e validação (analítica do plano atual) |
| `registry.service.get_client(db, membership, client_id, find_responsibles)` | Autoriza pela P-09 (404/403) antes de qualquer leitura; os tratadores já estão no app |
| `api/routes.py` | `get_clock`. Não use `_membership` nem copie: a autorização é por `api/client_access.py` |
| `core/money.py::format_brl` (DB-05) | Valor na mensagem do lote |

## 4. O que criar

### 4.1 Regras do quadro

- **Linhas do mês:** `list_transactions(month=mês)` de todas as contas do cliente.
- **Conta efetiva** de uma linha: `conta_para` da última revisão `aceitar`/`trocar`; senão, a conta da sugestão atual; senão, nenhuma.
- **Grupo** (cada linha em exatamente um):
  - `pending`: a última revisão é `pendente`, **ou** não há revisão e não há conta efetiva;
  - `ready`: tem conta efetiva e a última revisão não é `pendente`;
  - `client_confirmed`: sempre vazio na demo (vem com as perguntas, RF-PER).
- **Situação (`state`):** `a_revisar` (sem revisão), `aceita`, `trocada` ou `pendente` (a última revisão).
- **`reviewed_count`:** linhas com alguma revisão. **`total_count`:** todas as linhas.
- **`notices`:**
  - por `missing_rule_kind` das sugestões atuais: "Falta indicar a conta de imposto deste cliente: 7 movimentações seguiram para as outras camadas." (rótulos: imposto, tarifa bancária, IOF, aplicação);
  - extrato com `ai_enabled == False`: "A classificação automática da IA estava desligada neste extrato.";
  - extrato `aguardando`: "A classificação deste extrato ainda está em andamento. Atualize em alguns segundos.";
  - extrato `falhou`: "A classificação deste extrato não terminou. Use Classificar de novo.".
- **Ordem dos itens:** por conta bancária (na ordem do `list_uploads`) e, dentro dela, pela ordem do arquivo.

### 4.2 Regras das ações (tudo numa transação: revisão + aprendizado; depois commit)

| Ação | Exige | Grava | Ensina |
|---|---|---|---|
| `aceitar` | conta efetiva | `revisao(acao='aceitar', conta_de=conta efetiva, conta_para=conta efetiva)` | `learn(..., origin="aceite")` |
| `trocar` | `account_code` analítica do plano atual | `revisao(acao='trocar', conta_de=conta efetiva ou NULL, conta_para=código)` | `learn(..., origin="correcao")` |
| `pendente` | nada | `revisao(acao='pendente', conta_de=conta efetiva ou NULL, conta_para=NULL)` | não ensina (D6) |
| aceitar várias | **cada** id é do cliente e tem conta efetiva | uma `revisao` `aceitar` por id | um `learn` por id (os padrões repetidos só atualizam a mesma regra) |

- **Mensagens 422:**
  - sem conta efetiva: "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente.";
  - no lote, cita a primeira linha recusada: "A movimentação de 01/10/2026 (R$ -486,26) não tem conta sugerida. Escolha uma conta ou deixe pendente.";
  - conta de grupo: "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente.";
  - conta fora do plano: "A conta 7777 não está no plano do cliente.";
  - ação inválida: "Escolha aceitar, trocar ou pendente.".
- **404:** id malformado, de outro cliente ou inexistente, no lote ou na ação única. Mesmo corpo do cliente (P-01): "Você não tem acesso a este cliente.". Nada gravado.
- **Ordem (P-09 item 5):** 401 → 404/403 do cliente → 404 da movimentação → 422 do corpo.
- **`membro_id` e data:** o membro da sessão e o relógio `get_clock` (ACE-05), passado ao serviço como `now`.

### 4.3 Contratos e rotas

```python
class ReviewAction(StrEnum): ACCEPT = "aceitar"; CHANGE = "trocar"; PENDING = "pendente"
class ReviewState(StrEnum): TO_REVIEW = "a_revisar"; ACCEPTED = "aceita"; CHANGED = "trocada"; PENDING = "pendente"
class ReviewRefusedError(Exception): ...    # .message → 422

@dataclass(frozen=True, slots=True)
class ReviewItem:
    transaction_id: str; posted_on: date; amount_cents: int; description: str
    bank_account_nickname: str; account_code: str | None; account_name: str | None
    source: str; confidence: str; state: ReviewState

@dataclass(frozen=True, slots=True)
class ReviewBoard:
    period: date; statements: tuple[UploadSummary, ...]
    ready: tuple[ReviewItem, ...]; client_confirmed: tuple[ReviewItem, ...]; pending: tuple[ReviewItem, ...]
    accounts: tuple[LedgerAccountSummary, ...]   # só kind == "A"
    reviewed_count: int; total_count: int; notices: tuple[str, ...]

async def get_board(db, firm_id, client_id, month: date) -> ReviewBoard
async def review_transaction(db, firm_id, client_id, transaction_id, action, account_code, member_id, now) -> ReviewItem
async def accept_many(db, firm_id, client_id, transaction_ids, member_id, now) -> int
```

| Rota (`api/review_routes.py`) | Corpo | Resposta |
|---|---|---|
| `GET /clients/{client_id}/review?period=MM/AAAA` | — | 200 `{period, statements: [{statement_id, bank_account_nickname, origin, received_at, transaction_count, closing_balance_cents, classification, ai_enabled}], groups: {ready: {count, items}, client_confirmed: {count, items}, pending: {count, items}}, accounts: [{code, name}], reviewed_count, total_count, notices}`. `accounts` traz só as analíticas do plano atual, para o seletor da troca (`code` da rota = `classification` do `LedgerAccountSummary`): assim a WEB-05 não depende da rota de plano da CAD-05 |
| `POST /clients/{client_id}/transactions/{transaction_id}/review` | `{action: "aceitar"\|"trocar"\|"pendente", account_code?: str}` | 200 o item |
| `POST /clients/{client_id}/review/accept` | `{transaction_ids: [...]}` | 200 `{accepted: n}` |

A WEB-02 desenhou o `ReviewBoard` do front com esta forma. Se mudar um nome, avise o João (WEB-02) e o Arthur (WEB-05) no canal. Depois: `cd web && pnpm run gerar:api`.

**Nada de "saldo confere"** (D-G): o `closing_balance_cents` é "saldo final segundo o banco", só informativo.

### 4.4 Documentos

`docs/modulos/review.md` (grupos, situação, ações, transação única com `learn`), `ARCHITECTURE.md` §6 (`classification → review`, `uploads → review`), issue `contrato:` para a WEB-05.

## 5. Critérios → testes

`tests/review/test_review_transactions.py`, com `demo_world`.

**Estado inicial**, numa função auxiliar:
1. `set_rule_account` (tarifa 4101, imposto 2102), exceto no c8;
2. o EMP-1-01 recebido pelo link: pelo serviço `receive_statement` (ENV-01) ou, se a ENV-01 ainda não estiver na sua branch, por `INSERT` como superusuário a partir do gabarito;
3. classificado por `classify_transactions` com IA falsa "não sei", ou por `INSERT` em `sugestao` com 13 `regra` e 17 `nenhuma`.

Prefira os serviços: o teste fica mais perto do real.

| Critério | Teste | Observação |
|---|---|---|
| c1 | `::test_rev01_quadro_em_grupos_com_origem_e_extrato` | `client_as("contador_a").get(...)` |
| c2 | `::test_rev01_aceitar_registra_e_ensina` | Consulta direta em `revisao` e `regra_historico` |
| c3 | `::test_rev01_trocar_registra_de_para_e_ensina` | |
| c4 | `::test_rev01_pendente_nao_ensina` | |
| c5 | `::test_rev01_aceitar_varias_tudo_ou_nada` | Conte `revisao` antes e depois do lote recusado |
| c6 | `::test_rev01_so_conta_analitica_do_plano` | |
| c7 | `::test_rev01_acesso_p09_inclusive_no_lote` | Id do EMP-2: insira uma movimentação no EMP-2 no estado inicial |
| c8 | `::test_rev01_avisos_de_configuracao_e_ia` | Sem `set_rule_account`; classificação com `llm_client=None` |

## 6. Passo a passo

1. Com a costura na `developer`: `hx feature start REV-01`; empilhe ENV-01 e CLA-01 se ainda não estiverem na `developer`; `/planejar REV-01`.
2. **Primeiro commit:** `review/contracts.py` e os modelos Pydantic da resposta. Empurre e avise o Arthur.
3. **T1:** testes c1 a c8 (commit só de testes).
4. **T2:** `review/repository.py` (inserir revisão, última revisão por movimentação).
5. **T3:** `get_board` (c1, c8).
6. **T4:** `review_transaction` (c2 a c4, c6).
7. **T5:** `accept_many` (c5).
8. **T6:** rotas e P-09 (c7); `gerar:api`.
9. **T7:** docs, `hx verify`, `hx feature verify REV-01`, PR. Rode o `hx demo smoke`: o passo 7 deixa de ser `PULADO`.

## 7. Armadilhas

- **`learn` não faz commit**; você faz, depois da revisão. Se o `learn` falhar, o rollback desfaz a revisão também.
- **Aceitar depois de trocar** aceita a conta escolhida, não a sugestão antiga.
- **Lote com o mesmo id duas vezes:** trate como um só (`dict.fromkeys`).
- **Não leia `sugestao` nem `movimentacao` direto:** são de outros módulos (I-7). Use os serviços.
- **Valor na mensagem** só por `format_brl` (R3).

## 8. Fora do escopo

Exportação (RF-EXP), perguntas ao cliente e o grupo "Confirmadas pelo cliente" com dados, desfazer revisão, eventos versionados (I-13), trocar em lote (D-F).

## 9. Pronto quando

- [ ] 8 critérios verdes; `hx verify` verde; OpenAPI regenerado.
- [ ] Smoke com o passo 7 OK.
- [ ] Aviso ao Arthur: "REV-01 na developer, gere os tipos".
