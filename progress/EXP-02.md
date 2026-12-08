# EXP-02 · Layout final do Domínio: CSV

- Responsável: caio-nascime · Branch: `feat/EXP-02-layout-final-do-dominio-csv` · Início: 07/12/2026
- Ficha: `features/EXP-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Trocar o arquivo padrão da exportação para o CSV do leiaute 214 do Domínio (`;`, sem título, 6 colunas, conta pelo reduzido, histórico vazio, complemento em maiúsculo), sem migração e sem mudança de tela.

## Próxima ação
Acompanhar a issue de contrato #217 (v1 da #192; donos da WEB-08, ENV-06 e HAR-07 marcados) e pedir nova revisão do PR #211. Depois do merge: mandar `teste_importacao_dominio.csv` (sintético) à contadora para confirmar E7 e E8.

## Bloqueios e perguntas
- Aval escrito de outra pessoa do time no PR #211 para a exceção E10 e para a ficha nova (c2 e c3), porque quem autorizou é o autor do PR.
- Aprovação R16 de @marrathomaz (dona da EXP-01) ou do integrador para os testes alterados de `tests/export/test_export_spreadsheet.py`.
- `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida: só o dev pode rodar (é a lista de nomes reais).

## Feito
- 07/12 · S1 · ficha `features/EXP-02.json` e este progress criados à mão na branch (exceção E10); contexto `lastro_onda_final/docs/contexto/EXP-02.md` no lugar da versão de reserva.
- 07/12 · S1 · Avaliação do pacote (fora do repo, `AVALIACAO_EXP02.md`): **APROVADO COM AJUSTES**, sem bloqueante. `apply --check` limpo sobre `f1f21fa`; nada mudou na `developer` nos caminhos da exportação.
- 07/12 · S1 · Ajuste A1: `render_csv` com `quotechar=None`. Sem ele, uma descrição com aspas (`"`) levanta `csv.Error: need to escape` e a exportação responde 500. Teste de regressão `test_exp02_csv_aspas_na_descricao_nao_quebram` (fora dos critérios da ficha).
- 07/12 · S1 · Ajuste A3: `tests/export/test_export_dominio_layout.py` importava `from tests.export.test_export_spreadsheet`; `tests/` não é pacote e a coleta falhava (`ModuleNotFoundError: No module named 'tests'`), inclusive no `hx feature verify`. Passou a `from test_export_spreadsheet import ...`, o padrão de `tests/access` (`from test_login import ...`).
- 07/12 · S1 · Ajuste A2: `docs/modulos/export.md` atualizado para o CSV (antes dizia `.xlsx`, `PROVISORIO` e D23).
- 07/12 · S1 · R16 (testes da EXP-01, dona `marrathomaz`, em `tests/export/test_export_spreadsheet.py`): auxiliares (`EXPECTED_COLUMNS`, `CSV_ENCODING`, `_load_rows`, `_money`, nome `.csv`); `test_exp01_c1_mes_pronto_gera_planilha` (sem título, 6 colunas, histórico vazio, maiúsculo, `44,17`); `test_exp01_c2_entrada_inverte` (lê o CSV); `test_exp01_c3_codigo_reduzido` (mantém `0000045`; o fallback para a classificação sai e vira o c3 da EXP-02); `test_exp01_c6_valor_sem_float` (`486,26` e duas casas no CSV); `test_exp01_c7_layout_fora_codigo` (troca de colunas no CSV); `test_exp01_c8_baixar` (`.csv` e `text/csv; charset=windows-1252`). c4, c5, c9, c10 e o da transitória não mudam.
- 07/12 · S2 · Revisão da Júlia no PR #211 (8/12, pedir ajustes), conferida ponto a ponto e coerente. Aplicado: mensagem da falta de reduzido com a correção ("Carregue de novo o plano de contas com o código reduzido dessa conta.", RF-AVI-02), na ficha (c3), no teste e no código; `check_readiness(..., *, layout_path=None)` com teste `test_exp02_prontidao_le_o_mesmo_layout_da_geracao`; `status: LEIAUTE_214_A_CONFIRMAR_NA_IMPORTACAO`; docstring do `spreadsheet.py`; `docs/modulos/export.md`; E6 e E10 da §19; exemplos c3, c6 e c8 de `features/EXP-01.json` (só texto); este fim de sessão marcado.

