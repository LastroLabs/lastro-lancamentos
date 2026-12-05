# Lastro — Padrões de leitura dos extratos (Inter e Santander)

Documento para orientar o código da leitura de PDF (E1) e para registrar o que os arquivos de exemplo mostraram. Foi feito a partir dos arquivos que vocês enviaram, de testes que rodei sobre eles e de pesquisa pública. **Nenhum dado pessoal real aparece aqui**: os exemplos usam nomes e números inventados.

> **Aviso de privacidade.** Os arquivos reais têm nome de pessoas e de empresa, CPF (completo e parcial), agência e conta. Eles **não podem entrar no repositório**. Os testes usam arquivos sintéticos com o mesmo layout (§12).

---

## 1. Resumo: o que decidir e construir

1. **O PDF do Inter e o do Santander são legíveis por código**, sem IA e sem OCR. São PDFs digitais com texto selecionável.
2. **Biblioteca:** `pdfplumber` (licença MIT, Python puro). Evite `PyMuPDF`, que é AGPL. Testei o `pdfplumber` nos dois bancos e o resultado foi idêntico ao do `pdftotext -layout`.
3. **O Inter é o mais fácil e o mais seguro.** O PDF e o OFX do mesmo período dão as **mesmas linhas** (data, valor e descrição), nos dois meses que tenho. O PDF traz também o saldo depois de cada linha, o que permite verificar a leitura.
4. **O Santander "Extrato Consolidado Inteligente" PJ tem uma gramática própria** (§6): data só na primeira linha do dia, nome da contraparte na linha de baixo e débito marcado com um "-" no fim do valor. O PDF traz os **totais do mês**, e a leitura que fiz bate com eles nos centavos.
5. **Regra de ouro do leitor: nunca descartar linha em silêncio.** Se uma linha não for reconhecida, ou se os totais não baterem, o arquivo é recusado com mensagem clara (§9).
6. **O comprovante do Santander (`comprovante_78`) deve ser recusado** (§7).
7. **Atenção a um limite das amostras:** o PDF e o OFX do Inter são de uma **conta de pessoa física**. O MVP atende empresas (PJ). O formato do Inter PJ precisa ser conferido com uma amostra de empresa antes de dizer que o Inter está "pronto".
8. **O OFX é mais confiável que o PDF.** Na tela do cliente, peça OFX primeiro e deixe o PDF como alternativa.

---

## 2. Arquivos analisados

| Arquivo | O que é | Linhas | Observação |
|---|---|---|---|
| Inter OFX, 05/11 a 05/12/2026 | OFX 1.0.2 (SGML) | 57 | O leitor de OFX do repositório lê sem erro |
| Inter PDF, 05/11 a 05/12/2026 | Extrato PDF, 3 páginas | 57 | Igual ao OFX em data, valor e descrição |
| Inter OFX, CSV e PDF, 30/09 a 30/10/2026 | Os três formatos de um **segundo mês**, que já estavam na sessão | 78 | Igual entre si; dá um mês a mais de Inter |
| Santander PDF "Extrato Consolidado Inteligente" PJ, outubro/2026 | Extrato mensal oficial, 7 páginas | 124 | Totais impressos conferem com a leitura |
| Santander `comprovante_78.pdf` | Lista do internet banking para empresas, 2 páginas | 30 | **Não suportado** (§7) |

---

## 3. O que verifiquei por código

| Verificação | Resultado |
|---|---|
| Inter: linhas do PDF × linhas do OFX, por (data, valor), nos dois meses | **Iguais** (57 e 78) |
| Inter: descrição do PDF × `MEMO` do OFX | **Iguais** depois de juntar espaços repetidos (o OFX tem espaço duplo em alguns nomes de estabelecimento) |
| Inter: "Saldo total" do PDF × `LEDGERBAL` do OFX | **Iguais** nos dois meses |
| Inter: cadeia "saldo por transação" (saldo anterior + valor = saldo da linha) | **Zero quebras** nos dois meses |
| Inter: CSV × OFX por (data, valor) | **Iguais** |
| Santander: soma dos créditos e dos débitos lidos × "Total de Créditos" e "Total de Débitos" do resumo | **o mesmo valor nos dois** (92 créditos, 32 débitos, 124 linhas) |
| Santander: `pdfplumber` (com e sem `layout=True`) × `pdftotext -layout` | **Mesmo resultado** |
| Leitor de OFX do repositório sobre os dois OFX do Inter | Lê 57 e 78 linhas, `bank_code` 077, período e saldo final corretos |

