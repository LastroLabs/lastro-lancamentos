# Módulo `registry`: CNPJ (CAD-01), cliente (CAD-03), contas bancárias (CAD-04), sócios (CAD-07), esquema (DB-02, DB-04), plano de contas em TXT (CAD-02) e carga do plano (CAD-05)

`src/lastro/registry/` reúne o domínio de cadastro do cliente (cliente, contas bancárias, sócios, plano de contas e configuração). A **CAD-01** entrega a validação e normalização pura de CNPJ numérico e alfanumérico (padrão julho/2026, IN RFB nº 2.229/2024), sem acesso a banco nem HTTP. Decisões em `planos/CAD-01/plan.md`.

## Contrato público (versão 0)

- **Função:** `validate_cnpj(cnpj: str) -> CnpjValidationResult` em `lastro.registry.service`
- **Tipo de retorno:** `CnpjValidationResult` (`@dataclass(frozen=True, slots=True)`) em `lastro.registry.contracts`

```python
from lastro.registry.service import validate_cnpj

result = validate_cnpj(raw_cnpj)
```

| Campo | Tipo | Semântica |
|---|---|---|
| `is_valid` | `bool` | `True` quando o formato e os dois dígitos verificadores passam; `False` caso contrário |
| `normalized` | `str \| None` | 14 caracteres ASCII maiúsculos, sem máscara, quando válido; `None` quando recusado |
| `error_message` | `str \| None` | `None` quando válido; mensagem oficial em português simples quando recusado |

### Mensagens oficiais

| Situação | `error_message` |
|---|---|
| Entrada vazia ou só com espaços | `"Informe o CNPJ do cliente."` |
| Tamanho errado, caractere fora do padrão, máscara mal posicionada, 14 caracteres iguais ou dígito verificador incorreto | `"O CNPJ informado não é válido. Confira os números."` |

> **Versionamento (v0):** qualquer mudança de campo, assinatura ou mensagem oficial deve avisar o responsável pela `CAD-03` (`caio-nascime`), consumidora direta deste contrato.

## Regras de validação e normalização

- Remove espaços nas bordas (`.strip()`) antes de verificar se a entrada está vazia.
- Aceita apenas caracteres ASCII (`re.ASCII`), normalizando letras para maiúsculas:
  - sem máscara: `^[A-Z0-9]{12}[0-9]{2}$`
  - máscara oficial exata: `XX.XXX.XXX/XXXX-XX` (com letras/dígitos nas 12 primeiras posições e apenas dígitos nos 2 verificadores).
- Recusa sequências com todos os 14 caracteres idênticos (ex.: `00.000.000/0000-00`).
- Calcula os dois dígitos verificadores pelo Módulo 11 com `ord(char) - 48` (unificando numérico e alfanumérico), pesos `(5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)` e `(6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)`.

## Consumidores e impactos conhecidos

- **CAD-03 (consumidora direta):** `register_client` usa `result.error_message` direto, sem duplicar a string.
- **DB-01 (`cliente.cnpj_normalizado`):** a persistência precisa aceitar 14 caracteres alfanuméricos em texto (`TEXT`), nunca inteiro nem restrição apenas de dígitos.
- **P-13 (status HTTP de dado inválido):** 422, aprovada em 25/11 (`docs/decisoes/DECISIONS.md`). Este contrato devolve apenas a mensagem de erro; a tradução para status HTTP (RFC 9457) pertence à camada `api/`.
- **`tools/harness.py` (`check-clean`):** a função `cnpj_valido` do harness é propositalmente separada de `src/lastro/` (o código de produção não importa `tools/`). A `HAR-04` trata a parte alfanumérica no harness; manter atenção para que as duas regras não divirjam.
- **Demais contratos de `registry`:** os contratos `registry → classification/export` seguem `[definir]` em `ARCHITECTURE.md` (seção 10).

## Armadilhas

- **Não commitar literais de CNPJ com DV válido:** em testes e exemplos escritos, gere o DV em tempo de execução ou use exemplos com DV inválido (`docs/SECURITY.md` §3).
- **Pontuação fora do lugar não é removida:** o validador não faz `re.sub` genérico de não-alfanuméricos para evitar aceitar caracteres inválidos (como `#`) ou máscaras quebradas.
- **Sem acoplamento com HTTP ou banco:** `src/lastro/registry/cnpj.py` é interno ao módulo; outros módulos devem importar apenas `lastro.registry.service` e `lastro.registry.contracts`.

## Cadastro de cliente (CAD-03, versão 0)

Decisões em `planos/CAD-03/plan.md`. O isolamento tem duas camadas: toda consulta de `repository.py` filtra pelo `escritorio_id` da sessão, nunca do corpo, e o banco também esconde os clientes de outro escritório (RLS da NUC-03; ver `docs/modulos/access.md`, "Isolamento no banco"). Mantenha o filtro: a RLS é a segunda barreira, não a única.

### Serviço (`lastro.registry.service`)

