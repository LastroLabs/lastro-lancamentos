# Plan — NUC-05 · Fundação: leitura de PDF, dependências e migração

**Status:** aprovado
**Branch:** feat/NUC-05-fundacao-leitura-de-pdf-dependencias-e-m · **Data:** 05/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/NUC-05/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| — | Nenhuma em aberto: perguntas 1 a 5 resolvidas na seção 5 | — | — | — |

Mudanças sugeridas na ficha (o humano aplica em PR):
- c5: trocar "PDF com página sem texto" por "PDF cujas páginas não têm texto".
- c3: trocar "no contêiner `api`" por "no grupo principal do `pyproject.toml` (a imagem `runtime` usa `--no-dev`) e importáveis no ambiente de teste".
- c1: acrescentar "`sugestao.candidatas` e `pergunta.cancelada_em` existem".

## 2. Decisões tomadas pelo agente
### D1 · Bibliotecas: `pdfplumber` e `openpyxl`, no grupo principal (regra 12)
- **Alternativas PDF:** A) `pdfplumber` (MIT; usa `pdfminer.six`, MIT, e `pypdfium2`) · B) `pdfminer.six` direto (MIT; menos ajuda para linhas e posições) · C) `PyMuPDF` (AGPL: descartado).
- **Alternativas planilha:** A) `openpyxl` (MIT; lê e escreve) · B) `XlsxWriter` (BSD-2; só escreve) .
- **Escolhida:** A e A. **Motivo:** D-H já fixa o `pdfplumber`; o `openpyxl` é o do plano (EXP-01) e também lê, o que ajuda o teste da planilha. Ambos testados em Python 3.14 segundo o PyPI. A T1 de 26/11 (`DECISIONS.md`) tirou o `openpyxl` do **plano de contas**; ele volta só para a exportação (D-K): não reabre a T1.
- **Fontes:** https://pypi.org/project/pdfplumber (acesso 05/12/2026: MIT, testado em 3.10–3.14, fixa `pdfminer.six==20251107` e pede `pypdfium2>=4.18`) · https://xlsxwriter.readthedocs.io/alternatives.html (acesso 05/12) · https://openpyxl.readthedocs.io/en/3.1/performance.html (acesso 05/12). Licença do `pypdfium2` **não confirmada** na busca: conferir no PR.
- **Impacto:** T2, c3. Registrar no PR o tamanho da imagem `runtime` antes e depois (plano §17).
- [x] confirmar (caio-nascime, 05/12)

### D2 · c3 provado sem Docker dentro do teste
- **Alternativas:** A) teste confere `[project].dependencies` + `import` no `dev` + `uv lock --locked` · B) teste chama `docker compose run api` (não funciona: o `dev` não tem a CLI) · C) só manual.
- **Escolhida:** A — o estágio `runtime` do `Dockerfile:66` instala exatamente o grupo principal com `--locked --no-dev`; estar no grupo principal com o lock em dia implica estar no `api`.
- **Impacto:** T1, T2. Evidência manual no PR (pergunta 3).
- [x] confirmar (caio-nascime, 05/12)

### D3 · `extract_lines` tira o BOM antes de abrir o PDF
- **Alternativas:** A) passar os bytes como chegam · B) remover o BOM UTF-8 e espaços iniciais, como o `ofx._is_pdf`.
- **Escolhida:** B — o `_is_pdf` aceita BOM e espaços (`parsing/ofx.py:125`); sem tirar, os deslocamentos do `xref` ficam errados e o `pdfminer` pode falhar onde o arquivo é válido. O c5 só exige "tratado como PDF" (mensagem `PDF_*`, nunca `MSG_PDF` nem `MSG_NOT_OFX`).
- **Impacto:** T3, c5.
- [x] confirmar (caio-nascime, 05/12)

### D4 · R16 na DB-05: `HEAD="0010"` e c7 desce com `downgrade 0008`
- **Alternativas:** A) `HEAD="0010"`, `PREVIOUS="0008"` e no c7 `downgrade PREVIOUS` (desce as duas) · B) manter `HEAD="0009"` e subir só até a `0009` (`upgrade 0009`).
- **Escolhida:** A (contexto §7). A checagem de tabelas do c7 olha só as 7 da DB-05, então continua valendo; `test_nuc05_c7_db_05_continua_valida` confere, com a `0010` aplicada, que as 7 tabelas mantêm RLS forçada e que os CHECKs da `0009` não ampliados ainda recusam (`tipo_regra_sem_conta='outro'`).
- **Impacto:** T1, c7.
- [x] confirmar (caio-nascime, 05/12)

