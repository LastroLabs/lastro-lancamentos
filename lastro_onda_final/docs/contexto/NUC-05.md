# NUC-05 · Fundação: leitura de PDF, dependências e migração: contexto para implementação

**Dono:** Caio · **Janela:** Sáb H_PR → Corte A · **Prioridade:** must · **Módulo da ficha:** `core` · **Horas:** 6–8 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Tudo que os leitores e as tabelas novas precisam, para LEI-02, LEI-03 e EXP-01 começarem.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 3 | No celular, o cliente abre o link e envia um PDF de outro banco | Recusa com o que fazer | WEB-06, NUC-05 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** — (começa sem esperar ninguém).
- **Sequência do dono (WIP=1):** NUC-05 → NUC-06 → PER-01.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `uploads/service.py` importa `read_ofx` direto ✔; `ofx._is_pdf` reconhece PDF com BOM e espaços ✔; `ParsedStatement.transactions` nunca é vazio ✔.
- Migrações até a `0009` ✔. `RULE_TYPES` é texto literal na `0009` (não importável) e está duplicado no ORM (`classification/models.py`) ✔. `migrations/env.py` não tem `target_metadata`: nomes de constraint são literais ✔.
- Não há função de apoio para RLS: cada migração repete o laço `ENABLE/FORCE/CREATE POLICY` (copie o da `0009`) ✔.
- `tests/core/test_core_demo_schema.py` fixa `HEAD="0009"` e `PREVIOUS="0008"` ✔ (R16).
- O `hx demo pdf` (HAR-06) grava um PDF de recusa lido pelo `read_ofx`; `tests/parsing/test_parsing_ofx.py:24` e `tests/harness/test_demo_tools.py:334` fixam o `MSG_PDF` ✔.

## 4. Contratos e rotas desta ficha

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `parsing` | `read_statement(data) -> ParsedStatement` | PDF (por `ofx._is_pdf`) → leitor do banco pelo texto; senão `read_ofx` | NUC-05 |
| `parsing` | `read_inter_pdf(data)`, `read_santander_pdf(data)` | `bank_code` "077" e "033" | LEI-02, LEI-03 (NUC-05: recusam com `PDF_UNKNOWN`) |
| `parsing` | `PDF_UNKNOWN`, `PDF_NO_TEXT`, `PDF_INCOMPLETE` | Mensagens (9.1) | NUC-05 |
| `parsing` (interno) | `pdf_text.extract_lines(data) -> list[list[str]]` | Captura `PdfminerException` e senha → `PDF_UNKNOWN`; todas as páginas vazias → `PDF_NO_TEXT` | NUC-05 |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`migrations/versions/0010_*.py`; `pyproject.toml`, `uv.lock`; `parsing/{service,pdf_text}.py`, `parsing/{inter_pdf,santander_pdf}.py` (só a recusa); `uploads/service.py` (só a troca para `read_statement`); `questions/models.py`, `export/models.py`, `classification/models.py`, `registry/models.py` (CHECK de `conta_regra_cliente`) (ORM); `tools/pdf_sintetico.py`; `tools/demo.py` (`MSG_PDF_RECUSADO` passa a ser o `PDF_UNKNOWN`: o smoke do `hx demo` envia um PDF pela API); **R16:** `tests/core/test_core_demo_schema.py` (c1/c7), `tests/uploads/test_uploads_public_link.py:96`, `tests/uploads/test_uploads_receive.py:208`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| NUC-05 × ENV-05 | `uploads/service.py` | Sáb | Quem mergear depois faz rebase (uma linha de import contra o bloco do período) |
| NUC-05 × ENV-05 | `tests/uploads/test_uploads_public_link.py` (`:96` e `:193`) | Sáb | Trechos diferentes; o git junta |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### NUC-05 — Fundação: leitura de PDF, dependências e migração

- **Módulo:** core (exceção de fundação, como DB-05). **Requisitos:** BD-02, RF-SEG-02, RF-LEI-03. **Depende de:** —. **Esforço:** 6–8 h. **Dono:** caio-nascime. **Janela:** sábado H_PR → Corte A (seção 10).
- **Objetivo:** tudo que os leitores e as tabelas novas precisam, para LEI-02, LEI-03 e EXP-01 começarem.

**Passo a passo:**
1. **Dependências** (regra 12 no `plan.md`): `pdfplumber` (MIT; `pypdfium2` traz o pdfium, Apache/BSD; `PyMuPDF` descartado por ser AGPL) e `openpyxl` (MIT). Grupo principal; `uv lock`. Instalação limpa em Python 3.14, só *wheels* (provado pela auditoria); a imagem `runtime` ganha cerca de 20 MB `[planejar: medir]`.
2. **Migração `0010`** e ORM (seção 5), incluindo `classification/models.py` e o estado `resolvida`. O `plan.md` registra que o rascunho A6 da primeira auditoria não cobre `pergunta_movimentacao` nem `resolvida`. A tabela `pergunta` leva também **`cancelada_em`** (a REV-02 grava a data do cancelamento e a onda só tem uma migração, D-O).
3. **`parsing/pdf_text.py::extract_lines(data)`:** `pdfplumber.open(io.BytesIO(data))`, `page.extract_text() or ""` dividido por `\n`. Captura `pdfplumber.utils.exceptions.PdfminerException` e erro de senha → `UnreadableStatementError(PDF_UNKNOWN)`; todas as páginas com texto vazio → `PDF_NO_TEXT`. Nada do conteúdo em log.
4. **`parsing/service.py::read_statement(data)`:** `ofx._is_pdf(data)` → identifica o banco pelo texto (Inter: `Instituição: Banco Inter` e `Saldo do dia:`; Santander: `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente`) e chama o leitor; nenhum → `PDF_UNKNOWN`. Não é PDF → `read_ofx`. `uploads/service.py` passa a chamar `read_statement`. Os dois leitores começam recusando com `PDF_UNKNOWN`. O `read_ofx` **mantém** o `MSG_PDF` (fixado por `tests/parsing/test_parsing_ofx.py:24` e `tests/harness/test_demo_tools.py:334`); só o `read_statement` usa `PDF_UNKNOWN`.
5. **Mensagens** (propostas):
   - `PDF_UNKNOWN`: "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter ou do Santander."
   - `PDF_NO_TEXT`: "Este PDF é uma imagem e não dá para ler. Envie o extrato em OFX ou o PDF original baixado do banco."
   - `PDF_INCOMPLETE`: "Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX ou baixe o PDF de novo."
6. **Gerador sintético** `tools/pdf_sintetico.py::write_text_pdf(pages) -> bytes` (código de referência no apêndice A3 da auditoria): PDF 1.4, Helvetica com **`/Encoding /WinAnsiEncoding`**, texto em cp1252, posições `(x, y)`; documentar que linhas precisam de **ao menos 8 pt** de distância (com 3 pt o `pdfplumber` intercala o texto, provado).
7. **R16:** no commit de testes, atualizar os testes da seção 3 que fixam `HEAD="0009"` e "Ainda não lemos PDF…".

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | A `0010` sobe, isola e desce | Banco zerado → `alembic heads` = `0010`; `pergunta`, `pergunta_movimentacao` e `exportacao` com `relforcerowsecurity`; `conta_regra_cliente` aceita `maquininha`; `sugestao` aceita `cliente`; ESC-2 não vê linhas do ESC-1; `downgrade -1` em banco sem linhas novas → `0009` sem as tabelas |
| c2 | Restrições novas | Duas linhas vivas da mesma movimentação em `pergunta_movimentacao` → `UniqueViolation`; `pergunta` respondida sem `resposta` → `CheckViolation`; `receita` numa pergunta de `saida` → `CheckViolation`; `exportacao` com `linhas` 0 ou `sha256` de 63 caracteres → `CheckViolation`; `pergunta` `cancelada` sem `cancelada_por` → `CheckViolation`; `resolvida` sem `cancelada_por` → aceita |
| c3 | Dependências | `import pdfplumber, openpyxl` no contêiner `api`; `uv lock --locked` sem mudança |
| c4 | OFX continua igual pelo despachante | `read_statement(<EMP-1-01.ofx>)` = `read_ofx(...)`; `tests/parsing` e `tests/uploads` verdes, com as duas asserções de mensagem de PDF atualizadas para `PDF_UNKNOWN` (R16) |
| c5 | Recusas de PDF | PDF mínimo da HAR-06 → `PDF_UNKNOWN`; PDF com página sem texto → `PDF_NO_TEXT`; `%PDF` corrompido → `PDF_UNKNOWN` (sem `PdfminerException` escapando); PDF com BOM antes de `%PDF` → tratado como PDF |
| c6 | Gerador sintético | Duas páginas com "Período", "ação" e "débito" → `extract_lines` devolve as linhas na ordem e com os acentos certos |
| c7 | DB-05 continua válida | c1 e c7 da DB-05, atualizados (R16), verdes |

**Prova:** `tests/core/test_core_final_schema.py`, `tests/parsing/test_parsing_dispatch.py`.

**Ponto de corte (Corte A):** se a migração atrasar, mergear primeiro passos 1, 3 a 7 (destravam os leitores) e a migração em seguida, com PR só da ficha.

## 7. Testes de outras fichas a atualizar (R16)

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `tests/core/test_core_demo_schema.py` (c1 e c7 da DB-05) | `HEAD="0009"`, `PREVIOUS="0008"` e `downgrade -1` no c7 (com a `0010`, `-1` para na `0009`: use `downgrade PREVIOUS`) | NUC-05 |
| `tests/uploads/test_uploads_public_link.py:96`, `tests/uploads/test_uploads_receive.py:208` | "Ainda não lemos PDF…" | NUC-05 |
| `tests/harness/test_demo_smoke.py` (`test_int01_smoke_percorre_fluxo_e_diz_onde_parou`) | passa pelo `MSG_PDF_RECUSADO` de `tools/demo.py:45`; o teste não muda, o `tools/demo.py` sim | NUC-05 |

Atualize-os **no seu commit de testes**, listados no `plan.md` com o motivo.

## 8. Critérios → testes

Comandos de `features/NUC-05.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/core/test_core_final_schema.py::test_nuc05_c1_0010_sobe_isola_desce -q`
- **c2:** `pytest tests/core/test_core_final_schema.py::test_nuc05_c2_restricoes_novas -q`
- **c3:** `pytest tests/core/test_core_final_schema.py::test_nuc05_c3_dependencias -q`
- **c4:** `pytest tests/parsing/test_parsing_dispatch.py::test_nuc05_c4_ofx_continua_igual_pelo_despachante -q`
- **c4:** `pytest tests/parsing -q`
- **c4:** `pytest tests/uploads -q`
- **c5:** `pytest tests/parsing/test_parsing_dispatch.py::test_nuc05_c5_recusas_pdf -q`
- **c5:** `pytest tests/harness/test_demo_smoke.py -q`
- **c6:** `pytest tests/parsing/test_parsing_dispatch.py::test_nuc05_c6_gerador_sintetico -q`
- **c7:** `pytest tests/core/test_core_final_schema.py::test_nuc05_c7_db_05_continua_valida -q`
- **c7:** `pytest tests/core/test_core_demo_schema.py -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- O `read_ofx` **mantém** o `MSG_PDF`; só o `read_statement` usa `PDF_UNKNOWN`. Trocar a mensagem do `read_ofx` quebra dois testes que não são seus.
- `pdfplumber` levanta `PdfminerException` em PDF corrompido; página sem texto devolve `""` (não `None`): trate os dois.
- No gerador sintético, linhas a menos de 8 pt de distância saem intercaladas no `extract_text` (provado). Use `/Encoding /WinAnsiEncoding` e texto em cp1252, senão os acentos somem.
- O `downgrade` falha com `CheckViolation` se houver linhas com os valores novos: escreva isso na docstring; o teste roda em banco sem linhas novas.
- `pergunta.situacao` tem quatro estados; `resolvida` não exige `cancelada_por` (a reclassificação não tem membro), `cancelada` exige.
- O rascunho A6 da primeira auditoria é do modelo da v1.0 (sem `pergunta_movimentacao`): não copie sem ajustar.
- `questions/models.py` e `export/models.py` importam `uploads.models`/`registry.models` para as FKs: depende da exceção F4 estendida (registrada nos pré-requisitos).
- Dependências no grupo principal (a imagem `runtime` usa `--no-dev`); meça o tamanho da imagem antes e depois e anote no PR.
- `tools/` não está no `sys.path` dos testes: quem importa `pdf_sintetico` (NUC-05, LEI-02, LEI-03) insere o caminho no próprio teste ou o `import` só funciona por acaso da ordem da suíte.

## 10. Ponto de corte

Corte A (H_PR + 7 h, no máximo sábado 23h). Se a migração atrasar, entram primeiro as dependências, o `read_statement`, o `extract_lines` e o gerador (destravam LEI-02 e LEI-03), e a migração em seguida. **Atenção:** o corte não destrava o `hx`: LEI-02 e LEI-03 exigem a NUC-05 `passing` (c1 e c2 dependem da migração) e não há segundo `start` da mesma ficha. Júlia e Thomaz criam a branch à mão (sem `hx feature start` e sem o nome `feat/LEI-0x-*`) a partir da `developer` com a primeira parte, e rodam o `start` quando a NUC-05 estiver `passing`; a segunda parte vai numa branch criada à mão.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='caio-nascime'; hx feature start NUC-05`.
2. `/planejar NUC-05` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
