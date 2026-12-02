# CLA-01 · CLASSIFICAÇÃO E CONTAS DAS REGRAS: contexto para implementação

**Dono:** guin409 · **Janela:** Qua 13h → madrugada · **Módulo da ficha:** `classification` (toca também `registry` e `tests/registry/`) · **Junta:** CLA-01 e CAD-08 do plano v0.3, mais as leituras do `registry` que INT-01 e REV-01 precisam · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

O cérebro da demo. Para cada movimentação, tenta três camadas, nesta ordem:
1. **Palavra-chave**, com a conta que o contador indicou para aquele tipo;
2. **Histórico** do cliente;
3. **IA**, só com o que sobrou, anonimizado e só com contas analíticas do plano.

Grava uma sugestão atual por movimentação, com origem e confiança, e aprende quando o contador aceita ou troca. No `registry`, a ficha cria as contas das regras por tipo (tabela `conta_regra_cliente`, serviço e comando de linha) e as leituras do plano atual e dos sócios sem `membership`, que outros módulos usam.

## 1. Onde entra na demo

Quando o extrato chega, a INT-01 chama `classify_transactions`, e a revisão (REV-01) mostra:
- 13 linhas "regra" (alta);
- o que a IA acertou (média);
- as 4 da transitória como "não sei".

Quando o contador aceita ou troca, a REV-01 chama `learn`, e o próximo extrato (Conta reserva, `EMP-1-02`) já sai pelo histórico. É a frase da demo: "a regra e o histórico resolvem antes da IA, e cada revisão ensina o próximo extrato".

## 2. Dependências

- **`depende_de` (`passing`):** IA-02 (`suggest_accounts`, `LLMClient`, `CandidateAccount`, `InvalidLLMResponseError`) e CAD-04 (registry de contas bancárias, padrão de serviço).
- **Empilhada sobre:**
  - DB-05: tabelas `sugestao`, `regra_historico`, `conta_regra_cliente`; modelos `SuggestionRow`, `HistoryRule`, `RuleAccount`; `tests/classification/conftest.py`;
  - LEI-01: só a lista de preservação ampliada, que o c5 confere;
  - HAR-06: `demo_world`, com o plano atual já gravado;
  - CAD-05: `LedgerAccountSummary` e `registry.repository.list_current_chart_accounts`.
