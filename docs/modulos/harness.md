# Harness — contrato v0 do `hx`

O `hx` roda no host e só usa a biblioteca padrão do Python. Este documento registra o que outros módulos e fichas consomem dele: os comandos, o formato da ficha, a lista de nomes proibidos, as fixtures sintéticas e os códigos de saída. O contrato está em versão 0 (AGENTS.md, regra 11): mudou, abra issue `contrato:` e avise o dono do harness. Cada item cita o arquivo e a linha de onde foi tirado.

## Entrada

`tools/hx` procura `python3` e, se não achar, `python`; sem nenhum dos dois, sai com 1 e uma mensagem (`tools/hx:3-10`). Depois só repassa os argumentos para `tools/harness.py` (`tools/hx:11`). No PowerShell, o equivalente é `tools/hx.ps1`.

**Windows:** rode o `hx` pelo PowerShell (`. .\tools\hx.ps1`). No Git Bash, `python3` costuma ser o atalho da Microsoft Store: o `tools/hx` o encontra, mas ele não executa ("Python não foi encontrado"). Não rode `hx verify` nem `hx feature verify` de dentro do container `dev`: os dois chamam `docker compose run` e o container não tem a CLI do Docker ("Docker indisponível"). Só `hx check-clean` funciona lá dentro.

## Velocidade do `hx verify` (issue #93)

A suíte completa caiu de ~22 min para poucos minutos sem tirar teste (`planos/perf-93/plan.md`, `DECISIONS.md` §12):
- **Paralelo:** `pytest` roda em até 4 processos (`pytest-xdist`, `addopts` no `pyproject.toml`). Um arquivo (`.py`) ou um teste (`::`, como em cada critério do `hx feature verify`) roda em série. Para investigar uma falha em série: `pytest -n 0`. Regras para escrever teste seguro em paralelo: `CODING_STANDARDS.md`, seção 2.
- **Grupo do front:** o `pytest-xdist` 3.8 não aplica o `xdist_group` com o `pytest` 9.2; o `tests/conftest.py` corrige (`DECISIONS.md` §17, W3).
- **Banco rápido:** o PostgreSQL de teste usa a rede do container `dev` e não força gravação em disco (`DECISIONS.md` §17, W1).
- **Vitest uma vez só:** os testes do front leem o mesmo relatório (`tests/web/conftest.py`); teste novo do front usa a fixture `vitest_run`, sem chamar `pnpm` por conta própria.
- **Banco migrado:** as fixtures `migrated_database` e `head_database` copiam um banco-modelo já migrado (`CREATE DATABASE ... TEMPLATE`), criado uma vez por revisão e por processo (`tests/conftest.py`). Testes que sobem e descem migrações continuam usando `fresh_database`.
- **Um PostgreSQL por processo**, definido só em `tests/conftest.py` (`postgres_server`).
- **Front:** `web/node_modules` e a store do pnpm ficam no volume Docker `web-node-modules` (`docker-compose.yml`), não na pasta compartilhada. Para recomeçar do zero: `docker compose --profile dev down` e `docker volume rm <projeto>_web-node-modules` (o prefixo é o nome da pasta do repositório; ex.: `lastro_web-node-modules`). A pasta antiga `.pnpm-store/` na raiz do repositório (ignorada pelo Git) deixa de ser usada e pode ser apagada.
- **Imagem:** dependências Python com bytecode pré-compilado (`UV_COMPILE_BYTECODE=1` no `Dockerfile`). Mudou `pyproject.toml`, `uv.lock` ou `Dockerfile`? `docker compose --profile dev build dev`.

## Comandos

