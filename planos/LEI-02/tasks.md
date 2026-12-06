# Tasks — LEI-02 · Ler o PDF do Inter

**Plan:** planos/LEI-02/plan.md · **Ficha:** features/LEI-02.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c7
- **Regra de negócio (em linguagem simples):** o cliente pode mandar o PDF do Inter em vez do OFX. O sistema lê cada movimentação, prova que não perdeu nenhuma (cada saldo da linha = saldo anterior + valor; o último = "Saldo total") e recusa o arquivo se a prova falhar. Nada do extrato vai para o log.
- **Critérios de aceite:**
  - [ ] `tests/parsing/test_parsing_inter_pdf.py` com as 7 funções da ficha: `test_lei02_c1_le_sintetico`, `test_lei02_c2_pdf_ofx`, `test_lei02_c3_dia_atravessa_pagina`, `test_lei02_c4_integridade`, `test_lei02_c5_saldo_negativo_meio_dia`, `test_lei02_c6_ponta_ponta`, `test_lei02_c7_sem_conteudo_log`
  - [ ] Importa o gerador pelo nome do plan (D1): `tools/` e, no c6, `tests/uploads` entram no `sys.path` (D5)
  - [ ] c1–c5 e c7 chamam `lastro.parsing.service.read_statement`; c6 envia pela rota pública com `demo_world`, `app_at` e `issue_link(period="10/2026")`
  - [ ] c4 tem três casos: valor de uma linha do meio trocado, uma linha do meio removida (pergunta 3), "Saldo total" alterado; os três dão `PDF_INCOMPLETE`
  - [ ] c5 confere no gabarito que algum saldo é negativo **antes** de ler (o teste prova o que diz)
  - [ ] c7 usa `caplog` em nível INFO: há registro do `lastro.parsing.inter_pdf` com motivo e contagem (D6, pergunta 1); nenhum registro contém descrição, valor formatado ou o nome fictício do titular
  - [ ] Opcional (D4, fora do `verificacao`): sem `Período` → `PDF_UNKNOWN`; sem movimento → `MSG_NO_TRANSACTIONS`
  - [ ] Todos falham hoje pelo motivo certo (gerador ausente ou `PDF_UNKNOWN` do esqueleto); só dados inventados
  - [ ] `tests/parsing/test_parsing_dispatch.py` não muda (sem R16)
- **Layout real do "Saldo total" (plan, seção 4):** o teste monta o sintético com rótulos numa linha e três valores `R$` na seguinte (total, disponível, bloqueado) e confere que o leitor usa o primeiro
- **Exemplos:** sintético 01/10/2026 a 31/10/2026 → `bank_code` "077", `start_date` 01/10, `end_date` 31/10, `closing_balance_cents` do gabarito; `Pix enviado: "CONTRAPARTE_001"  -R$ 1.234,56  R$ 765,44` → −123456, descrição `Pix enviado: "CONTRAPARTE_001"`
- **Arquivos:** `tests/parsing/test_parsing_inter_pdf.py`
- **Fora do escopo:** código de produção e o gerador
- **Pronto quando:** `docker compose run --rm dev pytest tests/parsing/test_parsing_inter_pdf.py -q` mostra só falhas esperadas; `docker compose run --rm dev ruff check tests/parsing` limpo

## [ ] T2 · Gerador sintético do Inter (PDF, OFX e gabarito)
- **Critérios da ficha:** c1, c2, c3, c5 (dados de entrada de todos)
- **Regra de negócio (em linguagem simples):** um extrato inventado, com o mesmo desenho do PDF do Inter, e o OFX do mesmo período, para provar o leitor sem tocar em arquivo real.
- **Critérios de aceite:**
  - [ ] `gerar_extrato_inter(inicio, fim)` devolve `paginas`, `pdf`, `ofx` e `gabarito` (D1); mesma entrada → mesmos bytes
  - [ ] PDF de 3 páginas: `Solicitado em`, nome fictício, `CPF/CNPJ` com DV inválido, `Instituição: Banco Inter, Agência: 0001-9, Conta`, `Período: dd/mm/aaaa a dd/mm/aaaa`, o bloco do saldo como no real (linha de rótulos "Saldo total / Saldo disponível: / Saldo bloqueado:", linha com três valores `R$`, linha "(bloqueado + disponível)"); linhas de dia (`<d> de <Mês> de <aaaa>  Saldo do dia: R$ ...`) e de movimento; rodapé "Fale com a gente"; um dia que começa na página 1 e continua na 2; linhas a ≥ 8 pt
  - [ ] Modelo com saldo negativo no meio de um dia, "Compra no débito", espaço duplo numa descrição e dias só com movimento; cadeia de saldo fechando no "Saldo total"
  - [ ] OFX com `CHARSET:1252`, `BANKID` 077, `DTSTART`/`DTEND` do período, `LEDGERBAL`, um `STMTTRN` por linha só com `MEMO` (D2)
  - [ ] Só biblioteca padrão e `pdf_sintetico.py` (o `tools/` roda sem o pacote `lastro`)
