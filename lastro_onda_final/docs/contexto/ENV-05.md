# ENV-05 · Aviso de período e avisos ao cliente: contexto para implementação

**Dono:** Júlia · **Janela:** Sáb H_PR → H_PR + 4 h · **Prioridade:** must · **Módulo da ficha:** `uploads` · **Horas:** 3–4 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Aviso de período e avisos ao cliente.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 4 | Envia o PDF sintético do Santander e o do Inter | Leitura de PDF por código, com integridade; aviso de período incompleto | LEI-02, LEI-03, ENV-05 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** — (começa sem esperar ninguém).
- **Sequência do dono (WIP=1):** ENV-05 → LEI-03 → CLA-04 → (EXP-02).

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- Movimentação fora da competência recusa o arquivo (`WRONG_PERIOD`) ✔.
- `ReceivedStatement.warnings` existe (banco ausente; FITIDs já recebidos) ✔, mas `StatementResponse` (pública) não traz `warnings` ✔.
- `tests/uploads/test_uploads_public_link.py:193` e `tests/uploads/test_uploads_receive.py:192` fixam "…Exporte o mês certo." ✔ (R16).

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `uploads` | `StatementResponse` (pública) | + `warnings: list[str]` | ENV-05 |

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| POST | `/publico/{code}/statements` | `api/public_routes.py` | ENV-05 | link válido | igual | 201 + `warnings` |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`uploads/{service,contracts}.py` (bloco do período); `api/public_routes.py` (`warnings` na resposta); `docs/api/openapi.json` e `web/src/api/schema.d.ts` (regerados); **R16:** `tests/uploads/test_uploads_public_link.py:193`, `tests/uploads/test_uploads_receive.py:192`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| NUC-05 × ENV-05 | `uploads/service.py` | Sáb | Quem mergear depois faz rebase (uma linha de import contra o bloco do período) |
| ENV-05 × NUC-07 | `api/public_routes.py` (trechos diferentes) | Sáb | Quem mergear depois faz o rebase (sem `depende_de`) |
| NUC-05 × ENV-05 | `tests/uploads/test_uploads_public_link.py` (`:96` e `:193`) | Sáb | Trechos diferentes; o git junta |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### ENV-05 — Aviso de período e avisos ao cliente

- **Módulo:** uploads. **Requisitos:** RF-AVI-01, RF-AVI-02, RF-ENV-03 ("parcial", D-S). **Depende de:** —. **Esforço:** 3–4 h. **Dono:** camposs04 (Júlia). **Janela:** sábado H_PR → H_PR + 4 h.

**Regras:**
1. **Período declarado** = `start_date` e `end_date` do arquivo.
2. **Movimentação fora do mês:** continua recusando (`WRONG_PERIOD`); a mensagem passa a dizer o período exato: "Este extrato tem movimentações de 12/2026, mas o envio é para 11/2026. Exporte de 01/11/2026 a 30/11/2026." (descartada a alternativa de ignorar as linhas de fora: o PDF não tem FITID e elas sumiriam sem rastro).
3. **Cobertura incompleta:** período declarado começa depois do dia 1 ou termina antes do último dia → aceita com o aviso "O extrato vai de 05/11/2026 a 30/11/2026. Se houve movimentação de 01/11 a 04/11, envie também esse período." Sem período declarado, não avisa.
4. Os avisos vão em `ReceivedStatement.warnings` e em `StatementResponse.warnings` (campo novo, R16 da resposta pública).
5. **R16:** atualizar `tests/uploads/test_uploads_public_link.py:193` e `tests/uploads/test_uploads_receive.py:192`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Mês inteiro, sem aviso novo | `EMP-1-01.ofx` em 10/2026 → recebido, sem aviso de cobertura |
| c2 | Início depois do dia 1 | `DTSTART` 20261005 → aviso "O extrato vai de 05/10/2026 a 31/10/2026. Se houve movimentação de 01/10 a 04/10, envie também esse período." |
| c3 | Fim antes do último dia | `DTEND` 20261020 → aviso "… de 01/10/2026 a 20/10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período." |
| c4 | Fora do mês, recusa com o período certo | Linha de 01/11 num envio de 10/2026 → `wrong_period`, "… Exporte de 01/10/2026 a 31/10/2026." |
| c5 | O cliente recebe os avisos | `POST /publico/{code}/statements` com o OFX de c2 → 201 com `warnings` contendo o aviso; OFX sem `BANKID` → `warnings` com o aviso de banco ausente que já existe |

**Prova:** `tests/uploads/test_uploads_period_warning.py`.

## 7. Testes de outras fichas a atualizar (R16)

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `tests/uploads/test_uploads_public_link.py:193`, `tests/uploads/test_uploads_receive.py:192` | "…Exporte o mês certo." | ENV-05 |
| `tests/uploads/test_uploads_public_link.py:68-72` (`test_env02_envio_pelo_link_recebido`) | corpo exato da resposta, sem `warnings` | ENV-05 |

Atualize-os **no seu commit de testes**, listados no `plan.md` com o motivo.

## 8. Critérios → testes

Comandos de `features/ENV-05.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c1_mes_inteiro_sem_aviso_novo -q`
- **c2:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c2_inicio_depois_dia_1 -q`
- **c3:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c3_fim_antes_ultimo_dia -q`
- **c4:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c4_fora_mes_recusa_periodo_certo -q`
- **c5:** `pytest tests/uploads/test_uploads_period_warning.py::test_env05_c5_cliente_recebe_avisos -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A NUC-05 mexe em `uploads/service.py` (troca para `read_statement`) e em `test_uploads_public_link.py:96` no mesmo dia: trechos diferentes; quem mergear depois faz o rebase.
- Sem período declarado no arquivo, não avisa.
- Não ignore linhas de fora do mês: o PDF não tem FITID e elas sumiriam sem rastro.

## 10. Ponto de corte

Sábado H_PR + 4 h (19h com o default).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='camposs04'; hx feature start ENV-05`.
2. `/planejar ENV-05` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
