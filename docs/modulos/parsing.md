# Módulo `parsing`: leitura do extrato OFX (LEI-01)

`src/lastro/parsing/` transforma os bytes do arquivo que o cliente envia em movimentações, sem
banco de dados e sem rede. Decisões em `planos/LEI-01/plan.md`; contexto em
`docs/contexto/LEI-01.md`.

## Uso

```python
from lastro.parsing.contracts import UnreadableStatementError
from lastro.parsing.service import read_ofx

try:
    statement = read_ofx(file_bytes)
except UnreadableStatementError as error:
    resposta_ao_cliente = error.message  # frase pronta, em português simples
```

## Contrato (versão 0)

| Item | Campos |
|---|---|
| `ParsedStatement` | `bank_code: str \| None` (3 dígitos), `start_date` e `end_date: date \| None` (`DTSTART`, `DTEND`), `closing_balance_cents: int \| None` (só informa, D-G), `transactions: tuple[ParsedTransaction, ...]` (nunca vazia) |
| `ParsedTransaction` | `posted_on: date`, `amount_cents: int` (crédito positivo, débito negativo; `float` e `bool` recusados), `description: str` (fora do `repr`), `external_id: str \| None` (`FITID`) |
| `UnreadableStatementError` | `.message`: a frase para o usuário |

Consumidores: `uploads` (ENV-01) e `classification` (CLA-01). Mudou um campo? Issue `contrato:`
e aviso aos dois (regra 11).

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

## Mensagens (constantes em `parsing/ofx.py`)

| Caso | Texto |
|---|---|
| PDF | Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking. |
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
- **Fora desta versão:** PDF (RF-LEI-03), OFX 2.x como critério, cartão de crédito.
