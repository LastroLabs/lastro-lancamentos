# Plan — CLA-02 · Parecidas

**Status:** aprovado (caio-nascime, 06/12/2026)
**Branch:** feat/CLA-02-parecidas · **Data:** 06/12/2026 · **Responsável:** caio-nascime (o contexto da onda indica guin409; vale a ficha)
**Tasks:** planos/CLA-02/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | A camada precisa ler **todas** as regras de histórico ativas do cliente, e essa leitura não existe: `repository.active_history` só busca padrões exatos (`HistoryRule.padrao.in_(patterns)`). Pela `ARCHITECTURE.md` §3 e I-7, só o `repository.py` lê tabelas, mas ele está fora da lista de arquivos da CLA-02 no plano v1.4 §8.3 (R11). Pode a CLA-02 acrescentar uma função ao `classification/repository.py`? | ATENÇÃO | Sim, só uma função nova **no fim do arquivo**, sem tocar nas existentes. Nenhuma ficha aberta edita esse arquivo hoje: a CLA-04 mexe em `layers/{partner,own_transfer,operation}.py` e `rules.py`. | integrador (caio-nascime) |
| 2 | A D15 da demo (trigramas em Python, limite 0,6) está em `demo-plan-v0.4.md:143`, mas nunca foi colada no `DECISIONS.md` §16 (a tabela vai até D14). | ATENÇÃO | Registrar a D15 no §16 num PR de docs. Não impede começar. | caio-nascime |

Mudanças sugeridas na ficha (o humano aplica em PR):
- c2: **aplicada** (06/12, caio-nascime). O exemplo antigo (`CLIENTE` × `CONTRAPARTE`) dava 0,48 e passaria sem a regra do prefixo. Agora é `PIX RECEBIDO JOAO EXEMPLO` → `1103`; `PIX RECEBIDO JOSE EXEMPLO` → segue (0,79 pelo padrão inteiro, só o prefixo barra).
- c4 (0,27) e c7 (0,58) também ficam abaixo de 0,6 sem a regra do prefixo. Viram testes de regressão; quem prova a regra são c2, c6, c8 e c9.

## 2. Decisões tomadas pelo agente
### D1 · Semelhança como fração exata e limite `3/5`, sem float
- **Alternativas:** A) `Fraction` (comuns ÷ união) comparada com `Fraction(3, 5)` · B) `float` com `>= 0.6`.
- **Escolhida:** A. Um par pode cair exatamente no limite (`MARIA SOUZA` × `MARIA SOUSA` = 3/5, medido). Com fração, a borda não depende de arredondamento. Biblioteca padrão.
- **Impacto:** T2, c1, c3. [x] confirmar (caio-nascime, 06/12)

### D2 · Trigramas como o `pg_trgm`, calculados em Python e sem extensão no banco
- **Alternativas:** A) Python sobre o padrão de `normalize_pattern` · B) `pg_trgm` no PostgreSQL.
- **Escolhida:** A, como manda a D15. O B exigiria `CREATE EXTENSION` e uma migração nova, e a D-O proíbe migração além da `0010`. Isso responde ao `[planejar: confirmar que não precisa da extensão no banco]`: não precisa.
- **Regra:** cada palavra ganha dois espaços antes e um depois; os trigramas formam um conjunto; a semelhança é o índice de Jaccard. Na documentação, o exemplo `similarity('word','words')` = 0,571429 dá 4/7, que é Jaccard. A página mostra o número, mas não diz a fórmula; tirar Jaccard dele é inferência nossa.
- **Fonte:** https://www.postgresql.org/docs/current/pgtrgm.html (PostgreSQL 19, acesso em 06/12/2026).
- **Impacto:** T2. [x] confirmar (caio-nascime, 06/12)

### D3 · Regra com prefixo também fica fora da comparação
- **Alternativas:** A) compara só padrões **sem** prefixo dos dois lados · B) só a linha precisa estar sem prefixo.
- **Escolhida:** A. No plano 9.13, item 2, "parecidas só valem para padrão sem prefixo". Com o B, uma linha sem prefixo poderia herdar a conta de uma contraparte aprendida.
- **Impacto:** T4. [x] confirmar (caio-nascime, 06/12)

