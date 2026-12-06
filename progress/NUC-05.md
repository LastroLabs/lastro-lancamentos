# NUC-05 · Fundação: leitura de PDF, dependências e migração

- Responsável: caio-nascime · Branch: `feat/NUC-05-fundacao-leitura-de-pdf-dependencias-e-m` · Início: 05/12/2026
- Ficha: `features/NUC-05.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Fundação da onda 4: `pdfplumber` e `openpyxl`, `read_statement` com as recusas de PDF, gerador de PDF sintético e a migração `0010` (perguntas e exportação). Implementada, com as proteções para hospedagem pequena (leitura fora do loop, página liberada, limite de 50 páginas); ficha `passing`; PR #177 aberto para a `developer`, com a CI verde.

## Próxima ação
Revisão e merge do PR #177 (base `developer`); antes do merge, rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida. Depois do merge, LEI-02 e LEI-03 podem rodar o `hx feature start`; próxima ficha do dono: NUC-06.

## Bloqueios e perguntas
- A imagem `api` cresceu 89 MB (344 → 433 MB), contra ~20 MB estimados no plano: `pypdfium2`, `pillow` e `cryptography` vêm junto. Aceitar no PR. Otimização possível, fora desta ficha: tirar o `uv` (41 MB) da imagem `runtime`.
- O `Dockerfile` (fora dos arquivos previstos da ficha) mudou para corrigir o cache do `uv` na imagem `dev`: avisar o revisor, porque afeta a imagem de todos.
- Mensagem `PDF_TOO_MANY_PAGES` ("Este PDF tem mais de 50 páginas. Envie o extrato de um mês só, em OFX ou no PDF baixado do banco."): texto proposto pelo agente, confirmar. Confirmar também, nos extratos reais (LEI-02/03, issue #176), que nenhum mês passa de 50 páginas.
- Sem teste automatizado para o limite de páginas, o `page.close()` e o `asyncio.to_thread` (`tests/` não se edita ao implementar): abrir como mudança de teste à parte.
- Leituras simultâneas somam memória (com o `page.close()`, cerca de 45 MB por leitura além da API). Sem limite de leituras simultâneas: avaliar ao escolher a hospedagem.

## Feito
- 05/12 · S1 · Plan e tasks aprovados (`8137f79`).
- 05/12 · S1 · T1: testes de c1 a c7 e R16, commit só de testes **`f2aaa34`** (`f2aaa34033392bb57d6ba8418c03bae7001f3f95`).
- 05/12 · S2 · T2: `pdfplumber` e `openpyxl` em `[project].dependencies`; `uv.lock` atualizado (pdfplumber 0.11.11, openpyxl 3.1.5, pdfminer-six 20260107, pypdfium2 5.15.2).
- 05/12 · S2 · T3/T4: `parsing/pdf_text.py` (`extract_lines`, mensagens `PDF_*`), `parsing/service.py::read_statement`, leitores-esqueleto `inter_pdf.py` e `santander_pdf.py`; `docs/modulos/parsing.md` atualizado; issue `contrato:` #176.
- 05/12 · S2 · T5: `uploads/service.py` usa `read_statement`; `tools/demo.py::MSG_PDF_RECUSADO` = texto do `PDF_UNKNOWN` (copiado: o `demo.py` roda sem o pacote `lastro`); `tools/pdf_sintetico.py::write_text_pdf`; o PDF da demo passou a usar as peças do gerador com os mesmos bytes (sha256 conferido antes e depois).
- 05/12 · S2 · T6: migração `0010` (`pergunta`, `pergunta_movimentacao`, `exportacao`, RLS forçada, CHECKs ampliados, `sugestao.candidatas`) e ORM (`questions/models.py`, `export/models.py`, `classification/models.py`, `registry/models.py`).
- 05/12 · S2 · Commit do código `d144060`; ficha `passing` gravada pelo `hx feature verify`.
- 05/12 · S2 · `ARCHITECTURE.md:195`: exceção F4 ampliada a `questions/models.py` e `export/models.py` (e registrada a ampliação de 03/12 para `uploads.models`).
- 05/12 · S2 · Leitores de PDF passam a receber `data` (`ab5f3f9`); comentário na issue #176; PR #177 aberto para a `developer`.
- 06/12 · S2 · `Dockerfile`: `UV_CACHE_DIR=/root/.cache/uv` no `uv sync` da imagem `dev` (`6f2155c`), para o c3 passar na CI.
- 06/12 · S2 · `uploads/service.py`: `read_statement` passa a rodar com `asyncio.to_thread` (`23acbbf`), para a leitura de um PDF não parar a API.
- 06/12 · S2 · `extract_lines` libera cada página com `page.close()` depois de ler o texto (`16df82b`).
- 06/12 · S2 · Limite de 50 páginas (`MAX_PAGES`): acima disso, `PDF_TOO_MANY_PAGES` antes de ler o texto (`1c7b7f8`); mensagem pública em `parsing.service`; `docs/modulos/parsing.md` atualizado.

## Rodei
- 05/12 · S1 · `docker compose run --rm dev ruff check tests/` → limpo
- 05/12 · S1 · `docker compose run --rm dev pytest` (testes novos, R16, `test_parsing_ofx.py`, `test_demo_smoke.py`) → 11 falham pelo motivo esperado (sem 0010, sem `read_statement`, sem `pdfplumber`, sem `pdf_sintetico`), 33 passam
- 05/12 · S1 · `uv lock --locked` no contêiner `dev` → código 0 (funciona sem ajuste; pergunta 4 do plan)
- 05/12 · S2 · `docker compose run --rm dev uv lock` → 7 pacotes novos; imagens `dev` e `api` reconstruídas; `api` 344 MB → 433 MB
- 05/12 · S2 · `docker compose run --rm --no-deps api python -c "import pdfplumber, openpyxl"` → OK (0.11.11 e 3.1.5); licença do `pypdfium2` nos metadados: BSD-3-Clause, Apache-2.0
- 05/12 · S2 · `docker compose run --rm dev ruff check .` → limpo; `pytest -q` → 810 passed
- 05/12 · S2 · `hx check-clean` → 0 achados (verificação de nomes pulada: `LASTRO_NOMES_PROIBIDOS` não definida)
- 05/12 · S2 · `hx verify` → OK (ruff e pytest); `hx feature verify NUC-05` → c1 a c7 OK, ficha gravada
- 05/12 · S2 · `git diff f2aaa34 -- tests/` → vazio
- 05/12 · S2 · Depois da troca para `data`: `hx verify` → OK; `hx feature verify NUC-05` → c1 a c7 OK (evidência em `ab5f3f9`)
- 06/12 · S2 · `docker compose run --rm --user 1000:1000 dev pytest ...::test_nuc05_c3_dependencias -q` → 1 passed; `hx verify` local → OK
- 06/12 · S2 · CI do PR #177 no commit `6f2155c`: `verify` e `check-clean` → pass (duas execuções)
- 06/12 · S2 · Medição, `api` antes (`12f6c74`) × depois (`dd514b1`): imagem 343 → 433 MB; memória com a aplicação carregada 86,7 → 98,9 MB; carga 1,57–1,67 s → 1,63–1,82 s; PDF sintético de 7 páginas: ~0,36 s, memória 99 → 169 MB (pico 179 MB)
- 06/12 · S2 · PDF sintético de 30 páginas: maior pausa do loop 1,7–1,8 s direto → 0,19–0,24 s com `to_thread`
- 06/12 · S2 · Depois do `to_thread`: `hx verify` → OK; `hx feature verify NUC-05` → c1 a c7 OK; `git diff f2aaa34 -- tests/` vazio
- 06/12 · S2 · Pico de memória por páginas (sintético, 40 linhas/página), antes do `page.close()`: 7 → 141 MB, 30 → 207 MB, 100 → 465 MB, 300 (< 1 MB de arquivo) → 1.216 MB. Depois: 43–47 MB só a leitura (1 a 300 páginas), texto idêntico ao antigo em todos; 300 páginas ainda levam 18–24 s
- 06/12 · S2 · Depois do `page.close()`: `hx verify` → OK; `hx feature verify NUC-05` → c1 a c7 OK; `git diff f2aaa34 -- tests/` vazio
- 06/12 · S2 · Limite: 49 e 50 páginas lidas (1,8 e 2,1 s); 51 → `PDF_TOO_MANY_PAGES` em 0,01 s; 300 em 0,07 s; 2.000 (5,7 MB) em 0,54 s; com BOM, pelo `read_statement`, mesma recusa
- 06/12 · S2 · Depois do limite: `hx verify` → OK; `hx feature verify NUC-05` → c1 a c7 OK; `git diff f2aaa34 -- tests/` vazio

## Falhou
- (nada além das falhas esperadas da T1)
- 06/12 · S2 · `hx verify` na CI: c3 falhou (`uv lock --locked` → "Permission denied" em `/tmp/.cache/uv`). Causa: o `uv sync` do build gravava o cache em `/tmp/.cache/uv` (dono root, por causa do `XDG_CACHE_HOME`) e a CI roda com `--user uid:gid`. Corrigido no `Dockerfile` com `UV_CACHE_DIR=/root/.cache/uv` no `uv sync`; c3 passa com `--user 1000:1000`; imagem `dev` 1,14 GB → 942 MB.
- 05/12 · S2 · `ruff check` acusou BLE001 na captura ampla do `extract_lines` (decisão D5): resolvido com `# noqa: BLE001` e motivo, como no resto do repositório.

## Decisões
- 05/12 · S1 · D1 a D5 e perguntas 1 a 5 do plan confirmadas por caio-nascime.
- 05/12 · S1 · c5 sem o caso "PDF cortado pela metade": conforme o corte, viraria `PDF_NO_TEXT` em vez de `PDF_UNKNOWN`; o corrompido segue coberto por dois outros arquivos.
- 05/12 · S2 · Mensagens `PDF_*` definidas em `parsing/pdf_text.py` e reexportadas em `parsing/service.py` (evita import circular com os leitores).
- 05/12 · S2 · PDF sem nenhuma página → `PDF_UNKNOWN` (não `PDF_NO_TEXT`), para o `%PDF` corrompido que o `pdfplumber` abre sem páginas.
- 05/12 · S2 · `0010` com dois índices além do plano §5 (`pergunta` por escritório/cliente/competência e `pergunta_movimentacao` por escritório/pergunta): a onda tem uma só migração (D-O), então não daria para criá-los depois. Remover se o revisor não quiser.
- 06/12 · S2 · Os dois índices extras da `0010` ficam (decisão de caio-nascime).
- 06/12 · S2 · `asyncio.to_thread` na leitura do extrato (pedido de caio-nascime). Sem teste automatizado para o não bloqueio: `tests/` não se edita ao implementar.
- 06/12 · S2 · `page.close()` no `extract_lines` (pedido de caio-nascime): só o `extract_lines` toca o `pdfplumber` e nenhum objeto de página sai dele; LEI-02/03 leem por `extract_text()` (`leitores_pdf.md`). Quem usar coordenadas (reserva do Santander) deve ler dentro do mesmo laço, antes do `close()`.
- 06/12 · S2 · Limite de 50 páginas por PDF (decisão de caio-nascime). Texto da mensagem `PDF_TOO_MANY_PAGES` proposto pelo agente, a confirmar. Sem teste automatizado (não se edita `tests/` ao implementar). Se a LEI-03 mostrar que o extrato real do Santander passa de 50 páginas, rever.
- 05/12 · S2 · Leitores de PDF recebem `data` (bytes), não as linhas: segue o contrato do plano da onda §6 e os contextos da LEI-02/03 (decisão de caio-nascime; a task T4 dizia "linhas" e foi anotada). O texto é extraído duas vezes (reconhecer o banco e ler).
- 05/12 · S2 · `ruff format` só nos arquivos novos ou tocados; `tools/demo.py` já estava fora do formato e ficou assim (o `hx verify` roda só `ruff check`).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações