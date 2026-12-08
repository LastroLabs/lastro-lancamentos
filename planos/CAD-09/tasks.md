# Tasks — CAD-09 · Contas das regras e dos sócios, e a resposta reaplicada

**Plan:** planos/CAD-09/plan.md · **Ficha:** features/CAD-09.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/` nem `web/tests/`)
Comandos de teste no contêiner: `docker compose run --rm dev pytest … -q`. `hx` pelo PowerShell: `. .\tools\hx.ps1`.

---

## [ ] T1 · Escrever os testes dos critérios (e o R16)
- **Critérios da ficha:** c1 a c10
- **Regra de negócio (em linguagem simples):** o contador indica a conta de cada tipo de regra e de cada direção do sócio, só entre as contas analíticas do plano atual e só no cliente de que é responsável. Se um tipo reconhecido fica sem conta, a revisão avisa. Depois da configuração, "Classificar de novo" transforma as respostas do cliente que estavam sem conta em sugestão "cliente"; "Não sei" e linha já revisada nunca mudam.
- **Critérios de aceite:**
  - [ ] `tests/registry/test_registry_rule_routes.py` com `test_cad09_c1_ler`, `test_cad09_c2_gravar_regra`, `test_cad09_c3_gravar_socio`, `test_cad09_c4_so_analitica`, `test_cad09_c5_p_09` (via `demo_world.client_as`)
  - [ ] `tests/review/test_review_rule_notices.py::test_cad09_c10_aviso_conta_faltando` (suporte: `tests/review/rev01_support.py`)
  - [ ] `tests/web/test_web_rule_accounts.py::test_cad09_c6_tela` chama `vitest_run("cad09_rule_accounts.test.tsx")` e exige os testes Vitest que começam por `"c6 "` (molde: `tests/web/test_web_partners_bank_accounts.py`)
  - [ ] `web/tests/cad09_rule_accounts.test.tsx` monta a `ClientDetails` com API falsa (molde: `web/tests/cad10_partners_bank_accounts.test.tsx`)
  - [ ] `tests/questions/test_questions_reapply.py` com `test_cad09_c7_reaplicar`, `test_cad09_c8_nao_sei_nao_reaplica`, `test_cad09_c9_revisada_fica_fora`
  - [ ] R16 (resolvido no plan, seção 5): em `tests/api/test_api_final_stubs.py`, as 3 rotas da CAD-09 entram em `IMPLEMENTED`; nada mais muda no arquivo; motivo escrito no commit
  - [ ] Todos falham hoje pelo motivo certo (rota 501, seção vazia, `reapply_answers` devolve 0)
  - [ ] Só dados inventados; nomes de função únicos (R21)
- **Exemplos:**
  - c1: EMP-1 com `tarifa_bancaria → 4101` → 200, `rules` com 9 itens na ordem de `RuleKind`; `tarifa_bancaria` com `account_code "4101"`, `account_name "Despesas bancárias"`, `missing_code null`; os outros 8 nulos; `partner_accounts {inflow: null, outflow: null}`. Caso a mais (D4): `aplicacao` gravado como `"8888"` direto em `conta_regra_cliente` → `account_code null`, `missing_code "8888"`
  - c2: `PUT …/rule-accounts/maquininha {"account_code": "1103"}` (conta real do EMP-1, "Clientes a receber") → 200 `{account_code "1103", account_name "Clientes a receber"}`; `registry.get_rule_accounts` contém `maquininha: "1103"`
  - c3: `PUT …/partner-accounts/saida {"account_code": "4104"}` → 200; `get_partner_accounts().outflow_code == "4104"`
  - c4: `{"account_code": "41"}` → 422, `detail` "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."; `"7777"` → 422 "A conta 7777 não está no plano do cliente."; nada gravado
  - c5: nas 3 rotas, `contador_b` → 404; `chefe_1` (não atribuído) → 403 "Atribua este cliente a você para fazer isso."; sem sessão → 401
  - c6 (Vitest): abrir a seção → 11 linhas com os rótulos do plano 9.14; escolher "1103" na linha "Vendas na maquininha de cartão" e "Salvar" → um `PUT /rule-accounts/maquininha` com `{account_code: "1103"}` e a mensagem de sucesso; API falsa com plano vazio → aviso "sem plano" e seletores desabilitados
  - c7: extrato 12/2026 com `PIX ENVIADO CONTRAPARTE 31` (−5.000) e `… 32` (−7.000), IA falsa "não sei" → 1 pergunta; resposta `despesa` → `{updated: 0}`; `PUT …/rule-accounts/despesa {4102}`; `POST …/statements/{id}/classify` → as 2 linhas com `4102`/`cliente`, `ClassifyResponse.cliente == 2`, e no `GET …/review` as 2 em `client_confirmed`
  - c8: mesma montagem com resposta `nao_sei`, configurar `despesa → 4102` e classificar → sugestão continua `nenhuma`
  - c10: extrato com 3 sugestões `nenhuma` gravadas com `tipo_regra_sem_conta` = `maquininha` (2) e `transferencia` (1), mais 1 de `imposto`; `GET …/review` → `notices` traz, nesta ordem, o de imposto, depois "Falta indicar a conta de vendas na maquininha de cartão deste cliente: 2 movimentações seguiram para as outras camadas." e "Falta indicar a conta de transferência entre contas da empresa deste cliente: 1 movimentação seguiu para as outras camadas."; sem os tipos novos, só o de imposto (os testes atuais seguem iguais)
  - c9: grupo de 2 linhas respondido `despesa` sem conta; uma linha revisada (`trocar` para `4103`, gravada no banco); configurar `despesa → 4102`; classificar → a revisada continua sem sugestão `cliente`; a outra vira `4102`/`cliente`
- **Arquivos:** os de teste acima + `tests/review/test_review_rule_notices.py` + `web/tests/cad09_rule_accounts.test.tsx` + `tests/api/test_api_final_stubs.py` (R16)
- **Reaproveitar:** `demo_world`, `tests/nuc06_support.py` (`seed_statement`, `client_session`, `superuser`), `vitest_run`; padrão de `tests/questions/test_questions_flow.py` (`FakeAI`, link, `_classify`, `_post_answer`, `_review`: copiar, não importar)
- **Fora do escopo:** código de produção; outros testes de outras fichas
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_registry_rule_routes.py tests/web/test_web_rule_accounts.py tests/questions/test_questions_reapply.py tests/review/test_review_rule_notices.py -q` mostra só falhas esperadas e `pytest tests/api/test_api_final_stubs.py -q` passa

## [ ] T2 · Corpo das três rotas das contas
- **Critérios da ficha:** c1, c2, c3, c4, c5
- **Regra de negócio (em linguagem simples):** só o responsável pelo cliente lê e muda essas contas (P-09). A conta tem de ser analítica do plano atual; grupo, código inexistente ou cliente sem plano são recusados com a mensagem do serviço. Na leitura, uma conta que saiu do plano aparece como "saiu do plano", e não some calada.
- **Critérios de aceite:**
  - [ ] `GET` monta `rules` (9, ordem de `RuleKind`) com `get_configured_rule_codes` + nomes de `list_ledger_accounts`; código fora das analíticas do plano → `missing_code` (D4); `partner_accounts` por `get_partner_accounts`
  - [ ] `PUT …/rule-accounts/{kind}` e `PUT …/partner-accounts/{direction}` chamam `set_rule_account` / `set_partner_account` com `access.member_id` e `get_clock`; devolvem `AccountSelectionResponse`
  - [ ] 401/404/403 antes de qualquer validação (dependência `AuthorizedClient`); depois: `kind`/`direction` inválido ou `account_code` vazio → 422 em português (D3); `InvalidRuleAccountError` → 422 "Dados inválidos" + mensagem
  - [ ] `responses=` documenta 401, 403, 404 e 422 (sai o 501); modelos de resposta iguais aos da NUC-07
  - [ ] `pnpm run gerar:api` rodado; `docs/api/openapi.json` e `web/src/api/schema.d.ts` versionados (nunca à mão)
- **Exemplos:** `PUT …/rule-accounts/receita {"account_code": "3101"}` → 200 `{"account_code": "3101", "account_name": "Receita de vendas"}`; `PUT …/rule-accounts/income {…}` → 422 "Escolha um dos tipos da lista."; `PUT …/partner-accounts/meio {…}` → 422; cliente sem plano → 422 "Carregue o plano de contas do cliente antes de indicar as contas das regras."
- **Arquivos:** `src/lastro/api/rule_account_routes.py`; gerados
- **Reaproveitar:** `AuthorizedClient`, `problem`, `routes.INVALID_DATA_TITLE`, `routes.get_clock`, `get_session`, serviços de `registry` citados · **Não criar:** serviço novo em `registry`, handler global, enum no caminho
- **Fora do escopo:** tela; reaplicar
- **Decisões relacionadas:** D3, D4
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_registry_rule_routes.py tests/api/test_api_final_stubs.py -q` passa

## [ ] T3 · `reapply_answers`: a resposta vira sugestão quando a conta passa a existir
- **Critérios da ficha:** c7, c8, c9
- **Regra de negócio (em linguagem simples):** o cliente respondeu "Pagamento de fornecedor ou despesa" quando a empresa ainda não tinha conta para despesa; a linha ficou pendente com a nota. Quando o contador indica a conta e classifica de novo, essa resposta vira a sugestão "confirmada pelo cliente". "Não sei" não diz conta nenhuma, e o que o contador já revisou é decisão dele: nenhum dos dois muda. A resposta continua sem ensinar o histórico (D-N).
- **Critérios de aceite:**
  - [ ] Só mexe em `src/lastro/questions/reapply.py` (assinatura e reexporte iguais)
  - [ ] Alvo: linhas do extrato, de pergunta `respondida`, sugestão atual `nenhuma`, resposta ≠ `nao_sei`, com conta analítica do plano atual para (tipo, sinal) e não revisadas (D5)
  - [ ] Sem candidata → devolve 0 **sem** chamar `reviewed_ids` (o `test_nuc06_c10_contratos_publicados` passa um `lambda` síncrono)
  - [ ] `registry.lock_client` antes; `set_client_suggestion` uma vez por conta; `commit` ao fim; `rollback` e repassa o erro; devolve quantas linhas mudaram
  - [ ] Log só com contagens; nunca descrição, valor ou id
  - [ ] `pytest tests/questions tests/api tests/classification -q` continua verde (inclui PER-01 c10: `despesa` sem conta segue `nenhuma`)
- **Exemplos:** resposta `despesa`, `despesa → 4102` configurada, 2 linhas `nenhuma` → devolve 2, as duas `4102`/`cliente`/média; resposta `socio` numa saída com `outflow 4104` → `4104`; resposta `receita` sem conta de receita → 0, continua `nenhuma`; linha já `cliente` → não conta de novo
- **Arquivos:** `src/lastro/questions/reapply.py`
- **Reaproveitar:** `uploads.list_transactions`, `questions.repository.list_answered_lines`, `classification.current_suggestions`, `classification.set_client_suggestion`, `registry.get_rule_accounts`, `registry.get_partner_accounts`, `registry.lock_client` · **Não criar:** leitura nova em `repository.py`; nada em `questions/service.py` nem em `statement_flow.py`
- **Fora do escopo:** reaplicar sem "Classificar de novo" (a tela só avisa); `learn`/histórico
- **Decisões relacionadas:** D5
- **Pronto quando:** `docker compose run --rm dev pytest tests/questions/test_questions_reapply.py tests/classification/test_classification_layers_base.py -q` passa

## [ ] T4 · Aviso de conta faltando para os tipos novos (RF-CLA-10)
- **Critérios da ficha:** c10
- **Regra de negócio (em linguagem simples):** quando o sistema reconhece o tipo de uma movimentação mas o cliente não tem conta para ele, a linha segue para as outras camadas e o contador precisa ser avisado, na revisão, de que falta configurar. Hoje o aviso existe só para imposto, tarifa, IOF e aplicação; os cinco tipos novos (maquininha, transferência, receita, despesa, empréstimo) passam em silêncio.
- **Critérios de aceite:**
  - [ ] `_RULE_LABELS` ganha os 5 tipos **no fim**, com os rótulos da D7; os 4 avisos atuais ficam com a mesma ordem e o mesmo texto
  - [ ] Singular e plural iguais aos atuais ("1 movimentação seguiu…", "N movimentações seguiram…")
  - [ ] `pytest tests/review tests/classification -q` e `web/tests/web05_revisao.test.tsx` continuam verdes sem edição
- **Exemplos:** 2 linhas `maquininha` sem conta → "Falta indicar a conta de vendas na maquininha de cartão deste cliente: 2 movimentações seguiram para as outras camadas."; 1 `emprestimo` → "…empréstimos e financiamentos deste cliente: 1 movimentação seguiu…"; nenhuma sem conta → nenhum aviso novo
- **Arquivos:** `src/lastro/review/service.py` (só o dicionário `_RULE_LABELS`)
- **Reaproveitar:** `_notices` como está · **Não criar:** aviso novo na tela (o texto já vem da API e o `ReviewPage` o mostra); regra geral de rótulo
- **Fora do escopo:** fazer a CLA-04 reconhecer a maquininha; `review_progress` (ENV-06)
- **Decisões relacionadas:** D7
- **Pronto quando:** `docker compose run --rm dev pytest tests/review -q` passa

## [ ] T5 · Seção "Contas das regras e dos sócios" na página do cliente
- **Critérios da ficha:** c6
- **Regra de negócio (em linguagem simples):** numa tabela, cada tipo de movimento (e as duas direções do sócio) mostra a conta indicada ou "Não indicada"; o contador escolhe uma conta analítica e salva aquela linha. Sem plano de contas não há o que escolher: a tela avisa e trava os seletores.
- **Critérios de aceite:**
  - [ ] Recolhida ao abrir a página; "Mostrar contas" busca `GET …/rule-accounts` e `GET …/chart-of-accounts` (D1); "Ocultar contas" descarta o estado
  - [ ] 11 linhas (9 tipos + "Entrada de dinheiro do sócio" e "Retirada do sócio"), rótulos do plano 9.14, `<select>` próprio por linha (`id` por tipo, rótulo oculto "Conta para {tipo}", só `kind === "A"`) e botão pequeno "Salvar" habilitado quando a escolha muda (D2)
  - [ ] Atual: "{código} {nome}"; vazio: "Não indicada"; `missing_code`: "Não indicada (a conta {código} saiu do plano)"
  - [ ] Estados: carregando → `ListSkeleton`; sem plano → `Banner kind="warning"` + seletores `disabled`; erro → `feedback.problem`/`feedback.network` (banner da página, 401 vai a `/entrar`); sucesso → `feedback.done` com o texto da D6 e a linha atualizada
  - [ ] `ClientDetails.tsx`: só passar `apiClient`, `clientId` e `feedback` à seção (sem mudar a ordem das outras chamadas)
  - [ ] Nenhum texto literal em JSX; tokens por variável (`--bd`, `--pe`, `--peb`, `--ink2`), nunca valor solto; nada de cor sozinha
- **Referência visual:** protótipo `Lastro_site.html`, tela **c6 "Mapeamentos"** (tabela "Tipo | Conta do plano", aviso âmbar de linha sem conta); `DESIGN.md` §6 Tabela, Campo, Botões (`.btn.s` 32 px dentro de linha; um botão principal por região: aqui nenhum `button-primary`), Cartão e aviso, Skeleton; §2.3 (situação com texto, aviso sem borda colorida); §10 (Tab, foco visível, `.sr`). MIV pág. 10–11 (componentes) e 12–13 (tom: sucesso no passado, aviso diz o que fazer). Classes existentes: `card stack`, `card-head`, `data-table`, `field`, `picker`, `field-hint`
- **Exemplos:** `rules[maquininha] = null` → "Não indicada"; escolher "1103 Clientes a receber" → `PUT` → "Conta salva. Vale para as próximas classificações…"; 422 de grupo → banner com o `detail` da API; plano vazio → "Este cliente ainda não tem plano de contas…"
- **Arquivos:** `web/src/pages/accountant/client/RuleAccountsSection.tsx`, `web/src/pages/accountant/ClientDetails.tsx` (props)
- **Reaproveitar:** `Feedback`, `Banner`, `ListSkeleton`, `Icon`, padrão de `ChartOfAccountsPanel` (abrir/fechar com `aria-expanded`) e `PartnersSection` · **Não criar:** outro `AccountPicker`, CSS com valor solto, rota nova
- **Fora do escopo:** "Comece por um modelo", "Copiar de outro cliente" (protótipo), conta transitória (CAD-06), conta do banco (EXP-01)
- **Decisões relacionadas:** D1, D2, D4, D6
- **Pronto quando:** `docker compose run --rm dev pytest tests/web/test_web_rule_accounts.py -q` passa e `pytest tests/web -q` continua verde

## [ ] T6 · Textos e documentação
- **Critérios da ficha:** c6 (textos); apoio a todos
- **Regra de negócio (em linguagem simples):** todo texto de tela está no JSON de copy e, igual, no `microcopy.md`; quem pegar o código depois acha as rotas e o reaplicar descritos no doc do módulo.
- **Critérios de aceite:**
  - [ ] Chaves novas no fim de `web/src/copy/accountant.json` (D6), iguais na seção nova "### Contas das regras e dos sócios (CAD-09)" do `docs/design/microcopy.md`, separada da vizinha por uma linha fixa (R20)
  - [ ] `docs/modulos/registry.md`: as 3 rotas, recusas e `missing_code`; `docs/modulos/questions.md`: `reapply_answers` implementada (linha da tabela e regra); `docs/modulos/review.md`: avisos dos 9 tipos; `docs/modulos/web.md`: a seção (recolhida, salvar por linha)
  - [ ] Teste de textos da web continua verde (varredura de literais e microcopy)
- **Exemplos:** chave `ruleAccountsSaved` = "Conta salva. Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão."
- **Arquivos:** `web/src/copy/accountant.json`, `docs/design/microcopy.md`, `docs/modulos/{registry,questions,review,web}.md`
- **Fora do escopo:** textos de outras seções; `DECISIONS.md` (nada novo aqui, salvo resposta às perguntas do plan)
- **Pronto quando:** `docker compose run --rm dev pytest tests/web -q` passa

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/ web/tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK (em clone comum, não no worktree)
  - [ ] `hx feature verify CAD-09` grava `passing`
  - [ ] `progress/CAD-09.md` atualizado; PR para a `developer` com o template e a nota de 3 linhas; revisor confere que PER-01 e REV-02 estão na base
- **Pronto quando:** os três comandos do `hx` terminam com código 0