| Função | O que faz | Erros |
|---|---|---|
| `register_client(db, membership, name, cnpj) -> ClientSummary` | Só o chefe cadastra. Ordem fixa: papel, nome (`strip()`, vazio, depois mais de 255 caracteres), CNPJ (`validate_cnpj`). Commit só no sucesso | `ManagerOnlyError`, `InvalidClientDataError(message)`, `DuplicateCnpjError` (pelo `UNIQUE (escritorio_id, cnpj_normalizado)`, também em corrida) |
| `list_clients(db, membership, find_responsibles) -> list[ClientSummary]` | Clientes do escritório filtrados por `core.service.filter_visible_clients`, por nome | — |
| `get_client(db, membership, client_id, find_responsibles) -> ClientDetail` | Abre a ficha de um cliente com seus sócios ativos por `core.service.decide_access(..., Action.ACCESS, ...)` (CAD-07) | `ClientNotFoundError` (inexistente, id malformado ou de outro escritório: o mesmo erro), `ClientNotAssignedError` (chefe sem atribuição) |
| `list_partners(db, membership, client_id, find_responsibles) -> list[PartnerSummary]` | Lista os sócios ativos do cliente (`ativo IS TRUE`), ordenados por `(nome, id)` (CAD-07) | `ClientNotFoundError`, `ClientNotAssignedError` |
| `register_partner(db, membership, client_id, name, find_responsibles) -> PartnerSummary` | Cadastra um sócio do cliente. Checa acesso **antes** de validar `name` (P-09). `strip()`, vazio ou > 255 caracteres → recusa; grava `nome_normalizado` em maiúsculas sem diacríticos (NFKD) e espaços colapsados; aceita homônimos. Commit só no sucesso (CAD-07) | `ClientNotFoundError`, `ClientNotAssignedError`, `InvalidClientDataError(message)` |
| `client_exists(db, firm_id, client_id) -> bool` | Diz se o escritório tem o cliente; `False` para id malformado ou de outro escritório. A `api/` passa ao `access` (ACE-02/F5), que não lê `cliente` | — |
| `client_name(db, firm_id, client_id) -> str \| None` | Nome do cliente **ativo** do escritório, ou `None` para id malformado, cliente inexistente ou desativado (ACE-05, c10); nunca o CNPJ. A `api/` passa ao `access.open_client_link` (ACE-05, resposta 3). Versão 0 | — |

`membership` é o `Membership` de `lastro.core.contracts`, montado pela `api/` a partir do `SignedInMember` (`is_active=True`: o `identify` já recusou vínculo inativo). `find_responsibles(db, firm_id, client_ids) -> dict[str, str | None]` é passada pela `api/` (`lastro.access.service.responsible_member_ids`). O `registry` não importa nada do `access` (nem `access.contracts`) e não lê `atribuicao` (plano D3), para não formar ciclo com a ACE-02.

Contratos (`lastro.registry.contracts`, versão 0, sem id do escritório):
- `ClientSummary`: `client_id`, `name`, `cnpj` (14 caracteres, sem máscara) — usado em `register_client` e `list_clients`.
- `PartnerSummary`: `partner_id`, `name` — usado em `list_partners`, `register_partner` e `ClientDetail.partners`.
- `ClientDetail`: `client_id`, `name`, `cnpj`, `partners: tuple[PartnerSummary, ...]` — usado em `get_client`.

### Rotas (`lastro.api.routes`, sob `/api/v1`)

| Rota | Sucesso | Recusas |
|---|---|---|
| `POST /clients` (`{"name", "cnpj"}`) | 201, `{"id", "name", "cnpj"}` | 401 "Entre para continuar."; 403 "Só o chefe do escritório pode fazer isso."; 422 "Informe o nome do cliente.", "O nome do cliente deve ter no máximo 255 caracteres." ou a mensagem do CNPJ; 409 "Este CNPJ já está cadastrado no seu escritório." |
| `GET /clients` | 200, lista de `{"id", "name", "cnpj", "responsible"}` (ACE-03; nunca inclui sócios) | 401 |
| `GET /clients/{client_id}` | 200, `{"id", "name", "cnpj", "partners": [{"id", "name"}]}` | 401; 403 "Atribua este cliente a você para fazer isso."; 404 "Você não tem acesso a este cliente." (corpo idêntico para inexistente e outro escritório) |
| `POST /clients/{client_id}/partners` (`{"name"}`) | 201, `{"id", "name"}` | 401; 403 "Atribua este cliente a você para fazer isso." (antes da validação do nome); 404 "Você não tem acesso a este cliente."; 422 "Informe o nome do sócio." ou "O nome do sócio deve ter no máximo 255 caracteres." |
| `GET /clients/{client_id}/partners` | 200, lista de `{"id", "name"}` (`[]` quando vazio) | 401; 403 "Atribua este cliente a você para fazer isso."; 404 "Você não tem acesso a este cliente." |

O campo `responsible` da lista vem da ACE-03 (c6), montado pela `api/` com `access.service.responsibles_of`; ver "Carteira (ACE-03)" em `docs/modulos/access.md`. O `registry` continua sem ler `atribuicao` nem `usuario`.

## Contas bancárias do cliente (CAD-04, versão 0)

Decisões em `planos/CAD-04/plan.md`. Não há migração: a tabela `conta_bancaria` vem da DB-02 (`0003`) e a RLS da NUC-03. Nada é apagado: não existe rota `DELETE` nem função de exclusão.

### Serviço (`lastro.registry.service`)

Todas recebem `find_responsibles` (`access.service.responsible_member_ids`, passada pela `api/`). O acesso reaproveita a mesma regra de `get_client` via `_require_client_access` (P-09, sem consultar `socio`): ordem 401 → 404 → 403, e a recusa de acesso vem antes de qualquer validação.

