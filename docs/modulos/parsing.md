# Módulo `parsing`: leitura do extrato OFX e PDF (LEI-01, NUC-05)

`src/lastro/parsing/` transforma os bytes do arquivo que o cliente envia em movimentações, sem
banco de dados e sem rede. Decisões em `planos/LEI-01/plan.md` e `planos/NUC-05/plan.md`;
contexto em `docs/contexto/LEI-01.md`.

## Uso

```python
from lastro.parsing.contracts import UnreadableStatementError
from lastro.parsing.service import read_statement

try:
    statement = read_statement(file_bytes)  # OFX ou PDF; o envio (uploads) usa esta
except UnreadableStatementError as error:
    resposta_ao_cliente = error.message  # frase pronta, em português simples
```

## Contrato (versão 0)

| Item | Campos |
|---|---|
| `ParsedStatement` | `bank_code: str \| None` (3 dígitos), `start_date` e `end_date: date \| None` (`DTSTART`, `DTEND`), `closing_balance_cents: int \| None` (só informa, D-G), `transactions: tuple[ParsedTransaction, ...]` (nunca vazia) |
| `ParsedTransaction` | `posted_on: date`, `amount_cents: int` (crédito positivo, débito negativo; `float` e `bool` recusados), `description: str` (fora do `repr`), `external_id: str \| None` (`FITID`) |
| `UnreadableStatementError` | `.message`: a frase para o usuário |

| `read_statement(data) -> ParsedStatement` | Porta única (NUC-05): PDF vai para o leitor do banco; o resto, para `read_ofx` |
| `read_ofx(data) -> ParsedStatement` | Só OFX; mantém a mensagem antiga de PDF |
| `PDF_UNKNOWN`, `PDF_NO_TEXT`, `PDF_TOO_MANY_PAGES`, `PDF_INCOMPLETE` | Mensagens do caminho do PDF, públicas em `parsing.service` |

Consumidores: `uploads` (ENV-01) e `classification` (CLA-01). Mudou um campo? Issue `contrato:`
e aviso aos dois (regra 11).

## Caminho do PDF (NUC-05)

1. **É PDF?** Pelo mesmo teste do OFX (`ofx._is_pdf`: `%PDF` depois de BOM e espaços). Não é
   PDF → `read_ofx`, sem mudança.
2. **Texto:** `pdf_text.extract_lines(data)` tira o BOM e os espaços iniciais, abre com
   `pdfplumber` e devolve uma lista de linhas por página. Qualquer erro da biblioteca (arquivo
   corrompido, senha) vira `PDF_UNKNOWN`; no log vai só o tipo da exceção. Mais de 50 páginas
   (`MAX_PAGES`) → `PDF_TOO_MANY_PAGES`, antes de ler qualquer texto. Nenhuma página com
   texto → `PDF_NO_TEXT` (página vazia no meio segue para o leitor do banco). Cada página é
   liberada (`page.close()`) logo depois de lida: a memória não cresce com as páginas.
3. **Banco pelo texto:** Inter = "Instituição: Banco Inter" **e** "Saldo do dia:"; Santander =
   "EXTRATO CONSOLIDADO INTELIGENTE" **e** "Extrato_PJ_A4_Inteligente". Sem as marcas →
   `PDF_UNKNOWN`.
4. **Leitores:** `inter_pdf.read_inter_pdf(data)` (LEI-02) e
   `santander_pdf.read_santander_pdf(data)` (LEI-03) recebem os bytes do PDF, como chegaram, e
   chamam `extract_lines(data)` eles mesmos (o texto é extraído duas vezes: uma para reconhecer
   o banco e outra no leitor). Na NUC-05 os dois ainda recusam com `PDF_UNKNOWN`.
   `PDF_INCOMPLETE` existe para eles.

PDFs de teste: `tools/pdf_sintetico.py::write_text_pdf(pages)` (Helvetica WinAnsi, texto
cp1252). Linhas a **ao menos 8 pt** de distância, senão o `pdfplumber` intercala o texto. O
teste insere `tools/` no `sys.path` antes de importar.

## Regras de leitura

1. **Formato pelo conteúdo**, nunca pelo nome do arquivo: `%PDF` no começo (depois de BOM e
   espaços) é PDF; `OFXHEADER` ou `<OFX>` é OFX; o resto não é OFX.
2. **Codificação pelo cabeçalho:** `CHARSET:1252` → cp1252; `ENCODING:UTF-8` ou nenhuma
   declaração → UTF-8, e cp1252 se o UTF-8 falhar. O arquivo é decodificado uma vez.
3. **Tags:** folha SGML sem fechamento (`<TRNAMT>-10.00`) e folha fechada (`<MEMO>x</MEMO>`)
   são lidas igual. `\r\n` e `\n` dão o mesmo resultado.
4. **Estrutura:** um `STMTRS`. Dois ou mais → mais de uma conta. Nenhum `STMTTRN` → sem
   movimentações. Cartão de crédito (`CCSTMTRS`) → não é OFX nesta versão.
5. **Valor (`TRNAMT`):** `^[+-]?\d+([.,]\d{1,2})?$`, convertido por texto: `0.1` → 10,
   `-611,63` → -61163. Três casas, separador de milhar ou espaço → recusa com a linha.
6. **Data (`DTPOSTED`, `DTSTART`, `DTEND`):** os 8 primeiros caracteres como `AAAAMMDD`; hora e
   fuso são ignorados. Data impossível → recusa com a linha.
7. **Descrição:** `NAME MEMO`; um só quando são iguais; espaços internos colapsados; sem os dois,
   `""`.
8. **Banco (`BANKID`):** zeros à esquerda saem e o resto é completado para 3 dígitos (`1` e
   `0001` → `001`). Não numérico, ausente ou com mais de 3 dígitos → `None`.
9. **Saldo final:** `BALAMT` do `LEDGERBAL` (nunca o do `AVAILBAL`). Ausente ou ilegível → `None`,
   sem recusa (D-G; plano D4).
10. **Ordem:** a do arquivo.

## Mensagens

Do `read_statement` (constantes em `parsing/pdf_text.py`, reexportadas em `parsing/service.py`):

| Caso | Texto |
|---|---|
| PDF sem banco conhecido, corrompido ou com senha (`PDF_UNKNOWN`) | Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter ou do Santander. |
| PDF com mais de 50 páginas (`PDF_TOO_MANY_PAGES`) | Este PDF tem mais de 50 páginas. Envie o extrato de um mês só, em OFX ou no PDF baixado do banco. |
| PDF só com imagem (`PDF_NO_TEXT`) | Este PDF é uma imagem e não dá para ler. Envie o extrato em OFX ou o PDF original baixado do banco. |
| Leitor do banco não leu tudo (`PDF_INCOMPLETE`) | Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX ou baixe o PDF de novo. |

Do `read_ofx` (constantes em `parsing/ofx.py`):

| Caso | Texto |
|---|---|
| PDF (só quem chama `read_ofx` direto) | Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking. |
| Não é OFX, vazio ou cartão | Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato OFX e envie de novo. |
| Sem movimentações | O arquivo não tem movimentações. Confira se exportou o período certo. |
| Mais de uma conta | O arquivo tem mais de uma conta. Exporte o extrato de uma conta por vez. |
| Valor ilegível | O arquivo tem um valor que não conseguimos ler (linha N). Exporte o extrato de novo. |
| Data ilegível | O arquivo tem uma data que não conseguimos ler (linha N). Exporte o extrato de novo. |

`N` é a linha da tag; sem `TRNAMT` ou `DTPOSTED`, é a linha do `<STMTTRN>`.

## Armadilhas

- **Nada de log com descrição** (R9): a mensagem de erro leva o número da linha, nunca o
  conteúdo. A descrição fica fora do `repr` de `ParsedTransaction`.
- **O leitor não confere saldo nem mês.** `end_date` pode ser o último dia do mês sem
  movimentação nele (EMP-1-01: `DTEND` 31/10, última linha 27/10). Quem confere é a ENV-01.
- **Leitor próprio, sem biblioteca** (plano D1): `ofxparse` sem versão desde 2021, `ofxtools`
  GPL-3.0 e `ofx-br` novo demais. Trocar exige rodar `tests/parsing` inteiro.
- **`read_ofx` mantém o `MSG_PDF`:** dois testes de outras fichas o fixam. Só o
  `read_statement` usa as mensagens `PDF_*`.
- **Fora desta versão:** OFX 2.x como critério, cartão de crédito. PDF só do Inter e do
  Santander (D-H), lidos na LEI-02 e LEI-03.