Isso foram testes rápidos sobre os exemplos, não o leitor final. Servem para mostrar que o caminho é viável e para escrever os testes.

---

## 4. Inter

### 4.1 OFX (formato que já funciona)

- Cabeçalho `OFXHEADER:100`, `VERSION:102`, `ENCODING:USASCII`, `CHARSET:1252`.
- As tags de valor **têm** tag de fechamento (`<CODE>0</CODE>`), o que o leitor atual aceita (o `ofx.py` trata folhas abertas e fechadas).
- Por linha (`<STMTTRN>`): `TRNTYPE` (`PAYMENT` ou `CREDIT`), `DTPOSTED` (só `AAAAMMDD`, sem hora), `TRNAMT` (ponto decimal, negativo é saída), `FITID`, `MEMO`, `NAME`.
- `MEMO` traz o tipo e o texto original, como `Pix enviado: "Cp :<8 dígitos>-<NOME>"`. O `NAME` repete o nome em outro formato.
- O trecho `Cp :<8 dígitos>` parece ser o **ISPB da instituição da contraparte**. Conferi dois códigos na lista pública do Banco Central: `60701190` é o Itaú e `90400888` é o Santander. Os outros eu não conferi.
- Tipos vistos: compra no débito, Pix enviado, Pix recebido, Pix enviado devolvido (crédito), resgate e aplicação em CDB, pagamento de fatura do cartão.
- `BRANCHID` tem hífen (`0001-9`); `ACCTID` vem sem o dígito separado (`000000019`).
- `LEDGERBAL/BALAMT` é o saldo final. Não há saldo inicial.
- A ordem das linhas no arquivo é da mais recente para a mais antiga, e `FITID` repete o dia com um sufixo.

### 4.2 PDF

Estrutura (do texto extraído):

```
Solicitado em: <data> - <hora>
<NOME DO TITULAR>
CPF/CNPJ: <documento>, Instituição: Banco Inter, Agência: 0001-9, Conta: <conta com hífen>
Período: <dd/mm/aaaa> a <dd/mm/aaaa>
Saldo total   R$ <saldo>   (bloqueado + disponível)
...
<d> de <Mês por extenso> de <aaaa>  Saldo do dia: R$ <saldo>        Valor   Saldo por transação
<Tipo>: "<texto>"   -R$ <valor>   R$ <saldo depois da linha>
```

Regras de leitura:
- **Linha de dia:** `<d> de <Mês> de <aaaa> Saldo do dia: R$ ...`. A data vale para as linhas seguintes, inclusive na página seguinte. **Só aparecem os dias com movimento.**
- **Linha de movimento:** `<Tipo>: "<texto>"` seguido do valor (com `-R$` para saída) e do saldo depois da linha. Uma linha cabe numa linha do PDF; não vi quebra.
- **Descrição** = `<Tipo>: "<texto>"`, igual ao `MEMO` do OFX.
- **Dinheiro:** `R$ 1.234,56`, ponto de milhar e vírgula decimal. Converta para centavos inteiros, sem `float`.
- **Ignore** os rodapés (`Fale com a gente ...`) e o cabeçalho de página.
- **Ordem do PDF:** dentro do dia, crescente no tempo. O saldo por transação pode ficar **negativo no meio do dia** (por exemplo, quando um resgate automático aparece depois do pagamento). Não use "saldo nunca negativo" como regra.
- **Não há saldo inicial impresso.** Mas o saldo da primeira linha menos o valor dela dá o saldo anterior. Nos dois meses a cadeia inteira fecha.

### 4.3 CSV (terceiro formato, não planejado)