| Função | O que faz | Erros |
|---|---|---|
| `add_bank_account(db, membership, client_id, find_responsibles, bank, nickname, first_month=None, last_month=None) -> BankAccountSummary` | Acesso, depois dados, depois apelido repetido; trava `SELECT … FOR UPDATE` na linha do cliente; commit só no sucesso | `ClientNotFoundError`, `ClientNotAssignedError`, `InvalidBankAccountDataError(message)`, `DuplicateNicknameError` |
| `list_bank_accounts(db, membership, client_id, find_responsibles) -> list[BankAccountSummary]` | Contas do cliente na ordem de criação (ids UUIDv7) | `ClientNotFoundError`, `ClientNotAssignedError` |
| `update_bank_account(db, membership, client_id, account_id, find_responsibles, changes) -> BankAccountSummary` | `changes` traz só os campos enviados (P4): omitido não muda; `first_month`/`last_month` `None` limpam; `nickname` `None` ou vazio é recusado; `bank` igual ao gravado é aceito, outro é recusado | os mesmos; conta de outro cliente ou id malformado vira `ClientNotFoundError` |

`BankAccountSummary` (`lastro.registry.contracts`): `account_id`, `bank`, `bank_name` (do `bancos.csv`), `nickname`, `currency` (`BRL`), `first_month` e `last_month` (`AAAA-MM` ou `None`). Sem id do escritório.

### Meses de uso

`first_month` e `last_month` são opcionais e vêm como `AAAA-MM`. Ausente (`null`) e em branco (`""`) valem o mesmo: sem mês (P6). No PATCH, `null` e `""` limpam o mês; campo omitido não muda (P4).

### Ordem das checagens de dado (P5)

Banco vazio → apelido vazio → formato do banco (3 dígitos ASCII, `' 341 '` vira `'341'`) → banco na lista → apelido com mais de 255 caracteres → meses (`AAAA-MM`, gravado no dia 1; último antes do primeiro) → apelido repetido. Todo 422 vem antes do 409.

### Mensagens

'Informe o banco da conta.' · 'Dê um apelido para a conta.' · 'O código do banco tem 3 números. Confira e tente de novo.' · 'Não encontramos um banco com este código. Confira o número.' · 'O apelido deve ter no máximo 255 caracteres.' · 'Informe o mês no formato AAAA-MM, por exemplo 2026-10.' · 'O último mês não pode ser antes do primeiro.' · 'O banco de uma conta não pode ser trocado. Cadastre uma nova conta.' · 409 'Já existe uma conta com este apelido neste cliente. Use outro apelido.'

### Rotas (`/api/v1`)

| Rota | Sucesso | Recusas |
|---|---|---|
| `POST /clients/{client_id}/bank-accounts` (`bank`, `nickname`, `first_month?`, `last_month?`) | 201, `{"id", "bank", "bank_name", "nickname", "currency", "first_month", "last_month"}` | 401; 403 chefe sem atribuição; 404 sem acesso (corpo idêntico ao de cliente inexistente); 422; 409 |
| `GET /clients/{client_id}/bank-accounts` | 200, lista | 401, 403, 404 |
| `PATCH /clients/{client_id}/bank-accounts/{account_id}` | 200, conta | 401, 403, 404, 422, 409 |

Para o link público da ENV-01, `find_client_bank_account(db, firm_id, client_id, account_id)`
devolve a conta do cliente ou `None`; ID malformado ou de outro cliente nunca é aceito.
`list_client_bank_accounts(db, firm_id, client_id, month)` filtra contas em uso no mês
pelos limites opcionais `cobertura_inicio` e `cobertura_fim`. A API expõe só ID da conta,
apelido, código e nome do banco, em ordem alfabética de apelido para a escolha do cliente.

### Arquivos

- `registry/banks.py` lê `registry/data/bancos.csv` (colunas `codigo,nome,fonte`; participantes do STR com número-código, dados abertos do BCB, ODbL, acessado em 27/11/2026) uma vez. O nome do banco vem sempre do arquivo.
- `registry/bank_accounts.py`: validação pura (apelido normalizado por NFKD sem marcas, minúsculas e espaços reduzidos; mês por regex estrita).

### Armadilhas

- A unicidade do apelido não tem apoio do esquema: vale pela trava do cliente e pela comparação em Python. Quem gravar conta por outro caminho precisa repetir a regra.
- O `id` da conta é gerado na aplicação (`uuid7`), porque a tabela não tem coluna de criação e a lista ordena por ele.
- O `bancos.csv` é uma foto da lista do BCB de 27/11/2026 e é atualizado à mão, por PR, quando o BCB mudar a lista (P7). Enquanto isso, um banco novo recebe "Não encontramos um banco com este código". Bancos sem número-código no BCB (`n/a`) não entram.
- No PATCH, a trava do cliente vem antes da leitura da conta: a leitura sob a trava enxerga o PATCH anterior já gravado (corrida coberta por `test_contas_bancarias_corrida.py`).

## Esquema do cadastro e do plano de contas (DB-02, DB-04)

Texto da DB-02 trazido de `docs/modules/registry.md`, que deixa de existir (a pasta oficial é `docs/modulos/`).

A revisão Alembic `0003` acrescenta `plano_contas`, `conta_contabil`, `conta_bancaria` e `socio`. Cada tabela usa a chave primária `(escritorio_id, cliente_id, id)` e uma FK composta para `cliente`. A coluna `id` recebe UUID gerado pelo banco.

