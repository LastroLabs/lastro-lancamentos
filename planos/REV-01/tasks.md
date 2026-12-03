# Tasks — REV-01 · Revisar as movimentações do mês: quadro em grupos, aceitar, trocar a conta, deixar pendente e aceitar várias, ensinando o histórico

**Plan:** planos/REV-01/plan.md · **Ficha:** features/REV-01.json
**Ordem:** T1 → revisão humana dos testes → commit só de testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c8
- **Regra de negócio (em linguagem simples):** o contador abre o mês do cliente e vê cada movimentação num só grupo. Aceitar ou trocar a conta fica registrado e ensina o sistema para o próximo mês. Pendente fica registrado e não ensina. Aceitar várias grava tudo ou nada. Só o responsável pelo cliente mexe.
- **Critérios de aceite:**
  - [ ] Os 8 testes com os nomes de `verificacao`, em `tests/review/test_review_transactions.py`, todos com `demo_world`
  - [ ] Apoio em `tests/review/rev01_support.py` (D9): app com relógio fixo; link pela rota; estado inicial pelos serviços (`set_rule_account` tarifa 4101 e imposto 2102, exceto no c8; `receive_statement` do EMP-1-01 com origem link; `classify_transactions` com IA falsa "não sei", ou `llm_client=None` no c8; `set_classification_state('concluida', ai_enabled)`)
  - [ ] c2 e c3 leem o quadro depois da ação (achado 3); c5 conta `revisao` antes e depois do lote recusado e conta as regras **ativas** (plan §5); c7 recebe também o EMP-2-01 no EMP-2, pelo link do contador_b
  - [ ] c8 com asserção a mais: o EMP-1-02 recebido e deixado `aguardando` gera o aviso de classificação em andamento (D7)
  - [ ] Toda segunda ação na mesma linha avança o relógio (D1)
  - [ ] Todos falham hoje pelo motivo certo (rota ausente → 404 do FastAPI, ou import de `review.contracts` ausente)
  - [ ] Só dados sintéticos; nenhuma chamada de rede; chave de teste nunca começa com `sk-`