- 07/12 · S2 · Issue `contrato:` #217 aberta (download `.csv`, `reduced_only`, falta nova na prontidão, `layout_path`) e ligada ao corpo do PR #211.

## Rodei
- 07/12 · S1 · `hx state` → EXP-02 in_progress caio-nascime should · `hx check-clean` → 0 achados · `pytest tests/harness -q` (contêiner) → 225 passed
- 07/12 · S1 · `git apply --check exp02_csv_dominio.diff` sobre `origin/developer` (`f1f21fa`) → limpo
- 07/12 · S1 · `ruff check .` (contêiner) → All checks passed
- 07/12 · S1 · `pytest tests/export -q` → 15 passed (11 EXP-01 + 3 critérios + 1 regressão das aspas)
- 07/12 · S1 · `pytest tests/web/test_web_foundation.py -q` → 5 passed
- 07/12 · S1 · `pnpm exec tsc --noEmit -p .` → sem erro · `pnpm run test` → 224 passed (2ª e 3ª rodadas)
- 07/12 · S1 · `pnpm run gerar:api` → só a entrada `text/csv` em `openapi.json` e `schema.d.ts` (idênticos ao pacote)
- 07/12 · S1 · `hx verify` (2ª rodada) → ruff OK, pytest OK, RESULTADO: OK
- 07/12 · S1 · `hx feature verify EXP-02` → c1, c2, c3 OK; ficha gravada pelo `hx` no commit `d493069`
- 07/12 · S2 · Prova vermelha (código ainda antigo): c3 e o teste do `layout_path` → 2 failed (mensagem antiga; `TypeError: check_readiness() got an unexpected keyword argument 'layout_path'`)
- 07/12 · S2 · Depois do código: `ruff check .` → limpo · `pytest tests/export -q` → 16 passed

- 07/12 · S2 · `hx verify` (2ª rodada da revisão) → ruff OK, pytest OK, RESULTADO: OK · `hx feature verify EXP-02` → c1, c2, c3 OK (evidência no commit `d097ae5`)

## Falhou
- 07/12 · S1 · `hx verify` (1ª rodada) → 942 passed, 1 failed: `test_web01_cliente_da_api_gerado_do_openapi_e_estavel`, o `pnpm run gerar:api` não abriu `web/src/api/schema.d.ts` no bind mount (Docker Desktop recém-ligado, 4 processos). Sozinho passou em seguida e a 2ª rodada completa saiu verde; a EXP-02 não toca o teste nem o script. Tratado como ambiente.
- 07/12 · S1 · vitest (1ª rodada) → 223/224: `tests/orq_onda2.test.tsx` (convite do contador). Isolado passa 4/4 na `developer` e na branch; duas rodadas completas seguintes 224/224. Instabilidade sob carga, fora da exportação.
- 07/12 · S1 · Prova vermelha (worktree destacada no commit de testes, contêiner `dev`): `pytest tests/export -q` → 6 failed (os R16), 5 passed, 1 erro de coleta no arquivo novo (A3); depois do A3, `pytest tests/export/test_export_dominio_layout.py -q` → 4 failed (`KeyError: 'file_type'`, sem `spreadsheet.render`, prontidão `True`). Esperado: testes antes do código.
- 07/12 · S1 · Teste das aspas contra o código original do diff (sem `quotechar=None`) → `_csv.Error: need to escape, but no escapechar set` (A1 confirmado no Python 3.14).

- 07/12 · S2 · `hx verify` (1ª rodada da revisão) → 941 passed, 3 failed no grupo `web` (`test_rev02_c7_cliente_ve_grupo_opcoes`, `test_rev02_c8_cliente_responde`, `test_web01_front_instala_lint_testes_e_build_no_conteiner`: o vitest saiu com código 1). Isolados, os 3 passam (3 passed), e a 2ª rodada completa saiu verde. A revisão não tocou o front nem os gerados: mesma instabilidade sob carga de antes.

## Decisões
- 07/12 · S1 · **Exceção E10** (autorizada por Caio em 07/12): ficha e progress criados à mão na própria branch, já `in_progress`, sem `hx feature start`, porque o `start` exige a ficha mergeada na `developer` e a entrega é hoje às 23h59. O `tools/harness.py` não muda; `passing` e `evidencia` só pelo `hx feature verify`. Vale só para a EXP-02 (registrada na §19 do `docs/decisoes/DECISIONS.md`).
- 07/12 · S1 · O bloco de comentário do template fica: o `cmd_feature_start` também não o remove.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações