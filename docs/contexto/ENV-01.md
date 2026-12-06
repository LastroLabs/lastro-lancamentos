# ENV-01 · ENTRADA E ENVIO: contexto para implementação

**Dono:** camposs04 · **Janela:** Qua 13h–22h (se passar das 21h, a porta pública passa para o Caio) · **Módulo da ficha:** `uploads` (toca também `access`, `registry`, `api/public_routes.py`, `api/statement_flow.py`, `core/config.py` e o OpenAPI) · **Junta:** ENV-01 e ENV-02 do plano v0.3 · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

O passo em que o arquivo do cliente vira dado. São duas camadas:
1. **Núcleo** (`uploads.service.receive_statement`). Confere o arquivo em 6 passos, sem gravar nada, e só então grava envio, extrato e movimentações numa transação.
2. **Porta pública** (`/api/v1/publico/{code}/...`). Confere o link, dá ao núcleo o escopo que veio **só do link** e traduz cada recusa para HTTP com uma frase que o cliente entende.

## 1. Onde entra na demo

O cliente abre o link no celular (WEB-04) e escolhe a conta, que vem do GET desta ficha. Na primeira tentativa manda o PDF e recebe "Ainda não lemos PDF..."; depois manda o OFX e recebe "Recebemos o extrato...". Logo depois, a INT-01 classifica em segundo plano. Tudo que a revisão mostra (REV-01) sai das tabelas que esta ficha grava.

## 2. Dependências

- **`depende_de` (`passing`):** HAR-03 (fixtures) e CAD-04 (contas bancárias, `first_month`/`last_month`).
- **Empilhada sobre:**
  - DB-05: tabelas e modelos (`Upload`, `Statement`, `BankTransaction`), `api/problems.py`, `api/public_routes.py`, `python-multipart`;
  - LEI-01: `read_ofx`, `UnreadableStatementError`;
  - HAR-06: `demo_world`;
  - **ACE-05: `open_client_link`, `find_client_link`, `get_clock` e `LASTRO_LINK_DIAS`.** A ACE-05 precisa estar **mergeada** antes do merge desta ficha. Ela está pronta (PR #104 em rascunho, c1 a c11 `passing`, README alerta 1): tire do rascunho, aprove e mergeie de manhã. O limitador do c11 (`app.state.link_limiter`, `LASTRO_LINK_TENTATIVAS`, padrão 20 por IP em 15 min) já existe e as rotas públicas novas passam por ele.
- **Desbloqueia:** INT-01 (`receive_statement`, `list_transactions`, `set_classification_state` e o gancho da seção 4.6), REV-01 (`list_transactions`, `list_uploads`), WEB-04 (as duas rotas públicas).
- **Primeiro commit:** `uploads/contracts.py` com todas as dataclasses e assinaturas (seção 4.1). Caio (INT-01 e REV-01) escreve os testes contra elas.

## 3. O que já existe

| Onde | O que reaproveitar |
|---|---|
| ACE-05 (`feat/ACE-05-...`): `access/service.py::open_client_link(db, code, now, client_name)` | Ordem certa: `repository.find_client_link(db, _hash_token(code))` (pela função `buscar_link_por_hash`, NUC-03/R3) → `now > expires_at` recusa → `use_firm(db, lookup.firm_id)` → cliente e competência. `ClientLinkLookup(firm_id, link_id, client_id, period_id, expires_at)` e `find_period_month` |
| ACE-05: `access/contracts.py::InvalidClientLinkError`; `api/routes.py::get_clock` e o tratador 404 "Link inválido" | O `resolve_client_link` levanta o mesmo erro; a porta pública reusa o mesmo tratador e o mesmo relógio |
| `src/lastro/registry/repository.py` | `list_bank_accounts(db, firm_id, client_id)` → `BankAccountRow(account_id, bank, nickname, currency, first_month, last_month)` com `date` ou `None`; `find_bank_account`. Base das duas funções novas do `registry` |
| `src/lastro/registry/banks.py::bank_name(code)` | Nome do banco pela lista do Banco Central (`001` → "Banco do Brasil S.A.", `077` → "Banco Inter S.A.") |
| `src/lastro/registry/service.py::_account_summary` | Como montar `BankAccountSummary` |
| `src/lastro/core/db.py::use_firm` | Na porta pública não há sessão de usuário: o `use_firm` vem do link |
| DB-05: `api/problems.py::problem`, `api/public_routes.py` (`router`, `ERROR_HANDLERS`) | Onde as rotas e os tratadores entram |
| HAR-06: `demo_world` | Mundo pronto; crie a competência e o link no teste pela rota da ACE-05 (`POST /clients/{id}/links` como `contador_a`) |
| `tests/access/test_link_cliente.py` (ACE-05) | Como o relógio é trocado (`app.dependency_overrides[get_clock]`) |

## 4. O que criar

### 4.1 `src/lastro/uploads/contracts.py` (contrato v0)

```python
class UploadOrigin(StrEnum): LINK = "link"; ACCOUNTANT = "contador"

@dataclass(frozen=True, slots=True)
class UploadScope:                  # já autorizado pela porta (R1)
    firm_id: str; client_id: str; period_id: str; month: date   # dia 1
    origin: UploadOrigin; link_id: str | None; member_id: str | None

class RefusalKind(StrEnum):
    UNREADABLE = "unreadable"; TOO_LARGE = "too_large"; WRONG_ACCOUNT = "wrong_account"
    WRONG_BANK = "wrong_bank"; WRONG_PERIOD = "wrong_period"
    DUPLICATE_FILE = "duplicate_file"; ALREADY_RECEIVED = "already_received"

class StatementRefusedError(Exception):   # nada foi gravado
    def __init__(self, kind: RefusalKind, message: str) -> None: ...

@dataclass(frozen=True, slots=True)
class ReceivedStatement:
    upload_id: str; statement_id: str; bank_account_nickname: str; month: date
    new_count: int; closing_balance_cents: int | None; message: str
    warnings: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class StoredTransaction:
    transaction_id: str; statement_id: str; bank_account_id: str; posted_on: date
    amount_cents: int; description: str = field(repr=False); external_id: str | None

@dataclass(frozen=True, slots=True)
class UploadSummary:
    upload_id: str; bank_account_id: str; nickname: str; origin: UploadOrigin
    received_at: datetime; statement_id: str; closing_balance_cents: int | None
    transaction_count: int; classification: str    # 'aguardando' | 'concluida' | 'falhou'
    ai_enabled: bool | None
```

Na `service.py`:
- `receive_statement(db, scope, bank_account_id: str, filename: str, data: bytes, now: datetime) -> ReceivedStatement`
- `list_transactions(db, firm_id, client_id, *, statement_id: str | None = None, month: date | None = None) -> list[StoredTransaction]`, por extrato e na ordem do arquivo (`ordem`)
- `list_uploads(db, firm_id, client_id, month: date) -> list[UploadSummary]`
- `set_classification_state(db, firm_id, client_id, statement_id, state: str, ai_enabled: bool | None) -> None`, usado só pela INT-01

### 4.2 Núcleo: as 7 etapas, nesta ordem

As etapas 1 a 6 não gravam nada; recusa → `StatementRefusedError`.

| # | Etapa | Recusa | Mensagem |
|---|---|---|---|
| 1 | `len(data) > LASTRO_ENVIO_MB × 1024²` (padrão 20; `Settings.upload_max_mb`, `ge=1, le=20`) | `too_large` | O arquivo passa de 20 MB. Exporte um período menor. (com o valor configurado) |
| 2 | A conta é do cliente **e** está em uso no mês (`first_month <= mês <= last_month`, com nulo = sem limite), por `registry.service.find_client_bank_account` | `wrong_account` | Escolha uma das contas bancárias da lista. |
| 3 | `parsing.service.read_ofx(data)` | `unreadable` | o `.message` da LEI-01 |
| 4 | `parsed.bank_code` diferente do banco da conta; sem banco no arquivo → segue com aviso | `wrong_bank` | Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa. · aviso: O arquivo não diz de que banco é. Conferimos só o mês e as movimentações. |
| 5 | Alguma movimentação fora do mês da competência. Use o mês mais comum entre as fora do mês na mensagem | `wrong_period` | Este extrato tem movimentações de 10/2026, mas o envio é para 11/2026. Exporte de 01/11/2026 a 30/11/2026. |
| 6a | SHA-256 igual ao de um envio **desta conta** | `duplicate_file` | Este arquivo já foi recebido em 02/12/2026 às 14:05. Nada foi duplicado. (`recebido_em` do envio anterior, em horário de Brasília) |
| 6b | Já existe extrato desta conta neste mês | `already_received` | Já recebemos o extrato de 10/2026 da Conta movimento. Se precisar trocar, fale com o seu contador. |
| 7 | Grava numa transação: `envio` (com `conteudo` em `bytea`, decisão D8), `extrato` (`mes`, `banco`, `inicio`/`fim` do arquivo ou mín/máx das datas, `saldo_final_centavos` informativo, `soma_centavos`, `classificacao='aguardando'`) e `movimentacao` (`ordem` 1..N) | — | Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado! ("1 movimentação" no singular) |

- **Corrida:** dois envios ao mesmo tempo para a mesma conta e mês passam juntos pela etapa 6. A UNIQUE `(escritorio_id, conta_bancaria_id, mes)` da `0009` recusa o segundo. Capture o `IntegrityError` dessa restrição, faça rollback e devolva `already_received`.
- **`id_externo` repetido:** antes de gravar, busque os FITIDs do arquivo que a conta já tem (em outro mês) e os repetidos dentro do próprio arquivo. Grave só a primeira ocorrência e acrescente o aviso "N movimentações já tinham sido recebidas e foram ignoradas." Sem isso, a UNIQUE da `0009` vira erro 500.
- **Horário:** o Brasil não tem horário de verão desde 2019. `zoneinfo.ZoneInfo("America/Sao_Paulo")` funciona no contêiner; confira uma vez no `plan.md`.
- **Nome do arquivo:** só gravado (até 255 caracteres), nunca em log nem em mensagem (R9).
- **Saldo (D-G):** nunca recusa nada. O teste do c2 deixa a limitação escrita.

### 4.3 `registry` (funções novas, sem `membership`; a autorização é da porta)

- `find_client_bank_account(db, firm_id: str, client_id: str, account_id: str) -> BankAccountSummary | None`: `None` para id malformado, de outro cliente ou inexistente.
- `list_client_bank_accounts(db, firm_id: str, client_id: str, month: date) -> list[BankAccountSummary]`: as contas em uso no mês, na ordem de criação.

### 4.4 `access` (função nova)

```python
@dataclass(frozen=True, slots=True)
class ClientLinkScope:
    firm_id: str; client_id: str; period_id: str; month: date; link_id: str

async def resolve_client_link(db, code: str, now: datetime) -> ClientLinkScope: ...
```

Mesmos passos e mesma recusa (`InvalidClientLinkError`) do `open_client_link`. **Refatore o `open_client_link` para chamar o `resolve_client_link`** e depois buscar o nome: assim, quando o c10 da ACE-05 (cliente inativo, sem responsável) entrar, vale para as duas. Se o limitador do c11 da ACE-05 existir, as rotas novas passam por ele também.

### 4.5 Porta pública (`api/public_routes.py`)

| Rota | O que faz | Resposta |
|---|---|---|
| `GET /publico/{code}/bank-accounts` | `resolve_client_link` → `list_client_bank_accounts(month)` | 200 `[{bank_account_id, nickname, bank_code, bank_name}]` |
| `POST /publico/{code}/statements` (multipart: `bank_account_id` em `Form`, `file` em `UploadFile`) | `resolve_client_link` → `UploadScope(origin=LINK, link_id, member_id=None)` → `receive_statement(..., now=get_clock())` → `schedule_classification(...)` (seção 4.6) | 201 `{result: "recebido", message, transaction_count}` |

- **O escopo vem só do link** (c8 da ACE-05). Query e outros campos do corpo são ignorados.
- **Leia o arquivo com limite:** `await file.read(limite + 1)`, para não carregar um arquivo gigante inteiro na memória.
- **`ERROR_HANDLERS`:** `StatementRefusedError` → 413 (`too_large`), 409 (`duplicate_file`, `already_received`) ou 422 (o resto), com title "Arquivo não aceito" e detail igual ao `.message`. `InvalidClientLinkError` → o mesmo 404 da ACE-05 (title "Link inválido", detail "Este link não vale mais. Peça um novo ao seu contador.").
- **A resposta ao cliente nunca traz** ids de escritório, cliente, envio ou extrato, CNPJ, nem sugestão.

### 4.6 Gancho da classificação (para a INT-01 preencher)

Crie `src/lastro/api/statement_flow.py` só com:

```python
def schedule_classification(request: Request, background_tasks: BackgroundTasks,
                            firm_id: str, client_id: str, statement_id: str) -> None:
    """Agenda a classificação do extrato recebido (INT-01). Até a INT-01, não faz nada."""
```

A rota do POST chama essa função **depois** do `receive_statement` dar certo. A INT-01 só preenche o corpo, sem mexer na sua rota.

### 4.7 Documentos e geração

- `docs/modulos/uploads.md`: as 7 etapas, as mensagens e a exceção D8 (arquivo em `bytea` até a hospedagem).
- `docs/modulos/access.md` e `registry.md`: as funções novas.
- `ARCHITECTURE.md` §6: as linhas `uploads → api, review` e `access → api (resolve_client_link)`.
- `cd web && pnpm run gerar:api` no contêiner; versione `docs/api/openapi.json` e `web/src/api/schema.d.ts`.

## 5. Critérios → testes

| Critério | Teste | Como montar |
|---|---|---|
| c1 a c8 | `tests/uploads/test_uploads_receive.py::test_env01_*` (nomes na ficha) | `demo_world`; competência e link criados pela rota da ACE-05 como `contador_a`; o serviço chamado direto, com uma sessão do `Database` do `world.settings` e `use_firm` do ESC-1; `now = datetime(2026, 12, 2, 17, 5, tzinfo=UTC)` (14:05 em Brasília) |
| c2 | `::test_env01_saldo_so_informativo_limitacao_da_demo_ate_val01` | OFX alterados em `tmp_path` a partir do `synthetic_fixtures_dir` (tirar o bloco `<LEDGERBAL>`; tirar o `<STMTTRN>` do `F220920002`). O nome do teste diz que a conferência é da VAL-01 |
| c7 | `::test_env01_ilegivel_grande_ou_outra_conta_nao_grava` | PDF mínimo escrito no teste (`b"%PDF-1.4\n..."`); 21 MiB como `b"0" * (21 * 1024 * 1024)`; contagem nas 3 tabelas depois de cada caso |
| c9 a c13 | `tests/uploads/test_uploads_public_link.py::test_env02_*` | `world.app_client()` sem sessão; link por `POST /clients/{id}/links`; vencido com o relógio trocado; invalidado com `DELETE` |

## 6. Passo a passo

1. **Antes das 13h:** a ACE-05 (PR #104) mergeada; apagar a sua branch local `feat/ACE-05-...` com `git branch -D` (squash: o `hx` ainda a veria como aberta).
2. `hx feature start ENV-01`; empilhar DB-05, LEI-01 e HAR-06 (`git merge origin/feat/...`); `/planejar ENV-01`.
3. **Primeiro commit:** `uploads/contracts.py` e as assinaturas vazias. Empurrar e avisar no canal.
4. **T1:** testes c1 a c13 (commit só de testes).
5. **T2:** `registry` (`find_client_bank_account`, `list_client_bank_accounts`) e `uploads/repository.py`.
6. **T3:** núcleo, etapas 1 a 7 (c1 a c7).
7. **T4:** listagens e `set_classification_state` (c8).
8. **T5:** `resolve_client_link`, rotas públicas, tratadores e `statement_flow.py` (c9 a c13). **Às 21h, se não chegou aqui:** empurre o que tem e passe a T5 ao Caio com a nota de turno.
9. **T6:** docs, `gerar:api`, `hx verify`, `hx feature verify ENV-01`, `hx check-clean`, PR.

## 7. Armadilhas

- **`use_firm` na porta pública:** a sessão começa sem escritório; o `resolve_client_link` faz o `use_firm`, e daí em diante a RLS vale. Não chame nada do `registry` antes dele.
- **`python-multipart`:** sem ele, o FastAPI falha ao **definir** a rota com `Form`/`UploadFile`. Vem da DB-05.
- **Comparação de banco:** compare as strings de 3 dígitos (`"001"`), nunca `int`.
- **Mês da competência:** `scope.month` é o dia 1. Compare `(data.year, data.month)`.
- **`list_transactions` com `month`:** junta os extratos do mês de todas as contas, cada um na ordem do arquivo. A REV-01 usa assim.
- **Teste com 21 MiB:** monte em memória e passe direto ao serviço; pela rota, use `TestClient` com `files=`. Não escreva no repositório.

## 8. Fora do escopo

Envio pelo contador (ENV-03), vários arquivos por envio, PDF, conferência de saldo, troca de extrato já recebido, registrar tentativas recusadas (D11), fila (I-9), classificação (INT-01).

## 9. Pronto quando

- [ ] 13 critérios verdes; `hx verify` e `check-clean` verdes; OpenAPI regenerado.
- [ ] ACE-05 mergeada antes deste PR.
- [ ] Aviso no canal: "ENV-01 na developer: Caio (INT-01 e REV-01), rebase; Raissa, as rotas públicas da WEB-04 estão no schema".