`plano_contas` pertence a um cliente, tem versão positiva e única por cliente, e registra o membro do mesmo escritório que importou o plano (`situacao`: `importado`, `publicado` ou `substituido`). `conta_contabil` pertence a uma versão do plano do mesmo cliente; a conta pai precisa estar na mesma versão. O código contábil é texto e único apenas dentro daquela versão. `conta_bancaria` guarda o código do banco como texto e só referencia uma conta contábil do próprio cliente. `socio` guarda nome e nome normalizado.

`cliente.plano_atual_id` aponta para um plano do próprio cliente. As contas transitória, de entrada de sócio e de saída de sócio só podem apontar para contas desse plano (FK composta com `plano_atual_id`). A troca do plano exige limpar ou trocar, **no mesmo `UPDATE`**, uma conta configurada que não exista no plano novo. Uma conta configurada não pode permanecer quando o plano atual é nulo.

O downgrade da `0003` remove as quatro colunas de configuração e as quatro tabelas, preservando as tabelas e os registros da DB-01. Ele elimina os dados próprios da DB-02; deve ser executado apenas conforme o procedimento de migração do ambiente. As políticas de RLS vêm da NUC-03 (`0005`).

**DB-04 (revisão `0008`, com `down_revision = "0007"`: depois da `0005` e da `0006` da NUC-03 e da `0007` da ACE-02):** `conta_contabil` ganha:

| Coluna | Tipo | Regra |
|---|---|---|
| `codigo_reduzido` | `text`, nulo permitido | 7 dígitos atribuídos pelo programa contábil; é o código que a exportação usa (D-05). `UNIQUE (escritorio_id, cliente_id, plano_id, codigo_reduzido)` (`uq_conta_contabil_plano_reduzido`); nulos não conflitam |
| `tipo` | `text NOT NULL DEFAULT 'A'` | `CHECK (tipo IN ('S', 'A'))` (`ck_conta_contabil_tipo`). `S` = grupo (sintética), `A` = recebe lançamento (analítica). Linhas anteriores ficam `A` |

`codigo` **não muda de nome**: guarda a classificação em dígitos, sem pontos (`1101`, `9999`). Renomear quebraria os testes da DB-02 e da DB-03.

O downgrade da `0008` apaga `codigo_reduzido` e `tipo` com os valores gravados; as contas continuam, e no upgrade seguinte voltam como `A`, sem reduzido.

**Testes de esquema fixados na revisão da própria ficha.** Teste que compara a lista exata de colunas, ou o conteúdo inteiro das tabelas, sobe só até a revisão da sua ficha (DB-02 c1 na `0003`, DB-03 c4 na `0004`). Assim, uma migração posterior que acrescenta colunas não quebra a ficha antiga. Ficha nova que muda tabela de outra ficha prova as colunas de `head` nos próprios testes.

## Leitura do plano de contas em TXT (CAD-02, contrato v1)

O contador exporta o plano do programa contábil (Domínio) como texto de largura fixa. A CAD-02 lê e valida esse arquivo, sem banco nem HTTP. Implementação interna em `src/lastro/registry/chart_txt.py`, exposta só por `service.py` e `contracts.py`. Substitui o leitor `.xlsx`, que nunca chegou à `developer`; o `openpyxl` sai das dependências.

```python
from lastro.registry.service import read_chart_of_accounts

result = read_chart_of_accounts(data)  # bytes ou Path; nunca levanta exceção por arquivo ruim
```

### Formato da linha (78 caracteres, sem cabeçalho)

| Fatia | Campo | Observação |
|---|---|---|
| `[0:7]` | código reduzido | 7 dígitos; atribuído pelo programa contábil a cada cliente; não tem relação com a hierarquia |
| `[7:27]` | classificação | só dígitos, alinhada à esquerda, sem pontos; a hierarquia vem dela |
| `[27:67]` | nome | até 40 caracteres, truncado pelo programa; o tipo pode ficar colado ao nome (`...LTDAA`) |
| `[67]` | tipo | `S` (grupo) ou `A` (analítica) |
| `[68:78]` | espaços | posições 69 a 78; espaço e tab não contam; texto aqui recusa o arquivo (E9). Pode faltar: a linha de 68 a 77 caracteres é aceita |

A conta superior é o **maior prefixo próprio** da classificação que existe no arquivo (`110101` → `1101` → `11` → `1`). Não depende da máscara (`1.1.2.3.3` ou `1.1.1.2.5`) nem da ordem das linhas.

### Contrato (`lastro.registry.contracts`)

| Tipo | Campo | Tipo Python | Semântica |
|---|---|---|---|
| `ChartAccountEntry` | `line_number` | `int` | Posição da linha no arquivo (linhas em branco contam) |
| | `reduced_code` | `str` | 7 dígitos |
| | `classification` | `str` | Só dígitos |
| | `name` | `str` | Sem espaços nas pontas |
| | `kind` | `Literal["S", "A"]` | |
| | `parent_classification` | `str \| None` | `None` nas contas de topo |
| `ChartOfAccountsResult` | `accounts` | `tuple[ChartAccountEntry, ...]` | Aceitas, na ordem do arquivo; `()` na recusa |
| | `errors` | `tuple[str, ...]` | Linhas toleradas (deixadas de fora); `()` na recusa |
| | `warnings` | `tuple[str, ...]` | Não impedem a carga; `()` na recusa |
| | `refusal` | `str \| None` | Mensagem única de recusa; `None` quando aceito |