- Separador `;`, decimal vírgula, milhar ponto, data `dd/mm/aaaa`.
- Cabeçalho de quatro linhas (`Extrato Conta Corrente`, `Conta ;<conta>`, `Período ;...`, `Saldo ;...`), uma linha em branco e `Data Lançamento;Histórico;Descrição;Valor;Saldo`.
- `Histórico` é o tipo (`Pix enviado `, com espaço no fim, e `Compra no débito`) e `Descrição` é o nome do estabelecimento ou da pessoa, **em colunas separadas**. Mais limpo que o OFX.
- Mais recente primeiro. Sem identificador por linha.
- É o RF-LEI-07 (Could). Custa pouco (2 a 3 h), mas **não entra** a menos que sobre tempo.

---

## 5. O que os dois PDFs têm em comum (para o desenho do leitor)

- Cada banco tem um **leitor próprio**, escolhido por um texto de identificação.
- O leitor devolve a mesma estrutura do OFX (`ParsedStatement`), de modo que o resto do fluxo não muda.
- Todo leitor termina com uma **verificação de integridade própria** (§9).

---

## 6. Santander: "Extrato Consolidado Inteligente" PJ

### 6.1 Estrutura do documento

| Página | Conteúdo | O que o leitor faz |
|---|---|---|
| 1 | Propaganda | Ignora |
| 2 | Contatos, **Resumo do mês**, início da tabela de movimento | Lê o resumo e começa o movimento |
| 3 a 5 | Movimento | Lê |
| 5 | `SALDO EM <dd/mm>` final, textos legais, **Saldos por Período** | Para de ler o movimento |
| 6 e 7 | Crédito contratado, índices econômicos, propaganda | Ignora |

Cada página repete um cabeçalho (`EXTRATO CONSOLIDADO INTELIGENTE`, `<mês>/<ano>`, a linha do modelo `Extrato_PJ_A4_Inteligente 1.0 (...) - <data do modelo>`, um código `BALP_UY_...` e `Pagina: n/7`). Isso não é movimento.

**Resumo (página 2), com os rótulos que o leitor deve procurar:**
```
Nome / Agência / Conta Corrente
(=) Saldo de Conta Corrente em <dd/mm>      <saldo inicial>
(+) Total de Créditos                       <total>
(-) Total de Débitos                        <total>
(=) Saldo de Conta Corrente em <dd/mm>      <saldo final>
```
O Resumo traz o saldo inicial, o final e os **totais**, e o texto "Resumo - <mês>/<ano>" dá o mês e o ano.

### 6.2 Gramática da tabela de movimento

Começa em `SALDO EM <dd/mm>` e termina em `SALDO EM <dd/mm>`. Colunas: `Data`, `Descrição`, `Nº Documento`, `Créditos`, `Débitos`, `Saldo`.

Exemplo de como o texto extraído (com `pdftotext -layout`) aparece, com dados inventados:

```
01/10   PIX RECEBIDO                      -        200,00
        MARIA EXEMPLO DA SILVA
        APLICACAO CONTAMAX                -                    1.700,00-      0,00
02/10   PIX RECEBIDO                      123456     350,00
        JOAO EXEMPLO
        PAGAMENTO DARF EM CANAIS          000030                 1.111,11-
        INTERNET SIMPLES NACIONAL
```

Regras:

1. **A data só aparece na primeira movimentação do dia** (`dd/mm`, sem ano). As seguintes herdam a data, **inclusive na virada de página**. O ano vem do cabeçalho `<mês>/<ano>`; se o mês da linha for diferente do mês do cabeçalho, recuse o arquivo.
2. **Uma movimentação é a linha que tem valor.** A linha seguinte, sem valor e com recuo, é o **complemento** dessa mesma movimentação. Pode ser: o nome da contraparte (truncado em 25 caracteres), um número (CPF ou conta, às vezes sem pontuação), a competência de uma tarifa (`SETEMBRO / 2026`) ou o tipo do tributo (`INTERNET SIMPLES NACIONAL`).
3. **Crédito ou débito se decide pelo sinal do valor, não pela coluna.** O débito termina com `-` colado ao valor (`2.222,22-`); o crédito não tem sinal. **A posição horizontal das colunas muda de página para página** (a página 5 tem espaçamento diferente), então nunca use posição fixa.
4. **A coluna "Nº Documento"** vem com `-` quando vazia e com um número quando há (`123456`). O `-` sozinho **não é sinal de débito**: o débito é o `-` **depois** do valor. Quando o nome é longo, o texto bruto cola o marcador no fim do nome (`... ARRAIS- 2.250,00`); remova esse `-` da descrição.
5. **O primeiro valor da linha é o movimento.** Um segundo valor na mesma linha é o **saldo do dia** (só aparece na última linha do dia). Não use o saldo da tabela como informação: na conta do exemplo ele é sempre `0,00`, provavelmente porque o dinheiro é varrido para o investimento automático.
6. **Valor:** `1.234,56`; converta para centavos inteiros.
7. A **descrição** é o texto antes do documento (`PIX RECEBIDO`) mais o complemento (o nome). O tipo e o nome precisam continuar separáveis, porque a anonimização e as regras usam o tipo.

### 6.3 Tipos que aparecem (124 linhas do exemplo)

| Tipo no extrato | Linhas | Observação para as regras |
|---|---|---|
| `PIX RECEBIDO` | 72 | Nome da contraparte no complemento. Provavelmente receita de cliente (a confirmar com a contadora) |
| `APLICACAO CONTAMAX` e `RESGATE CONTAMAX AUTOMATICO` | 18 | Investimento automático: dinheiro que sai para a aplicação e volta. **Não é receita nem despesa.** Regra por cliente com a conta de aplicação financeira |
| `PIX ENVIADO` | 12 | Nome no complemento; pode ser sócio, fornecedor ou funcionário |
| `TED RECEBIDA` | 9 | Traz **CPF ou CNPJ na própria descrição** |
| `PAGAMENTO DE BOLETO` e `... OUTROS BANCOS` | 4 | O complemento é o beneficiário |
| `PAGAMENTO DARF EM CANAIS` | 2 | O complemento diz o tributo (`SIMPLES NACIONAL`, `TRIBUTOS FEDERAIS`). Regra de imposto |
| `TARIFA MENSALIDADE PACOTE SERVICOS` e `TARIFA AVULSA ENVIO PIX` | 2 | Regra de tarifa bancária (o complemento é a competência) |
| `DEP DINHEIRO ATM` e `DEP DINHEIRO CAIXA AG` | 3 | Depósito em dinheiro |
| `TRANSFERENCIA ENTRE CONTAS` e `TRANSF VALOR P/ CONTA DIF TITULAR` | 2 | O complemento é um número de 11 dígitos |

### 6.4 Armadilhas que o leitor precisa tratar

- **Variantes do mesmo extrato.** Na pesquisa vi dois outros modelos do Santander: o `Extrato_PF_A4_Inteligente` (pessoa física, com **uma** coluna de valor com sinal, saldo em cada linha e hora na data) e o `Extrato_PJ_Inteligente` de 2020 (modelo mais antigo). O leitor só deve aceitar o modelo que foi testado, lendo o texto do modelo (`Extrato_PJ_A4_Inteligente 1.0`). Qualquer outro, **recusar** com mensagem clara (§9).
- **Segunda tabela "Movimentação".** Em outros extratos PJ vi uma seção **Investimentos** com outra tabela "Movimentação" (colunas `Valor Principal`, `Valor Bruto`, `IR/IOF`, `Valor Líquido`, com `SALDO ANTERIOR`). **Ela não é movimento da conta corrente.** O leitor só lê entre `SALDO EM <dd/mm>` e o `SALDO EM <dd/mm>` seguinte à primeira tabela, e para ali.
- **Documentos com mais de uma conta ou mais de um mês:** recusar.
- **CPF e CNPJ dentro da descrição** (`TED RECEBIDA 001.xxx.xxx-xx`, `TED RECEBIDA 03xxxxxxxxxxxx`): a anonimização (IA-03) precisa pegar com e sem pontuação.
- **Nomes truncados em 25 caracteres:** a regra de sócio por prefixo (RF-CLA-02c) é pensada para isso.

---

## 7. Santander `comprovante_78` (recusar)

