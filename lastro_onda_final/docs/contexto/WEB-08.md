# WEB-08 · Tela de exportação: contexto para implementação

**Dono:** Raissa · **Janela:** Seg 08–14h · **Prioridade:** must · **Módulo da ficha:** `web` · **Horas:** 4–6 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Tela de exportação.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 8 | Exporta: vê linhas, entradas e saídas; baixa a planilha | Saída utilizável | EXP-01, WEB-08, EXP-02 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-07.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** WEB-08 testa com API falsa e só fica útil depois da EXP-01;
- **Sequência do dono (WIP=1):** NUC-07 → REV-02 → WEB-08.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `pages/accountant/ExportPage.tsx` vem vazia da NUC-07, com os tipos gerados das rotas finais.
- `formatMoney` e o `AccountPicker` (só analíticas) existem desde a WEB-02 ✔.

## 5. Arquivos que esta ficha edita (R11)

`pages/accountant/ExportPage.tsx`; `pages/accountant/ReviewPage.tsx` (botão "Exportar o mês")

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### WEB-08 — Tela de exportação

- **Módulo:** web. **Requisitos:** RF-EXP-01 a 03, RF-AVI-02. **Depende de:** NUC-07. **Esforço:** 4–6 h. **Dono:** RaissaOliveira19. **Janela:** segunda 08–14h.
- **Acesso:** o cabeçalho da revisão (`ReviewPage.tsx`) ganha o botão "Exportar o mês", que leva à tela; sem ele ninguém chega a ela.
- **Tela** (`/contador/clientes/$clientId/exportacao/$period`): faltas com atalho; conta contábil de cada banco (seletor de analíticas e "Salvar"); "Gerar planilha do mês" (desabilitado com faltas) → resumo **com linhas, linhas na transitória, total de entradas e total de saídas** (RF-EXP-03) e "Baixar"; exportações anteriores.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Faltas | 2 faltas → as mensagens; botão desabilitado |
| c2 | Conta do banco | Escolher "1101" → `PUT …/ledger-account` |
| c3 | Gerar e baixar | Pronto → "30 lançamentos, 4 na transitória · Entradas R$ … · Saídas R$ …" e "Baixar" |
| c4 | Erros | 409 → faltas; rede → mensagem padrão |

**Prova:** `tests/web/test_web_export.py`.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/WEB-08.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/web/test_web_export.py::test_web08_c1_faltas -q`
- **c2:** `pytest tests/web/test_web_export.py::test_web08_c2_conta_banco -q`
- **c3:** `pytest tests/web/test_web_export.py::test_web08_c3_gerar_baixar -q`
- **c4:** `pytest tests/web/test_web_export.py::test_web08_c4_erros -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Trabalhe contra a API falsa no formato da NUC-07; a EXP-01 mergeia até segunda 06h.
- Totais de entradas e saídas sempre por `formatMoney` a partir de centavos.

## 10. Ponto de corte

Segunda 14h (Corte D).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='RaissaOliveira19'; hx feature start WEB-08`.
2. `/planejar WEB-08` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