A `api/` decide pelo `refusal`: preenchido → 422 (P-13) com a mensagem; `None` → sucesso, com `errors` e `warnings` na resposta.

### Regra de leitura, nesta ordem

1. Bytes vazios → `refusal = "O arquivo não tem nenhuma conta."`
2. Acima de 20 MiB, começando com `PK\x03\x04` (`.xlsx`/ZIP) ou `%PDF-`, ou com byte `\x00` → `"Este arquivo não é um plano de contas em texto. Envie o plano de contas em arquivo .txt."`
3. Decodifica UTF-8 (com ou sem BOM); se falhar, Windows-1252 com `errors="replace"` (o cp1252 puro levanta em `0x81`, `0x8D`, `0x8F`, `0x90`, `0x9D`).
4. Separa com `split("\n")` e `rstrip("\r")` em cada linha (não `splitlines`, que quebra em outros caracteres). Linhas em branco são ignoradas; o número da linha é a posição real. Nenhuma linha com conteúdo → `"O arquivo não tem nenhuma conta."`
5. **Erro próprio** de cada linha: o primeiro da tabela abaixo. As causas vêm antes dos toleráveis, para a mensagem apontar o que de fato impede a carga.
6. **Repetições**, conferidas em toda linha, mesmo com erro próprio, e com prioridade sobre ele (é o que torna o resultado independente da ordem): reduzido válido que já apareceu (E6) e classificação legível que já apareceu (E7). A primeira ocorrência fica; a de baixo é a causa.
7. **Hierarquia**, sobre todas as linhas com classificação legível (primeira ocorrência), em ordem crescente de comprimento. `mínimo` é o menor comprimento do arquivo.
   - sem conta superior e mais longa que o mínimo → causa: `a conta {cla} não tem conta superior no arquivo.`
   - conta superior analítica → causa: `a conta {cla} está abaixo da conta analítica {pai} (linha {m}).`
   - conta superior não aceita → consequência: `a conta {cla} está abaixo da conta {pai} (linha {m}), que tem erro.`
8. Uma linha com erro próprio **tolerável** (E2, E2z, E4) fica de fora e vai para `errors` só se for a primeira com aquela classificação, for `A`, não tiver nenhuma linha abaixo dela e não tiver problema de hierarquia. Senão, o mesmo erro vira causa.
9. Mensagem de cada linha (uma só): repetição, depois causa de hierarquia, depois erro próprio. A consequência não é mostrada nem contada: a causa está na linha de cima.
10. Havendo causa → recusa com a **primeira causa** (menor número de linha) e a contagem das outras causas:
    - 1 causa: `{mensagem} Corrija essa linha e envie o arquivo de novo.`
    - mais de 1: `{mensagem} Há mais {n} {linha|linhas} com problema. Corrija e envie o arquivo de novo.` (`1 linha`, `3 linhas`)
11. Nenhuma analítica aceita: se houve linha tolerada, ela vira causa (passo 10); senão `"O arquivo não tem nenhuma conta analítica. Confira se é o plano de contas do cliente."`
12. Aceito: as contas na ordem do arquivo, os erros tolerados e um aviso para cada sintética aceita sem nenhuma linha abaixo dela: `Linha {n}: a conta sintética {cla} não tem contas abaixo dela.` Sintética cuja única filha foi tolerada não gera aviso (o erro da filha já aparece).

### Erros de linha (sempre com o prefixo `Linha {n}: `)

| Cód. | Condição | Mensagem | Classe |
|---|---|---|---|
| E1 | menos de 68 caracteres | `a linha está incompleta.` | causa |
| E8 | texto que não é espaço em branco depois da posição 78 (espaço e tab não contam) | `a linha tem texto depois da posição 78.` | causa |
| E3a | classificação vazia | `falta a classificação da conta.` | causa |
| E3b | classificação com algo além de dígitos | `a classificação "{valor}" precisa ter só números.` | causa |
| E5a | tipo em branco | `falta o tipo da conta (S ou A).` | causa |
| E5b | tipo diferente de S e A | `o tipo "{valor}" não é válido. Use S ou A.` | causa |
| E9 | texto que não é espaço em branco em `[68:78]`, as posições 69 a 78 (espaço e tab não contam); vem depois do E5: na linha deslocada, o tipo fora do lugar é a causa (c8) | `a linha tem texto depois do tipo da conta (posições 69 a 78).` | causa |
| E2 | reduzido vazio | `falta o código reduzido da conta.` | tolerável |
| E2 | reduzido que não tem 7 dígitos ASCII | `o código reduzido "{valor}" precisa ter 7 dígitos.` | tolerável |
| E2z | reduzido `0000000` | `o código reduzido não pode ser 0000000.` | tolerável |
| E4 | nome vazio | `falta o nome da conta.` | tolerável |
| E6 | reduzido já usado numa linha anterior | `o código reduzido {r} já aparece na linha {m}.` | causa |
| E7 | classificação já usada numa linha anterior | `a classificação {c} já aparece na linha {m}.` | causa |

Aspas só no valor recusado, como foi lido; códigos válidos aparecem sem aspas.

### Por que erro em grupo recusa o arquivo inteiro

