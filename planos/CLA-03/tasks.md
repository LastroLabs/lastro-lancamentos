# Tasks — CLA-03 · Transitória de verdade

**Plan:** planos/CLA-03/plan.md · **Ficha:** features/CLA-03.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1, c2, c3 (e o ajuste R16 de c4)
- **Regra de negócio (em linguagem simples):** a conta transitória é onde caem os lançamentos que ninguém soube classificar; se a IA a recebesse, poderia "classificar" nela e esconder o que falta revisar. Por isso a IA não vê essa conta, e uma resposta que a nomeie vale como "não sei".
- **Critérios de aceite:**
  - [ ] Existem, em `tests/classification/test_classification_transitory.py`, os três testes que a ficha cita: `test_cla03_c1_ia_nao_recebe_transitoria_configurada`, `test_cla03_c2_resposta_transitoria_vira_nao_sei`, `test_cla03_c3_reserva_pelo_nome`
  - [ ] Todos falham hoje pelo motivo certo (a conta ainda é enviada; a resposta `9999` ainda é aceita)
  - [ ] Testes extras (nomes `test_cla03_...` únicos): transitória configurada e outra conta de nome parecido **continua** enviada (pergunta 2); só havia a transitória → a IA não é chamada e `sent_to_ai == 0` (D4)
  - [ ] R16 (pergunta 1, resposta A): `test_cla01_ia_recebe_so_o_resto_analiticas_anonimizado` passa a esperar 12 contas, sem a `9999` (R16, só neste commit, motivo no PR)
  - [ ] Só dados inventados; sem rede
- **Exemplos:**
  - c1: contas `4101 "Despesas bancárias"`, `9999 "Valores a classificar"`, `transitory_code="9999"` → a IA falsa recebe só `4101`
  - c2: IA falsa responde `9999` para a linha `COMPRA EXEMPLO 1` → sugestão com conta `None` e origem `nenhuma`
  - c3: `transitory_code=None` e contas `4101` e `9998 "CONTA TRANSITORIA"` → a IA recebe só `4101`
- **Arquivos:** `tests/classification/test_classification_transitory.py` (novo); `tests/classification/test_classification_layers.py` (só o ajuste R16)
- **Reaproveitar:** `FakeAI` e `_client_session`/`_classify` de `test_classification_layers.py` (copiar o padrão, não importar); montagem de `LayerContext` de `test_classification_layers_base.py:60-95`. **Não criar:** fixture nova, dado real
- **Fora do escopo:** código de produção; mexer em `tests/ai` ou `tests/review`
- **Decisões relacionadas:** D4b, perguntas 1 e 2 (plan.md)
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification/test_classification_transitory.py -q` mostra só falhas esperadas

## [ ] T2 · A IA não recebe a transitória configurada e a resposta é validada pela lista filtrada
- **Critérios da ficha:** c1, c2
- **Regra de negócio (em linguagem simples):** antes de chamar a IA, a camada monta a lista de contas que ela pode escolher, sem a conta transitória do cliente. A mesma lista serve para conferir a resposta: se a IA devolver a transitória, não é uma resposta válida e a linha fica sem conta (`nenhuma`), para o contador revisar.
- **Critérios de aceite:**
  - [ ] Com `transitory_code="9999"`, o pedido à IA não traz a `9999`
  - [ ] Resposta `9999` → `nenhuma`, confiança baixa, `missing_rule_kind` preservado
  - [ ] Lista vazia depois do filtro → nada enviado, `sent_to_ai` fica 0
  - [ ] Sem `transitory_code` e sem conta de nome transitório, o comportamento é o de hoje (testes atuais verdes)
  - [ ] `context.candidates` não é alterado; logger continua `lastro.classification.service`
- **Exemplos:** c1 e c2 da T1; `transitory_code=None` com as 13 contas do `demo_world` → ver T3 e pergunta 1
- **Arquivos:** `src/lastro/classification/layers/ai.py`
- **Reaproveitar:** `LayerContext.transitory_code`, `CandidateAccount` · **Não criar:** filtro em `ai/provider.py`, campo novo no contexto, aviso na revisão
- **Fora do escopo:** histórico, parecidas, operação (pergunta 3); prompt da IA
- **Decisões relacionadas:** D1, D2, D4 (plan.md)
- **Pronto quando:** `pytest tests/classification/test_classification_transitory.py::test_cla03_c1_ia_nao_recebe_transitoria_configurada -q` e `...::test_cla03_c2_resposta_transitoria_vira_nao_sei -q` passam

## [ ] T3 · Reserva pelo nome quando o cliente não configurou a transitória
- **Critérios da ficha:** c3
- **Regra de negócio (em linguagem simples):** se o cliente ainda não escolheu a conta transitória, mas o plano tem uma conta cujo nome é claramente "transitória", a IA também não a recebe. É uma rede de segurança até o contador configurar (RF-CAD-04). Só vale sem configuração.
- **Critérios de aceite:**
  - [ ] `transitory_code=None` e conta `"CONTA TRANSITORIA"` (ou `"Transitória"`, com acento) → fora do pedido
  - [ ] Comparação pelo nome normalizado (`normalize_pattern`) contendo `TRANSITORI`, sem diferenciar caixa nem acento
  - [ ] Com `transitory_code` configurado, a reserva **não** roda (pergunta 2)
  - [ ] Sem aviso novo no quadro da revisão (`notices == []` continua)
- **Exemplos:** `9998 "CONTA TRANSITORIA"` → removida; `4102 "Aluguel"` → mantida; `9998 "Transitória de ativo"` com `9999` configurada → mantida
- **Arquivos:** `src/lastro/classification/layers/ai.py`
- **Reaproveitar:** `normalize_pattern` de `classification/rules.py` · **Não criar:** import de `lastro.ai.anonymization.fold` (fronteira, D3), helper compartilhado
- **Fora do escopo:** `ai/provider.py` (o filtro de resposta fica como está)
- **Decisões relacionadas:** D3 e pergunta 2 (plan.md)
- **Pronto quando:** `pytest tests/classification/test_classification_transitory.py::test_cla03_c3_reserva_pelo_nome -q` passa

## [ ] T4 · Documentar no módulo
- **Critérios da ficha:** c1 a c3 (documentação)
- **Regra de negócio (em linguagem simples):** quem ler `docs/modulos/classification.md` deve saber que a IA não vê a transitória, de que modo, e que a reserva por nome só vale sem configuração.
- **Critérios de aceite:**
  - [ ] Parágrafo curto na seção "Camadas": filtro por `transitory_code`, reserva pelo nome, resposta validada pela lista filtrada, sem aviso na revisão
  - [ ] Português do Brasil; sem dado real
- **Arquivos:** `docs/modulos/classification.md`
- **Fora do escopo:** `ARCHITECTURE.md`, `DECISIONS.md` (D-L já registrada)
- **Pronto quando:** `git diff -- docs/modulos/classification.md` mostra só esse parágrafo

## [ ] T5 · Verificação final
- **Critérios da ficha:** c4
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `pytest tests/classification -q`, `pytest tests/review -q` e `pytest tests/ai -q` verdes
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify CLA-03` grava `passing`
  - [ ] `progress/CLA-03.md` atualizado
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify CLA-03` terminam com código 0
