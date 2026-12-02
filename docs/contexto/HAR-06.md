# HAR-06 · MATERIAL DA DEMO: contexto para implementação

**Dono:** RaissaOliveira19 · **Janela:** Qua 08h–12h · **Módulo da ficha:** `harness` (toca `tools/`, `tests/conftest.py` e `tests/harness/`) · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

Cinco ferramentas para o time testar e para a banca ver, em ordem de importância:
1. **`demo_world`.** Fixture do pytest que grava no banco o cadastro sintético inteiro, incluindo o plano de contas atual de cada cliente, e entrega um `TestClient` já conectado por pessoa. É o que deixa ENV-01, CLA-01, INT-01 e REV-01 testarem em paralelo, sem esperar a CAD-05.
2. **`hx demo setup`.** Monta o mesmo cadastro numa API no ar, só pelas rotas, para o ensaio e a apresentação.
3. **`hx demo pdf`.** Gera um PDF sintético para mostrar a recusa ("Ainda não lemos PDF...").
4. **`hx demo preview`.** Mostra as descrições como a IA as recebe.
5. **`hx demo score`.** Compara o quadro da revisão com o gabarito.

Se faltar tempo, corte de baixo para cima: o `score` e o `preview` saem primeiro, o `demo_world` nunca.

## 1. Onde entra na demo

- **`demo_world`:** sustenta os testes das fichas da tarde e da noite.
- **`setup`:** prepara o ambiente do ensaio de quinta. A INT-01 (Caio) completa com o plano e as contas das regras, e usa no smoke.
- **`pdf`:** é o arquivo do passo "o cliente manda o arquivo errado".
- **`preview` e `score`:** aparecem no terminal ao lado da tela, para mostrar a anonimização e o acerto.

## 2. Dependências

- **`depende_de` (`passing`):** HAR-03 (gerador e `cnpjs_dos_clientes`), ACE-02 (contadores, convite e atribuição), CAD-04 (contas bancárias), CAD-07 (sócios), ADM-01 (comando que cria escritório e chefe).
- **Não depende da DB-05, da CAD-05 nem da LEI-01:** o `demo_world` usa só tabelas da `0001` à `0008`; o `preview` lê as descrições do gabarito, não do OFX.
- **Desbloqueia:** os testes de ENV-01 e CLA-01 (às 13h, empilhadas), INT-01 e REV-01 (`depende_de`). **Empurre o `demo_world` primeiro, até ~10h30, num PR em rascunho.**

## 3. O que já existe

| Onde | O que reaproveitar |
|---|---|
| `tests/conftest.py` | `database_templates` (sessão; `with database_templates.cloned("head") as db:`), `synthetic_fixtures_dir`, o carregamento de `tools/fixtures_sinteticas.py` por `importlib`. O `demo_world` mora aqui, ao lado delas |
| `tools/fixtures_sinteticas.py` | `gerar_arquivos(semente)` (inclui `cadastro.json`, `planos/*.txt`, `ofx/*`, `gabaritos/*`), `cnpjs_dos_clientes(semente)` (CNPJ sintético válido, só em memória; nunca grave em arquivo), `TRANSITORIA = "9.9.99"` |
| `tests/registry/test_contas_bancarias.py` | Como semear como superusuário (`psycopg.connect(**database.conninfo("postgres"))`), `_add_firm`, `_insert_client`, atribuição, `_signed_in` com `TestClient(create_app(Settings(...)), base_url="https://testserver")`. O `https` é obrigatório: o cookie `lastro_session` é `Secure` |
| `src/lastro/access/service.py::hash_password` | Hash Argon2 das senhas do mundo de teste |
| Tabelas (nomes físicos) | `escritorio(nome)`, `usuario(identificador_login, nome, credencial_hash, ativo)`, `membro(escritorio_id, usuario_id, papel 'chefe'/'contador', ativo)`, `cliente(escritorio_id, nome, cnpj_normalizado)`, `atribuicao(escritorio_id, cliente_id, membro_id, atribuido_por, inicio)`, `conta_bancaria(escritorio_id, cliente_id, banco, apelido, ...)`, `socio(...)`, `plano_contas(escritorio_id, cliente_id, versao, importado_por, importado_em, publicado_em, situacao)`, `conta_contabil(escritorio_id, cliente_id, plano_id, codigo, nome, pai_id, codigo_reduzido, tipo)`, `cliente.plano_atual_id`. Confira os nomes exatos em `access/models.py` e `registry/models.py` antes de escrever o SQL |
| `docs/modulos/registry.md`, "Carga do plano (CAD-05)" | Como a carga grava: versão 1 `publicado`, pais antes dos filhos (FK `fk_conta_contabil_pai` não adiável), `codigo` sem pontos, `plano_atual_id` no mesmo `UPDATE` |
| Rotas para o `setup` | `POST /api/v1/session` `{username, password}` → cookie; `POST /accountants` `{name, username}`; `POST /accountants/{id}/invitation` → `invitation_code`; `POST /invitations/accept` `{invitation_code, username, password}`; `POST /clients` `{name, cnpj}` (só chefe); `POST /clients/{id}/assignment` `{member_id}`; `POST /clients/{id}/bank-accounts` `{bank, nickname}`; `POST /clients/{id}/partners` `{name}` (só o responsável) |
| `python -m lastro.access.admin criar-escritorio --escritorio X --usuario U --nome N` | Cria escritório e chefe. Senha **só** por `LASTRO_SENHA_CHEFE` (ADM-01); nunca por argumento. Mínimo de 8 caracteres |
| `tools/harness.py` | `_criar_parser()`, `montar_comando_docker()` (`docker compose run --rm -T dev ...`), `HarnessErro` (ERRO/MOTIVO/CORREÇÃO), `_CPF`/`_CNPJ` e `varrer()` do `check-clean` (reuse nos testes de c5 e c6). O `hx` roda no Python da máquina, **só com a biblioteca padrão** |

