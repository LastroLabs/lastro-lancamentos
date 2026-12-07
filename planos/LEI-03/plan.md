# LEI-03 — PDF do Santander PJ

## 1. Objetivo e limites

Ler o PDF digital mensal **Extrato Consolidado Inteligente PJ** do Santander pela porta existente `parsing.service.read_statement(bytes)`. Entregar `ParsedStatement` com banco `033`, período do mês, saldo final do resumo e todas as movimentações da conta corrente em ordem, com valores inteiros em centavos. Os oito critérios de `features/LEI-03.json` são a prova.

O leitor aceita apenas esse modelo identificado por `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente`. Outros PDFs, inclusive o modelo PF e comprovantes, continuam recusados. Se o arquivo parecer desse modelo mas a leitura ou a conferência falhar, a recusa é `PDF_INCOMPLETE`. Investimentos após o saldo final da conta corrente ficam fora das movimentações.

## 2. Base existente e contratos

- NUC-05 já usa `pdfplumber` em `pdf_text.extract_lines` e escolhe o leitor pelo conteúdo. `santander_pdf.read_santander_pdf(data)` existe como stub. Não há necessidade de biblioteca nova, mudança na API nem novo contrato entre módulos.
- Reutilizar `ParsedStatement`, `ParsedTransaction` e `UnreadableStatementError`. `external_id` fica `None`: o número de documento do PDF não é o `FITID` do OFX.
- Preservar os contratos e os testes do OFX e do Inter. O link público já chama `read_statement` por `uploads` e verifica o banco da conta antes de gravar.
- Dados de teste serão totalmente sintéticos. `tools/pdf_sintetico.py::write_text_pdf` monta as páginas em memória; nenhuma amostra bancária real entra no repositório, teste, log ou prompt. Registrar apenas a **estrutura** do modelo em `docs/bancos/santander.md`.

## 3. Regras de leitura propostas

1. Reconhecer o cabeçalho do modelo PJ e a competência escrita como mês/ano; devolver o primeiro e o último dia desse mês. Exigir o bloco de resumo com totais de créditos, débitos e saldo final da conta corrente, além da seção `Conta Corrente` / `Movimentação` com as colunas data, descrição, documento, movimento e saldo.
2. `SALDO EM` antes das linhas define o saldo inicial; o `SALDO EM` final encerra a seção de conta corrente. Não ler valores de tabelas posteriores como transações. A data de uma linha sem data explícita herda a última data válida, inclusive após troca de página; sem data anterior, recusar.
3. Cada linha de movimento tem valor e saldo monetários na posição final. Interpretar `1.700,00-` e `- 1.700,00` como negativos, `200,00` como positivo, sem `float`. O documento pode estar vazio ou ser `-`; não entra na descrição. Linhas de complemento textual são unidas à descrição da movimentação precedente, com espaços colapsados.
4. Conferir a cadeia de saldos, desde o saldo inicial até o `SALDO EM` final, e comparar a soma de créditos, a soma de débitos e o saldo final com o resumo. Assim, linha removida ou total adulterado vira `PDF_INCOMPLETE`; nenhuma linha com valor na seção pode ser ignorada em silêncio. Sem movimentações, usar a recusa já definida para extrato vazio.
5. Recusar como `PDF_UNKNOWN` o modelo PF, comprovantes e PDFs sem as marcas e a estrutura indispensáveis; recusar como `PDF_INCOMPLETE` datas, linhas ou saldos inválidos do modelo PJ. Não registrar conteúdo do extrato em log.

As regras concretizam os exemplos da ficha e as decisões D-H, D-I, D-M e D-P em `docs/decisoes/DECISIONS.md`. A validação de um PDF real do mesmo modelo, se houver acesso autorizado, será manual e fora do Git; os testes automatizados usam apenas o modelo sintético.

## 4. Testes antes da implementação

Criar `tests/parsing/test_parsing_santander_pdf.py` com páginas sintéticas montadas por `write_text_pdf`, gabarito independente do leitor e os nomes exatos da ficha:

| Critério | Prova |
|---|---|
| c1 | 3 páginas: datas, descrições, valores, banco `033`, competência e saldo do resumo iguais ao gabarito |
| c2 | primeira linha sem data na página 3 herda a data da página 2 |
| c3 | complemento de PIX e DARF forma uma movimentação por lançamento |
| c4 | sinais nas duas grafias, documento vazio e PDF de 14 pt |
| c5 | total adulterado e movimento removido recebem `PDF_INCOMPLETE` |
| c6 | modelo PF e comprovante recebem `PDF_UNKNOWN` |
| c7 | tabela de investimentos depois do saldo final não vira movimentação |
| c8 | conta sintética `033`, envio pelo link público responde 201 e persiste as linhas |

Rodar os testes novos contra o stub e confirmar as recusas esperadas; commitar **só os testes** e registrar o hash antes de alterar `src/`. Depois implementar `santander_pdf.py`, documentação estrutural e `docs/modulos/parsing.md`, sem editar `tests/` durante a implementação. Se um teste estiver errado, parar e avisar, conforme regra 3 do `AGENTS.md`.

## 5. Verificação e entrega

Rodar `pytest tests/parsing`, `pytest tests/uploads`, `hx verify`, `hx feature verify LEI-03` e `hx check-clean` pelo PowerShell. O `hx verify` completo será executado em clone normal se os testes WEB-01 não conseguirem acessar o `.git` externo do worktree no contêiner. Atualizar `progress/LEI-03.md`, commitar a evidência gravada pelo harness e abrir PR contra `developer` com a tabela critério → teste.

## 6. Aprovação humana

- [ ] Plano e tarefas revisados por um humano antes dos testes.
- [ ] Regras de leitura e conferência da seção 3 aceitas ou ajustadas.
