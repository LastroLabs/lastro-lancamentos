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
Aplicar `exp02_csv_dominio.diff` com os ajustes da avaliação: commit só de testes, depois o de código; `hx verify` e `hx feature verify EXP-02`.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 07/12 · S1 · ficha `features/EXP-02.json` e este progress criados à mão na branch (exceção E10); contexto `lastro_onda_final/docs/contexto/EXP-02.md` no lugar da versão de reserva.

## Rodei
- 07/12 · S1 · `git apply --check exp02_csv_dominio.diff` sobre `origin/developer` (`f1f21fa`) → limpo

## Falhou
- (nada até aqui)

## Decisões
- 07/12 · S1 · **Exceção E10** (autorizada por Caio em 07/12): ficha e progress criados à mão na própria branch, já `in_progress`, sem `hx feature start`, porque o `start` exige a ficha mergeada na `developer` e a entrega é hoje às 23h59. O `tools/harness.py` não muda; `passing` e `evidencia` só pelo `hx feature verify`. Vale só para a EXP-02 (registrada na §19 do `docs/decisoes/DECISIONS.md`).
- 07/12 · S1 · O bloco de comentário do template fica: o `cmd_feature_start` também não o remove.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações