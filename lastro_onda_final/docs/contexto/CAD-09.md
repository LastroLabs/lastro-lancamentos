# CAD-09 · Contas das regras e dos sócios, e a resposta reaplicada: contexto para implementação

**Dono:** Guilherme · **Janela:** Seg, até 18h · **Prioridade:** should · **Módulo da ficha:** `registry` · **Horas:** 6–9 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

O contador configura, pela tela, a conta de cada tipo de regra e de cada direção do sócio; com isso, as respostas do cliente que estavam sem conta passam a virar sugestão.

Ficha densa (F1): junta o "reaplicar" da PER-02. Os critérios das partes juntadas foram renumerados em sequência.

## 1. Onde entra na demo

Não aparece como passo próprio no roteiro; sustenta os passos de outras fichas.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06, NUC-07, PER-01, REV-02.
- **Por que PER-01 e REV-02 estão no `depende_de`:** o c7 e o c8 usam `classification.service.set_client_suggestion` e o filtro da reclassificação (PER-01); o c7 espera o grupo "Confirmadas pelo cliente", que `review/service.py::_group` só devolve depois da REV-02.
- **Sequência do dono (WIP=1):** CLA-02 → IA-07 → CAD-09.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `set_rule_account` existe com `commit` dentro e as mensagens de `InvalidRuleAccountError` ✔; `set_partner_account` vem da NUC-06.
- `RuleKind` tem 9 tipos depois da NUC-06; a tela mostra 11 linhas (9 tipos + as duas direções do sócio).
- `questions/reapply.py` vem da NUC-06 como stub que devolve 0, já chamado pelo `statement_flow` ✔.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `questions` | `reapply_answers(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | 4.3, item 6; em `questions/reapply.py`, reexportada pelo `service.py` | CAD-09 (NUC-06: stub que devolve 0) |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| GET | `/clients/{id}/rule-accounts` | `api/rule_account_routes.py` | CAD-09 | responsável | — | 200 `{rules: [...], partner_accounts: {inflow, outflow}}` |
| PUT | `/clients/{id}/rule-accounts/{kind}` | `api/rule_account_routes.py` | CAD-09 | responsável | `{account_code}` | 200 |
| PUT | `/clients/{id}/partner-accounts/{direction}` | `api/rule_account_routes.py` | CAD-09 | responsável | `{account_code}` | 200 |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`api/rule_account_routes.py` (corpo); `pages/accountant/client/RuleAccountsSection.tsx`; `questions/reapply.py`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| PER-01 × REV-02 × CAD-09 | `questions/` | Dom → seg | Arquivos separados: PER-01 em `service.py`/`repository.py`, REV-02 em `cancel.py`, CAD-09 em `reapply.py` (stubs da NUC-06) |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### CAD-09 — Contas das regras e dos sócios, e a resposta reaplicada (junta o "reaplicar" da PER-02)

- **Módulos:** api, web. **Requisitos:** RF-CLA-02a, RF-CLA-02c, RF-CLA-10, RF-MAQ-01, RF-PER-05 (mapeamento do tipo respondido configurável pelo contador). **Depende de:** NUC-06, NUC-07, PER-01, REV-02. **Esforço:** 6–9 h (os serviços de conta já existem: `set_rule_account` ✔ e `set_partner_account` da NUC-06). **Dono:** guin409. **Janela:** segunda, até 18h (merge até 20h). **Prioridade:** should.
- **Objetivo:** o contador configura, pela tela, a conta de cada tipo de regra e de cada direção do sócio; com isso, as respostas do cliente que estavam sem conta passam a virar sugestão.
- **Escopo:** corpo das rotas da seção 7 com P-09 e as mensagens de `InvalidRuleAccountError` ✔; `RuleAccountsSection` com uma linha por tipo (nomes simples: "Tarifas bancárias", "Impostos (DARF, DAS, GPS, FGTS)", "IOF", "Aplicações e resgates", "Vendas na maquininha de cartão", "Transferências entre contas da empresa", "Vendas e recebimentos de clientes", "Despesas gerais (resposta do cliente)", "Empréstimos e financiamentos", "Entrada de dinheiro do sócio", "Retirada do sócio"), seletor só de analíticas, "Não indicada" quando vazio; regra cujo código saiu do plano atual → "Não indicada (a conta <código> saiu do plano)" `[planejar]`; sem plano → aviso e seletores desabilitados.
- **Reaplicar** (`questions/reapply.py::reapply_answers`, stub da NUC-06, que já a chama no `statement_flow` depois da `create_questions`): para cada linha de pergunta respondida, sem revisão e sem sugestão `cliente`, se o tipo respondido agora tem conta analítica do plano atual → `set_client_suggestion`. "Não sei" nunca é reaplicado. Ao salvar uma conta, a tela diz: "Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão."

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Ler | EMP-1 com tarifa `4101` → 9 tipos, tarifa com `4101` e nome; sócios nulos |
| c2 | Gravar regra | `PUT …/rule-accounts/maquininha` `{1104}` → 200; `get_rule_accounts` com `maquininha` |
| c3 | Gravar sócio | `PUT …/partner-accounts/saida` `{4104}` → 200 |
| c4 | Só analítica | `41` → 422 de grupo; `7777` → 422 de conta ausente |
| c5 | P-09 | `contador_b` → 404; `chefe_1` não atribuído → 403; sem sessão → 401 |
| c6 | Tela | 11 linhas; escolher "1104" na maquininha → `PUT`; sem plano → aviso |
| c7 | Reaplicar | Resposta `despesa` sem conta; o contador configura `despesa` → `4102`; `POST …/classify` → as linhas com `4102`/`cliente`, em "Confirmadas pelo cliente" |
| c8 | "Não sei" não reaplica | Resposta `nao_sei` → continua `nenhuma` depois do `classify` |
| c9 | Revisada fica de fora | Linha aceita pelo contador antes da configuração → não muda |

**Prova:** `tests/registry/test_registry_rule_routes.py` (c1 a c5), `tests/web/test_web_rule_accounts.py` (c6), `tests/questions/test_questions_reapply.py` (c7 a c9).

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/CAD-09.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/registry/test_registry_rule_routes.py::test_cad09_c1_ler -q`
- **c2:** `pytest tests/registry/test_registry_rule_routes.py::test_cad09_c2_gravar_regra -q`
- **c3:** `pytest tests/registry/test_registry_rule_routes.py::test_cad09_c3_gravar_socio -q`
- **c4:** `pytest tests/registry/test_registry_rule_routes.py::test_cad09_c4_so_analitica -q`
- **c5:** `pytest tests/registry/test_registry_rule_routes.py::test_cad09_c5_p_09 -q`
- **c6:** `pytest tests/web/test_web_rule_accounts.py::test_cad09_c6_tela -q`
- **c7:** `pytest tests/questions/test_questions_reapply.py::test_cad09_c7_reaplicar -q`
- **c8:** `pytest tests/questions/test_questions_reapply.py::test_cad09_c8_nao_sei_nao_reaplica -q`
- **c9:** `pytest tests/questions/test_questions_reapply.py::test_cad09_c9_revisada_fica_fora -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- `conta_regra_cliente.conta_codigo` não é remapeado num plano novo: mostre "Não indicada (a conta <código> saiu do plano)".
- "Não sei" nunca é reaplicado; linha revisada pelo contador nunca muda.
- Merge só depois da PER-01 (a `reapply_answers` lê o que a PER-01 grava).
- Não edite `questions/service.py`; só `reapply.py`.

## 10. Ponto de corte

Segunda 18h; merge até 20h. Se cair, as contas são configuradas pelo `hx demo setup` e por comando.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='guin409'; hx feature start CAD-09`.
2. `/planejar CAD-09` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