### D5 · Erros do `pdfplumber` capturados de forma ampla
- **Alternativas:** A) capturar só `pdfplumber.utils.exceptions.PdfminerException` e o erro de senha · B) A + qualquer `Exception` da abertura e da extração, convertida em `PDF_UNKNOWN` sem logar o conteúdo.
- **Escolhida:** B — o nome exato das exceções não foi verificado (biblioteca não instalada ainda); o c5 exige que nada escape. Log só do tipo da exceção.
- **Impacto:** T3, c5.
- [x] confirmar (caio-nascime, 05/12)

## 3. Resumo e abordagem
Fundação da onda 4: dependências de PDF e planilha, o despachante `read_statement` com as recusas de PDF, o gerador de PDF sintético e a migração `0010` (perguntas e exportação), para LEI-02, LEI-03, NUC-06 e EXP-01 começarem.
Ordem (plano 9.1 e corte A): (1) dependências e lock; (2) `parsing/pdf_text.py::extract_lines`; (3) `parsing/service.py::read_statement`, recusas e leitores-esqueleto `inter_pdf.py`/`santander_pdf.py`; (4) `uploads/service.py` troca `read_ofx` por `read_statement` e `tools/demo.py::MSG_PDF_RECUSADO` passa a ser o `PDF_UNKNOWN`; (5) `tools/pdf_sintetico.py::write_text_pdf`; (6) migração `0010` e ORM (`questions/models.py`, `export/models.py`, `classification/models.py`, `registry/models.py`). O `read_ofx` mantém o `MSG_PDF`. Se a migração atrasar, os passos 1 a 5 vão primeiro (corte A), sabendo que o `hx` só libera LEI-02/03 com a ficha `passing`.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/NUC-05.md` e `README.md`; plano v1.4 §2, 4–7, 8, 9.1 e 17; `docs/decisoes/onda_final_para_colar.md`. Todos existem. As decisões já estão coladas em `DECISIONS.md` §17 (confere, só muda o cabeçalho).
- **DECISIONS lidas:** D-H (PDF por `pdfplumber`, só Inter e Santander) · D-I (sem conferência de saldo; leitor recusa se falhar) · D-K (exportação, motiva o `openpyxl`) · D-O (uma migração, a `0010`) · F3 e "exceções de fundação" (NUC-05 toca vários módulos; F4 estendida a `questions/models.py` e `export/models.py`) · T1 de 26/11 (tirou o `openpyxl` do plano de contas) · nota de 05/12: PR #150 já mergeado.
- **Planos de dependências:** sem `depende_de`; nenhum plan herdado. Nenhum plan fora da lista foi necessário.
- **Código (confere com o contexto §3):** `uploads/service.py:14` importa `read_ofx` ✔; `ofx._is_pdf` com BOM e espaços (`parsing/ofx.py:125`) ✔; `MSG_PDF` em `ofx.py:22` ✔; `UnreadableStatementError(message)` em `parsing/contracts.py` ✔; migrações até `0009` ✔; `RULE_TYPES` literal em `0009:46` e duplicado em `classification/models.py:27` ✔; laço RLS em `0009:348-360` ✔; CHECK de `tipo` também em `registry/models.py:310` ✔; `HEAD="0009"`/`PREVIOUS="0008"` em `tests/core/test_core_demo_schema.py:42` ✔; c7 da DB-05 usa `downgrade -1` (`:605`) ✔; `MSG_PDF_RECUSADO` em `tools/demo.py:45` ✔; `pdf_de_demonstracao` em `tools/demo.py:773` (Helvetica WinAnsi, modelo para o gerador) ✔; `questions/` e `export/` só têm `__init__.py` ✔; `uv` existe na imagem base (`Dockerfile:9`); `runtime` usa `--no-dev` (`:66`) ✔.
- **Divergências:** (a) `ARCHITECTURE.md:195` ainda descreve a F4 só para `uploads`, `classification` e `review` (o plano cita `:180`); a extensão está só no `DECISIONS.md` — ATENÇÃO, sugerir atualizar o `ARCHITECTURE.md`. (b) Plano 9.1 passo 2 não cita `cancelada_em`; o contexto §6 cita: vale o contexto (pergunta 5). (c) Apêndices A3 (`write_text_pdf`) e A6 (rascunho da `0010`) dos relatórios de auditoria **não estão no repositório**: não verificável; usar `tools/demo.py::pdf_de_demonstracao` como base. (d) "hx verify ~7–8 min": superado pelo #150.
- **Reaproveitar:** `ofx._is_pdf`; `UnreadableStatementError`; `ParsedStatement`; laço RLS e padrão de PK da `0009`; `pdf_de_demonstracao`/`_texto_pdf` como modelo; fixtures `fresh_database`, `migrated_database`, `synthetic_fixtures_dir`; helpers de `test_core_demo_schema.py` (`_alembic`, `_seed_firm`).
- **Não criar:** segundo detector de PDF; função de apoio de RLS; mensagens de PDF fora de `parsing`.
- **Pesquisa externa:** D1 (links acima).

## 5. Decisões (já resolvidas)
- 05/12 · D1 a D5 confirmadas (por caio-nascime)
- 05/12 · Textos de `PDF_UNKNOWN`, `PDF_NO_TEXT` e `PDF_INCOMPLETE`: os do plano 9.1, registrados em `docs/modulos/parsing.md` (resposta à pergunta 1, por caio-nascime)
- 05/12 · `PDF_NO_TEXT` só quando todas as páginas estão sem texto; o teste usa PDF de 1 página; página vazia no meio segue para o leitor do banco (resposta à pergunta 2, por caio-nascime)
- 05/12 · c3 provado como na D2; o PR leva a saída do import no contêiner `api` e o tamanho da imagem (resposta à pergunta 3, por caio-nascime)
- 05/12 · O teste roda `uv lock --locked`; se falhar por falta de rede, vira conferência estática do `uv.lock`, anotada (resposta à pergunta 4, por caio-nascime)
- 05/12 · A `0010` cria `sugestao.candidatas` e `pergunta.cancelada_em`, conferidas no c1 (resposta à pergunta 5, por caio-nascime)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | "Página sem texto" × "todas as páginas vazias" (pergunta 2) | ATENÇÃO | c5 |
| 2 | Import "no contêiner `api`" não roda pelo pytest (pergunta 3, D2) | ATENÇÃO | c3 |
| 3 | `uv lock --locked` pode depender de rede (pergunta 4) | ATENÇÃO | c3 |
| 4 | Colunas `candidatas` e `cancelada_em` sem critério (pergunta 5) | ATENÇÃO | c1 |
| 5 | Mensagens de recusa só propostas (pergunta 1) | ATENÇÃO | c4, c5 |
| 6 | Corte A não destrava o `hx` dos leitores (contexto §10) | ATENÇÃO | — |
| 7 | `ARCHITECTURE.md` sem a F4 estendida | ATENÇÃO | c1 (ORM) |
| 8 | Ficha densa, 7 critérios e vários módulos: coberta por F3/exceção de fundação, não é achado | — | — |
| 9 | R16: 3 testes de outras fichas mudam no commit de testes (`test_core_demo_schema.py` c1/c7, `test_uploads_public_link.py:96`, `test_uploads_receive.py:208`); revisar com o dono da DB-05/ENV-01 ou o integrador | ATENÇÃO | c4, c7 |

## 7. Riscos
- Gerador sintético não cobre fontes embutidas nem colunas próximas dos PDFs reais (plano §17) → fica com LEI-02/03; aqui só o c6.
- Linhas a menos de 8 pt saem intercaladas → documentar na docstring do `write_text_pdf` e usar 14 pt no teste.
- `downgrade` falha com linhas novas (`CheckViolation`) → docstring; teste em banco sem linhas novas.
- Conflito com ENV-05 em `uploads/service.py` e `test_uploads_public_link.py` → quem mergear depois faz rebase.
- Dado real: nenhum PDF real no repositório; só PDFs gerados no teste. `hx check-clean` antes do PR.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Decisões do agente confirmadas (D1–D5)
- [x] Plan e tasks revisados por caio-nascime em 05/12