### D4 · O prefixo é reconhecido pelo início do texto, como na `questions`
- **Alternativas:** A) `pattern.startswith(prefix)`, igual a `questions/service.py::_has_name` · B) exigir palavra inteira depois do prefixo.
- **Escolhida:** A. Assim as perguntas e as parecidas usam o mesmo critério, e o A é mais conservador: `PIX TRANSFERENCIA …` também conta como prefixado. A função `has_transfer_prefix` fica em `similarity.py`, porque o `rules.py` é da CLA-04 (R11).
- **Impacto:** T2, c2, c6 a c9. [x] confirmar (caio-nascime, 06/12)

### D5 · "Único melhor" se mede pela conta e só entre regras válidas
- Antes de comparar, descarta as regras cuja conta não é analítica do plano atual (`context.candidates`), como a camada de histórico já faz.
- Empate no topo com **a mesma conta** sugere; com contas diferentes, a linha segue. É o que diz o contexto §9 ("empate entre contas diferentes → segue").
- A sugestão leva o `missing_rule_kind` da linha, como as outras camadas.
- **Impacto:** T4, c3. [x] confirmar (caio-nascime, 06/12)

### D6 · Interface que os testes fixam
- `lastro.classification.similarity`: `similarity(a, b) -> Fraction`, `THRESHOLD = Fraction(3, 5)` e `has_transfer_prefix(pattern) -> bool`. `classification.repository.active_history_rules(db, firm, client) -> list[tuple[str, str]]` devolve (padrão, conta).
- Os testes passam por `classify_transactions` com o banco do `demo_world` e uma IA falsa. "Segue" = a origem não é `parecidas` e a IA falsa recebeu a linha.
- c2, c6, c8 e c9 conferem antes que `similarity(padrão inteiro)` ≥ `THRESHOLD`. Assim o teste mostra que quem barra é o prefixo, e não a nota. O c2 também confere isso, pelo par `JOAO`/`JOSE` da ficha (0,79). O par antigo `CLIENTE`/`CONTRAPARTE` fica na T1 como regressão extra.
- Se a implementação precisar de outra forma, parar e avisar (regra 3).
- **Impacto:** T1 a T4. [x] confirmar (caio-nascime, 06/12)

## 3. Resumo e abordagem
A camada 5 (`layers/similar.py`) sugere a conta da regra de histórico mais parecida com a linha, com origem `parecidas` e confiança média. Ela só age quando há um único melhor com semelhança ≥ 0,6 e quando nem a linha nem a regra começam por prefixo de transferência.

Ordem:
1. Commit só de testes (T1).
2. `similarity.py`: funções puras (T2).
3. Leitura de todas as regras ativas, no fim de `repository.py` (T3, pergunta 1).
4. A camada (T4).