É uma lista do internet banking para empresas, não um extrato mensal:
- cada linha traz só o tipo e o valor (`PIX ENVIADO DEBITO R$ 100,00`), **sem o nome da contraparte**;
- as datas são cabeçalhos em extenso (`Quinta, 12 de novembro de 2026`) e **pulam dias**, indo de 8/10 a 12/11, ou seja, **não é um mês fechado**;
- **não tem saldo nem totais**;
- tem dados do titular no cabeçalho e o texto do SAC no meio da lista.

Se alguém enviar esse formato, o sistema deve recusar com algo como: *"Este PDF não é o extrato mensal do Santander. Baixe o 'Extrato Consolidado' no Internet Banking e envie de novo."*

---

## 8. Contrato de saída

O `ParsedStatement` atual já serve: `bank_code`, `start_date`, `end_date`, `closing_balance_cents`, `transactions` (`posted_on`, `amount_cents`, `description`, `external_id`).

| Campo | Inter PDF | Santander PDF |
|---|---|---|
| `bank_code` | `077` (do texto `Banco Inter`) | `033`, fixo para o leitor do Santander (o PDF cita o 033 nas dicas de boleto, mas não traz o código no movimento) |
| `start_date` / `end_date` | De `Período: dd/mm/aaaa a dd/mm/aaaa` | Primeiro dia do mês e último dia do mês do cabeçalho; ou do `SALDO EM` inicial e final |
| `closing_balance_cents` | "Saldo total" | `Saldo de Conta Corrente em <final>` |
| `posted_on` | Linha de dia | Herdada da última data vista |
| `amount_cents` | `-R$` é saída | `-` no fim é saída |
| `description` | `<Tipo>: "<texto>"` | `<TIPO>` + complemento |
| `external_id` | **`None`** (o PDF não tem identificador) | **`None`** |

**Pontos de decisão:**
- **Identificador de linha.** O PDF não traz `FITID`. Para não duplicar linhas ao reenviar, a identificação deve usar o que há: (data, valor, descrição, número da ocorrência no dia). Isso fica para a ficha, porque pode tocar o `uploads`.
- **Descrição entre formatos.** O OFX do Inter junta `NAME` e `MEMO` na descrição (o nome aparece duas vezes). O PDF só tem o equivalente do `MEMO`. Se um cliente mandar OFX num mês e PDF no outro, o histórico (que compara descrição) pode não reconhecer a mesma contraparte. Recomendo **não mexer no OFX agora**, e anotar como limitação.
- **Conta do extrato × conta do cadastro.** O número vem em formatos diferentes (`00000001-9` no PDF, `000000019` no OFX e no CSV). **Hoje o cadastro não guarda agência nem conta** (verificado no código, §13): a conta bancária tem só o código do banco, o apelido, a moeda e os meses de cobertura. Por isso o leitor **não pode** conferir "este extrato é desta conta". O que dá para conferir é o **banco** (`bank_code` do extrato × `banco` da conta escolhida no envio). Conferir agência e conta fica como evolução (a coluna `identificacao_protegida` já existe na tabela, mas nenhuma rota ou tela a usa).
- **Campos novos** (saldo inicial, totais declarados) mudam o contrato e exigem a issue `contrato:` (regra 11 do `AGENTS.md`). **Para a E1, não precisa**: faça a verificação de integridade dentro do leitor.

---

## 9. Verificação de integridade do leitor (a trava)

Não é a conferência de saldo do produto (que ficou adiada); é a prova de que o leitor leu tudo.

| Banco | O leitor deve conferir | Se falhar |
|---|---|---|
| **Santander** | Soma dos créditos lidos = "Total de Créditos" do resumo; soma dos débitos lidos = "Total de Débitos"; saldo inicial + créditos − débitos = saldo final | Recusar o arquivo |
| **Inter** | Cadeia do "saldo por transação" sem quebra; saldo da última linha = "Saldo total" | Recusar o arquivo |
| **Ambos** | Toda linha com valor foi reconhecida (nenhuma linha com valor ficou de fora) | Recusar o arquivo |

