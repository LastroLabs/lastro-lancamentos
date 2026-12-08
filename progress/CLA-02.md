# CLA-02 · Parecidas

- Responsável: caio-nascime · Branch: `feat/CLA-02-parecidas` · Início: 06/12/2026
- Ficha: `features/CLA-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
A camada `parecidas` sugere a conta da regra de histórico mais parecida (trigramas, Jaccard ≥ 0,6, um único melhor), origem `parecidas`, confiança média. Descrição com prefixo de transferência não é comparada.

## Próxima ação
Revisão do PR para a `developer`. Calibrar o limite 0,6 nos pilotos (CLA-02/P1).

## Bloqueios e perguntas
- Nenhum.
- CLA-02/P1 (DECISIONS §16): o limite 0,6 não foi calibrado com dado real; medir nos pilotos.

## Feito
- 06/12 · S1 · `/planejar CLA-02`: `planos/CLA-02/plan.md` e `tasks.md`. Commit `f25947e` (inclui D15, CLA-02/R1 e CLA-02/P1 no `DECISIONS.md` §16 e o exemplo do c2 na ficha, autorizados por caio-nascime; `estado` intocado).
- 06/12 · S2 · T1: `tests/classification/test_classification_similar.py` com os 9 testes da ficha. Commit só de testes **`dd21e2b`** (`dd21e2b58ff45304b077897f956aa93e74470bb4`), sem push.
- 06/12 · S3 · T2 a T4: `similarity.py`, `active_history_rules` no fim de `repository.py` e `layers/similar.py` (commit `964714e`). Sem mudança em `service.py`.

## Rodei
- 06/12 · S2 · `docker compose run --rm dev pytest tests/classification/test_classification_similar.py -q` → 9 falharam (`ModuleNotFoundError: lastro.classification.similarity`, esperado antes da T2)
- 06/12 · S2 · `docker compose run --rm dev ruff check tests/classification/test_classification_similar.py` → sem erros
- 06/12 · S2 · sonda temporária (apagada) de semeio, `learn` e IA falsa: histórico exato dá `historico`/alta sem chamar a IA; linha sem regra parecida chega à IA. `hx verify` não rodado.
- 06/12 · S3 · `hx feature verify CLA-02` → c1 a c9 OK, ficha gravada `passing`
- 06/12 · S3 · `hx verify` → ruff e pytest OK (arquitetura e E2E pulados: não implementados)
- 06/12 · S3 · `hx check-clean` → 0 achados (verificação de nomes pulada: `LASTRO_NOMES_PROIBIDOS` não definida)

## Falhou
- 06/12 · S2 · nada além das falhas esperadas dos testes novos.
- 06/12 · S3 · c2 falhava com `UniqueViolation` em `competencia`: o teste semeava dezembro duas vezes no mesmo cliente. Defeito do teste, não da camada.

## Decisões
- 06/12 · S1 · Manter o limite 0,6 e calibrar nos pilotos (CLA-02/P1); a função de leitura entra no `repository.py` (CLA-02/R1); trocar o exemplo do c2 na ficha (caio-nascime).
- 06/12 · S2 · "Segue" = origem diferente de `parecidas` e uma linha chegou à IA falsa (contada, não comparada por texto). D6 (interface `similarity`, `THRESHOLD`, `has_transfer_prefix`, `active_history_rules`) fixada pelos testes; ainda a confirmar no plan.
- 06/12 · S2 · c4, c5 e c7 passariam hoje sem o módulo novo; cada um confere a nota (ou a regra concorrente) via `similarity`, por isso falham no import.
- 06/12 · S3 · Com OK explícito de caio-nascime, o teste do c2 foi corrigido (`_run_case` ganhou `month`; a regressão usa novembro), commit `001f1c4`. É a única mudança em `tests/` depois de `dd21e2b`.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações