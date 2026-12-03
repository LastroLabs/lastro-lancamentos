# Tasks — INT-01 · Classificar o extrato logo depois do envio, completar o ambiente da demo e provar o fluxo de ponta a ponta

**Plan:** planos/INT-01/plan.md · **Ficha:** features/INT-01.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c9
- **Regra de negócio:** cada comportamento da ficha precisa de uma prova que falha hoje. Os testes montam o mundo com `demo_world`, gravam as contas das regras pelo serviço e usam IA falsa (nunca rede).
- **Critérios de aceite:**
  - [ ] Existem os 7 `test_int01_*` em `tests/api/test_api_demo_flow.py` e `test_har07_setup_completa_plano_e_contas_das_regras` e `test_int01_smoke_percorre_fluxo_e_diz_onde_parou` em `tests/harness/test_demo_smoke.py`, com esses nomes
  - [ ] Todos falham hoje pelo motivo certo (gancho vazio, rotas e passos ausentes)
  - [ ] Só dados inventados (EMP-1, EMP-2, `contador_a`); nenhuma chamada de rede; nenhum teste depende de outro
  - [ ] O c4 usa `caplog` e confere que não há descrição, nome de arquivo nem código do link
- **Exemplos:** c1: envio de `EMP-1-01.ofx` → 201, 13 `regra` e 17 `nenhuma`, `concluida`, `ia_ligada` true. c2: PDF → 422, IA falsa com 0 pedidos. c5: 14 revisadas (linhas em `revisao` gravadas direto) → `{regra: 0, historico: 0, ia: 16, nenhuma: 0}`.
- **Arquivos:** `tests/api/test_api_demo_flow.py`, `tests/harness/test_demo_smoke.py` (novos)
- **Reaproveitar:** `demo_world`, `world.app_client(app=app)`, `tests/harness/test_demo_tools.py` (como montar `Api` sobre `TestClient`) · **Não criar:** IA falsa compartilhada fora do teste
- **Fora do escopo:** código de produção; editar testes existentes
- **Pronto quando:** `docker compose run --rm dev pytest tests/api/test_api_demo_flow.py tests/harness/test_demo_smoke.py -q` mostra só falhas esperadas

## [ ] T2 · Classificar o extrato em segundo plano (gancho + `classify_statement`)
- **Critérios da ficha:** c1, c2, c3, c4, c7
- **Regra de negócio:** depois de gravar o extrato, o servidor classifica sem o cliente esperar. Camadas na ordem: regras, histórico, IA (último recurso). Sem IA configurada ou com IA falhando, as outras camadas valem e o extrato fecha como `concluida`. Erro inesperado marca `falhou`, nunca derruba o envio.
- **Critérios de aceite:**
  - [ ] `schedule_classification` agenda `classify_statement` em `BackgroundTasks`, com `Database`, `llm_client` e nível de `request.app.state`
  - [ ] `classify_statement` abre sessão própria, chama `use_firm`, tira as revisadas por `reviewed_transaction_ids` e grava `concluida` com `ia_ligada = outcome.ai_enabled`
  - [ ] Devolve `{regra, historico, ia, nenhuma}` pelos valores de `SuggestionSource`
  - [ ] Falha: rollback, `falhou` em transação nova, log só com tipo do erro e contagens
  - [ ] Recusa de arquivo não agenda nada (já garantido por `public_routes.py`)
- **Exemplos:** IA falsa "não sei" → 13 regra, 17 nenhuma. `llm_client None` → igual, `ia_ligada` false. TED enviada à IA como `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]`.
- **Arquivos:** `src/lastro/api/statement_flow.py`
- **Reaproveitar:** `uploads.service.list_transactions/set_classification_state`, `classification.service.classify_transactions`, `registry.service.list_ledger_accounts/get_rule_accounts/partner_names`, `review.service.reviewed_transaction_ids` · **Não criar:** consulta própria em tabela (I-7), fila
- **Fora do escopo:** fila e worker (I-9), camada de parecidas (CLA-02)
- **Decisões relacionadas:** D2, D3, pergunta 2
- **Pronto quando:** `pytest tests/api/test_api_demo_flow.py -k "ja_sai_classificado or recusado or sem_ia or falha_da_ia or anonimizado" -q` passa

## [ ] T3 · Rotas do extrato para o contador
- **Critérios da ficha:** c5, c6
- **Regra de negócio:** o contador lista os extratos do mês e pode classificar de novo. A nova classificação nunca refaz linha que o contador já revisou (aceitou, trocou ou deixou pendente). Quem não é o responsável não vê nada.
- **Critérios de aceite:**
  - [ ] `GET /clients/{client_id}/statements?period=MM/AAAA` responde 200 com a lista de `UploadSummary`; período ausente ou inválido → 422 "Informe a competência no formato MM/AAAA."
  - [ ] `POST /clients/{client_id}/statements/{statement_id}/classify` responde 200 `{regra, historico, ia, nenhuma}` aguardando o `classify_statement`
  - [ ] Ordem: sem sessão 401; `contador_b` 404 "Você não tem acesso a este cliente."; `chefe_1` não atribuído 403 "Atribua este cliente a você para fazer isso."; `statement_id` do EMP-2 no caminho do EMP-1 → 404
  - [ ] Uma sugestão atual por movimentação depois do reclassificar
  - [ ] OpenAPI regenerado e versionado