A orquestração em `service.py` já chama `similar` entre `history` e `operation` (`_LAYERS`), então c1 e c5 não pedem mudança em `service.py`. Não há rota, tela nem migração.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/CLA-02.md` e `README.md`; plano v1.4 §2, 4–7, 8 (8.3), 9.13 e 17; `docs/decisoes/onda_final_para_colar.md`. Os itens estão colados no `DECISIONS.md` §17 "Onda final" (confere). `leitores_pdf.md` não se aplica (só LEI-02 e LEI-03).
- **DECISIONS lidas:**
  - §16 D5 (precedência histórico → parecidas → IA) e D6 (padrão normalizado): seguidas.
  - D4 da demo e D-08 aberta: a confiança fica `media`, que é a fixa do plano 4.2.
  - D-03 (nomes não vão à IA): a camada não chama a IA.
  - D-N (o histórico não muda): a camada só lê.
  - D-O (sem migração): motivo da D2.
  - F3 (ficha densa: 9 critérios não é achado).
- **Plano da dependência:** `planos/NUC-06/plan.md` (**aprovado**). Conferido com o código:
  - D1 (`PendingLine`/`LayerContext` em `layers/base.py`): **confere**.
  - D7 (`suggest(context, pending) -> dict[int, Suggestion]`): **confere** (`layers/similar.py` devolve `{}`).
  - Prefixos (14 da 9.13 + 4 do `leitores_pdf.md`): **confere** (`rules.py`, reexportados por `classification/service.py`). O `[planejar: completar…]` do contexto já foi feito pela NUC-06.
- **Contexto da onda × código:**
  - "As regras ativas já são lidas pela camada de histórico": **divergente** (pergunta 1).
  - Os números do plano 9.13 **conferem**, recalculados num script fora do repositório: 0,74; 0,64; 0,62; 0,68; 0,68; 0,87; 0,60.
  - "Nas fixtures, nenhum par passa de 0,6": **confere**. Nos gabaritos EMP-1/2/9 não há par ≥ 0,6 entre padrões sem prefixo, então os testes de outras fichas não mudam (sem R16).
- **Código relacionado:**
  - `classification/service.py::classify_transactions` (`_LAYERS` na ordem certa).
  - `layers/history.py` (modelo da camada; filtra por `context.candidates`).
  - `rules.py::{TRANSFER_PREFIXES, normalize_pattern}` e `repository.py::active_history`.
  - `tests/nuc06_support.py::{seed_statement, client_session, NOW}`.
  - `service.learn` (cria regra de histórico nos testes).
  - `tests/classification/test_classification_layers.py::FakeAI` (modelo da IA falsa).
- **Dependências:** NUC-06 `passing`. Contas usadas nos exemplos (`4102`, `4103`, `1103`, `3101`, `4104`): analíticas em `fixtures/planos/EMP-1.txt`. O teste `test_nuc06_c2_camadas_novas_neutras` continua valendo, porque sem regra aprendida a camada devolve `{}`.
- **Não criar:** outra lista de prefixos, outro normalizador, extensão `pg_trgm`, migração, coluna, rota.
- **Fora do escopo:** RF-REV-06 (mostrar as parecidas que embasaram; Could) e "parecidas" contra movimentações não revisadas. O RF-CLA-04 diz "movimentações parecidas", e a D15 e o plano 9.13 o leem como regras de histórico ativas.
- **Pesquisa externa:** só a definição do `pg_trgm` (D2).

## 5. Decisões (já resolvidas)
- 05/12 · D15 da demo e plano v1.4 §9.13: trigramas, Jaccard, ≥ 0,6, único melhor, `parecidas`/média, padrão com prefixo não sugere (caio-nascime, plano da onda)
- 06/12 · `TRANSFER_PREFIXES` com 18 prefixos (NUC-06, seção 5, por caio-nascime)
- 06/12 · Pergunta 1: função de leitura no fim de `classification/repository.py`; pergunta 2: D15 registrada no `DECISIONS.md` §16 (CLA-02/R1 e D15, por caio-nascime)
- 06/12 · Limite 0,6 mantido; calibração nos pilotos (CLA-02/P1); exemplo do c2 trocado na ficha (por caio-nascime)
- 06/12 · D1 a D6 confirmadas (por caio-nascime)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Leitura de todas as regras ativas não existe, e `repository.py` está fora da lista do §8.3 (pergunta 1) | ATENÇÃO | c1 |
| 2 | c4 e c7 passam mesmo sem a regra do prefixo (0,27; 0,58) e viram regressão. O c2 foi corrigido na ficha (0,79) e agora prova a regra | ATENÇÃO | c4, c7 |
| 3 | D15 não registrada no `DECISIONS.md` (pergunta 2) | ATENÇÃO | todos |
| 4 | O "segue" não diz para onde a linha vai. Tomado como: não fica `parecidas` e chega à IA falsa (D6) | ATENÇÃO | c2–c4, c6–c9 |
| 5 | Nomes dos exemplos (`ANA LIMA`, `MARIA SILVA`) são comuns e não têm cara de falsos (SECURITY §3). Rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida | ATENÇÃO | c4, c6, c9 |
| 6 | Dependência NUC-06 `passing`; ficha `in_progress`; 9 critérios cobertos pela F3 | ok | — |

## 7. Riscos
- **Linha sem prefixo com nome de contraparte** (ex.: `BOLETO PAGO FORNECEDOR …`) pode herdar a conta de outra contraparte. → A confiança é média e o contador revisa. Nas fixtures não acontece (seção 4).
- **Prefixo novo de algum banco fora da lista** volta a ligar pessoas diferentes (a v1.1 errava assim). → A lista é a da NUC-06. Prefixo novo entra em `rules.py` por quem o achar, não aqui.
- **Custo:** linhas × regras comparações. → Os trigramas das regras são calculados uma vez por lote, e a camada só lê o banco se houver linha sem prefixo.
- **Descrição em log.** → A camada não registra nada (SECURITY: logs sem descrições).

## 8. Aprovação
- [x] Perguntas 1 e 2 respondidas (ATENÇÃO; não bloqueiam)
- [x] Decisões do agente D1 a D6 confirmadas
- [x] Plan e tasks revisados por caio-nascime em 06/12
