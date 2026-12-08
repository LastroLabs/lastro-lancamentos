# Tasks — NUC-05 · Fundação: leitura de PDF, dependências e migração

**Plan:** planos/NUC-05/plan.md · **Ficha:** features/NUC-05.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (`f2aaa34`) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [x] T1 · Escrever os testes dos critérios (inclui R16) — commit só de testes `f2aaa34`
- **Critérios da ficha:** c1 a c7
- **Regra de negócio:** o sistema passa a aceitar PDF pela mesma porta do OFX: OFX continua igual; PDF desconhecido, imagem ou corrompido é recusado com uma frase que diz o que fazer. O banco ganha as tabelas de perguntas e de exportação, isoladas por escritório como as outras.
- **Critérios de aceite:**
  - [ ] `tests/core/test_core_final_schema.py` com `test_nuc05_c1_0010_sobe_isola_desce`, `test_nuc05_c2_restricoes_novas`, `test_nuc05_c3_dependencias`, `test_nuc05_c7_db_05_continua_valida`
  - [ ] `tests/parsing/test_parsing_dispatch.py` com `test_nuc05_c4_ofx_continua_igual_pelo_despachante`, `test_nuc05_c5_recusas_pdf`, `test_nuc05_c6_gerador_sintetico`
  - [ ] c1 confere também `sugestao.candidatas` e `pergunta.cancelada_em` (pergunta 5 do plan)
  - [ ] c3 segue D2: `pdfplumber` e `openpyxl` em `[project].dependencies` (não no grupo `dev`), `import` dos dois e `uv lock --locked` com código 0
  - [ ] c7 segue D4: 7 tabelas da DB-05 com RLS forçada depois da `0010`; `tipo_regra_sem_conta='outro'` ainda dá `CheckViolation`
  - [ ] R16, cada um anotado no PR com o motivo: `test_core_demo_schema.py` (`HEAD="0010"`; c7 com `downgrade`, `PREVIOUS`), `test_uploads_public_link.py:96` e `test_uploads_receive.py:208` (texto do `PDF_UNKNOWN`)
  - [ ] `test_parsing_ofx.py:24` e `test_demo_tools.py:334` **não** mudam (o `read_ofx` mantém o `MSG_PDF`)
  - [ ] o teste insere `tools/` no `sys.path` ele mesmo antes de importar `pdf_sintetico` (como `test_demo_tools.py:24`)
  - [ ] Todos falham hoje pelo motivo certo; só dados inventados
- **Exemplos:** PDF de 1 página só com "Extrato teste" → `PDF_UNKNOWN`; PDF de 1 página com conteúdo vazio → `PDF_NO_TEXT`; `b"%PDF-1.4\nlixo"` → `PDF_UNKNOWN` e nenhuma outra exceção; `b"\xef\xbb\xbf" + pdf_de_demonstracao()` → mensagem `PDF_*`; c2: duas linhas `viva=true` com a mesma `movimentacao_id` → `UniqueViolation`; `exportacao.sha256` com 63 caracteres → `CheckViolation`
- **Arquivos:** `tests/core/test_core_final_schema.py`, `tests/parsing/test_parsing_dispatch.py`, os três arquivos R16
- **Reaproveitar:** fixtures `fresh_database`, `migrated_database`, `synthetic_fixtures_dir`; helpers e semeadura de `test_core_demo_schema.py` (importar de `conftest` o que já está lá; copiar `_seed_firm` só se não houver como importar)
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm dev pytest tests/core/test_core_final_schema.py tests/parsing/test_parsing_dispatch.py -q` mostra só falhas esperadas

## [x] T2 · Dependências
- **Critérios da ficha:** c3
- **Regra de negócio:** ler PDF e gerar planilha exigem duas bibliotecas; elas vão para a imagem que roda em produção, não só para a de desenvolvimento. É a única ficha da onda que acrescenta dependência (R15).
- **Critérios de aceite:**
  - [ ] `pdfplumber` e `openpyxl` em `[project].dependencies`, com comentário "NUC-05, plan D1", como as demais
  - [ ] `uv lock` atualizado; `uv lock --locked` sem mudança
  - [ ] Tamanho da imagem `runtime` antes e depois anotado (só no PR); licença do `pypdfium2` conferida no PyPI e anotada
- **Arquivos:** `pyproject.toml`, `uv.lock`
- **Não criar:** grupo novo de dependências
- **Decisões relacionadas:** D1, D2
- **Pronto quando:** `pytest tests/core/test_core_final_schema.py::test_nuc05_c3_dependencias -q` passa

## [x] T3 · `extract_lines`: texto do PDF, linha a linha
- **Critérios da ficha:** c5 (parte), c6 (parte)
- **Regra de negócio:** antes de reconhecer o banco, o sistema tira o texto de cada página. PDF que não abre (corrompido ou com senha) não é aceito; PDF que só tem imagem também não, mas com outra mensagem, porque o que fazer é diferente.
- **Critérios de aceite:**
  - [ ] `parsing/pdf_text.py::extract_lines(data) -> list[list[str]]` (uma lista de linhas por página)
  - [ ] tira BOM e espaços iniciais antes de abrir (D3)
  - [ ] erro de abertura ou extração → `UnreadableStatementError(PDF_UNKNOWN)`, sem deixar escapar exceção da biblioteca (D5)
  - [ ] todas as páginas sem texto → `PDF_NO_TEXT`
  - [ ] nada do conteúdo em log
- **Exemplos:** 2 páginas → `[["Período ..."], ["ação", "débito"]]`; página com `extract_text()` vazio em todas → `PDF_NO_TEXT`
- **Arquivos:** `src/lastro/parsing/pdf_text.py`, `src/lastro/parsing/ofx.py` (só se precisar expor as constantes de mensagem; preferir em `pdf_text.py` ou `service.py`)
- **Reaproveitar:** `UnreadableStatementError` · **Não criar:** detector de PDF novo
- **Pronto quando:** T4 e T5 passam o c5 e o c6

## [x] T4 · `read_statement` e os leitores-esqueleto
- **Critérios da ficha:** c4, c5
- **Regra de negócio:** uma porta só para o extrato. Se o arquivo é PDF, o sistema procura no texto a marca do Inter ou do Santander e chama o leitor daquele banco; sem marca, recusa dizendo quais arquivos aceita. Se não é PDF, segue o caminho do OFX de sempre. Nesta ficha os leitores do Inter e do Santander ainda recusam tudo; LEI-02 e LEI-03 os completam.
- **Critérios de aceite:**
  - [ ] `parsing/service.py::read_statement(data) -> ParsedStatement`; `ofx._is_pdf` decide o caminho
  - [ ] Marcas: Inter = "Instituição: Banco Inter" **e** "Saldo do dia:"; Santander = "EXTRATO CONSOLIDADO INTELIGENTE" **e** "Extrato_PJ_A4_Inteligente"
  - [ ] `parsing/inter_pdf.py::read_inter_pdf` e `parsing/santander_pdf.py::read_santander_pdf` recebem os bytes do PDF (`data`) e levantam `PDF_UNKNOWN` (05/12, por caio-nascime: era "recebem as linhas"; mudou para seguir o contrato do plano da onda §6 e os contextos da LEI-02/03, issue #176)
  - [ ] `PDF_UNKNOWN`, `PDF_NO_TEXT`, `PDF_INCOMPLETE` públicas em `parsing` com os textos do plano 9.1 (pergunta 1)
  - [ ] `read_ofx` e `MSG_PDF` intocados; `read_statement(OFX)` == `read_ofx(OFX)`
  - [ ] issue `contrato:` aberta para `parsing.read_statement` e as mensagens (regra 11); `docs/modulos/parsing.md` atualizado
- **Exemplos:** `EMP-1-01.ofx` sintético → mesmo `ParsedStatement` do `read_ofx`; PDF sintético com as duas marcas do Inter → `PDF_UNKNOWN` (vindo do leitor-esqueleto); PDF sem marca → `PDF_UNKNOWN`
- **Arquivos:** `src/lastro/parsing/{service,inter_pdf,santander_pdf}.py`, `docs/modulos/parsing.md`
- **Fora do escopo:** ler movimentações de PDF (LEI-02/03); `PDF_INCOMPLETE` só existe, não é usado
- **Pronto quando:** `pytest tests/parsing/test_parsing_dispatch.py::test_nuc05_c4_ofx_continua_igual_pelo_despachante -q` e `pytest tests/parsing -q` passam

## [x] T5 · Envio usa o despachante; demo e gerador sintético
- **Critérios da ficha:** c4, c5, c6
- **Regra de negócio:** o cliente que manda PDF pelo link passa a ver a recusa nova. A demo (`hx demo smoke`) espera essa mesma frase. Os leitores precisam de PDFs inventados para testar, com acentos corretos.
- **Critérios de aceite:**
  - [ ] `uploads/service.py` troca só o import e a chamada: `read_ofx` → `read_statement`
  - [ ] `tools/demo.py::MSG_PDF_RECUSADO` = `PDF_UNKNOWN` (o `hx demo pdf` continua gravando o mesmo arquivo)
  - [ ] `tools/pdf_sintetico.py::write_text_pdf(pages) -> bytes`: PDF 1.4, Helvetica `/WinAnsiEncoding`, texto cp1252, itens `(x, y, texto)` por página; docstring avisa "linhas a ao menos 8 pt"
- **Exemplos:** 2 páginas com "Período", "ação", "débito" a 14 pt → `extract_lines` devolve na ordem e com acento
- **Arquivos:** `src/lastro/uploads/service.py`, `tools/demo.py`, `tools/pdf_sintetico.py`
- **Reaproveitar:** `tools/demo.py::_texto_pdf` e a montagem de `pdf_de_demonstracao` (mover para `pdf_sintetico.py` e importar no `demo.py` só se não mudar os bytes do `hx demo pdf`)
- **Fora do escopo:** geradores por banco (`pdf_sintetico_inter.py` etc., LEI-02/03)
- **Pronto quando:** `pytest tests/parsing/test_parsing_dispatch.py -q`, `pytest tests/uploads -q` e `pytest tests/harness/test_demo_smoke.py -q` passam

## [x] T6 · Migração `0010` e ORM
- **Critérios da ficha:** c1, c2, c7
- **Regra de negócio:** perguntas ao cliente são guardadas em grupo (`pergunta`) com as linhas de extrato que cada uma cobre (`pergunta_movimentacao`); uma linha só pode estar em uma pergunta viva. Cada exportação fica registrada com o arquivo e seu hash. Tudo isolado por escritório, como as tabelas da demo. As regras ganham tipos novos (maquininha, transferência, receita, despesa, empréstimo) e a sugestão ganha a origem "cliente".
- **Critérios de aceite:**
  - [ ] `migrations/versions/0010_*.py` conforme plano §5: três tabelas com PK (`escritorio_id`, `cliente_id`, `id`), FKs com escopo, dinheiro `BIGINT`, laço RLS copiado da `0009`; CHECKs ampliados por drop/create com literais; `sugestao.candidatas TEXT[]`; `pergunta.cancelada_em`
  - [ ] CHECKs da `pergunta`: respondida ⇔ `resposta` e `respondida_em`; cancelada ⇒ `cancelada_por`; `receita` só entrada, `despesa` só saída; UNIQUE parcial (`escritorio_id`, `movimentacao_id`) WHERE `viva`
  - [ ] `downgrade` restaura os CHECKs da `0009`, remove coluna e tabelas; docstring avisa da `CheckViolation` com linhas novas
  - [ ] ORM: `questions/models.py` (`Question`, `QuestionLine`), `export/models.py` (`ExportRecord`), `SuggestionRow.candidates`, `RULE_TYPES` e CHECK de `origem` em `classification/models.py`, CHECK de `tipo` em `registry/models.py`
  - [ ] imports entre modelos só os da F4 estendida; sugerir no PR a atualização de `ARCHITECTURE.md:195`
- **Exemplos:** pergunta `cancelada` sem `cancelada_por` → `CheckViolation`; `resolvida` sem `cancelada_por` → aceita; `exportacao.linhas = 0` → `CheckViolation`
- **Arquivos:** `migrations/versions/0010_*.py`, `src/lastro/{questions,export,classification,registry}/models.py`
- **Não criar:** função de apoio para RLS; contratos ou serviços de `questions`/`export` (NUC-06)
- **Pronto quando:** `pytest tests/core/test_core_final_schema.py -q` e `pytest tests/core/test_core_demo_schema.py -q` passam

## [x] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff f2aaa34 -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK (PowerShell, fora do `dev`)
  - [ ] `hx feature verify NUC-05` grava `passing`
  - [ ] PR com: R16 e motivo, tamanho da imagem, saída do import no contêiner `api`, nota de 3 linhas
- **Pronto quando:** os três comandos do `hx` terminam com código 0
