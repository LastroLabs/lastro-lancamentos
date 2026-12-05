# HAR-07 · Material da demo final: contexto para implementação

**Dono:** Thomaz · **Janela:** Seg 08–14h · **Prioridade:** must · **Módulo da ficha:** `harness` · **Horas:** 5–7 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Material da demo final.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 0 | `hx demo setup`: cadastro, plano, conta Santander, regras, contas de sócio, transitória, conta contábil de cada banco. A tela de regras e sócios (CAD-09, CAD-10) só **se entrarem**; sem elas, `hx demo setup` e `registry/rule_accounts.py --socio` fazem a configuração | Configuração | HAR-07 |

**Versão da demo sem as `should`** (plano, seção 13): Se ENV-06, CLA-04, CAD-09 e CAD-10 não entrarem, o roteiro são os **passos 2 a 8** da seção 1: link, recusa do PDF de outro banco, os dois PDFs, classificação (regras, histórico, parecidas, IA), perguntas, revisão e exportação. A carteira não mostra situação, e a configuração é feita antes, pelo `hx demo setup` e por `registry/rule_accounts.py --socio`.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** colocar todas travaria o start): HAR-07 precisa de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 mergeadas antes do merge dela (não do start;
- **Sequência do dono (WIP=1):** LEI-02 → EXP-01 → HAR-07 → ENV-06.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `tools/demo.py:67` tem a lista própria `_ORIGENS` (regra, histórico, IA), usada pelo `hx demo score` ✔.
- O `hx demo pdf` já existe (HAR-06) e grava o PDF da recusa ✔; `tests/harness/test_demo_tools.py:334` depende dele.
- `tools/fixtures_sinteticas.py` sorteia o cadastro em sequência: acrescentar uma conta muda os números de todos os clientes seguintes ✔.
- Os sócios sintéticos "SOCIO TESTE 01/02" ficam iguais depois da normalização ✔.

## 5. Arquivos que esta ficha edita (R11)

`tools/demo.py` (`_ORIGENS`, `hx demo pdf`, `hx demo setup`), `docs/demo/roteiro_final.md`; **R16**, só se mudar o PDF da recusa: `tests/harness/test_demo_tools.py:334`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| NUC-06 × HAR-07 | `statement_flow._SOURCES` × `tools/demo._ORIGENS` | Sáb / seg | Arquivos diferentes; a HAR-07 atualiza `_ORIGENS` |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### HAR-07 — Material da demo final

- **Módulo:** harness. **Requisitos:** BD-07. **Depende de** (hx): NUC-05; **no merge:** LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 (as que tiverem sido cortadas ficam de fora). **Esforço:** 5–7 h. **Dono:** marrathomaz. **Janela:** segunda 08–14h (6 h, cabe nas 5–7 h; o ensaio 1 é às 14h).
- **Pode começar no domingo** (decidido em 05/12): com o PR da EXP-01 já aberto, adiantar o que não depende de ninguém: a conta 033 no `hx demo setup`, o `_ORIGENS`, o esqueleto do `docs/demo/roteiro_final.md` e o `hx demo pdf` com o PDF da recusa. O `hx feature start HAR-07` só exige a NUC-05 `passing`; valem o plano aprovado e o commit de testes antes do código.

**Passo a passo:**
1. **Conta 033 fora do sorteio:** criada só pelo `hx demo setup` (nunca em `tools/fixtures_sinteticas.py`, que muda os números de EMP-2 e EMP-9 se ganhar uma conta).
2. `hx demo pdf` (já existe, da HAR-06, e grava o PDF da recusa; **manter esse arquivo** e acrescentar): PDFs sintéticos do Inter (conta 077 do EMP-1) e do Santander (conta 033) de 11/2026, e um PDF de outro banco para a recusa. **Os PDFs e OFX sintéticos da demo declaram o mês inteiro** (01/11 a 30/11): sem isso a ENV-06 mostraria "extrato parcial"; conteúdo cobre cada camada (tarifa, DARF, aplicação, maquininha, sócio, transferência própria, PIX de terceiro, um histórico do mês anterior, uma parecida, perguntas). Os geradores gravam também o **gabarito** dos PDFs de 11/2026 (os dois bancos num arquivo, com `data`, `valor_centavos`, `descricao` igual à que o leitor produz e `conta_correta`): o `hx demo score` atual só compara com o gabarito do OFX de 10/2026 e ignora o resto. O roteiro usa `hx demo score --gabarito <arquivo> --competencia 11/2026`.
3. `hx demo setup`: regras novas, contas de sócio (comando `--socio`, NUC-06), transitória, conta contábil dos bancos; **inclusive `despesa` e `receita` no EMP-1** (D28) (decidido em 05/12). Para existirem histórico e parecidas, o setup também **envia o OFX de 10/2026, classifica e aceita** (ou troca) as linhas que ensinam o histórico: sem revisão do mês anterior essas duas origens nunca aparecem. A conta de regra é **por cliente** (`conta_regra_cliente`, único por `cliente_id` e `tipo`), não por conta bancária: vale para as três contas do EMP-1. Com `despesa`, a pergunta de débito respondida vira "Confirmadas pelo cliente" com ou sem a CLA-04. Com `receita`, o PIX de terceiro sai pela regra por operação (CLA-04); sem a CLA-04, as perguntas de crédito aparecem e, respondidas, viram "Confirmadas pelo cliente". O placar do gabarito do OFX de 10/2026 deixa de ser a referência da demo (vale o gabarito dos PDFs de 11/2026, passo 2).
4. `hx demo score` conta `parecidas` e `cliente`: acrescentar as duas a `_ORIGENS` em `tools/demo.py:67` (lista própria do harness, não é o `_SOURCES` do `statement_flow`).
5. `docs/demo/roteiro_final.md` com os números **gerados pelo `hx demo score`**, nunca escritos à mão. O roteiro mostra uma pergunta de débito respondida com "Pagamento de fornecedor ou despesa da empresa" aparecendo em "Confirmadas pelo cliente". Depois do merge da CLA-04 (segunda à tarde), o integrador regenera o roteiro (commit só de docs); se a CLA-04 for cortada, o roteiro diz "sem sócio, transferência e maquininha". O roteiro é montado pelas camadas e fichas presentes: sem ENV-06, pula os passos 1 e 9 da banca; sem CAD-09 e CAD-10, não mostra a tela de regras e sócios.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Ambiente completo | Banco zerado → EMP-1 com 3 contas, plano, regras, contas de sócio, transitória, conta contábil; segunda execução → "O ambiente já está pronto. Nada foi alterado." |
| c2 | Fixtures intactas | `hx fixtures build` → mesmos números de EMP-1, EMP-2 e EMP-9 de antes |
| c3 | PDFs determinísticos e limpos | Duas vezes → idênticos; o período declarado cobre o mês (01/11 a 30/11); `hx check-clean` → 0 |
| c4 | Cada camada presente aparece | Fluxo com os PDFs da demo, IA falsa e as regras `despesa` e `receita` que o setup configura no EMP-1 → cada origem das camadas já mergeadas aparece ao menos uma vez no `hx demo score` (o teste descobre as camadas presentes; não compara com números escritos); com a PER-01 presente, uma pergunta de débito respondida com `despesa` faz aparecer a origem `cliente` |
| c5 | A recusa continua | O `hx demo pdf` ainda grava o PDF da recusa da HAR-06; `tests/harness/test_demo_tools.py:334` verde |

**Prova:** `tests/harness/test_demo_final.py`.

## 7. Testes de outras fichas a atualizar (R16)

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `tests/harness/test_demo_tools.py:334` e c5 da HAR-06 | o `hx demo pdf` grava o PDF da recusa | HAR-07, **só se** mudar esse arquivo (o plano manda manter) |

Atualize-os **no seu commit de testes**, listados no `plan.md` com o motivo.

## 8. Critérios → testes

Comandos de `features/HAR-07.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/harness/test_demo_final.py::test_har07_c1_ambiente_completo -q`
- **c2:** `pytest tests/harness/test_demo_final.py::test_har07_c2_fixtures_intactas -q`
- **c3:** `pytest tests/harness/test_demo_final.py::test_har07_c3_pdfs_deterministicos_limpos -q`
- **c4:** `pytest tests/harness/test_demo_final.py::test_har07_c4_cada_camada_presente_aparece -q`
- **c5:** `pytest tests/harness/test_demo_final.py::test_har07_c5_recusa_continua -q`
- **c5:** `pytest tests/harness/test_demo_tools.py -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- Conta 033 **só** no `hx demo setup`, nunca nas fixtures.
- Mantenha o PDF da recusa da HAR-06; acrescente os novos.
- O roteiro é **gerado** pelo `hx demo score`, nunca escrito à mão; o c4 descobre as camadas presentes.
- D28 (decidido em 05/12): o setup configura `despesa` e `receita` no EMP-1. A regra é por cliente, não por conta bancária. O placar do OFX de 10/2026 não é a referência da demo.
- Merge só depois de LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 (as que não forem cortadas).

## 10. Ponto de corte

Segunda 14h (Corte D, ensaio 1). Se atrasar, a demo é montada à mão pelo `/docs`. Pode começar no domingo à noite, com o PR da EXP-01 aberto (seção 6).

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='marrathomaz'; hx feature start HAR-07`.
2. `/planejar HAR-07` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