Mensagens (no estilo das que o `ofx.py` já usa; a primeira substitui a `MSG_PDF` atual):
- Formato desconhecido: *"Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do banco."*
- Totais que não conferem: *"Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX, ou baixe o PDF de novo."*
- PDF sem texto (escaneado ou foto): *"Este PDF é uma imagem. Envie o extrato em OFX ou o PDF original do banco."*

**Resultado a mostrar ao contador:** quantas linhas foram lidas (no texto de confirmação do envio).

**Bônus para depois:** a cadeia de saldo do Inter, por linha, é uma **conferência de saldo completa e gratuita** para o PDF do Inter, e os totais do Santander também. Se a conferência de saldo voltar ao plano, esses dois já dão a base.

---

## 10. Como ler o PDF (técnica)

- **Biblioteca:** `pdfplumber`, que é MIT, Python puro e tem visualização para depurar. A pesquisa confirma o contraste: o `PyMuPDF` é **AGPL ou comercial**, o que trava uso em produto fechado ou SaaS. O `pdftotext` (poppler) funciona, mas exige o binário no Docker e é outra licença para verificar.
- **Modo:** texto por linha com `extract_text()` (ou `layout=True`); regex por tipo de linha. As coordenadas das palavras só valem como recurso de reserva, porque as colunas do Santander mudam de lugar entre páginas.
- **Sem OCR e sem IA.** PDF sem texto é recusado.
- **Um arquivo por banco** em `src/lastro/parsing/` (`pdf_inter.py`, `pdf_santander.py`), um módulo de apoio para a extração e uma função que escolhe o leitor pelo conteúdo do arquivo (começa com `%PDF`) e pelo texto de identificação.
- **Dinheiro:** nunca `float`; converta o texto para centavos inteiros (regra 8 do `AGENTS.md`).
- **Nada vai para o log:** mensagens de erro sem trechos do arquivo (como o `ofx.py` faz).

**Texto de identificação de cada formato:**

| Formato | O que procurar no texto |
|---|---|
| Inter PDF | `Instituição: Banco Inter` e `Saldo do dia:` |
| Santander consolidado PJ | `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente` |
| Santander comprovante | O nome do canal de internet banking no cabeçalho e linhas terminadas em `DEBITO` ou `CREDITO` e `R$` |

---

## 11. Notas para as outras frentes

- **Regras (A1, A4):** o exemplo do Santander mostra que **14,5% das linhas** são movimento do investimento automático. Sem regra, viram pergunta ao cliente. Tarifas e DARF também são candidatos a regra.
- **Anonimização (IA-03):** casos de teste a incluir: CPF com pontuação; CNPJ de 14 dígitos sem pontuação; número de 11 dígitos sem pontuação; `Cp :<8 dígitos>-<NOME>`; nome truncado; nome repetido em `NAME` e `MEMO`.
- **Exportação (E2b), achado da pesquisa:** a Central de Atendimento do Domínio explica a importação de lançamentos por planilha Excel. As colunas são Data (`DD/MM/AAAA`), Cód. Conta Débito, Cód. Conta Crédito, Valor, Cód. Histórico, Complemento Histórico e "Inicia Lote" (`1` no começo de cada lote), mais campos opcionais (matriz/filial, centro de custo). O texto diz para informar **só o código da conta** (o exemplo usa `5` em vez de `1.1.1.01.001`) e para **não informar valores negativos**. Há também um leiaute TXT "Lançamentos Contábeis em Lote" (registro 6000). **Isso é uma pista, não a resposta:** confirme com a contadora qual deles ela usa. Se for o código reduzido, o **plano de contas importado precisa carregar esse código**; conferir se o TXT do plano que o Lastro lê traz.

---

## 12. Testes e arquivos de exemplo

**Arquivos sintéticos** (nenhum dado real), no mesmo layout:
- um Inter PDF e o OFX equivalente, para o teste "PDF = OFX";
- um Santander PDF PJ com 3 a 4 dias, cobrindo virada de página, complemento de duas linhas, débito, crédito e documento com número;
- as variantes que devem ser **recusadas**: o comprovante, um PDF sem texto, um Santander PF, um PDF com total adulterado, um PDF com linha removida.