| Comando | O que faz | Origem |
|---|---|---|
| `hx state [--estado E]... [--atencao]` | Painel das fichas. `--estado` filtra e pode repetir; `--atencao` mostra só `blocked` e `regressed`. | `tools/harness.py:1508`, `:1511`, `:1517`, `:539`, `:563` |
| `hx check-clean` | Procura dado real e segredo; relata arquivo, linha e tipo, nunca o valor. | `tools/harness.py:1523`, `:800` |
| `hx verify` | Roda `ruff check .` e `pytest -q` no container Docker; os dois rodam mesmo que o primeiro falhe. Pytest sem teste coletado (código 5) conta como falha. | `tools/harness.py:1526`, `:820-821`, `:869` |
| `hx feature verify <ID>` | Roda os comandos de `verificacao` da ficha e grava estado e evidência. Só verifica fichas `in_progress`, `regressed` ou `passing`. | `tools/harness.py:1531`, `:909`, `:991` |
| `hx feature start <ID> [--sem-branch]` | Abre a feature: valida, pergunta se cria a branch a partir de `origin/developer`, cria o progress e passa a ficha a `in_progress`. Só inicia fichas `not_started` ou `regressed`, com todas as dependências `passing`. Não confere WIP nem exige o responsável da ficha (mudança de contrato, modo intenso, `DECISIONS.md` §15): outra branch `feat/*` ou PR aberto não bloqueia, e qualquer dev pode pegar a ficha de outra pessoa. Quem inicia (`HX_USUARIO`, ou `git config user.name`) vira o `responsavel` na ficha e no progress, e a troca sai na saída e no commit da ficha; sem identidade nenhuma, recusa com 2. Bloqueiam: estado diferente de `not_started`/`regressed`, dependência não `passing`, branch `feat/<ID>-*` já no origin e árvore suja. | `tools/harness.py:1536`, `:1541`, `:1062-1063`, `:1087-1088`, `:1118`, `:1142`, `:1276`, `:1341` |
| `hx demo setup` · `smoke` · `pdf` · `preview` · `score` | Material da demo (HAR-06, INT-01): cadastro pela API com plano e contas das regras, smoke do fluxo, PDF de recusa, prévia da IA e placar. Ver a seção "Demo". | `tools/harness.py` (`cmd_demo_*`), `tools/demo.py` |
| `hx fixtures build [--semente N] [--check]` | Gera `fixtures/` a partir da semente. Sem `--check`, apaga de `fixtures/` o que o gerador não produz, menos `.gitkeep`. Com `--check`, só compara com o disco e não grava nada. | `tools/harness.py:1551`, `:1563`, `:1567`, `:1381`, `:1471`, `:1482` |

## Ficha (`features/<ID>.json`)

Campos obrigatórios: `id`, `titulo`, `modulo`, `requisitos`, `prioridade`, `onda`, `essencial`, `estado`, `responsavel`, `depende_de`, `bloqueada_por`, `tipo_verificacao`, `criterios`, `verificacao` e `evidencia` (`tools/harness.py:164-180`).

- `id` segue o padrão `AAA-00`: 2 a 4 letras maiúsculas, hífen e 2 dígitos (`tools/harness.py:399`).
- `modulo` é um destes: `core`, `access`, `registry`, `uploads`, `parsing`, `validation`, `classification`, `questions`, `review`, `export`, `ai`, `observability`, `api`, `worker`, `harness`, `ci` ou `web` (`tools/harness.py:400-418`).
- `prioridade` é `must`, `should` ou `could`, e `onda` vai de 1 a 4 (`tools/harness.py:419-420`).
- `criterios` é uma lista com ao menos um critério, de `id` único (`tools/harness.py:277-287`).

O `estado` é um de `not_started`, `in_progress`, `passing`, `blocked` ou `regressed` (`tools/harness.py:163`). Regras por estado:

- `blocked` exige `bloqueada_por`; nos outros estados, `bloqueada_por` fica vazio (`tools/harness.py:331-332`, `:480-481`).
- `in_progress` exige `responsavel` (`tools/harness.py:333-334`).
- `passing` exige `evidencia`; `not_started` exige `evidencia` nula (`tools/harness.py:335-338`).

Só o `hx` muda o estado (AGENTS.md, regra 2). O `hx feature start` passa a ficha a `in_progress` (`tools/harness.py:1341`). O `hx feature verify` grava `passing` com a evidência (data, commit e resultados) quando tudo passa. Se uma ficha `passing` falhar, ela volta a `regressed` e a evidência antiga fica para auditoria (`tools/harness.py:1040-1049`).

## Nomes proibidos (`LASTRO_NOMES_PROIBIDOS`)

O `hx check-clean` lê os nomes proibidos da variável de ambiente `LASTRO_NOMES_PROIBIDOS`, com os nomes separados por `;` (`tools/harness.py:603`, `:683-686`). A lista nunca é versionada: ela existe só na máquina de cada dev e como segredo da CI, porque no Git revelaria os nomes dos pilotos (`docs/SECURITY.md:64`). Sem a variável, o comando avisa "verificação de nomes pulada (variável não definida)" em stderr e segue com as outras checagens (`tools/harness.py:604`, `:802-804`).

