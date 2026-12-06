# Tasks — NUC-06 · Fundação: camadas da classificação e contratos

**Plan:** planos/NUC-06/plan.md · **Ficha:** features/NUC-06.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios (e os dois R16)
- **Critérios da ficha:** c1 a c9 (+ c10, a aplicar na ficha: seção 5 do plan)
- **Regra de negócio (em linguagem simples):** a classificação passa a ser uma fila de camadas; hoje só três trabalham (palavra-chave, histórico, IA) e as quatro novas ficam prontas mas sem efeito. Ao mesmo tempo, o sistema publica as leituras de que as próximas fichas precisam (contas do sócio, perguntas respondidas, última exportação). Nada do que o contador vê pode mudar.
- **Critérios de aceite:**
  - [ ] `tests/classification/test_classification_layers_base.py`: `test_nuc06_c2_camadas_novas_neutras`, `test_nuc06_c3_regra_imports_vale_camadas`, `test_nuc06_c9_prefixos_publicados`, `test_nuc06_c10_contratos_publicados`
  - [ ] `tests/registry/test_registry_partner_accounts.py`: `test_nuc06_c4_contexto`, `test_nuc06_c5_contas_socio`, `test_nuc06_c8_regra_saiu_plano`
  - [ ] `tests/api/test_api_flow_order.py`: `test_nuc06_c6_ordem_statement_flow`
  - [ ] `tests/questions/test_questions_reads.py`: `test_nuc06_c7_leituras`
  - [ ] R16, com o motivo na mensagem do commit: `test_classification_boundaries.py:69` `glob` → `rglob` (c3); `test_api_demo_flow.py:338` passa a esperar `{"regra": 0, "historico": 0, "parecidas": 0, "ia": 16, "nenhuma": 0, "cliente": 0}` (D6)
  - [ ] Todos falham hoje pelo motivo certo (import ausente, `RuleKind` sem membro, chave ausente); `ruff check tests/` limpo
  - [ ] Só dados de `fixtures/cadastro.json` e valores inventados
- **Exemplos:**
  - c2: `LayerContext` com `partner_accounts=None`, `transitory_code=None`, `client_name=""`, linha `PIX RECEBIDO CONTRAPARTE` → `partner`, `own_transfer`, `similar`, `operation` devolvem `{}`.
  - c3 (D3): cópia de `classification/` em `tmp_path` com `layers/ruim.py` contendo `from lastro.access.repository import x`; `CLASSIFICATION` do módulo de fronteira apontado para a cópia → `AssertionError`.
  - c4: EMP-1, transitória `9999` gravada no teste (o `demo_world` a deixa vazia) → `transitory_code "9999"`, `partners ("SOCIO TESTE 01", "SOCIO TESTE 02")`, `partner_accounts PartnerAccounts(None, None)`, `client_name "CLIENTE SINTETICO 1"`.
  - c5: `"saida", "4104"` → `outflow_code "4104"`; `"41"` → `InvalidRuleAccountError` "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."; cliente sem plano → mensagem de plano ausente (seção 5 do plan: "…antes de indicar as contas dos sócios.").
  - c6 (D2): `create_questions` falso lê `extrato.classificacao` por outra conexão → `aguardando`; depois da chamada → `concluida`. Falso que levanta `IntegrityError` → `concluida`, sugestões atuais gravadas, nada de `falhou`.
  - c7: uma pergunta `respondida` (`despesa`) com duas linhas, uma `aberta` do mês, uma `aberta` de outro mês, uma `cancelada` (linhas `viva=false`) e duas exportações → `answers_for` 2 linhas; `count_open` = 1; `last_export` a de maior `gerada_em`, e `None` em mês sem exportação; `open_questions_for` só a linha da aberta.
  - c8: `tarifa_bancaria → 4101`; publicar plano sem `4101` → `rule_accounts` sem `tarifa_bancaria`; `TARIFA PACOTE` classificada com esse contexto → `nenhuma`, `missing_rule_kind tarifa_bancaria`.
  - c9: `from lastro.classification.service import TRANSFER_PREFIXES, normalize_pattern`; a lista contém os 18 prefixos da seção 5 do plan (os 14 da 9.13 e os 4 acrescentados) e `normalize_pattern(p) == p` para cada um.