Os sintéticos podem ser gerados com `reportlab` imitando o texto, ou guardados como **texto extraído** com nomes trocados. O texto extraído não testa a etapa PDF→texto; por isso o PDF real fica com vocês e roda à mão antes da entrega.

**Critérios de aceite sugeridos para a E1:**
1. Inter PDF: linhas lidas = linhas do OFX do mesmo período (data, valor e descrição, ignorando espaços repetidos).
2. Santander PDF: soma de créditos e de débitos = totais do resumo; contagem de linhas = a do gabarito.
3. Arquivo com uma linha removida ou um valor alterado: **recusado** com mensagem clara.
4. PDF de formato desconhecido, sem texto ou de outro modelo do banco: **recusado**.
5. Data herdada e ano vindo do cabeçalho, inclusive na virada de página.
6. Nenhuma mensagem de erro e nenhum log com trecho do arquivo.
7. Dinheiro em `int` de centavos, nunca `float`.

**Cobertura que falta** (para dizer na apresentação): um mês de cada banco; Inter apenas de pessoa física; Santander apenas o consolidado PJ de uma conta com investimento automático.

---

## 13. Riscos e perguntas em aberto

| Risco | Impacto | O que fazer |
|---|---|---|
| Amostras de um mês só por banco | O leitor pode falhar num caso raro | As travas do §9 recusam em vez de errar; pedir outro mês quando houver |
| Inter só de pessoa física | O PDF do Inter PJ pode ter outro layout | Pedir um PDF e um OFX do Inter PJ antes de afirmar o suporte |
| Mudança do modelo pelo banco | Leitor quebra | O texto do modelo identifica a versão; versão desconhecida é recusada |
| Santander sem OFX para comparar | O gabarito do PDF é só pelos totais | Os totais do resumo dão a prova; conferir à mão uma amostra de linhas |
| Descrição diferente entre OFX e PDF | Histórico não reconhece a contraparte | Aceitar como limitação (§8) |

**Perguntas respondidas:**
1. **Inter PJ:** não há amostra. Vale como limitação declarada e, se a banca perguntar, a resposta é "testado com PF; PJ depende de amostra".
2. **Santander em OFX:** não há. O PDF consolidado é o único caminho do Santander.
3. **Agência e conta no cadastro:** não existem (tabela `conta_bancaria`: `banco`, `apelido`, `moeda`, `cobertura_inicio/fim`, `conta_contabil_id`, `identificacao_protegida` sem uso). A E1 não precisa disso; a conferência do banco basta.

---

## Fontes

- Central de Atendimento Domínio, *Como importar lançamentos contábeis do Excel?*: https://suporte.dominioatendimento.com/central/faces/solucao.html?codigo=4707
- Central de Atendimento Domínio, *Como importar extrato bancário do Excel?*: https://suporte.dominioatendimento.com/central/faces/solucao.html?codigo=5482
- Central de Atendimento Domínio, *Como importar lançamentos contábeis exportados em arquivo TXT?*: https://suporte.dominioatendimento.com/central/faces/solucao-onvio.html?codigo=7584
- Omie, *Importando os lançamentos contábeis no sistema Domínio (leiaute com separador)*: https://ajuda.omie.com.br/pt-BR/articles/9009287-importando-os-lancamentos-contabeis-no-sistema-dominio-leiaute-com-separador
- Banco Central, lista de participantes do Pix (ISPB): https://www.bcb.gov.br/content/estabilidadefinanceira/pix/IQS_dados.pdf
- Santander, tabela de serviços (menciona o "Extrato Consolidado Inteligente"): https://cms.santander.com.br/sites/WPS/documentos/arq-pacotes-servicos-santander-pj-download-item2/26-09-01_123724_tabela-de-servicos-vigente-062026.pdf
- Exemplos públicos do mesmo extrato do Santander (investimentos e modelo PF): link retirado, porque o arquivo traz dados de terceiros
- Comparação de bibliotecas de PDF (licenças): https://www.llamaindex.ai/blog/how-to-extract-data-from-pdfs
- OFX 1.x é SGML e pode omitir tags de fechamento: https://hackage.haskell.org/package/ofx-0.4.0.4/docs/ofx.haddock
