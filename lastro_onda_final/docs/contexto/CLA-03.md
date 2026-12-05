# CLA-03 · Transitória de verdade: contexto para implementação

**Dono:** João · **Janela:** Dom 12h → seg 06h · **Prioridade:** must · **Módulo da ficha:** `classification` · **Horas:** 2–4 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Transitória de verdade.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 5 | Classificação: regras, sócio, transferência, histórico, parecidas, IA (sócio, transferência e maquininha **se a CLA-04 entrar**) | Cascata; a IA só vê texto anonimizado e nunca a transitória | CLA-02, CLA-03, CLA-04, IA-07 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-06.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start;
- **Sequência do dono (WIP=1):** FIX-01 → WEB-06 → CLA-03 → CAD-10.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `ai/provider.py` (`_TRANSITORY_MARK`) só **anula a resposta** que cai numa conta de nome "transitória"; a conta **é enviada** à IA hoje (`classification/service.py` monta as candidatas sem filtro).
- O `demo_world` dos testes não configura a transitória ✔; `LayerContext.transitory_code` vem da NUC-06.
- `test_review_transactions.py:140` exige `notices == []` ✔.

## 5. Arquivos que esta ficha edita (R11)

`classification/layers/ai.py`, `ai/provider.py`

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### CLA-03 — Transitória de verdade

- **Módulos:** classification (`layers/ai.py`), ai (`provider.py`). **Requisitos:** RF-CLA-06. **Depende de:** NUC-06. **Esforço:** 2–4 h. **Dono:** jvsauma. **Janela:** domingo 12h → segunda 06h.

**Passo a passo:** a camada `ai` tira `ctx.transitory_code` das candidatas enviadas; resposta igual ao código da transitória → `None`; quando o cliente **não** tem transitória configurada, a camada `ai` tira das candidatas as contas cujo nome normalizado contém "TRANSITORI" (reserva). `ai/provider.py` **não muda**: o filtro de resposta continua. **Sem aviso no quadro da revisão** (o aviso de transitória ausente fica na prontidão da EXP-01; o teste da REV-01 exige `notices == []`).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | A IA não recebe a transitória configurada | Transitória `9999` "Valores a classificar" → a IA falsa recebe as contas sem `9999` |
| c2 | Resposta com a transitória vira "não sei" | IA falsa responde `9999` → `nenhuma` |
| c3 | Reserva pelo nome | Sem `conta_transitoria_id` e conta "CONTA TRANSITORIA" → não enviada |
| c4 | Testes atuais | `tests/classification`, `tests/review` e `tests/ai` verdes sem edição |

**Prova:** `tests/classification/test_classification_transitory.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/CLA-03.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/classification/test_classification_transitory.py::test_cla03_c1_ia_nao_recebe_transitoria_configurada -q`
- **c2:** `pytest tests/classification/test_classification_transitory.py::test_cla03_c2_resposta_transitoria_vira_nao_sei -q`
- **c3:** `pytest tests/classification/test_classification_transitory.py::test_cla03_c3_reserva_pelo_nome -q`
- **c4:** `pytest tests/classification -q`
- **c4:** `pytest tests/review -q`
- **c4:** `pytest tests/ai -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A reserva pelo nome é na camada `ai.py`, sobre as **candidatas**; o filtro de resposta do `ai/provider.py` não muda.
- **Sem aviso** no quadro da revisão; o aviso de transitória ausente é da prontidão da EXP-01.

## 10. Ponto de corte

Segunda 06h (Corte C).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='jvsauma'; hx feature start CLA-03`.
2. `/planejar CLA-03` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
