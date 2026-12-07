# Tasks — CLA-02 · Parecidas

**Plan:** planos/CLA-02/plan.md · **Ficha:** features/CLA-02.json
**Ordem:** T1 → revisão humana dos testes → commit só de testes (anotar o hash) → T2 a T4 em sessão nova, sem editar `tests/` → T5

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c9
- **Regra de negócio:** quando o contador já ensinou uma descrição, uma linha nova com descrição **parecida** (não igual) recebe a mesma conta como sugestão média, antes da IA. Isso não vale quando a descrição começa por um tipo de transferência (`PIX RECEBIDO`, `TED ENVIADA`…). Nesse caso, o resto é o nome de uma pessoa, e nomes diferentes podem parecer iguais.
- **Critérios de aceite:**
  - [ ] Arquivo `tests/classification/test_classification_similar.py` com as 9 funções da `verificacao`, com os nomes exatos
  - [ ] Cada teste cria as regras de histórico com `classification.service.learn` (membro `contador_a`), semeia a linha com `nuc06_support.seed_statement` e chama `classify_transactions` com uma IA falsa local (como a `FakeAI` de `test_classification_layers.py`)
  - [ ] "Segue": a origem não é `parecidas` e a IA falsa recebeu a descrição da linha (D6)
  - [ ] c2, c6, c8 e c9 conferem antes que `similarity(padrão inteiro) >= THRESHOLD`, para provar que quem barra é o prefixo (D6); o c2 usa o par da ficha (`JOAO`/`JOSE`, 0,79) e o par antigo `CLIENTE`/`CONTRAPARTE` entra como regressão extra
  - [ ] Todos falham hoje pelo motivo certo: c1 porque a camada devolve `{}`, os outros porque `lastro.classification.similarity` não existe
  - [ ] Só dados inventados; nenhum teste de outra ficha muda (sem R16)
- **Exemplos:**
  - c1: regra `PAGTO ALUGUEL` → `4102`; linha `PAGTO ALUGUEL SALA` → (`4102`, `parecidas`, `media`), e a IA falsa não recebe nada.
  - c3: regras `MANUTENCAO PREDIO LESTE` → `4102` e `MANUTENCAO PREDIO OESTE` → `4103`; linha `MANUTENCAO PREDIO` (3/4 contra as duas) → segue.
  - c5: regra `CONTA ENERGIA` → `4103`; linha `CONTA ENERGIA 12` → `historico`, `alta`.
  - c7: regra `PIX ENVIADO MARIA EXEMPLO` → `4104`; linha `PIX RECEBIDO MARIA EXEMPLO` → segue.
- **Arquivos:** `tests/classification/test_classification_similar.py`
- **Reaproveitar:** `tests/nuc06_support.py::{seed_statement, client_session, NOW}`, `registry.service.{list_ledger_accounts, partner_names}`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification/test_classification_similar.py -q` mostra 9 falhas esperadas

## [ ] T2 · Semelhança por trigramas e prefixo (`classification/similarity.py`)
- **Critérios da ficha:** c1, c3, c6, c8, c9 (base)
- **Regra de negócio:** cada palavra vira pedaços de 3 letras, com dois espaços antes e um depois da palavra. A semelhança é: pedaços em comum ÷ pedaços distintos dos dois textos. Passa a partir de 3/5. O prefixo de transferência é reconhecido pelo começo do texto.
- **Critérios de aceite:**
  - [ ] `similarity(a, b) -> Fraction`; textos sem trigrama → `0`
  - [ ] `THRESHOLD == Fraction(3, 5)`; nenhuma comparação com `float` (D1)
  - [ ] `has_transfer_prefix(pattern)` usa `classification.rules.TRANSFER_PREFIXES` com `startswith`, como `questions/service.py::_has_name` (D4)
  - [ ] Módulo puro: sem banco, sem log, sem import de outro módulo
- **Exemplos:**
  - `PAGTO ALUGUEL` × `PAGTO ALUGUEL SALA` = 14/19
  - `CONTA ENERGIA` × `CONTA ENERGIA ELETRICA` = 7/11
  - `MARIA SOUZA` × `MARIA SOUSA` = 3/5 (passa no limite)
  - `PIX RECEBIDO CLIENTE` × `PIX RECEBIDO CONTRAPARTE` = 15/31
  - `has_transfer_prefix("PIX TRANSFERENCIA X")` → `True`; `has_transfer_prefix("PAGTO ALUGUEL")` → `False`
- **Arquivos:** `src/lastro/classification/similarity.py` (novo)
- **Reaproveitar:** `rules.TRANSFER_PREFIXES` · **Não criar:** outra lista de prefixos nem outro normalizador
- **Fora do escopo:** `pg_trgm` no banco (D2)
- **Decisões relacionadas:** D1, D2, D4
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification/test_classification_similar.py -q -k "c6 or c8 or c9"` passa na parte de semelhança (a camada ainda neutra pode manter falhas de origem até a T4)

## [ ] T3 · Ler todas as regras ativas do cliente (`repository.py`)
- **Critérios da ficha:** c1 (fonte das regras)
- **Regra de negócio:** para comparar, a camada precisa de todas as descrições que o contador já ensinou a esse cliente, e não só das iguais.
- **Critérios de aceite:**
  - [ ] Função nova `active_history_rules(db, firm_id, client_id) -> list[tuple[str, str]]` (padrão, conta), **no fim** de `classification/repository.py`, sem mexer nas funções existentes (pergunta 1)
  - [ ] Filtra por escritório, cliente e `ativa`; só leitura, sem `commit`
  - [ ] Regra desativada por uma correção (`replace_history`) não aparece
- **Exemplos:** EMP-1 com `PAGTO ALUGUEL` → `4102` e uma regra antiga desativada → só (`PAGTO ALUGUEL`, `4102`); EMP-2 não vê as regras do EMP-1.
- **Arquivos:** `src/lastro/classification/repository.py` (só o fim)
- **Reaproveitar:** modelo `HistoryRule`, padrão de `active_history` · **Não criar:** consulta fora do `repository.py` (I-7)
- **Fora do escopo:** índice ou migração
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification -q` sem regressão nos testes existentes

## [ ] T4 · Camada de parecidas (`layers/similar.py`)
- **Critérios da ficha:** c1 a c9
- **Regra de negócio:** entre as regras válidas sem prefixo, acha a mais parecida com cada linha sem prefixo. Sugere a conta dessa regra se a semelhança passar do limite e se não houver empate com outra conta. Senão, a linha segue para a próxima camada.
- **Critérios de aceite:**
  - [ ] Linha com padrão vazio ou com prefixo de transferência → não resolve (c2, c4, c6 a c9)
  - [ ] Se nenhuma linha pendente for comparável, devolve `{}` sem ler o banco
  - [ ] Regras com prefixo ou com conta fora de `context.candidates` são descartadas antes da comparação (D3, D5)
  - [ ] Trigramas das regras calculados uma vez por lote
  - [ ] Melhor semelhança ≥ `THRESHOLD` e uma só conta no topo → `Suggestion(tx, conta, SIMILAR, MEDIUM, missing_rule_kind da linha)`; empate com contas diferentes → não resolve (c3); empate com a mesma conta → resolve (D5)
  - [ ] Nada de descrição em log
- **Exemplos:**
  - `PAGTO ALUGUEL SALA` com a regra `PAGTO ALUGUEL` → `4102`, `parecidas`, `media`
  - `MANUTENCAO PREDIO` com `… LESTE` → `4102` e `… OESTE` → `4103` → segue
  - Com `… LESTE` e `… OESTE` → `4102` → `4102`
  - `TRANSF RECEBIDA MARIO SILVA` com a regra `TRANSF RECEBIDA MARIA SILVA` (13/15) → segue
- **Arquivos:** `src/lastro/classification/layers/similar.py`
- **Reaproveitar:** `rules.normalize_pattern`, `similarity.{similarity, THRESHOLD, has_transfer_prefix}`, `repository.active_history_rules`, `layers/history.py` como modelo · **Não criar:** mudança em `service.py` (a ordem em `_LAYERS` já está certa)
- **Fora do escopo:** mostrar as parecidas que embasaram (RF-REV-06, Could); regra por operação (CLA-04)
- **Decisões relacionadas:** D3, D5, D6
- **Pronto quando:** `docker compose run --rm dev pytest tests/classification/test_classification_similar.py -q` passa (9 testes)

## [ ] T5 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `pytest tests/classification tests/api tests/questions -q` verde: a contagem de origens do `test_api_demo_flow` não muda (sem par ≥ 0,6 nas fixtures)
  - [ ] `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida e `hx verify` em OK (PowerShell, `. .\tools\hx.ps1`, fora do container `dev`)
  - [ ] `hx feature verify CLA-02` grava `passing`
  - [ ] `progress/CLA-02.md` atualizado; PR para a `developer` com a nota de 3 linhas
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify CLA-02` terminam com código 0
