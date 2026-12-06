# Plan — NUC-06 · Fundação: camadas da classificação e contratos

**Status:** pronto para revisão
**Branch:** feat/NUC-06-fundacao-camadas-da-classificacao-e-cont · **Data:** 06/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/NUC-06/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| — | Nenhuma em aberto: perguntas 1 a 3 resolvidas na seção 5 | — | — | — |

Mudanças sugeridas na ficha (o humano aplica em PR):
- c1 a c9: `entrada` repete o título em c1, c2 e c9; usar o texto da tabela do plano 9.1.1 (já é o que o contexto diz que vale).
- Acrescentar **c10 · Contratos publicados** → `pytest tests/classification/test_classification_layers_base.py::test_nuc06_c10_contratos_publicados -q` (pergunta 2).

## 2. Decisões tomadas pelo agente
### D1 · `PendingLine` e `LayerContext` em `classification/layers/base.py`, não em `contracts.py`
- **Alternativas:** A) `layers/base.py` (interno do módulo) · B) `classification/contracts.py` (público).
- **Escolhida:** A — `LayerContext` carrega a sessão, o `LLMClient` e campos mutáveis (`sent_to_ai`, `ai_failed`); só as camadas usam. O nome do arquivo de teste da ficha (`test_classification_layers_base.py`) aponta para isso. `LayerContext` é `@dataclass(slots=True)` **sem** `frozen` (plano 4.2: campos mutáveis); `PendingLine` é `frozen=True, slots=True`, descrição fora do `repr`.
- **Impacto:** T2, c2. CLA-02/03/04 importam de `layers.base` (mesmo módulo, sem fronteira).
- [x] confirmar (caio-nascime, 06/12)

### D2 · `statement_flow` importa `questions` como módulo
- **Alternativas:** A) `from lastro.questions import service as questions` e chamar `questions.create_questions(...)` · B) importar as funções por nome.
- **Escolhida:** A — o c6 troca `create_questions` por um falso com `monkeypatch.setattr(questions_service, "create_questions", …)`; com import por nome a troca não pega. É o padrão já usado com `registry` e `uploads` no mesmo arquivo.
- **Impacto:** T5, c6.
- [x] confirmar (caio-nascime, 06/12)

### D3 · c3 provado com uma cópia temporária, sem escrever em `src/`
- **Alternativas:** A) o teste carrega o módulo do teste de fronteira (`importlib`), aponta `CLASSIFICATION` para uma árvore em `tmp_path` com `layers/ruim.py` importando `lastro.access.repository` e espera `AssertionError` · B) criar e apagar um arquivo de verdade em `src/lastro/classification/layers/` (quebra com `-n` do xdist e pode sobrar no disco).
- **Escolhida:** A. Depende do R16: com o `rglob`, a função lê `CLASSIFICATION` na hora da chamada.
- **Impacto:** T1, c3.
- [x] confirmar (caio-nascime, 06/12)

### D4 · Leituras novas seguem o padrão das leituras para outros módulos
- `classification_context`, `get_partner_accounts`, `open_questions_for`, `answers_for`, `count_open`, `last_export`, `member_names`, `statement_period`, `month_period`: id malformado → resposta vazia (`{}`, `0`, `None`, contexto vazio), como `registry.list_ledger_accounts` e `classification.current_suggestions`. Nenhuma faz `commit`.
- **Impacto:** T3, T4.
- [x] confirmar (caio-nascime, 06/12)

### D5 · Formas que o plano não fixa
- `ClassificationContext.bank_accounts`: `tuple[BankAccountSummary, ...]` de todas as contas do cliente (contrato existente; o contexto não sabe o mês). `partners`: `tuple[str, ...]` na ordem de `partner_names`.
- `ExportReadiness.bank_accounts`: dataclass nova `BankAccountLedger(account_id, nickname, ledger_code: str | None)` em `export/contracts.py`.
- `ClientAnswer.label`: texto da opção da seção 4.3 para o tipo **e** o sinal (o `socio` muda entre entrada e saída). A tabela de opções fica em `questions/contracts.py` (`ANSWER_OPTIONS`), para a PER-01 usar a mesma.
- `answers_for`: linhas de pergunta `respondida`, viva ou não (a linha resolvida depois continua com a resposta para a revisão). `count_open`: perguntas `aberta` da competência do mês. `last_export`: maior `gerada_em`.
- `set_partner_account` com `direction` fora de `entrada`/`saida` → `ValueError` (erro de programação; a rota da CAD-09 valida antes).
- `--socio entrada|saida` exclusivo com `--tipo` no `rule_accounts.py`; `--conta` continua obrigatório.
- **Impacto:** T3, T4. [x] confirmar (caio-nascime, 06/12)

### D6 · `ClassifyResponse` com as 6 origens e gerados regerados
- `parecidas` e `cliente` entram no `ClassifyResponse` (`api/statement_routes.py:46`, o arquivo que o contexto deixa `[planejar]`) e no `_SOURCES`; `counts["cliente"]` = retorno de `reapply_answers`. `docs/api/openapi.json` e `web/src/api/schema.d.ts` regerados com `pnpm run gerar:api` (R11: gerado não se edita à mão). A `ReviewPage.tsx:199` só lê `ia` e `nenhuma`: nada muda na tela.
- **Impacto:** T5, c1 (R16 do `test_api_demo_flow.py:338`).
- [x] confirmar (caio-nascime, 06/12)

### D7 · Interface que os testes da T1 fixam (o plan não a definia)
- Cada camada de `layers/` expõe `async def suggest(context, pending) -> dict[int, Suggestion]`.
- `LayerContext` tem `db`, `firm_id`, `client_id`, `candidates`, `rule_accounts`, `partners`, `partner_accounts`, `transitory_code`, `client_name`, `llm_client`, `level`, `sent_to_ai`, `ai_failed`.
- `ANSWER_OPTIONS` é um dicionário por sinal (`"entrada"`/`"saida"`) com os textos da seção 4.3; sem exigir ordem.
- `set_partner_account` devolve a conta escolhida, como `set_rule_account`; id malformado em `classification_context` devolve contexto vazio (`client_name ""`).
- `uploads.statement_period` devolve `(competencia_id como texto, mês)`.
- `--socio` junto com `--tipo` termina com o código 2 do `argparse`.
- **Impacto:** T2, T3, T4, T5. Se a implementação precisar de outra forma, parar e avisar (regra 3: não editar `tests/`).
- [x] confirmar (caio-nascime, 06/12)