- **Exemplos:** `gerar_extrato_inter(date(2026,10,1), date(2026,10,31))` → gabarito com N linhas, todas em 10/2026; `read_ofx(ofx)` lê N linhas, banco 077
- **Arquivos:** `tools/pdf_sintetico_inter.py`
- **Reaproveitar:** `write_text_pdf`, `texto_pdf` · **Não criar:** outro escritor de PDF; não importar o `_ofx` privado de `fixtures_sinteticas.py`
- **Fora do escopo:** o leitor; o par da demo de 11/2026 (é da HAR-07; aqui basta o período ser parâmetro)
- **Decisões relacionadas:** D1, D2
- **Pronto quando:** `pytest tests/parsing/test_parsing_inter_pdf.py -q` falha só por `PDF_UNKNOWN` (nenhum `ImportError`) e `pytest tests/parsing/test_parsing_dispatch.py -q` passa

## [ ] T3 · Leitor: cabeçalho, dias e movimentos
- **Critérios da ficha:** c1, c2, c3, c5
- **Regra de negócio (em linguagem simples):** o PDF do Inter mostra a data uma vez por dia ("5 de outubro de 2026  Saldo do dia: ..."); as linhas abaixo são daquele dia, mesmo depois de virar a página. Cada linha traz o tipo e o texto, o valor (com "-" na saída) e o saldo depois dela. O saldo pode ficar negativo no meio do dia (um resgate entra depois do pagamento) e isso é normal.
- **Critérios de aceite:**
  - [ ] `Período` → `start_date`/`end_date`; "Saldo total" (1º valor da linha de valores abaixo dos rótulos) → `closing_balance_cents`; `bank_code` "077"
  - [ ] Linha de dia: mês por extenso em português (com acento, sem diferenciar maiúsculas) → data corrente, mantida entre páginas
  - [ ] Linha de movimento → `ParsedTransaction(posted_on, amount_cents, description, None)`; descrição = `<Tipo>: "<texto>"` com espaços colapsados; valor e saldo por texto (`R$ 1.234,56` → 123456), sem `float`
  - [ ] Cabeçalho, linhas de título e rodapé ignorados; ordem das transações = ordem do arquivo
  - [ ] Recusas da D4: sem `Período` ou sem "Saldo total" → `PDF_UNKNOWN`; sem movimento → `MSG_NO_TRANSACTIONS`
- **Exemplos:** `31 de outubro de 2026  Saldo do dia: R$ 10,00` → data 31/10/2026; `Pix recebido: "CLIENTE_TESTE"  R$ 50,00  R$ -20,00` → +5000 (saldo −2000 aceito); `Compra no débito: "LOJA  TESTE"` → `Compra no débito: "LOJA TESTE"`
- **Arquivos:** `src/lastro/parsing/inter_pdf.py`
- **Reaproveitar:** `extract_lines`, `ParsedStatement`, `ParsedTransaction`, `PDF_UNKNOWN`, `ofx.MSG_NO_TRANSACTIONS` · **Não criar:** extração de texto nova; parser de dinheiro com `float` ou `Decimal` via `float`
- **Fora do escopo:** conferir agência e conta (D-P); mudar `ofx.py`, `service.py` ou `uploads`
- **Decisões relacionadas:** D4
- **Pronto quando:** `pytest tests/parsing/test_parsing_inter_pdf.py -q -k "c1 or c2 or c3 or c5"` passa

