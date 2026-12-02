# WEB-05 · TELA DA REVISÃO: contexto para implementação

**Dono:** arthurlleite · **Janela:** Qui 07h–11h · **Módulo da ficha:** `web` (toca também `tests/web/` e `docs/design/microcopy.md`) · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

A tela em que o contador revisa o mês. Ela liga o `ReviewBoard` da WEB-02 às rotas da REV-01 e ao "Classificar de novo" da INT-01. O contador:
- filtra por origem;
- aceita várias de uma vez;
- troca a conta de uma linha, escolhendo só entre as analíticas;
- deixa linhas pendentes.

Se esta tela não ficar pronta, o plano B é a REV-01 pelo `/docs`, sem perder a demo.

## 1. Onde entra na demo

São os minutos finais: "a regra e o histórico resolvem antes da IA, e cada revisão ensina o próximo extrato". O contador aceita as 13 por regra, troca a `PAGTO ALUGUEL`, deixa os PIX de contraparte pendentes e, depois do segundo extrato, mostra a linha vinda do histórico.

## 2. Dependências

- **`depende_de` (`passing`):** WEB-01.
- **WIP:** a LEI-01 (sua) precisa estar mergeada.
- **Empilhada sobre:**
  - WEB-02: `ReviewBoard`, `AccountPicker`, `SourceBadge`, `formatMoney`, `problem.ts`, página do cliente;
  - REV-01: rotas do quadro e das ações (no schema);
  - INT-01: `POST .../statements/{id}/classify`.
- **Começar antes da REV-01:** o contrato da tela está no `docs/contexto/REV-01.md` §4.3. Escreva os testes com a API falsa nessa forma e gere os tipos a partir da branch da REV-01 (`git merge origin/feat/REV-01-...` e `pnpm run gerar:api`). **Não versione** o schema gerado de uma branch que não é a sua base final: regenere depois do merge da REV-01.
- **Corte:** se a REV-01 não estiver mergeada até Qui 10h, a WEB-05 não entra na demo (README, seção 2).

## 3. O que já existe

| Onde | O que importa |
|---|---|
| WEB-02: `web/src/components/ReviewBoard.tsx`, `AccountPicker.tsx`, `SourceBadge.tsx` | Componentes só com props; a forma dos grupos é a da REV-01 |
| WEB-02: `/contador/clientes/$clientId` | A página do cliente; acrescente o botão "Revisar o mês", que leva à rota nova |
| REV-01 | `GET /clients/{id}/review?period=MM/AAAA` → `{period, statements, groups: {ready, client_confirmed, pending}, accounts, reviewed_count, total_count, notices}`; `POST /clients/{id}/transactions/{tid}/review {action, account_code?}`; `POST /clients/{id}/review/accept {transaction_ids}` |
| INT-01 | `POST /clients/{id}/statements/{statement_id}/classify` → `{regra, historico, ia, nenhuma}` |
| `web/tests/home.test.tsx` | Teste com `fetch` falso e `RouterProvider` |
| `tests/web/test_web_foundation.py::_run_component_tests` | Copie para o seu arquivo pytest |

## 4. O que criar

- **Rota `/contador/clientes/$clientId/revisao/$period`**, com `$period` no formato `2026-10` (barra não cabe no caminho). Converta para `10/2026` ao chamar a API.
- **`pages/accountant/ReviewPage.tsx`:**
  - carrega o quadro e renderiza o `ReviewBoard`;
  - **cabeçalho por extrato:** "Conta movimento: 30 movimentações · saldo final segundo o banco R$ -10.000,33" (`formatMoney`; "não informado" quando nulo), "IA ligada"/"IA desligada", situação da classificação e o botão "Classificar de novo";
  - **avisos:** a lista `notices`, como veio;
  - **filtro por origem** dentro de Prontas (regra, histórico, IA);
  - **"Aceitar selecionadas":** um `POST .../review/accept` com os ids selecionados **visíveis** (RF-REV-02: afeta só o grupo visível);
  - **por linha:** "Trocar conta" abre o `AccountPicker` com o `accounts` do quadro (só analíticas) e manda `{action: "trocar", account_code}`; "Aceitar" manda `{action: "aceitar"}`; "Deixar pendente" manda `{action: "pendente"}`;
  - **depois de cada ação:** recarregar o quadro.
- **"Classificar de novo":** `POST .../classify` → "Classificação refeita: 16 pela IA, 0 sem sugestão." (com os números da resposta) e recarrega.
- **D-G:** nenhuma frase do tipo "saldo confere" ou "extrato conferido". O saldo é "segundo o banco".
- **Textos:** em `web/src/copy/accountant.json` e no `docs/design/microcopy.md`.

## 5. Critérios → testes

Vitest: `web/tests/web05_revisao.test.tsx`, com `describe` "c1 ..." a "c5 ...". O `fetch` falso devolve um quadro montado como o da REV-01 (13 prontas de origem regra, 17 pendentes, `accounts` com 13 analíticas) e grava método, caminho e corpo das chamadas. Pytest: `tests/web/test_web05_tela_da_revisao.py`, um teste por critério.

## 6. Passo a passo

1. Com a LEI-01 mergeada: `hx feature start WEB-05`; empilhe WEB-02, e REV-01 se ainda não estiver na `developer`; `/planejar WEB-05`.
2. **T1:** testes com a API falsa (commit só de testes).
3. **T2:** rota e quadro (c1).
4. **T3:** aceitar selecionadas, trocar e pendente (c2, c3).
5. **T4:** classificar de novo e erros (c4, c5).
6. **T5:** `pnpm run gerar:api` **depois do merge da REV-01 e da INT-01**, `microcopy.md`, `pnpm run lint test build`, `hx verify`, `hx feature verify WEB-05`, PR.

## 7. Armadilhas

- **Seleção e filtro:** "Aceitar selecionadas" manda só os ids selecionados que estão visíveis com o filtro atual.
- **`openapi-fetch` em 4xx** devolve `{error}` sem lançar; a rede lança.
- **Não escreva tipo da API à mão.** Até o merge da REV-01, gere localmente a partir da branch dela.
- **Recarregar depois da ação** evita mostrar estado velho. Não tente atualizar a lista localmente.

## 8. Fora do escopo

Exportação, perguntas ao cliente, desfazer revisão, troca em lote (D-F), edição do plano.

## 9. Pronto quando

- [ ] 5 critérios verdes; testes da WEB-01 e da WEB-02 intactos; `hx verify` verde.
- [ ] Fluxo feito à mão contra a API no ar (depois do `hx demo smoke` verde), registrado no `progress/WEB-05.md`.