Medido nos dois planos reais (294 contas, 77 S e 217 A): um erro na raiz `1` derrubaria 72 contas (24%), na `3`, 121 contas, na `32`, 101 contas. Aceitar o resto em silêncio entregaria um plano mutilado. Por isso só a analítica folha com erro simples é tolerada, e todo o resto recusa com uma mensagem só.

### Armadilhas

- **Fatiar depois de decodificar.** Em UTF-8, um acento ocupa 2 bytes; fatiar bytes desloca o tipo. Um arquivo quase todo UTF-8 com 1 byte inválido cai inteiro no Windows-1252 e é recusado por E5a (comportamento fixado em teste).
- **O reduzido mais a classificação formam uma sequência de 8 a 27 dígitos** (`00071921101`). Com 11 ou 14 dígitos, o `check-clean` a trata como candidata a CPF ou CNPJ. Fixture e exemplo escritos precisam passar no `check-clean`.
- **Limitações registradas (fora do MVP):** não confere se a conta superior tem o comprimento do nível anterior da máscara; o formato foi confirmado com uma contadora e dois planos.

## Carga do plano (CAD-05, versão 0)

Decisões em `planos/CAD-05/plan.md`. Não há migração: usa `plano_contas`, `conta_contabil`, `cliente` e `conta_bancaria` (`DB-02`, `DB-04`) com RLS da `NUC-03`. A rota recebe o arquivo via `multipart/form-data`, mas sem parâmetro `File()`: o FastAPI não toca no corpo antes da sessão (401) e do acesso (404/403, `P-09`). Só depois do `_own_client` o serviço chama `read_data()`, que faz o parsing com o `MultiPartParser` da Starlette sobre um stream limitado a `MAX_CHART_BYTES` + 64 KiB de margem multipart. Corpo acima disso recebe 422 (`CHART_TOO_LARGE_MESSAGE`) antes de ser lido inteiro; multipart malformado ou sem a parte `file` recebe 422 de arquivo ausente. Em seguida chama `read_chart_of_accounts` e grava numa transação só (plano D2 e D7).

### Serviço (`lastro.registry.service`)

Ambas recebem `find_responsibles` (`access.service.responsible_member_ids`, passada pela `api/`) e aplicam `_own_client` antes de qualquer leitura ou validação (`404` para inexistente, id malformado, outra carteira ou outro escritório; `403` para chefe sem atribuição).

| Função | O que faz | Erros |
|---|---|---|
| `load_chart_of_accounts(db, membership, client_id, find_responsibles, read_data) -> ChartLoadSummary` | Checa acesso e só então chama `read_data()`, que recebe e faz o parsing do corpo (o corpo de quem não tem acesso não é lido nem analisado); recusa arquivo ausente ou multipart malformado (`None`), corpo acima do limite (`read_data` levanta `InvalidClientDataError(CHART_TOO_LARGE_MESSAGE)`) ou `refusal` de `read_chart_of_accounts` sem tocar no banco; trava o cliente (`FOR UPDATE`), publica nova versão (`versao = max + 1`), marca a anterior como `substituido`, insere contas pais antes dos filhos e remapeia/limpa configuração e contas bancárias na mesma transação. Commit só no sucesso | `ClientNotFoundError`, `ClientNotAssignedError`, `InvalidClientDataError(message)` |
| `list_chart_of_accounts(db, membership, client_id, find_responsibles) -> list[LedgerAccountSummary]` | Lista as contas do plano atual ordenadas por `conta_contabil.codigo`, com `parent_classification` resolvida pelo `pai_id` (`[]` quando `plano_atual_id` é nulo) | `ClientNotFoundError`, `ClientNotAssignedError` |

Contratos (`lastro.registry.contracts`, versão 0, sem id do escritório):
- `ChartLoadSummary`: `previous_count`, `current_count`, `errors: tuple[str, ...]`, `warnings: tuple[str, ...]`.
- `LedgerAccountSummary`: `account_id`, `reduced_code`, `classification`, `name`, `kind` (`"S"` ou `"A"`), `parent_classification` (`str | None`).

### Rotas (`lastro.api.routes`, sob `/api/v1`)

| Rota | Sucesso | Recusas |
|---|---|---|
| `POST /clients/{client_id}/chart-of-accounts` (`multipart/form-data`, campo `file`) | 201, `{"previous_count", "current_count", "errors", "warnings"}` | 401 `"Entre para continuar."`; 403 `"Atribua este cliente a você para fazer isso."` (antes de validar arquivo); 404 `"Você não tem acesso a este cliente."` (corpo idêntico ao de cliente inexistente); 422 `"Envie o plano de contas em arquivo .txt."` ou a mensagem única de `refusal` do leitor |
| `GET /clients/{client_id}/chart-of-accounts` | 200, lista de `{"id", "reduced_code", "classification", "name", "kind", "parent_classification"}` (`[]` sem plano) | 401, 403, 404 |

### Regras de gravação (conferidas com RLS como `lastro_app`)

