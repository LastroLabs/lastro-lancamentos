# Costura da INT-01 com a REV-01: guia para quem implementa

Escrito em 02/12/2026 a partir da branch `chore/costura-int01-rev01`, que sai da `developer` em `964ac21`. Vale para quem implementa a **INT-01** (integração, ambiente e smoke) e a **REV-01** (revisão pela API). Complementa `docs/contexto/INT-01.md` e `docs/contexto/REV-01.md`; onde este guia diverge deles, vale este guia (seção 6).

## 1. Para que serve

Antes da costura, a REV-01 só podia começar depois do merge da INT-01. Duas peças eram das duas fichas ao mesmo tempo:

- a definição de **movimentação revisada**: a INT-01 precisa dela para não classificar de novo o que o contador já decidiu; a REV-01, para contar o progresso do quadro;
- a **regra de acesso P-09** nas rotas novas, que ficam fora de `routes.py` (R8).

Escritas por duas pessoas, as duas peças davam conflito de merge em `review/repository.py`, `review/service.py`, `ARCHITECTURE.md` e `docs/modulos/review.md`. Isso foi testado em 02/12, simulando as duas branches. A costura entra na `developer` antes e as duas fichas só a **usam**. Com isso, INT-01 e REV-01 andam em paralelo, cada uma em seus arquivos.

A costura não depende da ENV-01 nem da CLA-01. Ela não muda nenhum critério de nenhuma ficha.

## 2. O que a costura entrega

| Peça | Onde | Para quem |
|---|---|---|
| `reviewed_transaction_ids` | `src/lastro/review/service.py` (consulta em `repository.py`) | INT-01 e REV-01 |
| `AuthorizedClient`, `require_client_access`, `ClientAccess` | `src/lastro/api/client_access.py` | rotas da INT-01 (`statement_routes.py`) e da REV-01 (`review_routes.py`) |
| O modelo `Review` passa a carregar `uploads.models` | `src/lastro/review/models.py` | REV-01, ao gravar revisões pelo ORM |
| 25 testes | `tests/review/test_review_reviewed_ids.py`, `tests/api/test_api_client_access.py` | nenhuma ficha edita estes testes |

## 3. `reviewed_transaction_ids`: quais linhas já foram revisadas

```python
from lastro.review.service import reviewed_transaction_ids

reviewed: set[str] = await reviewed_transaction_ids(db, firm_id, client_id, transaction_ids)
```

**Regra:** uma movimentação é **revisada** quando tem **alguma** linha em `revisao`, com qualquer ação: `aceitar`, `trocar` ou `pendente`. Uma linha deixada pendente conta como revisada.

| Situação | Resposta |
|---|---|
| Várias revisões da mesma linha | conta uma vez |
| Lista vazia | `set()` |
| Id repetido na entrada | aparece uma vez |
| Id malformado (`"abc"`, `""`) ou que não existe | ignorado, sem erro |
| Id de outro cliente ou de outro escritório | ignorado |
| Id em outra grafia (maiúsculas, sem hífen, `UUID`) | aceito; volta em texto canônico (minúsculas, com hífens) |
| Linha revisada, mas que não estava na pergunta | não volta |
| `firm_id` ou `client_id` malformado | `set()` |
| Sessão sem `use_firm` | `set()`, porque a RLS esconde tudo (ver armadilha 1) |

**Transação:** a função só lê e **não faz commit**. Ela também enxerga uma revisão que quem chama gravou e ainda não confirmou.

**Quem chama** já autorizou o acesso ao cliente (R1) e já chamou `use_firm` na sessão. Numa rota com sessão, o `require_signed_in_member` já fez isso.

### 3.1 Na INT-01: `classify_statement` (c5)

A tarefa em segundo plano não tem requisição. Ela abre a própria sessão e usa a função para tirar as linhas revisadas antes de classificar:

```python
async with database.sessionmaker() as db:
    await use_firm(db, UUID(firm_id))                      # sem isto, tudo some (armadilha 1)
    lines = await uploads.list_transactions(db, firm_id, client_id, statement_id=statement_id)
    reviewed = await reviewed_transaction_ids(db, firm_id, client_id, [t.transaction_id for t in lines])
    to_classify = [t for t in lines if t.transaction_id not in reviewed]
    ...
```

No c5, as 14 linhas revisadas ficam de fora e a IA recebe as outras 16. A função devolve os ids em texto canônico, então a comparação por texto só funciona se os ids de `list_transactions` também vierem assim (`str(UUID)`). Confira isso quando a ENV-01 for implementada; se vierem em outra grafia, normalize com `str(UUID(x))` antes de comparar.

