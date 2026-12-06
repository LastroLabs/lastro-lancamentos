# Tasks — ENV-05 · Aviso de período e avisos ao cliente

**Plan:** planos/ENV-05/plan.md · **Ficha:** features/ENV-05.json
**Ordem:** T1 → revisão humana dos testes → commit só de testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios e atualizar os de outra ficha (R16)
- **Critérios da ficha:** c1, c2, c3, c4, c5
- **Regra de negócio (em linguagem simples):** o extrato precisa cobrir o mês inteiro do envio. Quando o arquivo diz que começa depois do dia 1 ou termina antes do último dia, o sistema aceita e avisa quais dias faltam. Movimentação de outro mês continua sendo recusada, mas a mensagem agora diz o período exato a exportar. O cliente vê os avisos na resposta do link.
- **Critérios de aceite:**
  - [ ] `tests/uploads/test_uploads_period_warning.py` tem as cinco funções da `verificacao`: `test_env05_c1_mes_inteiro_sem_aviso_novo`, `test_env05_c2_inicio_depois_dia_1`, `test_env05_c3_fim_antes_ultimo_dia`, `test_env05_c4_fora_mes_recusa_periodo_certo`, `test_env05_c5_cliente_recebe_avisos`
  - [ ] Testes extras, fora da `verificacao` (nomes `test_env05_extra_*`), com as regras da seção 5 do plan:
    - lacuna dupla: `DTSTART` 20261005 e `DTEND` 20261020 → um aviso só: "O extrato vai de 05/10/2026 a 20/10/2026. Se houve movimentação de 01/10 a 04/10 e de 21/10 a 31/10, envie também esses períodos."
    - só `DTSTART` 20261005 (sem `DTEND`) → "O extrato vai de 05/10/2026 a 31/10/2026. Se houve movimentação de 01/10 a 04/10, envie também esse período."; só `DTEND` 20261031 (sem `DTSTART`) → sem aviso
    - passa do mês: `DTSTART` 20260925 e `DTEND` 20261031, sem linha fora de 10/2026 → recebido (201), um aviso: "O extrato vai de 25/09/2026 a 31/10/2026, mas o envio é para 10/2026. Confira se exportou o período certo: de 01/10/2026 a 31/10/2026."
    - passa do mês + lacuna: `DTSTART` 20260925 e `DTEND` 20261020 → um aviso só: "O extrato vai de 25/09/2026 a 20/10/2026, mas o envio é para 10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período."
    - ordem (D4): OFX sem `BANKID` e com `DTSTART` 20261005 → `warnings` = [banco ausente, aviso de período]
    - sem `DTSTART` nem `DTEND` → sem aviso
  - [ ] R16, com o motivo na mensagem do commit: `test_uploads_public_link.py:193` ("…Exporte de 01/10/2026 a 31/10/2026."), `test_uploads_receive.py:192` ("…Exporte de 01/11/2026 a 30/11/2026."), `test_uploads_public_link.py:68-72` (corpo ganha `"warnings": []`)
  - [ ] Os textos esperados são literais, iguais aos do plano §9.2. O teste não importa constantes do código.
  - [ ] Todos os novos falham hoje pelo motivo certo (aviso ausente, texto velho, campo ausente), não por erro de import ou de fixture
  - [ ] Só o OFX sintético de `synthetic_fixtures_dir`, alterado em memória
- **Exemplos (dados inventados):**
  - c1: `EMP-1-01.ofx` sem alteração, escopo 10/2026 → recebido, `warnings == ()`
  - c2: `DTSTART` trocado para `20261005` → `warnings` contém "O extrato vai de 05/10/2026 a 31/10/2026. Se houve movimentação de 01/10 a 04/10, envie também esse período."
  - c3: `DTEND` trocado para `20261020` → "O extrato vai de 01/10/2026 a 20/10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período."
  - c4: um `DTPOSTED` trocado para `20261101`, escopo 10/2026 → `RefusalKind.WRONG_PERIOD`, "Este extrato tem movimentações de 11/2026, mas o envio é para 10/2026. Exporte de 01/10/2026 a 31/10/2026.", nada gravado
  - c5: `POST /publico/{code}/statements` com o OFX do c2 → 201, `warnings` com o aviso do c2; o mesmo POST com OFX sem `BANKID` → 201, `warnings` contém "O arquivo não diz de que banco é. Conferimos só o mês e as movimentações."