## 4. O que criar

### 4.1 `demo_world` (em `tests/conftest.py`)

```python
@pytest.fixture
def demo_world(database_templates, synthetic_fixtures_dir) -> DemoWorld: ...
```

- Clona o banco `head`, lê `cadastro.json` de `synthetic_fixtures_dir` e grava, como superusuário: escritórios, usuários (senha aleatória por pessoa, `secrets.token_urlsafe`, hash por `hash_password`), membros, clientes (CNPJ de `cnpjs_dos_clientes(1)`, só em memória), atribuições (`atribuido_por` = o chefe), contas bancárias (sem meses de uso), sócios e o **plano atual** de cada cliente (seção 4.2).
- **Não** cria competência, link, envio nem nada da `0009`: cada ficha monta o próprio estado inicial.
- Importa `lastro` **dentro** da fixture, como o `synthetic_fixtures_dir` faz com o gerador. Assim, quem não usa a fixture não carrega o app.

`DemoWorld` (dataclass congelada) expõe:

| Membro | Para quê |
|---|---|
| `database` | o banco clonado (para `Settings` e conexões diretas) |
| `firm_id("ESC-1")`, `member_id("contador_a")`, `client_id("EMP-1")`, `bank_account_id("EMP-1", "Conta movimento")`, `ledger_account_id("EMP-1", "2102")` | ids gravados, em `str` |
| `client_as("contador_a") -> TestClient` | um `TestClient` novo, já com `POST /session` feito (cada chamada, uma sessão) |
| `app_client() -> TestClient` | sem sessão (para as rotas públicas) |
| `settings` | o `Settings` do banco, para quem monta o app com `dependency_overrides` |

O `TestClient` usa `base_url="https://testserver"`. Quem precisa trocar dependências (`get_clock`, a IA) cria o app com `create_app(world.settings)` e sobrescreve antes de abrir o `TestClient`. Ofereça `client_as(..., app=app)` para isso.

### 4.2 Plano gravado como a carga

Para cada cliente: um `plano_contas` (`versao` 1, `situacao` `publicado`, `importado_por` o responsável, `importado_em` e `publicado_em` iguais). Depois as contas do `plano` do cadastro, com `codigo` = `classificacao` (sem pontos), `nome`, `tipo`, `codigo_reduzido` = `reduzido` e `pai_id` pela classificação do pai. O pai é o maior prefixo próprio presente, a mesma regra da CAD-02. Grave em ordem crescente de comprimento da classificação (pais antes dos filhos). Por último, `UPDATE cliente SET plano_atual_id`.