## [ ] T4 · Integridade e log sem conteúdo
- **Critérios da ficha:** c4, c7
- **Regra de negócio (em linguagem simples):** antes de aceitar, o leitor refaz a conta: saldo anterior + valor tem de dar o saldo impresso em cada linha, e o último saldo tem de ser o "Saldo total". Se uma linha sumiu, um valor foi trocado ou uma linha com "R$" não foi entendida, o arquivo é recusado com a frase que manda reenviar. O log diz só o motivo e quantas linhas foram lidas.
- **Critérios de aceite:**
  - [ ] Saldo anterior da primeira linha = saldo dela − valor dela; quebra da cadeia → `PDF_INCOMPLETE`
  - [ ] Saldo da última linha ≠ "Saldo total" → `PDF_INCOMPLETE`
  - [ ] Linha com `R$` que não é dia, movimento nem "Saldo total" → `PDF_INCOMPLETE`; movimento antes do primeiro dia → `PDF_INCOMPLETE` (D4)
  - [ ] Na recusa, um registro INFO do logger do módulo com o motivo (`cadeia`, `saldo_total`, `linha_desconhecida`) e `linhas lidas: N` (D6); nenhuma descrição, valor, data ou nome
  - [ ] "Saldo do dia" não entra na conta (D3)
- **Exemplos:** valor da linha 12 trocado de −15000 para −16000 → `PDF_INCOMPLETE`, log "motivo cadeia; linhas lidas: 11"; "Saldo total" +1 centavo → `PDF_INCOMPLETE`, motivo `saldo_total`
- **Arquivos:** `src/lastro/parsing/inter_pdf.py`
- **Reaproveitar:** `PDF_INCOMPLETE`; padrão de log de `pdf_text.py:76` · **Não criar:** mensagem nova ao usuário
- **Fora do escopo:** conferência de saldo do produto (D-I; não é a VAL-01)
- **Decisões relacionadas:** D3, D6
- **Pronto quando:** `pytest tests/parsing/test_parsing_inter_pdf.py -q -k "c4 or c7"` passa

## [ ] T5 · Ponta a ponta e documentação do módulo
- **Critérios da ficha:** c6
- **Regra de negócio (em linguagem simples):** o cliente do EMP-1 escolhe a "Conta reserva" (Inter, 077), envia o PDF de 10/2026 pelo link e recebe "Recebemos o extrato ...: N movimentações".
- **Critérios de aceite:**
  - [ ] c6 passa **sem** mudar `uploads` ou `api` (o caminho já chama `read_statement`); se precisar mudar, pare e registre no plan
  - [ ] `docs/modulos/parsing.md`: regras de leitura do Inter, as recusas da D4 e as limitações (primeira linha removida não detectável; "Saldo do dia" não conferido; OFX real `NAME MEMO` × PDF `MEMO`; "Saldo total" com bloqueado; amostra só de pessoa física)
- **Exemplos:** POST `/api/v1/publico/{code}/statements` com o PDF → 201, `transaction_count` N, `warnings` `[]`
- **Arquivos:** `docs/modulos/parsing.md`
- **Fora do escopo:** tela, copy, `tools/demo.py` (HAR-07)
- **Pronto quando:** `pytest tests/parsing/test_parsing_inter_pdf.py::test_lei02_c6_ponta_ponta -q` passa

## [ ] T6 · Validação manual com PDF real (fora do repositório)
- **Critérios da ficha:** nenhum (evidência do PR, plano 9.7); roda quem tem os arquivos (hoje caio-nascime), com `LASTRO_LLM_API_KEY` vazio (D-M), fora do clone
- **Regra de negócio (em linguagem simples):** o sintético só prova o leitor contra o próprio gerador; o PDF de verdade pode ter detalhes que ele não imita.
- **Critérios de aceite:**
  - [ ] Já feito em 06/12 (contagens, ver plan seção 4): formato, ordem, saldo negativo, 3 páginas. PDF × OFX do mesmo período já comparados (57 = 57; descrição do PDF = `MEMO`). Falta: o `read_statement` pronto rodando no real, com a contagem e "igual ao OFX por (data, valor)"
  - [ ] Sem outras amostras para o MVP (plan, seção 5): não buscar outro mês nem Inter PJ; as limitações vão no PR e em `docs/modulos/parsing.md`
  - [ ] PR registra só contagens e "igual ao OFX"; nenhum nome, valor, trecho ou arquivo real
- **Fora do escopo:** commitar qualquer coisa do real
- **Pronto quando:** a nota está no PR e `hx check-clean` segue verde

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` (com `LASTRO_NOMES_PROIBIDOS`) e `hx verify` em OK
  - [ ] `hx feature verify LEI-02` grava `passing`
  - [ ] `progress/LEI-02.md` atualizado
- **Pronto quando:** os três comandos do `hx` terminam com código 0 (no Windows, `. .\tools\hx.ps1`, fora do contêiner `dev`)