- **Exemplos:** EMP-1-01 classificado → `ready.count 13`, `pending.count 17`, `total_count 30`; `PAGTO ALUGUEL` trocada para 4102 → `state trocada`, `account_name "Aluguel"`
- **Arquivos:** `tests/review/test_review_transactions.py`, `tests/review/rev01_support.py`
- **Reaproveitar:** `demo_world` (`client_as`, `client_id`, `bank_account_id`, `member_id`, `firm_id`); padrão de `tests/uploads/env01_support.py` e a IA falsa de `tests/classification/test_classification_layers.py` · **Não criar:** edição em `test_review_reviewed_ids.py` nem em `test_api_client_access.py`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/review/test_review_transactions.py -q` mostra só falhas esperadas, e `pytest tests/review/test_review_reviewed_ids.py tests/api/test_api_client_access.py -q` continua verde

## [ ] T2 · Contratos e repositório da revisão
- **Critérios da ficha:** base de c1 a c8
- **Regra de negócio (em linguagem simples):** cada decisão do contador é uma linha nova em `revisao`; nada é apagado nem alterado. A situação de hoje de uma linha é a última decisão sobre ela.
- **Critérios de aceite:**
  - [ ] `review/contracts.py` com `ReviewAction`, `ReviewState`, `ReviewGroup`, `ReviewItem`, `ReviewBoard`, `ReviewRefusedError(message)` e `TransactionNotFoundError` (D2), como no contexto §4.3
  - [ ] Em `repository.py`, **abaixo** da função da costura: inserir revisão; última revisão por movimentação, por `(revisada_em DESC, id)`; última `aceitar`/`trocar` por movimentação (D5)
  - [ ] Nenhuma função da costura muda; os contratos são empurrados logo e o Arthur (WEB-05) é avisado
- **Exemplos:** linha com `trocar 4102` e depois `pendente` → última `pendente`, última escolha 4102; linha sem revisão → nenhuma
- **Arquivos:** `src/lastro/review/contracts.py`, `src/lastro/review/repository.py`
- **Reaproveitar:** `Review`; o padrão `any_(bindparam(..., ARRAY(Uuid)))` da costura · **Não criar:** migração; coluna nova (D1)
- **Fora do escopo:** serviço e rotas
- **Decisões relacionadas:** D1, D2, D5
- **Pronto quando:** `ruff check src/lastro/review` limpo e `pytest tests/review/test_review_reviewed_ids.py -q` verde

## [ ] T3 · Quadro do mês (`get_board`) e `GET /clients/{client_id}/review?period=MM/AAAA`
- **Critérios da ficha:** c1, c8
- **Regra de negócio (em linguagem simples):** a linha está **pronta** se tem conta (a escolhida pelo contador ou a sugerida) e a última decisão não é pendente. Está **pendente** se o contador a deixou pendente ou se não há conta nenhuma. "Confirmadas pelo cliente" fica vazio na demo. O quadro avisa o que falta configurar e quando a IA não rodou.
- **Critérios de aceite:**
  - [ ] Cada linha do mês em exatamente um grupo; `count` de cada grupo; `reviewed_count` por `reviewed_transaction_ids`; `total_count` = linhas do mês
  - [ ] Itens na ordem do `list_uploads` e, dentro do extrato, na ordem do arquivo (achado divergente §4)
  - [ ] `statements` com `statement_id`, `bank_account_nickname`, `origin`, `received_at`, `transaction_count`, `closing_balance_cents`, `classification` e `ai_enabled`; nada de "saldo confere" (D-G)
  - [ ] `accounts` só com as analíticas do plano atual (`code`, `name`) (D10); `source`, `confidence` e `account_name` como na D6
  - [ ] `notices` na ordem e com os textos da D7 e do plan §5
  - [ ] Competência ausente ou inválida → 422 "Informe a competência no formato MM/AAAA." (D8)
- **Exemplos:** EMP-1-01 sem contas das regras e IA desligada → "Falta indicar a conta de imposto deste cliente: 7 movimentações seguiram para as outras camadas.", depois a de tarifa bancária (6), depois "A classificação automática da IA estava desligada neste extrato."; `period=13/2026` → 422
- **Arquivos:** `src/lastro/review/service.py` (abaixo da costura), `src/lastro/api/review_routes.py`
- **Reaproveitar:** `AuthorizedClient`, `list_transactions(month=)`, `list_uploads`, `current_suggestions`, `list_ledger_accounts`, `reviewed_transaction_ids`, `problem` · **Não criar:** consulta a `sugestao` ou `movimentacao`
- **Fora do escopo:** ações; grupo "confirmadas pelo cliente" com dados (RF-PER)
- **Decisões relacionadas:** D5, D6, D7, D8, D10
- **Pronto quando:** `pytest tests/review/test_review_transactions.py::test_rev01_quadro_em_grupos_com_origem_e_extrato tests/review/test_review_transactions.py::test_rev01_avisos_de_configuracao_e_ia -q` passa

## [ ] T4 · Ação numa linha (`review_transaction`) e `POST /clients/{client_id}/transactions/{transaction_id}/review`
- **Critérios da ficha:** c2, c3, c4, c6
- **Regra de negócio (em linguagem simples):** aceitar confirma a conta que está na linha e ensina "esta descrição vai para esta conta". Trocar grava a conta antiga e a nova e ensina a nova. Pendente só registra. Só vale conta analítica do plano atual: grupo nunca recebe lançamento.
- **Critérios de aceite:**
  - [ ] Uma transação: `lock_client` → linha do cliente (senão `TransactionNotFoundError`, 404) → validação → `revisao` com membro e `now` de `get_clock` → `learn` (`aceite` ou `correcao`; pendente não ensina) → commit; erro → rollback
  - [ ] `aceitar` sem conta efetiva → 422 "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente."
  - [ ] `trocar` para grupo → 422 "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."; fora do plano → 422 "A conta 7777 não está no plano do cliente."; sem conta → texto do plan §5
  - [ ] `action` ausente ou inválida → 422 "Escolha aceitar, trocar ou pendente."; nada gravado em nenhum 422
  - [ ] Resposta 200 com o item (mesmo formato do quadro)
- **Exemplos:** aceitar `PAGTO DARF IMPOSTOS` → `revisao(aceitar, 2102, 2102)` e regra ativa `PAGTO DARF IMPOSTOS → 2102 (aceite)`; trocar `PAGTO ALUGUEL` sem sugestão → `conta_de` nulo, `conta_para 4102`, regra `correcao`; pendente em `PIX RECEBIDO CONTRAPARTE 90` → nenhuma regra `PIX RECEBIDO CONTRAPARTE`
- **Arquivos:** `src/lastro/review/service.py`, `src/lastro/api/review_routes.py`
- **Reaproveitar:** `learn`, `current_suggestions`, `list_transactions` sem filtro (D3), `list_ledger_accounts`, `lock_client` · **Não criar:** validação de conta em outro lugar que não o serviço da revisão; normalização do padrão (é do `learn`)
- **Fora do escopo:** desfazer revisão; trocar em lote (D-F)
- **Decisões relacionadas:** D1 a D3, D5, D8
- **Pronto quando:** `pytest tests/review/test_review_transactions.py -q -k "aceitar_registra or trocar_registra or pendente_nao_ensina or so_conta_analitica"` passa

## [ ] T5 · Aceitar várias (`accept_many`) e `POST /clients/{client_id}/review/accept`
- **Critérios da ficha:** c5
- **Regra de negócio (em linguagem simples):** o contador marca várias linhas e aceita de uma vez. Se uma delas não tem conta, nada é gravado, e a mensagem diz qual linha impediu, com data e valor.
- **Critérios de aceite:**
  - [ ] Ids repetidos contam uma vez; ordem das checagens da D4; uma `revisao` `aceitar` e um `learn` por id; um commit só
  - [ ] Recusa cita a primeira linha sem conta: "A movimentação de 01/10/2026 (R$ -486,26) não tem conta sugerida. Escolha uma conta ou deixe pendente." (valor por `format_brl`)
  - [ ] Lista vazia ou ausente → 422 com o texto do plan §5
  - [ ] 200 `{accepted: n}`
- **Exemplos:** 13 de origem regra → `{accepted: 13}`, 2 regras ativas novas; 12 de regra + `CONTA ENERGIA` de 01/10 → 422 e `revisao` com a mesma contagem de antes
- **Arquivos:** `src/lastro/review/service.py`, `src/lastro/api/review_routes.py`
- **Reaproveitar:** o que a T4 criou para achar a linha e a conta efetiva; `core.money.format_brl` · **Não criar:** segunda regra de conta efetiva
- **Fora do escopo:** limitar o lote ao "grupo visível" (é da WEB-05, achado 5)
- **Decisões relacionadas:** D4, D5
- **Pronto quando:** `pytest tests/review/test_review_transactions.py::test_rev01_aceitar_varias_tudo_ou_nada -q` passa

## [ ] T6 · Acesso P-09 nas três rotas e cliente da API gerado
- **Critérios da ficha:** c7
- **Regra de negócio (em linguagem simples):** só o responsável pelo cliente revisa. Contador de outra carteira não sabe que o cliente existe (404). O chefe que não é o responsável recebe 403 e o pedido para se atribuir. Uma linha de outro cliente no lote derruba o lote inteiro.
- **Critérios de aceite:**
  - [ ] As três rotas usam `AuthorizedClient` com o parâmetro `{client_id}` (armadilha 2) e respondem 401, 404 e 403 antes do corpo
  - [ ] `TransactionNotFoundError` no `ERROR_HANDLERS` com o mesmo tratador de `ClientNotFoundError` (D2): corpo idêntico
  - [ ] `cd web && pnpm run gerar:api` no contêiner; `docs/api/openapi.json` e `web/src/api/schema.d.ts` versionados
- **Exemplos:** contador_b no quadro do EMP-1 → 404 "Você não tem acesso a este cliente."; chefe_1 → 403 "Atribua este cliente a você para fazer isso."; sem sessão → 401; lote do contador_a com um id do EMP-2 → 404 e nada gravado
- **Arquivos:** `src/lastro/api/review_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts`
- **Reaproveitar:** `api/client_access.py`, `routes.EXCEPTION_HANDLERS` · **Não criar:** `_membership` ou cópia dele; tratador próprio para 404/403; rota em `routes.py` (R8)
- **Fora do escopo:** telas (WEB-05)
- **Pronto quando:** `pytest tests/review/test_review_transactions.py::test_rev01_acesso_p09_inclusive_no_lote tests/web -q` passa

## [ ] T7 · Documentos e contrato
- **Critérios da ficha:** — (regras 11 e R7)
- **Critérios de aceite:**
  - [ ] `docs/modulos/review.md`: grupos, situação, conta efetiva (D5), ações, transação única com `learn`, ordem das checagens e a limitação do empate de horário (D1)
  - [ ] `ARCHITECTURE.md` §6: linha "review → api (REV-01)" com o quadro e as ações, consumida pela WEB-05
  - [ ] Issue `contrato:` citando a WEB-05 (Arthur) e a WEB-02 (João)
  - [ ] Nenhum dado real; sem descrição de movimentação em log (R9)
- **Arquivos:** `docs/modulos/review.md`, `ARCHITECTURE.md`
- **Fora do escopo:** editar o texto da costura no `review.md`
- **Pronto quando:** `hx check-clean` termina em OK

## [ ] T8 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] Os 25 testes da costura verdes (`pytest tests/review tests/api -q`)
  - [ ] `hx check-clean` e `hx verify` em OK (PowerShell: `. .\tools\hx.ps1`)
  - [ ] `hx feature verify REV-01` grava `passing`
  - [ ] Depois do merge da INT-01: `hx demo smoke` com o passo 7 OK, e aviso ao Arthur: "REV-01 na developer, gere os tipos"
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify REV-01` terminam com código 0