## Fixtures sintéticas

O gerador é `tools/fixtures_sinteticas.py`. `gerar_arquivos(semente)` é uma função pura, que devolve um mapa de caminho relativo a `fixtures/` para bytes; a mesma semente gera os mesmos bytes. A **semente padrão é 1** (`SEMENTE_PADRAO`). `--semente` aceita inteiro ≥ 0. Antes de gravar, o `hx fixtures build` aborta se alguma linha gerada tiver achado do `check-clean` (`_exigir_sem_documentos` em `tools/harness.py`, trava D7). O reduzido seguido da classificação forma uma sequência de 8 a 27 dígitos; quando ela vira CPF ou CNPJ válido, o gerador passa ao reduzido seguinte, com limite de tentativas (`_TENTATIVAS_DO_REDUZIDO`) para que a trava aborte, em vez de travar o build, se tudo for acusado.

Caminhos, todos relativos a `fixtures/` (`tools/harness.py:732`):

- `cadastro.json` (`_cadastro` em `tools/fixtures_sinteticas.py`);
- `planos/<cliente>.txt`: o plano de contas no formato TXT de 78 colunas, em UTF-8 com CRLF (HAR-05; formato em `docs/modulos/registry.md`, "Leitura do plano de contas em TXT");
- `ofx/<cliente>-<nn>.ofx` e `gabaritos/<cliente>-<nn>.json`, um par por conta bancária (`_ofx` e `_gabarito` em `tools/fixtures_sinteticas.py`).

Formato do c6, o que a CAD-05 e a IA-02 leem:

- **`cadastro.json`:** `semente` e `escritorios`. Cada escritório tem `id`, `usuarios` e `clientes`. Cada cliente tem `id`, `nome`, `responsavel`, `socios`, `plano`, `plano_txt` e `contas_bancarias` (`banco`, `apelido`, `ofx` e `gabarito`). Não traz CNPJ nem movimentações (`_cadastro` em `tools/fixtures_sinteticas.py`). No `plano`, cada conta tem `codigo` (com pontos, ex.: `1.1.01`), `classificacao` (o código sem pontos, ex.: `1101`), `reduzido` (7 dígitos entre `0000001` e `9999999`, único no cliente; `0000000` é recusado pela CAD-02), `nome`, `tipo` (`S` grupo, `A` analítica) e `transitoria`. O plano tem 10 grupos e 13 analíticas, com os grupos antes das contas abaixo deles; a transitória é a analítica `9.9.99` (`9999`), abaixo de `9` e `9.9` (`PLANO_BASE` em `tools/fixtures_sinteticas.py`). Só analíticas aparecem como `conta_correta` no gabarito.
- **Gabarito:** `cliente`, `banco`, `apelido`, `saldo_inicial_centavos`, `saldo_final_centavos` e `movimentacoes` (`_gabarito` em `tools/fixtures_sinteticas.py`). Cada movimentação tem `data`, `valor_centavos`, `descricao`, `id_transacao` e `conta_correta` (`_movimentacoes` no mesmo arquivo).

`cnpjs_dos_clientes(semente)` devolve o CNPJ válido de cada cliente (id → CNPJ sem máscara), e o primeiro é alfanumérico. Esses CNPJs só existem em tempo de execução e nunca são gravados em arquivo (`tools/fixtures_sinteticas.py:11-12`, `:193-213`).

Nos testes, a fixture de sessão `synthetic_fixtures_dir` grava numa pasta temporária os mesmos bytes da semente padrão (`tests/conftest.py:25-37`).

## Códigos de saída e erros