**Não** preencha `conta_transitoria_id` nem as contas de sócio: isso é da CAD-06 e ninguém da demo usa.

### 4.3 `tools/demo.py` (biblioteca padrão)

```python
class DemoErro(Exception): ...            # mensagem ao usuário + código de saída

class Api(Protocol):
    def request(self, method: str, path: str, *, json: object | None = None,
                cookie: str | None = None) -> tuple[int, dict[str, str], object | None]: ...

class UrllibApi:                          # http://localhost:8000 por padrão (LASTRO_DEMO_API)
    ...                                   # lê o Set-Cookie e devolve o valor de lastro_session

CriarEscritorio = Callable[[str, str, str, str], None]   # (escritorio, usuario, nome, senha)

def setup(api: Api, cadastro: dict, cnpjs: dict[str, str], senha: str,
          criar_escritorio: CriarEscritorio) -> list[str]: ...   # linhas de saída
def escrever_pdf(destino: Path) -> None: ...
def linhas_da_previa(descricoes: list[str], anonimizar: Callable[[list[str]], list[str]]) -> list[str]: ...
def placar(quadro: dict, gabarito: dict) -> str: ...
```

- **Cookie à mão:** o `http.cookiejar` não reenvia cookie `Secure` por `http://`. O `UrllibApi` lê `Set-Cookie: lastro_session=...` da resposta do `POST /session` e manda `Cookie: lastro_session=...` nas chamadas seguintes.
- **`setup`:** primeiro tenta entrar como `chefe_1`. Se entra e o `GET /clients` já tem os 2 clientes do ESC-1, imprime "O ambiente já está pronto. Nada foi alterado." e sai com 0. Senão, monta na ordem: escritório e chefe (`criar_escritorio`) → contadores (cadastro, convite, aceite) → clientes → atribuições → contas e sócios (como o responsável). Qualquer status inesperado → `DemoErro("Não consegui <passo> (erro <status>). Nada mais foi feito.", saída 1)`. Nomes de exibição inventados a partir do handle ("Contador A", "Chefe 1").
- **`criar_escritorio` real:** `subprocess.run(["docker", "compose", "exec", "-T", "-e", "LASTRO_SENHA_CHEFE", "api", "python", "-m", "lastro.access.admin", "criar-escritorio", ...], env={**os.environ, "LASTRO_SENHA_CHEFE": senha})`. A senha vai **só** no ambiente do processo filho. Nos testes, `criar_escritorio` é uma função que chama `lastro.access.service.create_firm_with_manager` no banco do teste.
- **`escrever_pdf`:** PDF 1.4 de uma página, escrito à mão (sem biblioteca nova), com o texto "Extrato sintético — demonstração" em Helvetica. Calcule a tabela `xref` com os deslocamentos reais. Sem data de criação nem ID aleatório, para ser igual byte a byte.
- **`linhas_da_previa`:** `"{n:>2} | {texto}"` por descrição. A função `anonimizar` é injetada: no comando real ela é `lastro.ai.service.anonymize` com os sócios do cliente, rodada **no contêiner** (`montar_comando_docker(["python", "tools/demo.py", "previa", ...])`), porque o `hx` da máquina não tem `pyyaml` nem o pacote `lastro`.
- **`placar`:** lê `groups.*.items` do quadro da REV-01 (`account_code`, `source`, `posted_on`, `amount_cents`, `description`) e casa cada item com o gabarito por (data, valor, descrição); repetidos casam um a um. Para cada origem (`regra`, `historico`, `ia`): acertos/total, com acerto quando o código é o do gabarito sem pontos. "Transitória sem chute": entre as linhas cujo gabarito é a transitória (`9.9.99`), quantas ficaram sem conta. "Total": acertos, mais transitória sem conta, sobre todas as linhas.

### 4.4 Subcomandos no `tools/harness.py`

`hx demo setup | pdf | preview | score`, carregando `tools/demo.py` só dentro do comando, como o `fixtures build` faz com o gerador. Mensagens no formato ERRO/MOTIVO/CORREÇÃO do `HarnessErro` quando o erro é do `hx` (Docker ausente, API fora do ar: "A API não respondeu em http://localhost:8000. Rode docker compose up -d --wait e tente de novo."). `fixtures/demo/` já está ignorado pelo Git (o `/fixtures/` inteiro está no `.gitignore`).

