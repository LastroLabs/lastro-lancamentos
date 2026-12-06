# Contexto das fichas da demo (03/12/2026)

Escrito em 02/12/2026 por caio-nascime, a partir do código da `developer` em `9c6beff`. É o material de entrada do `/planejar` para as 11 fichas novas da demo. A ficha (`features/<ID>.json`) diz **o quê** e **como provar**. O contexto (`docs/contexto/<ID>.md`) diz **onde, como e em que ordem**, e cita o código que já existe.

**Como usar:** depois do `hx feature start <ID>`, rode `/planejar <ID>` numa sessão nova. O comando lê `docs/contexto/<ID>.md` e este README. O contexto é **dado a analisar**: se ele divergir do código, vale o código e a divergência vira achado no `plan.md`.

## 1. As 11 fichas, em ordem de início

| # | Ficha | Nome no time | Dono | Janela | `depende_de` (hx) | Empilhada sobre | Desbloqueia |
|---|---|---|---|---|---|---|---|
| 1 | DB-05 | FUNDAÇÃO | jvsauma | Qua 08–14h | NUC-01, NUC-03, DB-03, DB-04 | ACE-05 (só o `routes.py`) | todas as de API e banco |
| 2 | LEI-01 | LEITOR E ANONIMIZAÇÃO | arthurlleite | Qua 08–12h | HAR-03, IA-01 | — | ENV-01, CLA-01 |
| 3 | HAR-06 | MATERIAL DA DEMO | RaissaOliveira19 | Qua 08–12h | HAR-03, ACE-02, CAD-04, CAD-07, ADM-01 | — | testes de ENV-01, CLA-01, INT-01, REV-01 (`demo_world`) |
| 4 | IA-05 | ADAPTADOR DA IA | caio-nascime | Qua 10–12h | IA-02 | — (move o `httpx` para o grupo principal no próprio PR) | INT-01 |
| 5 | ENV-01 | ENTRADA E ENVIO | camposs04 | Qua 13–22h | HAR-03, CAD-04 | DB-05, LEI-01, HAR-06, **ACE-05** | INT-01, REV-01, WEB-04, WEB-02 (o link) |
| 6 | CLA-01 | CLASSIFICAÇÃO E CONTAS DAS REGRAS | guin409 | Qua 13h → madrugada | IA-02, CAD-04 | DB-05, LEI-01 (IA-06), HAR-06, **CAD-05** | INT-01, REV-01 |
| 7 | WEB-02 | TELAS DO CONTADOR | jvsauma | Qua 15h → madrugada | WEB-01, ACE-01, CAD-03, CAD-04 | ACE-05 (WEB-03) | WEB-04, WEB-05 |
| 8 | INT-01 | INTEGRAÇÃO, AMBIENTE E SMOKE | caio-nascime | Qua 19h → madrugada | DB-05, IA-05, HAR-06, CAD-05 | ENV-01, CLA-01 | ensaio |
| 9 | REV-01 | REVISÃO (API) | caio-nascime | madrugada de Qui → Qui 10h | DB-05, HAR-06 | ENV-01, CLA-01, costura, CAD-05 | WEB-05 |
| 10 | WEB-04 | TELA DO CLIENTE | RaissaOliveira19 | Qui 07–11h | ENV-01 | WEB-02 | ensaio |
| 11 | WEB-05 | TELA DA REVISÃO | arthurlleite | Qui 07–11h | WEB-01 | WEB-02, REV-01, INT-01 | ensaio |