## 3. Resumo e abordagem
Dividir `classify_transactions` em camadas sem mudar o resultado, e publicar os contratos, as leituras reais e os stubs de que PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 precisam a partir de hoje.
Ordem (contexto §6): (1) commit só de testes, com os dois R16; (2) `classification/layers/` (`keyword`, `history`, `ai` extraídas; `partner`, `own_transfer`, `similar`, `operation` neutras) e a orquestração em `service.py`, mantendo a assinatura e acrescentando `partner_accounts=None`, `transitory_code=None`, `client_name=""`; `SuggestionSource.CLIENT`, `TRANSFER_PREFIXES`, reexporte de `normalize_pattern`; (3) `registry`: `RuleKind` ampliado, `PartnerAccounts`, `ClassificationContext`, `classification_context`, `get/set_partner_account`, `get_configured_rule_codes`, `--socio` (funções novas **no fim** dos arquivos); (4) `questions` e `export`: contratos, leituras reais e stubs; `access.member_names`, `uploads.statement_period`/`month_period` no fim; (5) `statement_flow`: contexto, nova ordem, `try` próprio com `rollback` e `ClassifyResponse`; (6) docs e issue `contrato:`. Contrato público antes do código (R12).

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/NUC-06.md` e `README.md`; plano v1.4 §2, 4–7, 8, 9.1.1, 9.13 (prefixos) e 17; `docs/decisoes/onda_final_para_colar.md`; `leitores_pdf.md` §6.3 (só os tipos, pela pergunta 1). Todos existem; as decisões estão coladas no `DECISIONS.md` §17 "Onda final" (confere).
- **DECISIONS lidas:** D-J e D21 (opções e agrupamento → `AnswerKind`, `ANSWER_OPTIONS`) · D-L (transitória nunca vai à IA → `transitory_code` no contexto, usado pela CLA-03) · D-N (histórico não muda) · D-O (sem migração nova: a NUC-06 não cria coluna) · D-R (transferência própria por texto → `client_name`) · F3 e "exceções de fundação" (ficha densa e multimódulo: não é achado) · D3 da demo (código da conta em texto, sem FK → `conta_regra_cliente` não é remapeada, c8) · D5 da demo (precedência; a 4.2 a amplia) · F4 (só modelos importam modelos; nada muda aqui). NUC-05 não tem entrada própria além de D-O.
- **Plano da dependência:** `planos/NUC-05/plan.md` (**aprovado**) e `progress/NUC-05.md`. Herdado e conferido: `0010` com `pergunta`, `pergunta_movimentacao`, `exportacao`, `cancelada_em` e CHECKs ampliados (`classification/models.py:27` `RULE_TYPES` e `ORIGINS` com `cliente` ✔; `questions/models.py` `Question`/`QuestionLine` ✔; `export/models.py` `ExportRecord` ✔). NUC-05 `passing` e mergeada na `developer` (`629c2e9`). FIX-01 (`3a4eea2`) e NUC-07 (`c5834d9`) também já estão na base: o conflito FIX-01 × NUC-06 do contexto não existe mais.
- **Conferência do contexto §3 com o código:** `classify_transactions` com as 3 camadas no corpo e `commit` dentro (`classification/service.py:134`) — confere · `statement_flow.classify_statement` marca `concluida` logo depois (`:89`) e o `except Exception` marca `falhou` (`:97`) — confere · `set_classification_state` faz `commit` (`uploads/service.py:259`) — confere · `get_rule_accounts` filtra analíticas do plano atual (`registry/repository.py:583`) e `set_rule_account` faz `commit` (`registry/service.py:785`) — confere · teste de fronteira com `glob("*.py")` (`test_classification_boundaries.py:69`) — confere · `test_api_demo_flow.py:338` com 4 origens — confere · "56 testes passaram com o rascunho A7" — **não verificável** (o apêndice A7 não está no repositório). `use_firm` reaplica o escritório depois do `rollback` (`core/db.py:48`) — confere, o c6 funciona.
- **Divergências:** (a) contexto §6 passo 6 pede as setas no `ARCHITECTURE.md` §6, mas elas **já estão lá** desde 05/12 (`ARCHITECTURE.md:145-157`, marcadas "(onda final)"): resta tirar a marca das setas que esta ficha realiza — ATENÇÃO. (b) As contas de sócio ficam em `cliente.conta_entrada_socio_id`/`conta_saida_socio_id` como **id** de `conta_contabil` (`registry/models.py:94`), remapeadas pela carga do plano (`_persist_chart`, `registry/service.py:832`), ao contrário das regras (código, sem remapear): `get_partner_accounts` lê pelo join com o plano atual, como `find_transitory_account` (`registry/repository.py:319`) — confere com "analítica do plano atual". (c) O `demo_world` deixa a transitória vazia (`tests/conftest.py`, `_seed_demo_chart`): o c4 configura a `9999` no próprio teste.
- **Reaproveitar:** `match_rule_kind`/`normalize_pattern` (`classification/rules.py`); `repository.active_history`/`replace_suggestions`; `suggest_accounts`; `registry.list_ledger_accounts`, `partner_names`, `client_name`, `lock_client`, `repository.get_client_chart_config`, `find_chart_account_by_classification`, `find_transitory_account`; `review.reviewed_transaction_ids` (passado por parâmetro, R17); fixtures `demo_world`, `synthetic_fixtures_dir`; helpers `_client_session`/`_publish_chart` de `tests/registry/test_registry_rule_accounts.py` (copiar o padrão, não importar).
- **Não criar:** segunda normalização de descrição; validação de conta analítica duplicada (extrair a de `set_rule_account` para um auxiliar privado e usar nos dois); migração (D-O); rotas (são da NUC-07, já respondem 501).
- **Pesquisa externa:** sem pesquisa externa necessária (nenhuma biblioteca, formato ou regra fiscal nova).

## 5. Decisões (já resolvidas)
- 06/12 · `TRANSFER_PREFIXES` = os 14 da 9.13 mais `PAGAMENTO DE BOLETO OUTROS BANCOS`, `PAGAMENTO DE BOLETO`, `TRANSFERENCIA ENTRE CONTAS` e `TRANSF VALOR P CONTA DIF TITULAR` (`leitores_pdf.md` §6.3), na forma de `normalize_pattern` e do mais longo ao mais curto; `DEP DINHEIRO …` fora (resposta à pergunta 1, por caio-nascime; avisar guin409 na CLA-02)
- 06/12 · Os itens sem critério entram, provados pelo teste extra `test_nuc06_c10_contratos_publicados`; a ficha ganha um c10 com esse comando, aplicado pelo humano em PR (resposta à pergunta 2, por caio-nascime)
- 06/12 · `set_partner_account` sem plano: "Carregue o plano de contas do cliente antes de indicar as contas dos sócios."; a mensagem de grupo é a mesma de `set_rule_account` (resposta à pergunta 3, por caio-nascime)
- 06/12 · D1 a D6 confirmadas (por caio-nascime)
- 06/12 · D7 confirmada (por caio-nascime)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Itens do passo a passo sem critério que os prove (resolvido: pergunta 2, seção 5) | ATENÇÃO | — |
| 2 | Lista de prefixos incompleta no plano (resolvido: pergunta 1, seção 5) | ATENÇÃO | c9 |
| 3 | `entrada` de c1, c2 e c9 repete o título; o contexto supre | ATENÇÃO | c1, c2, c9 |
| 4 | Os comandos do c1 cobrem `classification`, `api` e `review`, mas a ficha mexe também em `registry`, `uploads`, `access`, `questions` e `export`: a regressão desses só aparece no `hx verify` | ATENÇÃO | c1 |
| 5 | c8, segunda metade ("a tarifa vira `nenhuma` com `missing_rule_kind`"), já é o comportamento de hoje; o teste prova pelo caminho novo (`classification_context` → `classify_transactions`) | ATENÇÃO | c8 |
| 6 | R16: dois testes de outra ficha mudam no commit de testes (`test_classification_boundaries.py:69` → `rglob`, motivo c3; `test_api_demo_flow.py:338` → 6 origens, motivo D6). Revisão pelo dono da CLA-01/INT-01 ou pelo integrador | ATENÇÃO | c1, c3 |
| 7 | `ARCHITECTURE.md` §6 já tem as setas (divergência a) | ATENÇÃO | — |
| 8 | Ficha densa e multimódulo: coberta por F3 e pela exceção de fundação; dependência NUC-05 `passing` | — | — |
| 9 | Risco de dado real: só `cadastro.json` sintético (EMP-1, `SOCIO TESTE 01/02`) | — | — |

## 7. Riscos
- Prazo: o contexto marca merge até domingo 12h (Corte A2) e a ficha é a mais apertada do caminho crítico → T2 a T5 nessa ordem; T6 (docs) é curta e pode ir no mesmo PR depois do código verde.
- Comportamento muda sem querer ao mover o código → c1 roda as três pastas antes de qualquer outra mudança (T2 isolada); logger da `ai.py` continua `lastro.classification.service` (plano 4.2; nenhum teste prova o nome, conferir na revisão).
- Sessão "transaction aborted" depois de `IntegrityError` → `await db.rollback()` antes do `set_classification_state` (c6 prova).
- `review/service.py:98` (`_RULE_LABELS`) ignora os tipos novos de `RuleKind`: sem efeito hoje (nenhuma camada os produz); avisar a CLA-04 no PR.
- Conflito com PER-01 em `statement_flow.py` e `classification/service.py` → NUC-06 mergeia antes; funções novas no fim dos arquivos (R11).
- Contratos v0 mudam (regra 11) → issue `contrato:` antes do código, citando PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01, ENV-06.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Perguntas 1 a 3 (ATENÇÃO) aceitas no padrão (caio-nascime, 06/12)
- [x] Decisões do agente D1 a D7 confirmadas (caio-nascime, 06/12)
- [ ] Plan e tasks revisados por <nome> em DD/MM
