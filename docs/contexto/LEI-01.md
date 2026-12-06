# LEI-01 · LEITOR E ANONIMIZAÇÃO: contexto para implementação

**Dono:** arthurlleite · **Janela:** Qua 08h–12h · **Módulo da ficha:** `parsing` (toca também `src/lastro/ai/preservation_lists.yaml` e `tests/ai/`) · **Junta:** LEI-01 e IA-06 do plano v0.3 · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

Duas entregas pequenas e independentes, na ordem:
1. **Leitor de OFX.** Uma função pura `read_ofx(bytes) -> ParsedStatement`, sem banco e sem dependência nova. Transforma o arquivo do banco em movimentações com valor em centavos e recusa o que não consegue ler com uma frase que o cliente entende.
2. **Lista de preservação.** Acrescenta 11 palavras e move 2 em `preservation_lists.yaml`, para a IA receber `PAGTO ALUGUEL` em vez de `PAGTO EMPRESA_002`.

## 1. Onde entra na demo

- **Leitor:** o cliente envia o OFX pelo link, e a ENV-01 chama `read_ofx`. Se o arquivo é PDF ou texto, a frase da recusa aparece no celular do cliente.
- **Lista:** a CLA-01 anonimiza o que sobra para a IA. Sem a lista ampliada, 13 das 17 linhas que vão à IA chegam sem sentido (medido abaixo), e a demo da IA fica fraca.

## 2. Dependências

- **`depende_de` (`passing`):** HAR-03 (gerador de OFX e `synthetic_fixtures_dir`) e IA-01 (anonimização e listas).
- **WIP:** a ACE-03 (sua, PR #98 com mudanças pedidas) precisa estar mergeada **e a branch local apagada com `git branch -D`** (squash), ou o `hx feature start LEI-01` recusa. Se o PR #98 não sair até as 08h, apague a branch local mesmo assim: o trabalho continua no PR.
- **Arquivos novos do módulo:** esta ficha cria `parsing/contracts.py`, `parsing/service.py`, `parsing/ofx.py` e `docs/modulos/parsing.md`; a DB-05 não cria nada em `parsing/`.
- **Desbloqueia:** ENV-01 (`read_ofx`) e CLA-01 (o texto legível que vai à IA). Os dois empilham sobre esta branch às 13h, então **empurre o contrato `parsing/contracts.py` na primeira hora**.

## 3. O que já existe

| Onde | O que importa |
|---|---|
| `tools/fixtures_sinteticas.py` (`_ofx`, `_decimal`, `_data_ofx`) | Como o gerador escreve o OFX: cabeçalho `OFXHEADER:100 ... ENCODING:USASCII CHARSET:1252`, SGML sem tag de fechamento nas folhas, `<BANKID>001`, `<DTSTART>`, `<DTEND>`, `<STMTTRN>` com `TRNTYPE`, `DTPOSTED` (8 dígitos), `TRNAMT` com ponto (`-486.26`), `FITID`, `MEMO`; `<LEDGERBAL><BALAMT>-10000.33`. Nenhum `NAME` |
| `tests/conftest.py::synthetic_fixtures_dir` | Pasta com `ofx/EMP-1-01.ofx` etc. e `gabaritos/EMP-1-01.json` (`movimentacoes`: `data`, `valor_centavos`, `descricao`, `id_transacao`). Nunca leia o `fixtures/` da raiz no teste (não existe na CI) |
| `src/lastro/ai/preservation_lists.yaml` | Três listas: `operacao` (fica em claro em todos os níveis), `atividade` (só em `pessoas_protegidas`), `conflito`. Cada entrada: `palavra`, `fonte`, `revisado`. ALUGUEL (linha ~675) e ENERGIA (~690) estão em `atividade`, com fonte CNAE |
| `tests/ai/test_anonimizar.py::test_listas_versionadas_com_fonte_e_sem_conflito` | Regras que a lista precisa seguir: palavra `^[A-Z]+$`; fonte `^https://\S+ \(acesso em DD/MM/AAAA\)$` ou `CNAE 0000-0/00`; `revisado` `pendente` ou um handle; **nenhuma palavra repetida entre listas** (por isso mover, não copiar) |
| `tests/ai/test_anonimizar.py::test_nenhum_nome_de_pessoa_sai_em_claro` | Usa `PIX SOCIO TESTE` e o sócio `SOCIO TESTE A`. Com SOCIO na lista, `SOCIO` sairia em claro e o teste quebraria. Por isso SOCIO fica de fora |
| `src/lastro/ai/anonymization.py` (`load_preservation_lists`, `fold`) | Lê o YAML em cada chamada; não há cache para limpar |

**Medido em 02/12 na `developer` (nível `estrito`, sócios SOCIO TESTE 01/02):**

| Entrada | Hoje | Depois da ficha (simulado numa cópia) |
|---|---|---|
| `CONTA ENERGIA` | `CONTA EMPRESA_001` | `CONTA ENERGIA` |
| `PAGTO ALUGUEL` | `PAGTO EMPRESA_002` | `PAGTO ALUGUEL` |
| `PAGTO DARF IMPOSTOS` | `PAGTO DARF PESSOA_001` | `PAGTO DARF IMPOSTOS` |
| `FOLHA PAGAMENTO` | `PESSOA_002 PAGAMENTO` | `FOLHA PAGAMENTO` |
| `VENDA CARTAO LOTE 46` | `PESSOA_003 CARTAO PESSOA_004 46` | igual à entrada |
| `BOLETO PAGO FORNECEDOR 22` | `BOLETO PAGO PESSOA_005 22` | igual à entrada |
| `PIX RECEBIDO CLIENTE 50` | `PIX RECEBIDO PESSOA_006 50` | igual à entrada |
| `PIX RECEBIDO CONTRAPARTE 90` | `PIX RECEBIDO PESSOA_007 90` | igual à entrada |
| `PRO LABORE SOCIO TESTE 12` | `PESSOA_008 12` | `PRO LABORE PESSOA_001 12` |
| TED do `EMP-1-01` | `TED ENVIADA PESSOA_009 [CPF] PESSOA_010 [CNPJ] [AGENCIA] [CONTA]` | `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]` |
| `PIX RECEBIDO MARIA DAS DORES TESTE` | `PIX RECEBIDO PESSOA_011` | `PIX RECEBIDO PESSOA_002` |
| `PAGTO ALUGUEL ALFA COMERCIO LTDA` | `PAGTO EMPRESA_003` | `PAGTO ALUGUEL EMPRESA_001` |

Na simulação, os 29 testes de `tests/ai` passaram sem edição.

## 4. O que criar

### 4.1 `src/lastro/parsing/contracts.py` (contrato v0; empurre primeiro)

```python
@dataclass(frozen=True, slots=True)
class ParsedTransaction:
    posted_on: date
    amount_cents: int            # __post_init__ recusa float e bool (como _require_cents da IA-02)
    description: str = field(repr=False)   # não vai para log (R9)
    external_id: str | None

@dataclass(frozen=True, slots=True)
class ParsedStatement:
    bank_code: str | None        # 3 dígitos
    start_date: date | None
    end_date: date | None
    closing_balance_cents: int | None   # só informativo na demo (D-G)
    transactions: tuple[ParsedTransaction, ...]

class UnreadableStatementError(Exception):
    def __init__(self, message: str) -> None: ...   # .message = frase ao usuário
```

### 4.2 `src/lastro/parsing/service.py`

`read_ofx(data: bytes) -> ParsedStatement`. Função pura; o leitor fica num arquivo privado, `parsing/ofx.py`.

**Regras do leitor:**
1. **Formato pelo conteúdo, nunca pela extensão.** Começa com `%PDF` (depois de BOM e espaços) → recusa de PDF. Tem `OFXHEADER` ou `<OFX>` (sem diferença de maiúsculas) → OFX. Vazio ou o resto → "não é OFX".
2. **Cabeçalho do OFX 1.x:** linhas `CHAVE:VALOR` antes do `<OFX>`. `CHARSET:1252` → cp1252. `ENCODING:UTF-8` → UTF-8. Sem nenhum dos dois → tenta UTF-8 e, se falhar, cp1252. Decodifique o arquivo inteiro uma vez.
3. **Tags:** percorra com uma expressão como `<(/?)([A-Za-z0-9.]+)>([^<\r\n]*)`, guardando o número da linha de cada tag (conte as quebras antes da posição). Folha SGML não fecha; o valor é o texto até a próxima tag ou o fim da linha, sem espaços nas pontas. Um leitor assim também lê tags fechadas (XML), mas OFX 2.x não é critério desta ficha.
4. **Estrutura:** `STMTRS` dentro de `BANKMSGSRSV1`. Mais de um `STMTRS` → recusa ("mais de uma conta"). Nenhum `STMTTRN` → recusa ("não tem movimentações"). Cartão de crédito (`CCSTMTRS`) fica de fora: trate como "não é OFX".
5. **Valor (`TRNAMT`, `BALAMT`):** `^[+-]?\d+([.,]\d{1,2})?$`. A parte inteira vezes 100, mais os centavos com 2 dígitos (`0.1` → 10). Fora disso (3 casas, separador de milhar, letra) → recusa com a linha da tag. **Nunca `float`, nem `Decimal` com `float`.**
6. **Data (`DTPOSTED`, `DTSTART`, `DTEND`):** os 8 primeiros caracteres como `AAAAMMDD`, por `date(int, int, int)`. Inválida ou com menos de 8 dígitos → recusa com a linha.
7. **Descrição:** `MEMO`; se não houver, `NAME`; com os dois diferentes, `NAME MEMO`; com os dois iguais, só um. Espaços internos colapsados. Sem nenhum dos dois → `""`.
8. **Banco (`BANKID`):** só dígitos; sem zeros à esquerda; completado para 3 com zeros (`1` → `001`, `0001` → `001`). Não numérico, ausente ou com mais de 3 dígitos depois de tirar os zeros → `None`.
9. **Saldo final:** `LEDGERBAL/BALAMT`, ou `None`. Nunca recusa nada (D-G).
10. **Ordem:** as transações na ordem do arquivo.

**Mensagens** (constantes no `parsing/ofx.py`; a ENV-01 reusa pelo `.message`):

| Caso | Texto |
|---|---|
| PDF | Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking. |
| Não é OFX, ou vazio | Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato OFX e envie de novo. |
| Sem movimentações | O arquivo não tem movimentações. Confira se exportou o período certo. |
| Mais de uma conta | O arquivo tem mais de uma conta. Exporte o extrato de uma conta por vez. |
| Valor ilegível | O arquivo tem um valor que não conseguimos ler (linha N). Exporte o extrato de novo. |
| Data ilegível | O arquivo tem uma data que não conseguimos ler (linha N). Exporte o extrato de novo. |

### 4.3 Lista de preservação

- **Acrescente a `operacao`:** IMPOSTOS, FOLHA, FORNECEDOR, VENDA, LOTE, CLIENTE, LABORE, PRO, CONTRAPARTE, CPF, CNPJ. Cada uma com `fonte` numa URL pública onde a palavra aparece inteira, sem acento ou com acento que o `fold` tira (gov.br da Receita para IMPOSTOS, CPF, CNPJ e "pró-labore"; eSocial para FOLHA; norma do Banco Central para CONTRAPARTE, FORNECEDOR, CLIENTE, VENDA e LOTE da maquininha), e `revisado: pendente`. Abra a página antes de citar, anote a data de acesso e não invente URL (regra 12). Se não achar fonte para uma palavra, pare e avise: ela sai da lista e a linha da fixture continua com pseudônimo.
- **Mova** ALUGUEL e ENERGIA de `atividade` para `operacao`, mantendo a fonte CNAE que já têm (o teste aceita CNAE em qualquer lista).
- **Não acrescente SOCIO** (seção 3).
- Atualize o comentário do topo do YAML, se ele disser quantas palavras há.

## 5. Critérios → testes

| Critério | Teste | Como montar |
|---|---|---|
| c1 | `tests/parsing/test_parsing_ofx.py::test_lei01_le_ofx_inteiro_igual_ao_gabarito` | `read_ofx((synthetic_fixtures_dir / "ofx/EMP-1-01.ofx").read_bytes())` contra `gabaritos/EMP-1-01.json` |
| c2 | `::test_lei01_valor_em_centavos_por_texto` | Função auxiliar que monta um OFX mínimo em `tmp_path` com N transações e um `TRNAMT` variável; para o ilegível, conferir que a linha da mensagem é a do `TRNAMT` |
| c3 | `::test_lei01_data_com_e_sem_hora_e_fuso` | Mesma montagem |
| c4 | `::test_lei01_codificacao_do_cabecalho_preserva_acento` | `"...ESCRITÓRIO".encode("cp1252")` e `.encode("utf-8")` |
| c5 | `::test_lei01_recusa_o_que_nao_e_ofx_legivel` | `pytest.raises(UnreadableStatementError)` e `.message` exata |
| c6 | `::test_lei01_descricao_e_identificador` | OFX com `NAME` e `MEMO` |
| c7 | `::test_lei01_banco_normalizado_e_saldo_ausente` | Troca do `BANKID`; OFX sem o bloco `LEDGERBAL` |
| c8 | `tests/ai/test_ai_preservation_demo.py::test_ia06_lista_tem_palavras_contabeis_com_fonte` | `yaml.safe_load` do arquivo; conjunto de palavras por lista |
| c9 | `::test_ia06_descricoes_contabeis_legiveis_no_estrito` | `lastro.ai.service.anonymize(..., level=NameProtectionLevel.STRICT)` |
| c10 | `::test_ia06_nomes_e_documentos_continuam_protegidos` | Pseudônimo por regex (`PESSOA_\d{3}`, `EMPRESA_\d{3}`); a TED lida do gabarito, não escrita no teste |
| c11 | arquivos inteiros `tests/ai/test_anonimizar.py` e `tests/ai/test_gateway_vazamento.py` | Nenhuma edição; o PR mostra `git diff developer -- tests/ai/test_anonimizar.py tests/ai/test_gateway_vazamento.py` vazio |

Nenhum CPF ou CNPJ literal no teste novo: a TED vem do gabarito sintético (`docs/SECURITY.md` §3).

## 6. Passo a passo

1. `hx feature start LEI-01`, `/planejar LEI-01`. A regra 12 pede comparar leitor próprio com 2 bibliotecas de OFX (licença, manutenção, Python 3.14). Recomendação: leitor próprio, porque o OFX 1.x é SGML sem fechamento, as bibliotecas comuns convertem valor por `float` ou estão sem manutenção, e o leitor tem menos de 150 linhas.
2. **Primeiro commit:** `parsing/contracts.py` com as dataclasses e o erro, e `read_ofx` levantando `NotImplementedError`. **Empurre**: ENV-01 e CLA-01 escrevem os testes contra isso.
3. **T1:** testes c1 a c10 (commit só de testes). O c11 já existe.
4. **T2:** cabeçalho, codificação e detecção de formato (c4, c5).
5. **T3:** tags, valor, data, descrição, banco e saldo (c1, c2, c3, c6, c7).
6. **T4:** lista de preservação (c8 a c11). É independente do leitor: se o leitor travar, entregue a lista antes.
7. **T5:** `docs/modulos/parsing.md` (contrato e mensagens), linha `parsing → uploads (ParsedStatement)` no `ARCHITECTURE.md` §6, issue `contrato:` para a ENV-01. Depois `hx verify`, `hx feature verify LEI-01`, `hx check-clean` e PR.

## 7. Armadilhas

- **`\r\n`:** os OFX do gerador usam `\n`, mas os de banco real costumam usar `\r\n`. Use `splitlines()` ou tire o `\r` do valor.
- **`TRNAMT` com espaço** (`- 611.63`) é ilegível. Não tente adivinhar.
- **`DTEND` pode ser o último dia do mês, sem movimentação nele** (é o caso do EMP-1-01: DTEND 31/10, última linha 27/10). O leitor só informa; quem confere o mês é a ENV-01.
- **Nada de log com descrição** (R9). Mensagem de erro com o número da linha, nunca com o conteúdo.
- **Lista:** palavra nova em `operacao` fica em claro **em todos os níveis**. Antes de pôr uma palavra, pense se ela pode ser parte de nome de pessoa. As 11 desta ficha passaram no teste do corpus de 200 nomes sintéticos na simulação.

## 8. Fora do escopo

PDF do BB e do Inter (RF-LEI-03), OFX 2.x como critério, cartão de crédito, conferência de saldo e de período (ENV-01, VAL-01), telefone, e-mail e Pix na anonimização (IA-03), filtro do plano para a IA (IA-04).

## 9. Pronto quando

- [ ] 11 critérios verdes; `tests/ai` inteiro verde; `hx verify` verde.
- [ ] Aviso no canal: "LEI-01 mergeada: Júlia e Guilherme, rebase".
- [ ] `progress/LEI-01.md` atualizado. Depois do merge, a WIP fica livre para a WEB-05 na quinta.