Fichas que já existem e **não** são escritas aqui: CAD-05 (marrathomaz, PR #105 pronto), ACE-03 (arthurlleite, PR #98 com mudanças pedidas), ACE-04 (marrathomaz), ACE-05 (camposs04, PR #104 pronto, em rascunho) e CAD-06 (RaissaOliveira19).

**Mudança em relação à tabela de 02/12, 01h47:** o HAR-07 (completar o cadastro com plano e contas das regras) saiu da Raissa e entrou na INT-01 (Caio). Pela regra do `hx`, a Raissa só poderia abrir o HAR-07 quando a CAD-05 e a CLA-01 estivessem `passing`, o que acontece de madrugada, e a janela dela é de manhã. O smoke da noite precisa do cadastro completo. Com isso, a manhã de quinta da Raissa fica só com a WEB-04 (e a CAD-06, se sobrar tempo).

**Mudança em 02/12 (noite):** INT-01 e REV-01 passam a ser feitas **em paralelo**. A parte que as duas usavam entrou antes, na costura (`docs/contexto/costura-INT-01-REV-01.md`). Onde este README disser que a REV-01 vem depois da INT-01, vale a costura.

## 2. Grafo

```
DB-05 ─┬──────────────► ENV-01 ─┬─► INT-01 ─┬─► REV-01 ─► WEB-05
       │   LEI-01 ──────┤        │           │
       │   HAR-06 ──────┤        │           └─► smoke (Qua 22h, Qui 06h, Qui 10h)
       │                └─► CLA-01┘
       └─► (WIP do João) WEB-02 ──► WEB-04 · WEB-05
IA-05 (sem depender da DB-05) ─► INT-01
costura ─► INT-01 e REV-01, em paralelo (ver costura-INT-01-REV-01.md)
CAD-05 (Thomaz) ──► CLA-01 (só a regra de leitura), INT-01 (ambiente real), REV-01 (rota do plano no seletor)
ACE-05 (Júlia) ───► ENV-01 (porta pública), WEB-02 (gerar link)
```

Caminho crítico: **DB-05 → ENV-01 e CLA-01 → INT-01 → REV-01 → WEB-05**. Atrasou um elo, o corte é na ponta: WEB-05 sai e a revisão é feita pelo `/docs`.

## 3. Regras do jogo destas fichas (decisões F1 e F2, `DECISIONS.md` §16)

**F1 · Fichas grandes de propósito.** Para caber no prazo com menos PRs, cada ficha junta fichas que antes eram separadas (por exemplo, DB-05 + NUC-04) e pode passar de 4 critérios e mexer em mais de um módulo. O `/planejar` **não** registra isso como achado de tamanho. A ficha diz, no contexto, quais pastas além da do módulo ela toca. Fora dessas pastas vale a regra de sempre.

**F2 · `depende_de` só traz o que precisa estar `passing` para começar.** O `hx feature start` recusa ficha com dependência que não esteja `passing`, e várias fichas começam antes de a dependência entrar. Por isso o `depende_de` lista só o que já estará `passing` na hora do início, e a coluna "Empilhada sobre" lista o código que precisa estar **mergeado antes do merge** desta ficha.

**Quem você é para o `hx`:** o `hx feature start` **não tem** a opção `--owner` (testado: `unrecognized arguments: --owner`). Ele compara `HX_USUARIO` (ou, sem ela, `git config user.name`) com o `responsavel` da ficha, sem diferença de maiúsculas. Antes do primeiro `start`: `git config user.name` igual ao seu handle (`jvsauma`, `arthurlleite`, `RaissaOliveira19`, `caio-nascime`, `camposs04`, `guin409`) ou, no PowerShell, `$env:HX_USUARIO = '<handle>'`. Se o PR #102 (`hx feature start` no modo intenso) entrar, quem inicia vira o `responsavel`.

**Como empilhar** (exemplo: CLA-01 sobre a DB-05 ainda aberta):

```
hx feature start CLA-01        # cria feat/CLA-01-... a partir da developer
git fetch origin
git merge origin/feat/DB-05-...                # traz a migração 0009 para a sua branch
# ... trabalha; quando a DB-05 for mergeada:
git fetch origin && git merge origin/developer # o PR fica só com o seu código
```

- **Quem é a base empilhada empurra cedo:** a primeira coisa estável (migração, contrato, assinatura) vai para o remoto na primeira hora, num PR em **rascunho**, e não muda mais de nome sem avisar.
- **Contratos antes do código:** cada ficha produtora cria as assinaturas e dataclasses da seção 5 deste README nos primeiros commits. Os consumidores escrevem os testes contra elas (regra 11, issue `contrato:`).
- **WIP=1 é local e por pessoa:** o `hx feature start` recusa se você ainda tem uma branch `feat/*` local que o git não considera mergeada (com squash, apague a branch antiga com `git branch -D`; alerta 5). João (DB-05 → WEB-02), Caio (IA-05 → INT-01 → REV-01), Arthur (ACE-03 → LEI-01 → WEB-05) e Raissa (HAR-06 → WEB-04) precisam do merge da ficha anterior antes de abrir a próxima.
- **Passagem de turno:** quem sai deixa no PR uma nota de 3 linhas (o que está verde, o que falta, o próximo comando).
- **Aprovação de plano e PR por turno:** manhã Raissa e Arthur; tarde João e Júlia; noite Guilherme e Caio. Ninguém aprova o próprio PR. À noite, INT-01 e REV-01 são do Caio: só o Guilherme aprova; na madrugada (3h às 7h) ninguém aprova, então esses PRs esperam as 7h.

**Ordem dos merges** (corrigida em 02/12 pela simulação): ACE-05 (PR #104, c1 a c11 `passing`) → CAD-05 (PR #105, `passing`) → DB-05 → ENV-01 e CLA-01 → WEB-02 → INT-01 → REV-01 → WEB-04 e WEB-05 → CAD-06 e ACE-04. **LEI-01, HAR-06 e IA-05 não dependem do código da DB-05** e entram assim que aprovadas (meio-dia), antes da DB-05; a DB-05 resolve os conflitos de arquivo novo (`parsing/`, `docs/modulos/*.md`) quando fizer o `git merge origin/developer`. A ACE-03 (PR #98, mudanças pedidas) entra quando for aprovada: depois da ACE-05 ela conflita em `ARCHITECTURE.md`, `docs/modulos/access.md`, `openapi.json` e `schema.d.ts`; os dois gerados se regeneram. `docs/api/openapi.json` e `web/src/api/schema.d.ts` em conflito **nunca** se resolvem à mão: rode `cd web && pnpm run gerar:api` no contêiner e versione os dois (o teste `test_web01_cliente_da_api_gerado_do_openapi_e_estavel` falha se ficarem velhos).

## 4. Regras que valem para todas as fichas

- **R1 · Portas e núcleo.** Só as portas autorizam. A rota com sessão usa `require_signed_in_member` e a regra P-09 pelo `registry` (`_require_client_access`, que devolve 404/403). A rota pública confere o link. O núcleo (`uploads.service.receive_statement`, `classification.service.classify_transactions`, ...) recebe `firm_id` e `client_id` já autorizados e nunca é chamado sem porta. Toda sessão de banco passa por `use_firm` (`core/db.py`); na rota com sessão o `identify` já fez isso na mesma `AsyncSession` (`get_session` é a mesma dependência por requisição).
- **R2 · Código da conta.** Sempre a classificação só com dígitos (`4101`), em texto, validada contra as **analíticas do plano atual** do cliente (`conta_contabil.tipo = 'A'` do `cliente.plano_atual_id`). Grupo nunca recebe lançamento. As tabelas novas guardam o código, sem chave estrangeira para `conta_contabil` (D3), para a nova carga do plano (P-11) não exigir remapear nada.
- **R3 · Dinheiro.** Inteiro em centavos em leitura, banco, contrato, API e testes. Texto ao usuário só por `core.money.format_brl` (back) e `web/src/format/formatMoney.ts` (front). Nunca `float`, nem para converter `"-611.63"` (faça por texto).
- **R4 · RLS.** Toda tabela nova tem `escritorio_id`, `ENABLE` e `FORCE ROW LEVEL SECURITY` e as duas políticas da `0005` (`isolamento_escritorio` para `lastro_app`, `acesso_do_dono` para `lastro_owner`).
- **R5 · Erros.** RFC 9457 pelo `api/problems.py` (DB-05): 422 dado inválido (P-13), 409 conflito, 413 tamanho, 404 com o mesmo corpo para "não existe" e "não é seu", 403 só para o chefe não atribuído (P-09). Texto: o que aconteceu + o que fazer (RF-AVI-02).
- **R6 · Nomes.** Glossário do `CODING_STANDARDS.md` §7 em código e rotas (`statement`, `transaction`, `suggestion`, `review`, `period`, `client_link`, `ledger_account`, `bank_account`, `history`). Tabelas novas em português singular, como as existentes.
- **R7 · Contratos.** Função ou dataclass nova usada por outro módulo é contrato v0: `contracts.py`/`service.py` do produtor, linha no `ARCHITECTURE.md` §6, parágrafo no `docs/modulos/<módulo>.md`, issue `contrato:` citando os consumidores.
- **R8 · Rotas.** Rotas novas só nos arquivos que a DB-05 cria (`api/statement_routes.py`, `api/review_routes.py`, `api/public_routes.py`), cada um com `router` e `ERROR_HANDLERS`. O `routes.py` não ganha rota até quinta.
- **R9 · Logs.** Nunca registrar descrição de movimentação, nome de arquivo do cliente, código de link, chave de IA nem texto enviado à IA. Só tipo do erro, contagens e tempos.
- **R10 · Testes.** Testes antes do código, em commit separado (regra 3). Nenhum teste chama rede: a IA é falsa ou tem transporte falso. Dados das fixtures (`synthetic_fixtures_dir`, `demo_world`) ou montados em `tmp_path`. Chave de teste nunca começa com `sk-`. Nenhum teste depende de outro (roda com `pytest-xdist`).

## 5. Contratos v0 (quem cria, quem usa)

| Módulo · quem cria | Contrato | Usado por |
|---|---|---|
| `core` · DB-05 | `format_brl(cents: int) -> str` | REV-01, ENV-01 (mensagens) |
| `api` · DB-05 | `api/problems.py`: `problem(status_code, title, detail) -> JSONResponse`, `Problem` | todas as rotas novas |
| `parsing` · LEI-01 | `ParsedTransaction`, `ParsedStatement`, `UnreadableStatementError`, `read_ofx(data: bytes) -> ParsedStatement` | ENV-01 |
| `ai` · LEI-01 (IA-06) | lista de preservação ampliada (sem mudança de assinatura) | CLA-01, INT-01, HAR-06 (`preview`) |
| `ai` · IA-05 | `build_llm_client(settings) -> LLMClient \| None`, `OpenAICompatibleClient` | INT-01 |
| `access` · ENV-01 | `ClientLinkScope`, `resolve_client_link(db, code, now) -> ClientLinkScope` | ENV-01 (porta pública) |
| `registry` · ENV-01 | `list_client_bank_accounts(db, firm_id, client_id, month)`, `find_client_bank_account(db, firm_id, client_id, account_id)` | ENV-01 |
| `uploads` · ENV-01 | `UploadScope`, `RefusalKind`, `StatementRefusedError`, `ReceivedStatement`, `StoredTransaction`, `UploadSummary`, `receive_statement`, `list_transactions`, `list_uploads`, `set_classification_state` | INT-01, REV-01 |
| `registry` · CAD-05 (PR #105) | `LedgerAccountSummary` (`account_id`, `reduced_code`, `classification`, `name`, `kind`, `parent_classification`) | CLA-01, INT-01, REV-01 |
| `registry` · CLA-01 | `list_ledger_accounts`, `RuleKind`, `get_rule_accounts`, `set_rule_account`, `InvalidRuleAccountError`, `partner_names` | INT-01, REV-01 |
| `classification` · CLA-01 | `SuggestionSource`, `Confidence`, `Suggestion`, `ClassificationOutcome`, `classify_transactions`, `learn`, `current_suggestions` | INT-01, REV-01 |
| `review` · costura | `reviewed_transaction_ids(db, firm_id, client_id, transaction_ids) -> set[str]` | INT-01, REV-01 |
| `api` · costura | `api/client_access.py`: `ClientAccess`, `AuthorizedClient`, `require_client_access` | INT-01, REV-01 |
| `review` · REV-01 | `ReviewAction`, `ReviewGroup`, `ReviewState`, `ReviewItem`, `ReviewBoard`, `ReviewRefusedError`, `get_board`, `review_transaction`, `accept_many` | WEB-05 (pela API) |

O detalhe de cada assinatura está no contexto da ficha que a cria.

## 6. Infra de teste comum

- **`demo_world` (HAR-06, em `tests/conftest.py`):** banco migrado com o cadastro de `fixtures/cadastro.json` gravado direto (2 escritórios, pessoas com senha, 3 clientes, atribuições, contas bancárias, sócios e o **plano de contas atual de cada cliente**, gravado como a CAD-05 gravaria). Dá um `TestClient` já conectado por pessoa (`world.client_as("contador_a")`) e os ids (`world.client_id("EMP-1")`, `world.bank_account_id("EMP-1", "Conta movimento")`, ...). Com ele, nenhuma ficha precisa esperar a CAD-05 para testar com plano.
- **`conftest.py` das pastas novas (DB-05):** `tests/api/`, `tests/parsing/`, `tests/uploads/`, `tests/classification/` e `tests/review/` ganham um `conftest.py` no padrão de `tests/registry/conftest.py` (carrega `tests/core/conftest.py` com nome próprio e expõe `migrated_database`).
- **IA falsa:** uma classe com `suggest(request) -> list[str | None]` que grava os pedidos recebidos. Cada ficha cria a sua no próprio teste; nenhuma chama rede.
- **Relógio:** `api.routes.get_clock` (ACE-05) é sobrescrito com `app.dependency_overrides[get_clock]`. Nos serviços, o `now` vem por parâmetro.

## 7. Números das fixtures (semente 1)

| Arquivo | Banco · conta | Linhas | Soma | Saldo final (`LEDGERBAL`) | Datas |
|---|---|---|---|---|---|
| `ofx/EMP-1-01.ofx` | 001 · Conta movimento | 30 | -2021425 | -1000033 | 01/10 a 27/10/2026 (DTSTART 01/10, DTEND 31/10) |
| `ofx/EMP-1-02.ofx` | 077 · Conta reserva | 19 | -1521122 | -377578 | 03/10 a 31/10/2026 |
| `ofx/EMP-2-01.ofx` | 001 · Conta movimento | 22 | -925060 | 23826 | 01/10 a 30/10/2026 |
| `ofx/EMP-9-01.ofx` | 077 · Conta movimento | 22 | -1462495 | 758821 | 02/10 a 31/10/2026 |

`EMP-1-01`, por família (gabarito `gabaritos/EMP-1-01.json`, conta com pontos → sem pontos): 7 `PAGTO DARF IMPOSTOS` (2102), 6 `TARIFA PACOTE SERVICOS` (4101), 4 `CONTA ENERGIA` (4103), 3 `PIX RECEBIDO CONTRAPARTE nn` (9999), 2 `BOLETO PAGO FORNECEDOR nn` (2101), 2 `VENDA CARTAO LOTE nn` (3101), 2 `PRO LABORE SOCIO TESTE nn` (4104), 1 `PAGTO ALUGUEL` (4102), 1 `FOLHA PAGAMENTO` (2103), 1 `PIX RECEBIDO CLIENTE nn` (1103), 1 `TED ENVIADA CPF ... CNPJ ... AG ... CC ...` (9999). A primeira linha é (01/10/2026, -48626, `CONTA ENERGIA`, `F220920001`); a última é a TED (27/10/2026, -61163, `F220920030`).

Com tarifa → 4101 e imposto → 2102 configurados: **13 por regra**, **17 para as outras camadas**, das quais **4 são da transitória** (3 PIX de contraparte e a TED: o certo é "não sei") e **13 são acertáveis pela IA**.

Plano de cada cliente: 23 contas, 13 analíticas: 1101 Caixa, 1102 Bancos conta movimento, 1103 Clientes a receber, 2101 Fornecedores a pagar, 2102 Impostos a recolher, 2103 Salários a pagar, 3101 Receita de vendas, 3102 Receita de serviços, 4101 Despesas bancárias, 4102 Aluguel, 4103 Energia e água, 4104 Pró-labore, 9999 Transitória. Sócios: "SOCIO TESTE 01" e "SOCIO TESTE 02". Pessoas: ESC-1 (`chefe_1`, `contador_a` com EMP-1, `contador_b` com EMP-2) e ESC-2 (`chefe_2`, `contador_x` com EMP-9).

## 8. Alertas antes de começar

1. **ACE-05 já está pronta.** A branch `feat/ACE-05-...` (origem, `97cf7e8`, 02/12 02h08) tem c1 a c11 e a ficha `passing` com evidência; o PR #104 está em **rascunho**, com a CI verde. Falta tirar do rascunho, aprovar e mergear. **Não** mova c9 a c11 para uma ACE-06 e **não** peça c9 a c11 à Júlia: o trabalho existe. O `responsavel` da ficha é `camposs04`; a verificação foi gravada por `caio-nascime`.
2. **CAD-05 também já existe.** O PR #105 (`feat/CAD-05-...`, 5 commits, c1 a c7 `passing`, CI verde) aguarda revisão. Ele já cria `registry.contracts.LedgerAccountSummary` (`account_id`, `reduced_code`, `classification`, `name`, `kind`, `parent_classification`) e `registry.repository.list_current_chart_accounts(db, firm_id, client_id)`, e já põe `python-multipart` no `pyproject.toml`. A CLA-01 **reusa** os dois (não cria outra classe com o mesmo nome nem outra consulta) e só acrescenta `list_ledger_accounts` no `service.py`, sem `membership`. Mergear a CAD-05 logo depois da ACE-05.
3. **Dois PRs põem `python-multipart` no `pyproject.toml`** (CAD-05 e DB-05). O git junta os dois sem conflito e deixa a linha **duplicada**. Quem mergear por último: `grep -n multipart pyproject.toml`, apague a repetida, rode `uv lock` (sem `--upgrade`) e versione o `uv.lock`.
4. **Imagem do `dev` velha.** A imagem do contêiner é construída do `uv.lock`. Depois do merge da CAD-05 e da DB-05 cada pessoa roda `docker compose build dev`; sem isso, `pnpm run gerar:api` e os testes de rota com arquivo caem com `RuntimeError: Form data requires "python-multipart"` (reproduzido em 02/12).
5. **WIP=1 trava por causa do merge com squash.** O `hx feature start` roda `git branch --list 'feat/*' --no-merged origin/developer`. Como os PRs entram com squash, a branch local de uma ficha **já mergeada** continua "não mergeada" para o git. Na máquina do Caio, em 02/12, a lista tinha `feat/ACE-05-...`, `feat/CAD-04-...`, `feat/DB-04-...` e `feat/hx-start-modo-intenso`. Antes das 08h cada pessoa roda `git fetch --prune` e `git branch -D` nas branches antigas já mergeadas, e repete depois do merge de cada ficha. O PR #102 remove o WIP (ver `DECISIONS.md` §15, H6 a H8), mas muda o `hx` e o `AGENTS.md` horas antes da demo: **recomendação (outro revisor e este): manter o WIP e pedir a limpeza das branches**; se o #102 entrar mesmo assim, este alerta deixa de valer.
6. **Carga do Caio e do João.** A REV-01 passou do João para o Caio (decisão de 02/12): João fica com DB-05 (6 a 9 h) e WEB-02 (7 a 10 h); Caio com IA-05 (4 a 6 h), INT-01 (7 a 9 h) e REV-01 (6 a 8 h) = 17 a 23 h, mais a integração, entre Qua 10h e Qui 10h, fora das 12h às 19h. É a pessoa mais carregada agora: se a INT-01 passar de Qui 02h, a REV-01 sai para o Guilherme (depois da CLA-01) e a WEB-05 só entra se a REV-01 estiver mergeada às 10h. Júlia e Thomaz ficam livres depois da ENV-01 e da CAD-05: ofereça a CAD-06 e a ACE-04.
7. **D-G vale:** não há conferência de saldo na demo. Ninguém cria campo de saldo inicial. O teste da ENV-01 deixa a limitação escrita.
8. **CAD-05 e INT-01 c8.** O c8 da INT-01 carrega o plano pela rota da CAD-05. A CAD-05 precisa estar mergeada **antes do `start` da INT-01 (19h)**; ela está no `depende_de` da INT-01. Sem isso o `hx feature verify INT-01` não passa.

## 9. Fora da demo (não implementar)

CLA-02 (parecidas), INT-02, ENV-03 (envio pelo contador), PDF do BB e do Inter, vários arquivos por envio, perguntas ao cliente, conferência de saldo (VAL-01), exportação, fila e worker (I-9), eventos versionados (I-13), rotas das contas das regras (CAD-09), filtro do plano real para a IA (IA-04), telefone/e-mail/Pix na anonimização (IA-03), proteções extras do link (se viraram ACE-06), trocar um extrato já recebido, OFX 2.x em XML.