- **Não depende da CAD-05 para os testes:** o `demo_world` grava o plano como a carga gravaria, e o c12 publica um plano novo direto no banco. Mas o **código** usa a classe e a consulta da CAD-05 (abaixo), então empilhe sobre ela ou espere o merge.
- **CAD-05 (PR #105, `passing`):** já existem `registry.contracts.LedgerAccountSummary` e `registry.repository.list_current_chart_accounts(db, firm_id, client_id) -> list[LedgerAccountRow]` (plano atual, ordenado por `codigo`, `[]` sem plano). **Não crie outra classe nem outra consulta.** Se a CAD-05 ainda não estiver na `developer`, empilhe sobre `origin/feat/CAD-05-...`.
- **Desbloqueia:** INT-01 (`classify_transactions`, `list_ledger_accounts`, `get_rule_accounts`, `partner_names`) e REV-01 (`current_suggestions`, `learn`, `list_ledger_accounts`). **Empurre `classification/contracts.py` e as assinaturas do `registry` na primeira hora.**

## 3. O que já existe

| Onde | O que importa |
|---|---|
| `src/lastro/ai/service.py::suggest_accounts(items, *, llm_client, accounts_by_client, partners_by_client, level)` | Recebe `ClientDescription(firm_id, client_id, description, amount_cents)`, agrupa por cliente, anonimiza descrições e nomes de conta, chama `llm_client.suggest` e troca código fora da lista por `None`. **Síncrona.** Levanta `InvalidLLMResponseError` se a quantidade não bate |
| `src/lastro/ai/contracts.py` | `CandidateAccount(code, name)`, `NameProtectionLevel`, `LLMClient` |
| `src/lastro/ai/service.py::load_name_protection_level` | Nível padrão; a INT-01 passa `app.state.name_protection_level` |
| `src/lastro/registry/service.py` | Padrão de serviço: `UUID(...)` dentro de `try` (malformado → não encontrado), `repository.*`, commit no serviço, `rollback` em `BaseException` |
| `src/lastro/registry/repository.py` | `list_partners(db, firm_id, client_id)` (sócios ativos) e `find_client`. Base de `partner_names` |
| `src/lastro/registry/models.py` | `Client.plano_atual_id`, `ChartOfAccounts`, `LedgerAccount(codigo, nome, tipo, codigo_reduzido, ativo)` |
| `src/lastro/access/admin.py` | Modelo do comando de linha: `argparse`, `asyncio.run`, `get_settings()`, `Database`, códigos de saída 0/1/2, mensagens em constantes |
| `tests/registry/test_contas_bancarias.py` | Como semear e conectar; `tests/registry/conftest.py` já expõe `migrated_database` |
| `docs/contexto/README.md` §7 | Números do EMP-1-01 (13 por regra, 17 para a IA, 4 da transitória) |

## 4. O que criar

### 4.1 `registry` (contratos v0)

```python
class RuleKind(StrEnum):
    BANK_FEE = "tarifa_bancaria"; TAX = "imposto"; IOF = "iof"; INVESTMENT = "aplicacao"

# LedgerAccountSummary já existe (CAD-05): account_id, reduced_code, classification (só dígitos),
# name, kind ("S" ou "A") e parent_classification. O que esta ficha chama de `code` é `classification`.

class InvalidRuleAccountError(Exception): ...   # .message

async def list_ledger_accounts(db, firm_id: str, client_id: str) -> list[LedgerAccountSummary]
async def partner_names(db, firm_id: str, client_id: str) -> list[str]
async def get_rule_accounts(db, firm_id: str, client_id: str) -> dict[RuleKind, str]
async def set_rule_account(db, firm_id: str, client_id: str, kind: RuleKind, account_code: str,
                           member_id: str | None, now: datetime) -> LedgerAccountSummary
```

- **`list_ledger_accounts`** no `service.py` apenas chama `repository.list_current_chart_accounts` e monta os `LedgerAccountSummary` como a `list_chart_of_accounts` da CAD-05 (sem `membership`).
- **Sem `membership`:** quem chama já autorizou (R1). Id malformado, cliente de outro escritório ou sem plano → lista vazia ou `{}`, nunca erro.
- **`get_rule_accounts`** devolve só os tipos cuja conta é **analítica no plano atual** (a consulta junta `conta_regra_cliente` com as contas do plano atual). É isso que faz a nova carga não exigir remapear nada (P-11, decisão D3).
- **`set_rule_account`:** confere na ordem: cliente sem plano → "Carregue o plano de contas do cliente antes de indicar as contas das regras."; código fora do plano → "A conta 7777 não está no plano do cliente."; grupo → "A conta 21 é um grupo. Escolha uma conta analítica do plano do cliente.". Grava com `INSERT ... ON CONFLICT (escritorio_id, cliente_id, tipo) DO UPDATE` e faz commit.
- **Comando `src/lastro/registry/rule_accounts.py`** (`python -m lastro.registry.rule_accounts --escritorio-id ... --cliente-id ... --tipo imposto --conta 2102`): conecta como `lastro_app` (`DATABASE_URL`), faz `use_firm` com o escritório informado e confere se o cliente existe nele ("Cliente não encontrado neste escritório.", saída 1). Chama `set_rule_account` com `member_id=None`. Sucesso: "Conta das regras de imposto do cliente: 2102 Impostos a recolher." (saída 0). Uso errado: saída 2. A INT-01 chama esse comando no `hx demo setup`.

### 4.2 `classification` (contratos v0)

```python
class SuggestionSource(StrEnum): RULE="regra"; HISTORY="historico"; SIMILAR="parecidas"; AI="ia"; NONE="nenhuma"
class Confidence(StrEnum): HIGH="alta"; MEDIUM="media"; LOW="baixa"

@dataclass(frozen=True, slots=True)
class TransactionToClassify:          # a INT-01 monta a partir de uploads.StoredTransaction
    transaction_id: str; description: str = field(repr=False); amount_cents: int

@dataclass(frozen=True, slots=True)
class Suggestion:
    transaction_id: str; account_code: str | None; source: SuggestionSource
    confidence: Confidence; missing_rule_kind: RuleKind | None

@dataclass(frozen=True, slots=True)
class ClassificationOutcome:
    suggestions: tuple[Suggestion, ...]; sent_to_ai: int; ai_enabled: bool; ai_failed: bool

def normalize_pattern(description: str) -> str
def match_rule_kind(description: str) -> RuleKind | None

async def classify_transactions(db, firm_id, client_id, transactions: Sequence[TransactionToClassify],
        accounts: Sequence[LedgerAccountSummary], rule_accounts: Mapping[RuleKind, str],
        partners: Sequence[str], llm_client: LLMClient | None, now: datetime,
        level: NameProtectionLevel | None = None) -> ClassificationOutcome     # faz commit
async def learn(db, firm_id, client_id, description: str, account_code: str,
        member_id: str, origin: str, now: datetime) -> None                     # NÃO faz commit
async def current_suggestions(db, firm_id, client_id, transaction_ids: Sequence[str]) -> dict[str, Suggestion]
```

O contrato `TransactionToClassify` é próprio da classificação: assim a CLA-01 não espera o `uploads/contracts.py` da ENV-01. A INT-01 faz a conversão.

### 4.3 Regras de negócio

- **Normalização (D6):** maiúsculas → sem acento (`unicodedata` NFKD) → dígitos trocados por espaço → pontuação trocada por espaço → espaços colapsados → `strip`. `Pagto Aluguel - Out/2026` → `PAGTO ALUGUEL OUT`.
- **Palavra-chave** (palavra inteira na descrição normalizada):

  | Tipo | Palavras |
  |---|---|
  | `iof` | IOF |
  | `imposto` | DARF, GPS, FGTS; DAS só se a descrição também tiver PAGTO, PAGAMENTO, PGTO, DEB, SIMPLES ou MEI ("DAS" é conector de nome) |
  | `aplicacao` | APLICACAO, RESGATE |
  | `tarifa_bancaria` | TARIFA, TAR |

  Precedência quando dois casam: `iof` → `imposto` → `aplicacao` → `tarifa_bancaria`.
- **Camada 1, regra:** o tipo casou **e** `rule_accounts[tipo]` é analítica em `accounts` → origem `regra`, confiança `alta`. Tipo casou sem conta → segue para as próximas camadas com `missing_rule_kind` (RF-CLA-10).
- **Camada 2, histórico:** regra **ativa** do cliente com o mesmo padrão, cuja conta ainda é analítica em `accounts` → `historico`, `alta`. Padrão vazio não consulta.
- **Camada 3, parecidas:** é da CLA-02, fora da demo. Deixe o lugar marcado com um comentário.
- **Camada 4, IA:**
  - entram as que sobraram, **numa chamada por cliente**;
  - candidatas: só `kind == "A"`, como `CandidateAccount(code, name)`;
  - a chamada sai do loop de eventos: `await anyio.to_thread.run_sync(partial(suggest_accounts, ...))`, porque a porta é síncrona e um provedor lento travaria a API;
  - sem `llm_client`, não chama;
  - `InvalidLLMResponseError` ou **qualquer** exceção do cliente → todas sem conta e `ai_failed=True`, com log só do tipo;
  - código devolvido que não é analítica → sem conta (o gateway já troca o desconhecido por `None`; confira de novo o `kind`, porque o gateway aceita qualquer código da lista que você mandou).
- **Confiança (D4, fixa por origem na demo):** regra e histórico alta; IA média; nenhuma baixa.
- **Gravação:** na mesma transação, marque `atual = false` nas sugestões atuais das movimentações classificadas e insira as novas (`atual = true`), depois faça commit. A UNIQUE parcial da `0009` garante uma só.
- **`learn`:**
  - normaliza a descrição; padrão vazio → nada;
  - desativa a regra ativa do mesmo padrão (`ativa = false`) e insere a nova com `origem` `aceite` ou `correcao`;
  - **sem commit**: a REV-01 grava a revisão e o aprendizado na mesma transação;
  - não valida a conta: quem chama já validou contra o plano.
- **Pendente não ensina:** é regra da REV-01, mas o motivo é daqui. `PIX RECEBIDO CONTRAPARTE 90` e `... 77` viram o mesmo padrão.
- **Logs:** só contagens e tipos de erro (R9).

### 4.4 Documentos

`docs/modulos/classification.md` (camadas, normalização, confiança, `learn` sem commit) e `docs/modulos/registry.md` (contas das regras, leituras sem `membership`, comando). Linhas no `ARCHITECTURE.md` §6: `registry → classification, api, review` e `classification → review, api`. Issues `contrato:` para Caio (INT-01) e João (REV-01).

## 5. Critérios → testes

| Critério | Teste | Como montar |
|---|---|---|
| c1, c3 a c9 | `tests/classification/test_classification_layers.py::test_cla01_*` | `demo_world`; uma função auxiliar do teste grava, como superusuário, competência, envio, extrato e as 30 movimentações do `gabaritos/EMP-1-01.json`, para não depender da ENV-01. As contas vêm de `list_ledger_accounts`. IA falsa local que grava os `LLMRequest` |
| c2 | `::test_cla01_tipo_por_palavra_inteira_das_e_precedencia` | Funções puras |
| c5 | `::test_cla01_ia_recebe_so_o_resto_analiticas_anonimizado` | `level=NameProtectionLevel.STRICT` por argumento; o texto da TED lido do gabarito; procure `[CPF]` e a ausência dos dígitos originais |
| c10 | `tests/registry/test_registry_reads_for_modules.py::test_cla01_plano_atual_e_socios_sem_membership` | `demo_world` e sessões com `use_firm` |
| c11 a c13 | `tests/registry/test_registry_rule_accounts.py::test_cad08_*` | No c12, um plano novo gravado direto no banco (versão 2, `publicado`, a anterior `substituido`, `plano_atual_id` trocado), como a CAD-05 faria. No c13, `subprocess` com `sys.executable -m lastro.registry.rule_accounts` e `DATABASE_URL` do banco de teste (como `tests/access` testa o ADM-01) |

## 6. Passo a passo

1. `hx feature start CLA-01`; empilhe DB-05, LEI-01 e HAR-06; `/planejar CLA-01`.
2. **Primeiro commit:** contratos do `registry` e do `classification` com as assinaturas. Empurre e abra a issue `contrato:`.
3. **T1:** testes c1 a c13 (commit só de testes).
4. **T2:** `registry`: `list_ledger_accounts`, `partner_names`, `get_rule_accounts`, `set_rule_account` (c10 a c12).
5. **T3:** comando `rule_accounts` (c13).
6. **T4:** `normalize_pattern`, `match_rule_kind` (c2).
7. **T5:** camadas regra e histórico, gravação, `current_suggestions` (c1, c3, c4, c9).
8. **T6:** camada IA (c5 a c7).
9. **T7:** `learn` (c8).
10. **T8:** docs, `hx verify`, `hx feature verify CLA-01`, `hx check-clean`, PR.

## 7. Armadilhas

- **`anyio` e sessão do SQLAlchemy:** não use a `AsyncSession` dentro da thread. Monte os `ClientDescription` antes, chame a IA na thread e grave depois, já no loop.
- **TAR:** casa `TAR PACOTE`, mas não `TARDE` nem `TARIFARIO` (palavra inteira na descrição normalizada).
- **Conta do histórico que saiu do plano:** pule a regra (não sugira conta inexistente). Não desative a regra: o plano pode voltar.
- **Sugestão "nenhuma" com `missing_rule_kind`:** a REV-01 usa para o aviso "Falta indicar a conta de imposto deste cliente...". Grave em `sugestao.tipo_regra_sem_conta`.
- **Cliente sem plano:** `accounts` vazio → nada vai à IA, tudo `nenhuma`, sem erro.
- **Não importe** `uploads` nem `review`: a classificação recebe tudo por parâmetro.

## 8. Fora do escopo

Parecidas (CLA-02), rotas das contas das regras (CAD-09), filtro do plano real para a IA (IA-04), eventos versionados de sugestão (I-13), regras de sócio e maquininha (RF-CLA-02c, RF-MAQ-01).

## 9. Pronto quando

- [ ] 13 critérios verdes; `tests/ai` intacto; `hx verify` e `check-clean` verdes.
- [ ] Aviso no canal: "CLA-01 na developer: Caio (INT-01 e REV-01), rebase; comando `rule_accounts` pronto para o setup".
- [ ] `progress/CLA-01.md` com a próxima ação.