1. **Recusa não grava nada.** Com arquivo ausente ou `refusal` preenchido, 422 antes de abrir escrita no banco; o plano atual e a configuração não mudam.
2. **Versão nova.** `plano_contas` com `versao = max + 1` e `situacao = 'publicado'` (`importado_em = publicado_em = now()`); o anterior passa a `'substituido'` e **continua no banco** (P-11 substitui o plano atual, não apaga o histórico).
3. **Contas.** `codigo` = classificação, `codigo_reduzido`, `nome`, `tipo` e `pai_id` resolvido por `parent_classification`. Gerar os ids (`uuid7()`) na aplicação e **inserir em ordem crescente de comprimento da classificação**: com `executemany`, uma filha antes da conta pai dá `ForeignKeyViolation` (`fk_conta_contabil_pai`, não adiável).
4. **Troca do plano atual e remapeamento no mesmo `UPDATE`.** `plano_atual_id` passa ao plano novo e cada conta de configuração (`conta_transitoria_id`, `conta_entrada_socio_id`, `conta_saida_socio_id`) é remapeada apenas para conta analítica (`tipo = 'A'`) com a mesma classificação no plano novo; se sumir ou virar grupo (`'S'`), fica `NULL` (pergunta 3, coerente com `CAD-06` c7). Em `UPDATE`s separados, a FK com `plano_atual_id` recusa.
5. **Conta bancária.** `conta_bancaria.conta_contabil_id`, se preenchido, segue a mesma regra na mesma transação: remapeado apenas para conta analítica (`tipo = 'A'`) com a mesma classificação no plano novo, ou `NULL` caso contrário.
6. **Resposta.** Contagem antes e agora, `errors` e `warnings`.

## Conta transitória (CAD-06, versão 0)

O responsável pelo cliente escolhe uma conta **analítica** (`tipo = 'A'`) pela classificação (`codigo`) no plano atual. O valor fica em `cliente.conta_transitoria_id`, que já é protegido pela FK composta da DB-02. Nova carga do plano preserva a escolha quando a classificação reaparece como analítica e a limpa quando desaparece ou vira grupo, conforme a CAD-05. Não há migração nem limpeza manual nesta ficha.

### Serviço e repositório

`get_transitory_account(db, membership, client_id, find_responsibles)` devolve `TransitoryAccountSummary(account_id, classification, name)` ou `None`. `set_transitory_account(db, membership, client_id, find_responsibles, classification)` devolve a mesma conta após gravá-la. Ambos verificam o acesso por `_own_client` antes de ler o plano ou validar a classificação. A API passa `access.service.responsible_member_ids`; o `registry` não importa `access` nem lê `atribuicao`.

Na indicação, `repository.lock_client` usa `FOR UPDATE` na linha do cliente, como a carga da CAD-05. Só então o serviço lê `plano_atual_id` e busca `conta_contabil` pela tupla `(escritorio_id, cliente_id, plano_id, codigo)`. Grupo é recusado. A atualização muda somente `conta_transitoria_id` e faz commit. Qualquer recusa faz rollback, sem alterar a escolha anterior. A leitura junta `cliente` e `conta_contabil` pelo escritório, cliente, plano atual e conta configurada; uma conta de outro cliente ou versão nunca aparece.

### Rotas (`/api/v1`)

| Rota | Sucesso | Recusas |
|---|---|---|
| `GET /clients/{client_id}/transitory-account` | 200, `{"account": {"id", "classification", "name"} \| null}` | 401 sessão; 403 chefe sem atribuição; 404 cliente inexistente, id malformado, outra carteira ou escritório |
| `PUT /clients/{client_id}/transitory-account`, corpo `{"classification": "9999"}` | 200, `{"id", "classification", "name"}` | 401, 403 e 404 como acima; 422 em RFC 9457 com a mensagem abaixo |

Os corpos 404 são idênticos para inexistente, outra carteira e outro escritório. O chefe do mesmo escritório sem atribuição recebe 403 antes da validação da classificação (P-09). A rota `GET /clients/{client_id}` conserva o contrato da CAD-07; a tela pode chamar a rota específica para mostrar a transitória.

Mensagens 422: classificação ausente ou vazia → `Informe a classificação da conta transitória.`; classificação `X` ausente ou sem plano → `A conta X não existe no plano de contas deste cliente.`; grupo `X` → `A conta X é um grupo. Escolha uma conta analítica.`

## Contas das regras e leituras internas (CLA-01)

`list_ledger_accounts` e `partner_names` leem o plano atual e os sócios ativos para
chamadores que já autorizaram o cliente. A sessão mantém o escopo do escritório.

`lock_client(db, firm_id, client_id)` trava a linha do cliente até o fim da transação de
quem chama. A `classification` usa antes de gravar sugestões e aprendizado, para que dois
escritores do mesmo cliente rodem um depois do outro. Ids malformados não travam nada.
Outros módulos usam esta função, nunca `registry/repository.py` (I-7).

`set_rule_account` grava um código de conta analítica por cliente e tipo de regra.
`get_rule_accounts` retorna os códigos que continuam analíticos no plano atual. Um
código ausente fica fora da resposta enquanto não estiver em um plano atual.

Para configurar pelo terminal, use
`python -m lastro.registry.rule_accounts --escritorio-id <id> --cliente-id <id> --tipo imposto --conta 2102`.
O comando usa `DATABASE_URL`, define o escritório da sessão e valida o cliente nesse escopo.

## Contexto da classificação e contas dos sócios (NUC-06, versão 0)

`RuleKind` ganhou `CARD_MACHINE` (`maquininha`), `OWN_TRANSFER` (`transferencia`),
`INCOME` (`receita`), `EXPENSE` (`despesa`) e `LOAN` (`emprestimo`).