- **Exemplos:** 14 revisadas, IA devolve o gabarito → `{regra: 0, historico: 0, ia: 16, nenhuma: 0}` e as 14 mantêm a sugestão anterior.
- **Arquivos:** `src/lastro/api/statement_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts` (gerados)
- **Reaproveitar:** `AuthorizedClient`, `problem(...)`, `ClientNotFoundError` · **Não criar:** outra checagem P-09; rota em `routes.py` (R8)
- **Fora do escopo:** quadro da revisão (REV-01), botão da tela (WEB-05)
- **Decisões relacionadas:** D1, D4
- **Pronto quando:** `pytest tests/api/test_api_demo_flow.py -k "preserva_revisado or p09" -q` e `cd web && pnpm run gerar:api` sem diferença

## [ ] T4 · Setup da demo com plano de contas e contas das regras
- **Critérios da ficha:** c8
- **Regra de negócio:** o ambiente da demo só está pronto quando cada cliente tem o plano carregado e o EMP-1 tem as contas das regras (tarifa 4101, imposto 2102). Rodar de novo não muda nada.
- **Critérios de aceite:**
  - [ ] EMP-1, EMP-2 e EMP-9 ganham o plano pela rota da CAD-05 (23 contas, 13 analíticas), como o responsável, só se o `GET` vier vazio
  - [ ] `gravar_conta_da_regra(firm_id, client_id, tipo, conta)` injetada; a real roda `docker compose exec -T api python -m lastro.registry.rule_accounts ...`
  - [ ] 2ª execução: "O ambiente já está pronto. Nada foi alterado." só com cadastro e 3 planos presentes
  - [ ] O teste da HAR-06 segue verde sem edição (parâmetros novos opcionais, pergunta 1)
- **Exemplos:** banco zerado → setup completo; de novo → só `GET`s e a mensagem de pronto. API em 500 no upload do plano → "Não consegui …", saída 1.
- **Arquivos:** `tools/demo.py`, `tools/harness.py` (ligar o injetor real)
- **Reaproveitar:** `_Montagem.chamar`, `DemoErro`, `MSG_PRONTO`, `registry/rule_accounts.py` · **Não criar:** dependência de multipart (montar à mão)
- **Fora do escopo:** rota das contas das regras (CAD-09)
- **Decisões relacionadas:** D5, perguntas 1 e 5
- **Pronto quando:** `pytest tests/harness/test_demo_smoke.py::test_har07_setup_completa_plano_e_contas_das_regras tests/harness/test_demo_tools.py -q` passa

## [ ] T5 · `hx demo smoke`
- **Critérios da ficha:** c9
- **Regra de negócio:** um comando percorre o caminho da demo e diz em que passo parou, para saber se o ensaio pode começar.
- **Critérios de aceite:**
  - [ ] Passos 1 a 7: API no ar, Ambiente pronto, Link gerado, PDF recusado com a mensagem de `MSG_PDF`, Extrato recebido (30 movimentações; 409 "já recebido" conta como OK), Classificação concluída (consulta até 30 s), Quadro da revisão (OK ou PULADO se a rota não existir)
  - [ ] Para no primeiro `FALHOU`: "FALHOU no passo 5: envio do extrato (erro 500)", saída 1; sem falha, saída 0
  - [ ] Nunca imprime código do link, senha, CNPJ nem descrição
- **Exemplos:** API com IA falsa → tudo OK, saída 0. 500 no envio → para no passo 5.
- **Arquivos:** `tools/demo.py` (`smoke`), `tools/harness.py` (`hx demo smoke`)
- **Reaproveitar:** `Api`, `setup`, `ler_quadro` · **Não criar:** cliente HTTP novo
- **Fora do escopo:** gerar o PDF (`hx demo pdf` é pré-requisito)
- **Pronto quando:** `pytest tests/harness/test_demo_smoke.py::test_int01_smoke_percorre_fluxo_e_diz_onde_parou -q` passa

## [ ] T6 · Documentação e smoke real
- **Critérios da ficha:** c8, c9 (prova manual do caminho real)
- **Regra de negócio:** o teste injeta o que o ambiente real faz por `docker compose`; só rodar de verdade prova esse caminho.
- **Critérios de aceite:**
  - [ ] `docs/modulos/harness.md` (seção Demo) descreve setup completo e smoke; `ARCHITECTURE.md` só se surgir contrato novo
  - [ ] Smoke real rodado (`docker compose up -d --build --wait`, `hx fixtures build`, `hx demo pdf`, `hx demo setup`, `hx demo smoke`) e resultado em `progress/INT-01.md`, sem dado real
- **Arquivos:** `docs/modulos/harness.md`, `progress/INT-01.md`
- **Fora do escopo:** mudar o `ARCHITECTURE.md` além de contrato novo
- **Pronto quando:** `hx demo smoke` termina com saída 0, ou o passo que falhou está descrito em `progress/INT-01.md`

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify INT-01` grava `passing`
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify INT-01` terminam com código 0