| Código | Quando | Origem |
|---|---|---|
| 0 | Deu certo. | `tools/harness.py:11` |
| 1 | Falha esperada: teste vermelho, achado do `check-clean`, `fixtures/` fora de dia no `--check`. | `tools/harness.py:11`, `:812`, `:1482-1490` |
| 2 | Erro de uso (o argparse aborta com 2) ou de ambiente (`HarnessErro`), como `fixtures` existir como arquivo (em `fixtures build` e `--check`; [#59](https://github.com/LastroLabs/lastro-lancamentos/issues/59), `docs/decisoes/DECISIONS.md` §13), uma subpasta de `fixtures/` (`ofx`, `planos` ou `gabaritos`) existir como arquivo (em `fixtures build` e `--check`; [#80](https://github.com/LastroLabs/lastro-lancamentos/issues/80), `docs/decisoes/DECISIONS.md` §14) ou `progress` existir como arquivo (em `feature start`, antes da rede e do `git switch`; [#81](https://github.com/LastroLabs/lastro-lancamentos/issues/81), `docs/decisoes/DECISIONS.md` §14). | `tools/harness.py:11`, `:1578`, `:1581-1583`, `:1402-1409`, `:1477`, `:1412-1423`, `:1479`, `:1265-1273`, `:1290` |

Todo erro de negócio sai em stderr, em três linhas (`tools/harness.py:33-47`):

```text
ERRO: o que aconteceu
MOTIVO: por que aconteceu
CORREÇÃO: o que fazer
```

Só o bloco `if __name__ == "__main__"` chama `sys.exit`; `main()` devolve o código, o que permite testar (`tools/harness.py:12`, `:1575-1589`).

## Demo (HAR-06, INT-01, HAR-07)

Material para o time testar e para a banca ver. A lógica fica em `tools/demo.py` (só biblioteca
padrão); o `tools/harness.py` só monta as dependências reais. Decisões em `planos/HAR-06/plan.md`.

### `demo_world` (fixture do pytest, `tests/conftest.py`)

Grava num banco novo (clone do modelo `head`) o cadastro sintético da semente 1: escritórios,
pessoas, clientes (CNPJ de `cnpjs_dos_clientes`, só em memória), atribuições, contas bancárias,
sócios e o plano atual de cada cliente, gravado como a carga da CAD-05 grava. Não cria
competência, link nem envio: cada ficha monta o próprio estado inicial.

```python
def test_algo(demo_world):
    emp_1 = demo_world.client_id("EMP-1")
    with demo_world.client_as("contador_a") as client:  # TestClient já com sessão
        client.get(f"/api/v1/clients/{emp_1}")
```

| Membro | Para quê |
|---|---|
| `client_as(handle, app=None)` | `TestClient` novo, já com `POST /session`; cada chamada é uma sessão |
| `app_client(app=None)` | `TestClient` sem sessão (rotas públicas) |
| `firm_id`, `member_id`, `client_id`, `bank_account_id(cliente, apelido)`, `ledger_account_id(cliente, codigo)` | ids gravados, em `str`; código contábil sem pontos (`2102`) |
| `database`, `settings` | banco clonado e `Settings`, para conexão direta ou `create_app(settings)` com `dependency_overrides` |

Escopo `function` (cada teste ganha um banco). A semente grava numa transação só.

### Comandos

| Comando | O que faz |
|---|---|
| `hx demo setup` | Monta o mesmo cadastro numa API no ar, só pelas rotas: escritório e chefe pelo comando da ADM-01, contadores por convite, clientes, atribuições, contas e sócios. Depois (INT-01), carrega o plano de contas de `fixtures/planos/` em cada cliente que não tem plano (pela rota da CAD-05, como o responsável) e grava as contas das regras do EMP-1 (tarifa 4101, imposto 2102) pelo comando `lastro.registry.rule_accounts` no container `api`. Exige `hx fixtures build` antes. Na segunda vez, "O ambiente já está pronto. Nada foi alterado." Para no primeiro erro: "Não consegui <passo> (erro <status>). Nada mais foi feito." |
| `hx demo smoke` | Percorre o fluxo da demo numa API no ar e diz em que passo parou: 1 API no ar, 2 Ambiente pronto (roda o `setup`), 3 Link gerado, 4 PDF recusado com a mensagem certa, 5 Extrato recebido (30 movimentações; "já recebido" também conta como OK), 6 Classificação concluída (consulta até 30 s), 7 Quadro da revisão (OK, ou PULADO se a rota da REV-01 não existir). Para no primeiro erro: "FALHOU no passo N: <passo> (erro <status>)" e saída 1; tudo certo, saída 0. Nunca imprime código do link, senha, CNPJ nem descrição. Exige `hx fixtures build` e `hx demo pdf` antes. |
| `hx demo pdf` | Grava `fixtures/demo/EMP-1-01.pdf`, PDF sintético igual byte a byte, para mostrar a recusa ("Não reconhecemos este PDF...", NUC-05). Desde a HAR-07 grava também os dois PDFs de novembro e o gabarito `fixtures/gabaritos/EMP-1-11.json` (ver a extensão HAR-07 abaixo) |
| `hx demo preview [--cliente EMP-1]` | Mostra as descrições do gabarito como a IA as recebe (roda `tools/demo.py previa` no container, com `anonymize` e o nível de `NAME_PROTECTION_LEVEL`) |
| `hx demo score [--cliente EMP-1] [--competencia 10/2026]` | Lê o quadro da revisão (`GET /clients/{id}/review?period=`, REV-01) como o responsável e compara com o gabarito: "Regra a/b · Histórico a/b · IA a/b · Transitória sem chute a/b · Total a/b" |

**Extensão HAR-07 ([issue de contrato #209](https://github.com/LastroLabs/lastro-lancamentos/issues/209)):** `hx demo setup` completa o EMP-1 com a conta Santander 033, contas das regras de receita e despesa, contas dos sócios, transitória, contas contábeis dos três bancos e histórico sintético de outubro. A segunda execução confere a conta 033, a transitória, as contas contábeis dos bancos e o histórico antes de dizer que nada mudou. As contas das regras e dos sócios não são relidas: a rota `GET /clients/{client_id}/rule-accounts` responde 501 até a CAD-09. `hx demo pdf` também grava `fixtures/demo/EMP-1-11-inter.pdf`, `fixtures/demo/EMP-1-11-santander.pdf` e `fixtures/gabaritos/EMP-1-11.json`; o PDF de recusa anterior continua igual. Para novembro, `hx demo score --gabarito fixtures/gabaritos/EMP-1-11.json --competencia 11/2026` inclui **Parecidas** e **Cliente** no placar, porque o gabarito traz linhas com `origem_esperada` dessas camadas (ou porque o quadro as usou). O roteiro e o resultado medido ficam em `docs/demo/roteiro_final.md`.

| Variável | Uso |
|---|---|
| `LASTRO_DEMO_SENHA` | Senha de todas as pessoas da demo (`setup`, `smoke` e `score`). Sem ela: "Defina a senha da demo na variável LASTRO_DEMO_SENHA." e saída 2 |
| `LASTRO_DEMO_API` | Endereço da API (padrão `http://localhost:8000`) |

Ensaio (rodado em 02/12/2026, num projeto Docker separado): `docker compose up -d --wait`,
`LASTRO_DEMO_SENHA=<senha> hx demo setup` (dois escritórios em ~4 s), de novo (pronto, nada
alterado), `hx fixtures build`, `hx demo pdf`, `hx demo preview`.

### Armadilhas

- **Senha só no ambiente.** O `setup` passa a senha ao comando da ADM-01 por
  `docker compose exec -e LASTRO_SENHA_CHEFE`, nunca em argumento (`ps` mostra argumentos), e
  nunca a imprime. O mesmo vale para CNPJ: só em memória.
- **Cookie à mão.** O cookie de sessão é `Secure`; por `http://` o `http.cookiejar` não o
  devolve. O `UrllibApi` lê o `Set-Cookie` e manda `Cookie: lastro_session=...` em cada chamada.
- **`hx fixtures build` apaga o PDF.** Ele remove de `fixtures/` o que o gerador não produz,
  inclusive `fixtures/demo/`. Rode `hx demo pdf` de novo depois.
- **Ambiente pela metade.** Se o `chefe_1` entra mas faltam clientes, o `setup` não tenta
  remendar: pede para zerar o banco (`docker compose down -v`) e rodar de novo.
- **Contas das regras sem rota de leitura (até a CAD-09).** O `setup` só sabe se o ambiente
  está pronto pelos planos. Por isso grava as contas do EMP-1 enquanto ainda falta algum plano
  (o do EMP-1 vai primeiro e as contas logo depois): se a gravação falhar, a próxima execução
  não se diz pronta e grava de novo. Um banco em que só o plano do EMP-1 falta (montado à mão)
  escapa disso.
- **Classificação em segundo plano (INT-01, D7).** O envio pelo link agenda a classificação em
  `BackgroundTasks`, no mesmo processo. Se ela falhar, o extrato fica `falhou` e o contador usa
  `POST /clients/{id}/statements/{sid}/classify`, que responde 500 "Tente classificar de novo
  em alguns minutos." quando a classificação falha de novo.
- **`score` depende da REV-01.** O formato do quadro (`groups.*.items` com `account_code`,
  `source`, `posted_on`, `amount_cents`, `description`) segue `docs/contexto/REV-01.md`; se a
  REV-01 mudar um nome, o ajuste é em `demo.placar`.