Leituras para chamadores que já autorizaram o cliente (id malformado ou cliente de outro
escritório → resposta vazia; nada é gravado):

- `classification_context(db, firm_id, client_id) -> ClassificationContext(accounts,
  rule_accounts, partners, partner_accounts, transitory_code, client_name, bank_accounts)`.
  `rule_accounts` só tem códigos analíticos do plano atual: o código salvo em
  `conta_regra_cliente` não é remapeado numa carga nova, e o que saiu do plano vira
  "sem conta". `bank_accounts` são todas as contas bancárias do cliente (`BankAccountSummary`).
- `get_partner_accounts(db, firm_id, client_id) -> PartnerAccounts(inflow_code, outflow_code)`:
  as contas de `cliente.conta_entrada_socio_id` e `conta_saida_socio_id`, só se estiverem no
  plano atual (a carga da CAD-05 as remapeia pelo código, como a transitória).
- `get_configured_rule_codes(db, firm_id, client_id) -> dict[RuleKind, str]`: todos os códigos
  salvos, sem filtro, para a CAD-09 dizer "a conta X saiu do plano".

`set_partner_account(db, firm_id, client_id, direction, account_code, member_id, now)` grava a
conta do sócio (`direction` `"entrada"` ou `"saida"`; outro valor → `ValueError`) e devolve a
`LedgerAccountSummary` escolhida. Trava o cliente, faz `commit` no sucesso e `rollback` na
recusa, como `set_rule_account`; as duas usam a mesma validação de conta analítica. Recusas
(`InvalidRuleAccountError`): sem plano → `Carregue o plano de contas do cliente antes de
indicar as contas dos sócios.`; código fora do plano → `A conta X não está no plano do
cliente.`; grupo → `A conta X é um grupo. Escolha uma conta analítica do plano do cliente.`
`member_id` e `now` mantêm a assinatura de `set_rule_account`: a linha do cliente não guarda
autor (sem migração, D-O).

Pelo terminal: `python -m lastro.registry.rule_accounts --escritorio-id <id> --cliente-id <id>
--socio saida --conta 4104`. `--socio` e `--tipo` são exclusivos (os dois juntos → código 2
do `argparse`); `--conta` é sempre obrigatório. É o caminho do `hx demo setup` e o plano B se
a CAD-09 não entrar.

## Rotas das contas das regras e dos sócios (CAD-09)

`api/rule_account_routes.py`, com `AuthorizedClient`: 401, 404 e 403 vêm antes do corpo e antes de
checar o tipo ou a direção do caminho (P-09). Não há serviço nem migração novos.

| Rota | Sucesso | Recusas |
|---|---|---|
| `GET /clients/{client_id}/rule-accounts` | 200, `{rules, partner_accounts}`: 9 itens `{kind, account_code, account_name, missing_code}` na ordem de `RuleKind`, e `{inflow, outflow}` | 401, 403, 404 |
| `PUT /clients/{client_id}/rule-accounts/{kind}` (`{account_code}`) | 200, `{account_code, account_name}` (`set_rule_account`) | 401, 403, 404; 422 |
| `PUT /clients/{client_id}/partner-accounts/{direction}` (`{account_code}`) | 200, `{account_code, account_name}` (`set_partner_account`) | 401, 403, 404; 422 |

- **Leitura:** o código vem de `get_configured_rule_codes` (sem filtro) e o nome, das contas analíticas de
  `list_ledger_accounts`. Código que não é mais analítica do plano atual vira `account_code` e `account_name`
  nulos com `missing_code` (a tela diz "a conta X saiu do plano"). Os códigos dos sócios vêm de
  `get_partner_accounts` (a carga os remapeia, nunca "saem do plano").
- **422** (título "Dados inválidos", em português): `kind` fora de `RuleKind` → "Escolha um dos tipos da lista.";
  `direction` fora de `entrada` e `saida` → "Escolha entrada ou saída."; `account_code` vazio → "Escolha uma conta do plano.";
  `InvalidRuleAccountError` → a mensagem do serviço (grupo, código fora do plano, cliente sem plano). Nada é gravado.
- A gravação usa `access.member_id` e o relógio `routes.get_clock`; o serviço faz o `commit`.

## Conta contábil das contas bancárias (EXP-01, versão 0)

Cada conta bancária do cliente pode apontar para uma conta analítica do plano atual (`conta_bancaria.conta_contabil_id`, remapeada ou anulada pela carga da CAD-05). A configuração pertence ao cliente e sobrevive à reatribuição (RF-EXP-04).

- `set_bank_ledger_account(db, firm_id, client_id, bank_account_id, account_code, member_id=None) -> LedgerAccountSummary`: para chamador que já autorizou o cliente (P-09). Trava o cliente (`lock_client`), valida existência do cliente e da conta bancária (`ClientNotFoundError` se ausente, malformada ou de outro cliente), valida a conta analítica no plano atual via `_current_analytic_account` (`InvalidRuleAccountError` para sem plano, ausente ou grupo), grava com `update_bank_account_ledger`, faz `commit` no sucesso e `rollback` no erro.
- `bank_account_ledger_codes(db, firm_id, client_id) -> dict[str, str]`: leitura sem escrita que devolve `{bank_account_id: classification}` apenas para contas bancárias ligadas a uma conta analítica do plano atual (id malformado → `{}`). Consumida por `export.service`.