- **Arquivos:** os 4 arquivos de teste acima (novos) e os 2 do R16
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification/test_classification_layers_base.py tests/registry/test_registry_partner_accounts.py tests/api/test_api_flow_order.py tests/questions/test_questions_reads.py -q` mostra só falhas esperadas

## [ ] T2 · Camadas da classificação, sem mudar comportamento
- **Critérios da ficha:** c1, c2, c3, c9
- **Regra de negócio (em linguagem simples):** cada forma de achar a conta vira uma peça separada, chamada na ordem do plano 4.2 (palavra-chave → sócio → transferência própria → histórico → parecidas → regra por operação → IA). O que sobra fica "sem conta". Assim CLA-02, CLA-03 e CLA-04 trabalham cada uma no seu arquivo.
- **Critérios de aceite:**
  - [ ] `layers/{base,keyword,partner,own_transfer,history,similar,operation,ai}.py`; as quatro novas devolvem `{}`
  - [ ] `classify_transactions` mantém os parâmetros de hoje e ganha `partner_accounts=None`, `transitory_code=None`, `client_name=""`
  - [ ] `SuggestionSource.CLIENT = "cliente"`; `TRANSFER_PREFIXES` (18 prefixos, seção 5 do plan) e `normalize_pattern` disponíveis em `classification.service`
  - [ ] Logger da `ai.py`: `logging.getLogger("lastro.classification.service")`
  - [ ] `pytest tests/classification tests/review -q` verde **antes** das demais tasks
- **Exemplos:** `TARIFA PACOTE` com `tarifa_bancaria → 4101` → `regra`/alta; sem a conta → passa adiante com `missing_rule_kind`; histórico `PIX RECEBIDO CONTRAPARTE → 1103` → `historico`; IA falha → `nenhuma`, `ai_failed=True`.
- **Arquivos:** `src/lastro/classification/{service,contracts}.py`, `src/lastro/classification/layers/*.py` (novos)
- **Reaproveitar:** `rules.match_rule_kind`, `rules.normalize_pattern`, `repository.active_history`, `repository.replace_suggestions`, `ai.service.suggest_accounts` · **Não criar:** outra normalização; lógica de parecidas, sócio ou transitória (CLA-02/03/04)
- **Fora do escopo:** `set_client_suggestion` (PER-01)
- **Decisões relacionadas:** D1; seção 5 do plan (prefixos)
- **Pronto quando:** `pytest tests/classification -q` e `pytest tests/review -q` passam

## [ ] T3 · `registry`: tipos de regra, contexto e contas de sócio
- **Critérios da ficha:** c4, c5, c8
- **Regra de negócio (em linguagem simples):** a classificação recebe numa só leitura tudo o que sabe do cliente: plano, contas das regras ainda válidas, sócios, contas de entrada e saída do sócio, transitória e nome. Conta de regra que sumiu do plano novo conta como "sem conta". A conta do sócio só pode ser analítica do plano atual.
- **Critérios de aceite:**
  - [ ] `RuleKind` + `CARD_MACHINE="maquininha"`, `OWN_TRANSFER="transferencia"`, `INCOME="receita"`, `EXPENSE="despesa"`, `LOAN="emprestimo"`
  - [ ] `PartnerAccounts`, `ClassificationContext` (D5) em `registry/contracts.py`; `classification_context`, `get_partner_accounts`, `set_partner_account` (com `commit`, `rollback` na recusa), `get_configured_rule_codes` (sem filtro) no **fim** de `registry/service.py`
  - [ ] Validação de analítica extraída de `set_rule_account` para um auxiliar privado usado pelas duas funções; mensagens de `set_rule_account` inalteradas
  - [ ] `rule_accounts.py --socio entrada|saida --conta 4104` grava e responde em português; `--tipo` e `--socio` exclusivos
- **Exemplos:** ver c4, c5, c8 na T1; id malformado → contexto vazio (D4); `direction="x"` → `ValueError`.
- **Arquivos:** `src/lastro/registry/{contracts,service,repository,rule_accounts}.py`
- **Reaproveitar:** `list_ledger_accounts`, `partner_names`, `client_name`, `repository.list_rule_accounts`, `get_client_chart_config`, `find_chart_account_by_classification`, padrão de `find_transitory_account` · **Não criar:** migração; outra leitura de sócios
- **Fora do escopo:** rotas (CAD-09); `set_bank_ledger_account` (EXP-01)
- **Decisões relacionadas:** D4, D5; seção 5 do plan (mensagem sem plano)
- **Pronto quando:** `pytest tests/registry -q` passa

## [ ] T4 · `questions`, `export` e leituras de apoio
- **Critérios da ficha:** c7 (+ c10 sugerido)
- **Regra de negócio (em linguagem simples):** as telas e a exportação precisam saber, sem esperar a PER-01, o que o cliente respondeu em cada linha, quantas perguntas estão abertas no mês e qual foi a última exportação. Criar e reaplicar perguntas e cancelar ficam como peças vazias, cada uma no arquivo da ficha que vai preenchê-la.
- **Critérios de aceite:**
  - [ ] `questions/contracts.py`: `AnswerKind`, `QuestionState`, `AnswerOption`, `ANSWER_OPTIONS` (textos da seção 4.3), `PublicQuestionLine`, `PublicQuestion`, `QuestionsView`, `ClientAnswer`
  - [ ] `questions/service.py`: `create_questions` → `0`; `open_questions_for`, `answers_for`, `count_open` reais; reexporta `cancel.cancel_question` (`NotImplementedError`) e `reapply.reapply_answers` (→ `0`)
  - [ ] `export/contracts.py`: `ExportSummary`, `ExportReadiness`, `BankAccountLedger`; `export/service.py::last_export` real com `generated_by_name`
  - [ ] `access.service.member_names`, `uploads.service.statement_period` e `month_period` no **fim** dos arquivos
  - [ ] `questions` não importa `review` (R17); `export → access` só por `service`
- **Exemplos:** ver c7 na T1; `month_period` de mês sem competência → `None`; `member_names` com id de outro escritório → ausente do dicionário.
- **Arquivos:** `src/lastro/questions/{contracts,service,repository,cancel,reapply}.py`, `src/lastro/export/{contracts,service,repository}.py`, `src/lastro/access/service.py`, `src/lastro/uploads/service.py` (e os `repository.py` desses módulos, se faltar consulta)
- **Reaproveitar:** `Question`, `QuestionLine`, `ExportRecord` (NUC-05); `competencia` de `access.models` só via `uploads`/`access` · **Não criar:** agrupamento, teto e respostas (PER-01); `check_readiness`/`generate_export` (EXP-01)
- **Fora do escopo:** rotas (já respondem 501, NUC-07)
- **Decisões relacionadas:** D4, D5
- **Pronto quando:** `pytest tests/questions -q` passa

## [ ] T5 · `statement_flow`: contexto, nova ordem e resposta com 6 origens
- **Critérios da ficha:** c6, c1
- **Regra de negócio (em linguagem simples):** depois de classificar, o sistema cria as perguntas e reaplica respostas e só então diz que o extrato está pronto, para o cliente nunca ver "pronto" sem as perguntas. Se a etapa das perguntas falhar, a classificação já está salva e o extrato fica pronto mesmo assim.
- **Critérios de aceite:**
  - [ ] Usa `registry.classification_context` e passa os opcionais a `classify_transactions`
  - [ ] Ordem: `classify_transactions` → `questions.create_questions(…, reviewed_ids=reviewed_transaction_ids)` → `questions.reapply_answers(…)` → `set_classification_state("concluida")`
  - [ ] Falha nas perguntas: `try` próprio, `await db.rollback()`, log só com o tipo do erro, `concluida` na mesma sessão
  - [ ] `_SOURCES` e `ClassifyResponse` com `parecidas` e `cliente`; `counts["cliente"]` = retorno de `reapply_answers`
  - [ ] `pnpm run gerar:api` regera `docs/api/openapi.json` e `web/src/api/schema.d.ts`
- **Exemplos:** ver c6 na T1; "Classificar de novo" do EMP-1 → `{"regra": 0, "historico": 0, "parecidas": 0, "ia": 16, "nenhuma": 0, "cliente": 0}`.
- **Arquivos:** `src/lastro/api/statement_flow.py`, `src/lastro/api/statement_routes.py`, gerados
- **Reaproveitar:** `review.service.reviewed_transaction_ids`, `_mark_failed` · **Não criar:** filtro da reclassificação (PER-01)
- **Fora do escopo:** `tools/demo._ORIGENS` (HAR-07)
- **Decisões relacionadas:** D2, D6
- **Pronto quando:** `pytest tests/api -q` passa

## [ ] T6 · Documentos e issue de contrato
- **Critérios da ficha:** apoio a todos (regra 11, R12)
- **Regra de negócio (em linguagem simples):** quem pega PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 precisa achar os contratos escritos, não só no código.
- **Critérios de aceite:**
  - [ ] Issue `contrato:` aberta **antes** do código da T2, citando os donos das fichas consumidoras
  - [ ] `docs/modulos/questions.md` e `docs/modulos/export.md` criados (contratos, leituras, stubs e quem implementa)
  - [ ] `docs/modulos/classification.md` (camadas, ordem, `TRANSFER_PREFIXES`) e `docs/modulos/registry.md` (contexto, contas de sócio, `--socio`) atualizados
  - [ ] `ARCHITECTURE.md` §6: tirar "(onda final)" só das setas que esta ficha realiza (divergência a)
- **Arquivos:** os documentos acima
- **Fora do escopo:** `DECISIONS.md` (só se o humano pedir)
- **Pronto quando:** os quatro documentos citam as assinaturas iguais às do código (conferência na revisão)

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK (PowerShell: `. .\tools\hx.ps1`; fora do container `dev`)
  - [ ] `hx feature verify NUC-06` grava `passing`
  - [ ] PR para a `developer` com a nota de 3 linhas e os dois R16 listados com motivo
- **Pronto quando:** os três comandos do `hx` terminam com código 0