- `hx demo score` precisa de cliente e competência: `--cliente EMP-1 --competencia 10/2026 --gabarito fixtures/gabaritos/EMP-1-01.json`. Ele entra como o responsável (senha de `LASTRO_DEMO_SENHA`), acha o id pelo `GET /clients` e lê o quadro.

### 4.5 Documento

`docs/modulos/harness.md`: seção "Demo" com os quatro comandos, variáveis (`LASTRO_DEMO_SENHA`, `LASTRO_DEMO_API`) e o `demo_world`.

## 5. Critérios → testes

| Critério | Teste | Como montar |
|---|---|---|
| c1 | `tests/harness/test_demo_world.py::test_har06_mundo_comum_monta_cadastro_e_sessoes` | Usa a própria fixture; chamadas pela API com `client_as` |
| c2 | `::test_har06_plano_do_mundo_igual_a_carga` | Consulta direta como superusuário |
| c3 | `tests/harness/test_demo_tools.py::test_har06_setup_monta_cadastro_pela_api_e_para_no_erro` | `Api` falsa por cima de um `TestClient` (app com banco `head` vazio, sem `demo_world`); `criar_escritorio` chamando o serviço; para o 500, uma `Api` que devolve 500 no `POST /clients` |
| c4 | `::test_har06_senha_so_por_variavel_e_nunca_impressa` | `monkeypatch.delenv`; `capsys`; `criar_escritorio` falso que grava os argumentos recebidos |
| c5 | `::test_har06_pdf_deterministico_sem_dado_pessoal` | `tmp_path`, duas gravações, `read_bytes()` iguais; `harness.varrer` na pasta |
| c6 | `::test_har06_previa_mostra_texto_anonimizado` | `anonymize` real, nível estrito por argumento; o texto da TED vem do gabarito |
| c7 | `::test_har06_placar_por_origem` | Quadro falso montado a partir do gabarito (13 regra certas etc.) |

Atenção ao `xdist`: os testes de `tests/harness` rodam em paralelo; cada um usa `tmp_path` e o próprio banco.

## 6. Passo a passo

1. `hx feature start HAR-06`, `/planejar HAR-06`.
2. **T1:** testes c1 a c7 (commit só de testes).
3. **T2:** `demo_world` (c1, c2). **Empurre e avise no canal**: é o que ENV-01, CLA-01, INT-01 e REV-01 importam.
4. **T3:** `tools/demo.py` com `Api`, `UrllibApi` e `setup` (c3, c4).
5. **T4:** `escrever_pdf` (c5).
6. **T5:** `linhas_da_previa` e `placar` (c6, c7).
7. **T6:** subcomandos do `hx` e `docs/modulos/harness.md`. Rode `hx demo setup` de verdade uma vez (`docker compose up -d --wait`), anotando o resultado no `progress`.
8. **T7:** `hx verify`, `hx feature verify HAR-06`, `hx check-clean`, PR.

## 7. Armadilhas

- **CNPJ:** nunca grave em arquivo nem imprima. `cnpjs_dos_clientes` existe para isso: o CNPJ é refeito pela semente, só em memória.
- **Senha em argumento:** o `ps` mostra argumentos de processo. Só ambiente.
- **`demo_world` é por teste** (escopo `function`), porque cada teste muda o banco. O clone do modelo `head` é rápido (issue #93).
- **Convite:** o `POST /accountants/{id}/invitation` devolve `invitation_code` uma vez só. Use na hora.
- **Sócios:** a rota exige o responsável, não o chefe. Entre como `contador_a` para os sócios do EMP-1.

## 8. Fora do escopo

Carga do plano e contas das regras no `setup` (INT-01), OFX de variação (era da CLA-02, que saiu), `hx demo smoke` (INT-01), qualquer código em `src/lastro/`.

## 9. Pronto quando

- [ ] 7 critérios verdes; `hx verify` e `check-clean` verdes.
- [ ] Aviso no canal: "`demo_world` na developer: usem `world.client_as(...)`".
- [ ] `progress/HAR-06.md` com o resultado do `hx demo setup` real.