- **Arquivos:** `tests/uploads/test_uploads_period_warning.py` (novo); `tests/uploads/test_uploads_public_link.py`; `tests/uploads/test_uploads_receive.py`
- **Reaproveitar:** `tests/uploads/conftest.py`, `env01_support.py` (`send`, `issue_link`, `app_at`, `ofx_bytes`, `scope_for`, `receive`, `counts`) · **Não criar:** fixture OFX nova em disco
- **Fora do escopo:** código de produção; teste de front
- **Pronto quando:** `docker compose run --rm dev pytest tests/uploads -q` mostra só as falhas esperadas (os cinco novos, os extras e os três R16)

## [ ] T2 · Recusa de mês errado com o período exato
- **Critérios da ficha:** c4
- **Regra de negócio (em linguagem simples):** "Exporte o mês certo." não diz ao cliente quais datas escolher no internet banking. A recusa continua igual (nada é gravado, e as linhas de fora não são descartadas, porque o PDF não tem FITID e elas sumiriam sem rastro), mas termina com o primeiro e o último dia do mês do envio.
- **Critérios de aceite:**
  - [ ] A mensagem mantém a primeira frase e troca a última por "Exporte de 01/MM/AAAA a DD/MM/AAAA.", com DD = último dia do mês do envio
  - [ ] O mês citado na primeira frase continua sendo o mais comum entre as linhas de fora (regra da ENV-01)
  - [ ] `RefusalKind`, status 422 e a ordem das conferências não mudam
- **Exemplos:** envio 10/2026 com linha de 01/11 → "…Exporte de 01/10/2026 a 31/10/2026."; envio 02/2028 → "…a 29/02/2028." (bissexto); envio 11/2026 → "…a 30/11/2026."
- **Arquivos:** `src/lastro/uploads/service.py` (bloco do período, linhas 88-99)
- **Reaproveitar:** `_period`; `calendar.monthrange` (D2) · **Não criar:** funções públicas `statement_period`/`month_period` (são da NUC-06; D1)
- **Fora do escopo:** ignorar as linhas de fora do mês
- **Decisões relacionadas:** D1, D2
- **Pronto quando:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c4_fora_mes_recusa_periodo_certo -q` e `pytest tests/uploads/test_uploads_receive.py::test_env01_movimentacoes_do_mes_da_competencia -q` passam

## [ ] T3 · Aviso de cobertura incompleta
- **Critérios da ficha:** c1, c2, c3
- **Regra de negócio (em linguagem simples):** o OFX diz que período cobre (`DTSTART` e `DTEND`). Se começa depois do dia 1 ou termina antes do último dia, pode faltar movimentação. Isso não é motivo para recusar (D-S, RF-ENV-03 "parcial"), mas o cliente precisa saber quais dias enviar. Quando o arquivo não declara o período, não há o que comparar e não sai aviso.
- **Critérios de aceite:**
  - [ ] O aviso usa só o período **declarado** (`parsed.start_date`/`end_date`), nunca as datas das linhas
  - [ ] Mês inteiro declarado → nenhum aviso novo
  - [ ] Início depois do dia 1 → aviso com a lacuna "01/MM a (início − 1)/MM"; fim antes do último dia → lacuna "(fim + 1)/MM a último/MM"
  - [ ] **No máximo um aviso de período por arquivo** (plan §5): lacuna dupla junta as duas lacunas numa frase ("… e de …, envie também esses períodos.")
  - [ ] Lado não declarado conta como coberto e aparece no texto como o limite do mês
  - [ ] Período declarado que passa do mês (início antes do dia 1 ou fim depois do último dia) → aceita e avisa com "…, mas o envio é para MM/AAAA." Sem lacuna, termina com "Confira se exportou o período certo: de 01/MM/AAAA a DD/MM/AAAA."; com lacuna do outro lado, termina com a frase da lacuna
  - [ ] Nunca recusa por causa do período declarado: a recusa de mês errado continua só pelas datas das linhas
  - [ ] O aviso entra em `warnings` depois do de banco ausente e antes do de FITIDs (D4)
  - [ ] Roda depois da recusa de mês errado: arquivo recusado não recebe aviso
- **Exemplos:** `DTSTART` 20261005, `DTEND` 20261031 → "O extrato vai de 05/10/2026 a 31/10/2026. Se houve movimentação de 01/10 a 04/10, envie também esse período."; `DTEND` 20261020 → "…de 01/10/2026 a 20/10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período."; `DTSTART` 20260925 → "O extrato vai de 25/09/2026 a 31/10/2026, mas o envio é para 10/2026. Confira se exportou o período certo: de 01/10/2026 a 31/10/2026."; `DTSTART` 20260925 + `DTEND` 20261020 → "…de 25/09/2026 a 20/10/2026, mas o envio é para 10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período."; sem `DTSTART`/`DTEND` → sem aviso
- **Arquivos:** `src/lastro/uploads/service.py` (bloco do período)
- **Reaproveitar:** a lista `warnings` de `receive_statement` · **Não criar:** campo novo em `ReceivedStatement` (o `warnings` já existe)
- **Fora do escopo:** gravar o aviso no banco; avisar o contador; arquivo complementar (ENV-07, fora da onda)
- **Decisões relacionadas:** D1, D2, D4; respostas 1 a 3 (plan §5)
- **Pronto quando:** `pytest tests/uploads/test_uploads_period_warning.py -k "c1 or c2 or c3 or extra" -q` passa

## [ ] T4 · Avisos na resposta pública e gerados regerados
- **Critérios da ficha:** c5
- **Regra de negócio (em linguagem simples):** hoje o serviço já monta os avisos (banco ausente, FITIDs repetidos), mas a rota do link os descarta: o cliente nunca vê. A resposta do envio passa a trazer a lista, vazia quando não há aviso.
- **Critérios de aceite:**
  - [ ] `StatementResponse` (`api/public_routes.py`) tem `warnings: list[str]` obrigatório (D3), preenchido com `list(received.warnings)`
  - [ ] Envio sem aviso → `"warnings": []`. O corpo do c10 da ENV-01 fica igual ao do teste atualizado na T1.
  - [ ] `pnpm run gerar:api` (em `web/`) rodado; `docs/api/openapi.json` e `web/src/api/schema.d.ts` mostram `warnings` em `StatementResponse`, sem outra mudança fora disso
  - [ ] Pergunta 4 respondida (issue `contrato:` ou não) e, se for preciso, a issue aberta antes do código
- **Exemplos:** OFX do c2 pelo link → 201 `{"result": "recebido", "message": "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!", "transaction_count": 30, "warnings": ["O extrato vai de 05/10/2026 …"]}`; OFX sem `BANKID` → `warnings` com o aviso de banco ausente
- **Arquivos:** `src/lastro/api/public_routes.py` (só `StatementResponse` e o `return` de `receive_statement`); `docs/api/openapi.json`, `web/src/api/schema.d.ts` (gerados)
- **Reaproveitar:** `ReceivedStatement.warnings` · **Não criar:** um modelo de resposta novo; mudança no `live_scope` (é da NUC-07)
- **Fora do escopo:** mostrar os avisos na tela (`UploadResult.tsx` é da WEB-06); mocks do Vitest
- **Decisões relacionadas:** D3; pergunta 4
- **Pronto quando:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c5_cliente_recebe_avisos -q` e `pytest tests/uploads/test_uploads_public_link.py -q` passam

## [ ] T5 · Doc do módulo
- **Critérios da ficha:** c2, c3, c4 (documentação)
- **Regra de negócio (em linguagem simples):** a doc do módulo não pode dizer que o aviso de período falta depois que ele existe.
- **Critérios de aceite:**
  - [ ] `docs/modulos/uploads.md:41` passa a descrever o aviso de cobertura (só pelo período declarado; sem período, não avisa) e a recusa com o período exato
  - [ ] A frase sobre a conferência de saldo (RF-AVI-01, D-I) continua dizendo que ela não existe
- **Arquivos:** `docs/modulos/uploads.md`
- **Fora do escopo:** `features/ENV-01.json` e `docs/contexto/ENV-01.md` (sugestão no plan; o humano aplica)
- **Pronto quando:** `git diff docs/modulos/uploads.md` mostra só o trecho do período

## [ ] T6 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `tools/hx check-clean` e `tools/hx verify` em OK
  - [ ] `tools/hx feature verify ENV-05` grava `passing`
  - [ ] `progress/ENV-05.md` atualizado; PR para a `developer` com a nota de 3 linhas e os testes R16 listados com o motivo
- **Pronto quando:** os três comandos do `hx` terminam com código 0
