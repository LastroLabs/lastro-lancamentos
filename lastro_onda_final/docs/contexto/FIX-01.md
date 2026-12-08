# FIX-01 · Correções herdadas: contexto para implementação

**Dono:** João · **Janela:** Sáb (itens 1 e 2 até H_PR + 5 h) · **Prioridade:** must · **Módulo da ficha:** `registry` · **Horas:** 3–5 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Correções herdadas.

## 1. Onde entra na demo

Não aparece como passo próprio no roteiro; sustenta os passos de outras fichas.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** — (começa sem esperar ninguém).
- **Sequência do dono (WIP=1):** FIX-01 → WEB-06 → CLA-03 → CAD-10.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- Commits `c16e44c` (código, 4 linhas em `registry/service.py`) e `2a10ae6` (teste `tests/registry/test_registry_reads_for_modules.py`) na branch órfã `origin/feat/CLA-01-…`; o cherry-pick aplica limpo ✔.
- O `docker-compose.yml` não passa `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS` e `LASTRO_ENVIO_MB` ao serviço `api` ✔; o `.env.example` já tem as três (`:26`, `:30`, `:32`) ✔; o campo é `Settings.upload_max_mb` (`core/config.py:52`, `le=20`) ✔.
- `test_web05_classificar_de_novo` e `test_web05_erros_em_portugues` falham às vezes dentro do `hx verify` e passam isolados; numa execução completa da segunda auditoria, passaram ✔.

## 5. Arquivos que esta ficha edita (R11)

`registry/service.py` e `tests/registry/test_registry_reads_for_modules.py` (cherry-pick `c16e44c` e `2a10ae6`); `docker-compose.yml`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| FIX-01 × NUC-06 | `registry/service.py` | Sáb | FIX-01 até H_PR + 5 h; NUC-06 depois |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### FIX-01 — Correções herdadas

- **Módulo:** registry. **Depende de:** —. **Esforço:** 3–5 h (o item 3 é obrigatório sem o PR #150). **Dono:** jvsauma (João). **Janela:** sábado (itens 1 e 2 mergeados até H_PR + 5 h; o item 3 pode ir num segundo PR da mesma ficha depois, `[planejar: o hx aceita? senão a ficha inteira mergeia depois da NUC-06]`).

**Itens (diagnóstico confirmado pela auditoria):**
1. **Correção perdida da CLA-01:** cherry-pick de `2a10ae6` (teste) e `c16e44c` (código) da branch `origin/feat/CLA-01-…`: as leituras `list_ledger_accounts`, `partner_names`, `lock_client` e `get_rule_accounts` tratam `TypeError` e `AttributeError` de entrada inválida.
2. **Variáveis do compose:** `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS` e `LASTRO_ENVIO_MB` no `environment` do serviço `api` (o `.env.example` já tem as três ✔).
3. **Testes instáveis da WEB-05** (`test_web05_classificar_de_novo`, `test_web05_erros_em_portugues`, que falham dentro do `hx verify` e passam isolados): **obrigatório** (o PR #150 ficou para depois da entrega). Investigar a causa (provável disputa entre execuções do Vitest no mesmo `hx verify`) e corrigir sem copiar o #150 inteiro.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Leituras resistem a entrada inválida | O teste de `2a10ae6`, sem edição, verde |
| c2 | Variáveis chegam ao contêiner | `.env` com `LASTRO_ENVIO_MB=1` → no contêiner `api`, `Settings().upload_max_mb` = 1 (`core/config.py:52`) |
| c3 | WEB-05 estável no mesmo processo | `pytest tests/web -q` verde, com os dois testes da WEB-05 no mesmo processo, como no `hx verify` |

**Prova:** `tests/registry/test_registry_reads_for_modules.py`, `tests/harness/test_compose_env.py`. **Evidência no PR (não é critério, R21):** as 20 execuções seguidas dos dois testes da WEB-05. A instabilidade é intermitente (uma execução completa passou na segunda auditoria): uma execução não prova nada.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/FIX-01.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/registry/test_registry_reads_for_modules.py -q`
- **c2:** `pytest tests/harness/test_compose_env.py::test_fix01_c2_variaveis_chegam_conteiner -q`
- **c3:** `pytest tests/web -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Itens 1 e 2 mergeados até H_PR + 5 h: a NUC-06 edita o mesmo `registry/service.py` a partir do Corte A.
- Não copie o PR #150 inteiro; ache a causa (provável disputa entre execuções do Vitest no mesmo processo).
- As 20 execuções seguidas vão como nota no PR, não como critério (o `hx` não aceita).
- `requisitos` está vazio nesta ficha: se o `hx` recusar, preencha com o requisito que o integrador indicar.

## 10. Ponto de corte

Itens 1 e 2: sábado H_PR + 5 h (20h com o default). Item 3: sábado à noite ou domingo; se o `hx` não aceitar um segundo PR da mesma ficha, a ficha inteira mergeia depois da NUC-06.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='jvsauma'; hx feature start FIX-01`.
2. `/planejar FIX-01` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