### 3.2 Na REV-01: `reviewed_count` do quadro (c1, c2)

```python
lines = await uploads.list_transactions(db, firm_id, client_id, month=month)
reviewed = await reviewed_transaction_ids(db, firm_id, client_id, [t.transaction_id for t in lines])
reviewed_count = len(reviewed)
total_count = len(lines)
```

Para o **estado** de cada linha (`aceita`, `trocada`, `pendente`), a REV-01 precisa da **última** revisão. Isso é outra consulta, que a REV-01 cria no mesmo `review/repository.py`. Ela fica **abaixo** das funções da costura e **não** altera as que já existem (seção 5).

## 4. `AuthorizedClient`: a regra P-09 nas rotas novas

### 4.1 Como dependência (prefira esta forma)

```python
from lastro.api.client_access import AuthorizedClient

@router.post("/clients/{client_id}/transactions/{transaction_id}/review")
async def review_one(
    access: AuthorizedClient,
    transaction_id: str,
    body: ReviewRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> ReviewItemResponse:
    item = await review.review_transaction(
        db, access.firm_id, access.client_id, transaction_id,
        body.action, body.account_code, access.member_id, now,
    )
    ...
```

O que ela garante, coberto pelos testes:

- **Ordem da P-09 (item 5):** 401 sem sessão → 404 (inexistente, malformado, de outro escritório ou de outra carteira) → 403 (chefe do mesmo escritório que não é o responsável). Tudo isso **antes** de validar o corpo e os parâmetros de consulta. Uma checagem feita dentro da rota não consegue isso, porque o FastAPI valida o corpo antes de chamar a rota.
- **404 sempre igual,** seja qual for o motivo (P-01). O 403 não traz nenhum dado do cliente.
- **Sem cache:** reatribuir o cliente revoga o acesso já na próxima requisição (I-5).
- **`ClientAccess`:**
  - `firm_id`: o escritório da sessão. A sessão `db` da mesma requisição já está com `use_firm` desse escritório; o FastAPI reaproveita a mesma sessão em todas as dependências.
  - `client_id`: em texto canônico, mesmo que o caminho venha em maiúsculas. Use este valor, e não o do caminho, ao chamar os serviços.
  - `member_id`: o membro conectado. É o autor da revisão na REV-01.

As respostas 404 e 403 saem dos tratadores que o app já registra (`routes.EXCEPTION_HANDLERS`). Não registre outro tratador para elas.

### 4.2 Como função

```python
access = await require_client_access(db, member, client_id)
```

Faz a mesma checagem e devolve o mesmo `ClientAccess`. Use só em rota **sem corpo e sem parâmetro obrigatório**, porque ela roda depois da validação do FastAPI.

### 4.3 Onde cada ficha usa

| Ficha | Rota | Forma |
|---|---|---|
| INT-01 | `GET /clients/{client_id}/statements?period=MM/AAAA` | `AuthorizedClient` (armadilha 3) |
| INT-01 | `POST /clients/{client_id}/statements/{statement_id}/classify` | `AuthorizedClient`; depois, extrato de outro cliente → 404 com o mesmo corpo (c6) |
| REV-01 | `GET /clients/{client_id}/review?period=MM/AAAA` | `AuthorizedClient` |
| REV-01 | `POST /clients/{client_id}/transactions/{transaction_id}/review` | `AuthorizedClient` |
| REV-01 | `POST /clients/{client_id}/review/accept` | `AuthorizedClient`; id de outro cliente no lote → 404 e nada gravado (c7) |

Os testes de acesso das fichas (INT-01 c6 e REV-01 c7) continuam sendo das fichas: a costura não os substitui.

## 5. Quem mexe em quê depois da costura

| Arquivo | INT-01 | REV-01 |
|---|---|---|
| `api/statement_flow.py`, `api/statement_routes.py` | cria | — |
| `tools/demo.py`, `tools/harness.py`, `tests/harness/test_demo_smoke.py` | altera | — |
| `api/review_routes.py`, `review/contracts.py` | — | cria |
| `review/service.py`, `review/repository.py` | só importa | acrescenta funções **abaixo** das da costura |
| `api/client_access.py`, `tests/review/test_review_reviewed_ids.py`, `tests/api/test_api_client_access.py` | não edita | não edita |
| `ARCHITECTURE.md` §6 | a linha `review → api` já existe | acrescenta a linha do quadro (`review → web`, pela API) |
| `docs/api/openapi.json`, `web/src/api/schema.d.ts` | regenera | regenera |

**Arquivos gerados:** se `openapi.json` e `schema.d.ts` derem conflito, quem mergear por último roda `cd web && pnpm run gerar:api` no contêiner. Nunca resolva à mão.

**Ordem dos merges:**
1. costura;
2. ENV-01 e CLA-01;
3. INT-01 e REV-01, em qualquer ordem. O passo 7 do smoke aceita OK ou `PULADO`.

## 6. O que mudou em relação aos contextos de 02/12

Os três arquivos de contexto (`README.md`, `INT-01.md` e `REV-01.md`) já foram atualizados no mesmo PR da costura. Em resumo:

- **`docs/contexto/INT-01.md`, §4.2 e T2:** a INT-01 **não** cria mais `reviewed_transaction_ids`, que já está na `developer`. A T2 sai do plano.
- **`docs/contexto/REV-01.md`, §2 e §6, passo 1:** a REV-01 **não** espera o merge da INT-01. Ela começa a partir da `developer` com a costura e empilha a ENV-01 e a CLA-01.
- **Os dois contextos** sugerem promover `_membership` de `routes.py` ou copiar as 6 linhas. Não faça nenhum dos dois: use `api/client_access.py`.

## 7. Armadilhas

1. **Esquecer `use_firm` numa sessão aberta à mão** (a da tarefa em segundo plano da INT-01). Nada falha: a RLS esconde todas as linhas e a função responde `set()`. Na INT-01, isso faria a classificação refazer linhas já revisadas. O c5 pega esse erro.
2. **Parâmetro do caminho com outro nome.** `AuthorizedClient` lê `{client_id}` do caminho. Com outro nome (`{id}`, `{cliente_id}`), o FastAPI passa a procurar `client_id` na consulta e responde 422 antes de autorizar.
3. **O 422 padrão do FastAPI sai em inglês e fora do RFC 9457.** Exemplo, conferido: `{"detail":[{"type":"missing","loc":["query","period"],"msg":"Field required"}]}`. Não há tratador de `RequestValidationError` no app, e isso fere o RF-AVI-02. Para ter as mensagens das fichas, declare o campo de forma permissiva e valide no serviço ou na rota com `problem(...)`:
   - INT-01: `period: str | None = None` → "Informe a competência no formato MM/AAAA.";
   - REV-01: `action: str` no corpo → "Escolha aceitar, trocar ou pendente.".

   Mesmo assim, a ordem fica certa: o acesso continua respondendo antes.
4. **Importação circular.** `client_access.py` importa `routes.py` (para `require_signed_in_member`). Nunca importe `client_access` dentro de `routes.py`.
5. **Mudar o significado de "revisada"** (por exemplo, deixar `pendente` de fora) quebra o c5 da INT-01 ou o c1 da REV-01. Abra issue `contrato:` antes e avise as duas fichas.
6. **Gravar `Review` por um caminho que não carrega o modelo.** `review/models.py` já carrega `uploads.models`. Não remova esse import: sem ele, o primeiro `flush` falha com `NoReferencedTableError`.

## 8. Pendências da costura

- **Exceção F4 do `DECISIONS.md`:** ela autoriza `review/models.py` a importar só `access` e `registry`. A costura passa a importar também `uploads.models`. A exceção precisa ser ampliada pelo aprovador (camposs04) ou por quem aprovar o PR.
- **CLA-01:** `classification/models.py` não carrega `uploads.models`, e `sugestao` aponta para `movimentacao`. A gravação da CLA-01 funciona, mas `pytest tests/classification tests/access/test_identity_schema.py` falha com `NoReferencedTableError` (reproduzido na branch dela em 02/12). A correção é a linha `import lastro.uploads.models` nesse arquivo, feita pela CLA-01.
- **Custo da checagem:** `require_client_access` usa `registry.get_client`, que também lê os sócios do cliente. É uma consulta a mais por requisição, aceitável na demo. Trocar por uma leitura só de acesso se o `registry` ganhar uma função pública para isso.

## 9. Como conferir

```
. .\tools\hx.ps1
hx verify
```

Os 25 testes da costura têm de continuar verdes no `hx verify` das duas fichas. Se algum quebrar, quem quebrou foi a mudança da ficha, não o teste: **não edite os testes da costura** (regra 3 do `AGENTS.md`).
