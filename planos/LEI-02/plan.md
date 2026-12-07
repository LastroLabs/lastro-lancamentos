# Plan — LEI-02 · Ler o PDF do Inter

**Status:** aprovado (caio-nascime, 06/12/2026)
**Branch:** feat/LEI-02-ler-o-pdf-do-inter · **Data:** 06/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/LEI-02/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | c7 diz "log com tipo e contagem" sem dizer qual log, qual tipo e qual contagem. O que o teste deve exigir? | ATENÇÃO | D6: na recusa, um registro do logger `lastro.parsing.inter_pdf` com o motivo (`cadeia`, `saldo_total` ou `linha_desconhecida`) e a contagem de linhas lidas; nenhum registro (de nenhum logger) contém descrição, valor ou nome do titular | caio-nascime |
| 3 | c4 "linha removida": tirar a **primeira** linha do extrato não é detectável (o saldo anterior da primeira é derivado dela). Restringir a uma linha do meio? | ATENÇÃO | Sim: o teste remove uma linha do meio; a limitação vai para `docs/modulos/parsing.md` | caio-nascime |

Resolvidas em 06/12: 2 (medida, amostras e PJ) e 4 (saldo bloqueado), na seção 5. Pendentes 1 e 3: se ninguém decidir, vale o padrão sugerido.

Mudanças sugeridas na ficha (o humano aplica em PR):
- c4: "Valor trocado, linha do meio removida ou 'Saldo total' diferente → `PDF_INCOMPLETE`".
- c7: "Erro → um log com o motivo e a contagem de linhas lidas; nenhum log com descrição, valor ou nome".
- c6: "→ 201 com N movimentações e sem avisos" (o PDF de 10/2026 declara o mês inteiro).
- c2: comparar (data, valor) e a descrição do PDF com o `MEMO` do OFX (medido no real: `NAME MEMO` difere em 57 de 57).

## 2. Decisões tomadas pelo agente
### D1 · Gerador com um modelo fixo que cobre todos os casos; os testes adulteram as páginas
- **Alternativas:** A) uma função `gerar_extrato_inter(inicio, fim)` devolve `paginas` (itens `(x, y, texto)`), `pdf`, `ofx` e `gabarito`; o modelo tem 3 páginas, um dia que atravessa a página 1→2, saldo negativo no meio de um dia, "Compra no débito" (acento) e espaço duplo numa descrição; c4 edita `paginas` e chama `write_text_pdf` · B) um parâmetro por caso · C) cada teste escreve as páginas à mão.
- **Escolhida:** A — determinístico, um gabarito só, e c4 adultera exatamente uma coisa. Os nomes ficam fixos aqui porque a T1 escreve os testes antes do gerador existir.
- **Impacto:** T1, T2; c1 a c5.
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

### D2 · OFX equivalente com `MEMO` e sem `NAME`, em cp1252; o gerador escreve o próprio OFX
- **Alternativas:** A) `MEMO` = descrição do PDF, sem `NAME` · B) `NAME` e `MEMO`, como o OFX real do Inter · C) reaproveitar `fixtures_sinteticas._ofx`.
- **Escolhida:** A — com B, `ofx._description` (`parsing/ofx.py:264`) junta `NAME MEMO` e o c2 (que compara descrição) não passa; o plano manda não mexer no OFX (contexto §9). C não serve: é privado, fixo em 10/2026 e ASCII (quebra em "débito"). Cabeçalho `CHARSET:1252`, como o real (`leitores_pdf.md` §4.1).
- **Impacto:** T2, c2. A diferença real `NAME`+`MEMO` × PDF vira limitação em `docs/modulos/parsing.md`.
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

### D3 · Integridade na ordem do arquivo; "Saldo do dia" só marca o dia
- **Alternativas:** A) cadeia na ordem do arquivo; anterior da primeira = saldo − valor; saldo da última = "Saldo total"; linha com `R$` que não é dia, movimento nem "Saldo total" → `PDF_INCOMPLETE` · B) A + "Saldo do dia" = saldo da última linha do dia.
- **Escolhida:** A — é a especificação (plano 9.7 passo 3; `leitores_pdf.md` §9). B reforça, mas o sentido do "Saldo do dia" no real não foi medido (pergunta 2); entra depois se a medida confirmar.
- **Impacto:** T4, c4.
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

### D4 · Recusas fora dos critérios
- **Alternativas:** A) marcas do Inter sem `Período` ou sem "Saldo total" → `PDF_UNKNOWN`; sem nenhum movimento → `MSG_NO_TRANSACTIONS` (`ofx.py:27`); movimento antes de qualquer linha de dia, ou dia com data impossível → `PDF_INCOMPLETE` · B) tudo `PDF_INCOMPLETE`.
- **Escolhida:** A — sem período ou saldo não é o modelo testado; mês sem movimento é legítimo e a frase do OFX já diz o que fazer (`ParsedStatement.transactions` nunca é vazia).
- **Impacto:** T3, T4. Sem critério na ficha: testes opcionais na T1 (não entram no `verificacao`).
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

### D5 · Testes pela porta pública; c6 reaproveita os ajudantes do ENV-01
- **Alternativas:** A) c1 a c5 e c7 chamam `parsing.service.read_statement` (o `inter_pdf` é privado do módulo); c6 insere `tests/uploads` no `sys.path` (como já se faz com `tools/`) e usa `app_at`, `issue_link` de `env01_support.py` e o `demo_world` · B) chamar `read_inter_pdf` direto e copiar os ajudantes.
- **Escolhida:** A — prova o despachante junto e não duplica código de teste; nenhum teste de outra ficha muda (sem R16).
- **Impacto:** T1.
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

### D6 · Log da recusa (sugestão para a pergunta 1)
- **Escolhida:** `logging.getLogger(__name__)` em `inter_pdf.py`, nível INFO (como `pdf_text.py:76`), mensagem com o motivo fixo e `linhas lidas: N`. Nunca descrição, valor, data, nome ou trecho da linha.
- **Impacto:** T4, c7.
- [x] confirmar (caio-nascime, 06/12, na aprovação do plan)

## 3. Resumo e abordagem
Ler o PDF do Inter por código, com prova de que nada ficou de fora (cadeia do saldo por transação e "Saldo total"), devolvendo o mesmo `ParsedStatement` do OFX.
Ordem: (1) T1 testes, commit só de testes; (2) gerador `tools/pdf_sintetico_inter.py` sobre `write_text_pdf` (PDF de 3 páginas, OFX equivalente, gabarito); (3) `parsing/inter_pdf.py::read_inter_pdf`: `extract_lines(data)` → cabeçalho (`Período`, "Saldo total"), linha de dia (data corrente, vale na página seguinte), linha de movimento → transação (`external_id` None, espaços colapsados, dinheiro por texto, sem `float`); ignora cabeçalho de página e rodapé; (4) integridade e log; (5) ponta a ponta pelo link (deve passar sem código novo em `uploads`); (6) doc do módulo e validação manual fora do repositório. Nenhum contrato muda: `read_inter_pdf(data)` já existe (`inter_pdf.py:11`, issue #176).

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/LEI-02.md`, `README.md` e `leitores_pdf.md`; plano v1.4 §2, 4–7, 8 (8.3: LEI-02 edita `parsing/inter_pdf.py` e `tools/pdf_sintetico_inter.py`), 9.7 e 17; `docs/decisoes/onda_final_para_colar.md`. Todos existem; as decisões já estão em `DECISIONS.md` §17 (confere).
- **DECISIONS lidas:** D-H (PDF por `pdfplumber`, só Inter e Santander; RF-LEI-03) · D-I (sem conferência de saldo; o leitor recusa se a integridade falhar) · D-M (arquivo real nunca no repositório; validação manual sem chave de LLM) · D-P (agência e conta não conferidas; só o banco) · F3 (ficha densa: 7 critérios não é achado) · nota de 05/12: PR #150 já mergeado (o "~7–8 min" do `hx verify` está superado). NUC-05 não tem `depende_de`: não há segundo nível.
- **Plano herdado:** `planos/NUC-05/plan.md` (**aprovado**) e `progress/NUC-05.md`. Conferência com o código: D3 BOM tirado no `extract_lines` — **confere**; D5 captura ampla, log só do tipo (`pdf_text.py:76`) — **confere**; leitores recebem `data` — **confere** (`inter_pdf.py:11`); `page.close()` e `MAX_PAGES = 50` (`pdf_text.py:35`) — **confere**; `asyncio.to_thread` no envio (`uploads/service.py:119`) — **confere**. Pendência herdada: confirmar no real que o mês não passa de 50 páginas (pergunta 2).
- **Contexto × código:** contexto §3 (`extract_lines`, marcas do Inter em `service.py:30`, `write_text_pdf` em `pdf_sintetico.py:74`) — **confere**. `leitores_pdf.md` §10 chama o arquivo de `pdf_inter.py`; o código e o plano usam `inter_pdf.py` — **divergente**, vale o código. Contexto e plano dão Thomaz como dono; a ficha tem `responsavel: caio-nascime` — **divergente** (pergunta 2).
- **Medida no PDF real (06/12, só contagens; arquivo fora do repo, nenhum conteúdo lido):** 3 páginas (34, 32 e 26 linhas); 22 linhas de dia; 57 movimentos, **todos numa linha só** (tipo, texto, valor e saldo); saldo negativo no formato `-R$` (3 casos); saída com `-R$` (50 de 57); dias crescentes, sem repetição; cadeia de saldo **sem quebra na ordem do arquivo** (56 quebras na inversa); rodapé "Fale com a gente" 3 vezes. **Divergente do contexto:** o contexto diz `Saldo total   R$ <saldo>` numa linha; no real a linha 4 traz os rótulos ("Saldo total", "Saldo disponível:", "Saldo bloqueado:"), a linha 5 traz **três** valores `R$` (total, disponível, bloqueado) e a linha 6 "(bloqueado + disponível)". O total bate com o último saldo (aqui bloqueado = 0). Vale o real: o leitor lê o 1º valor da linha de valores abaixo dos rótulos, e o gerador imita esse layout. **Não exercitado:** dia atravessando a página (as páginas 2 e 3 começam com linha de dia; c3 fica só no sintético).
- **PDF × OFX reais do mesmo período (06/12, só contagens):** 57 movimentos nos dois; (data, valor) iguais como multiconjunto; período e `BANKID` 077 iguais; `LEDGERBAL` = último saldo do PDF; `FITID` presente e único nas 57; OFX em cp1252, mais recente primeiro. **Descrição:** PDF = `MEMO` em 57 de 57 grupos; PDF = `NAME MEMO` (o que `ofx._description` monta) em **0 de 57**; o OFX real tem `NAME` em todas as linhas e `NAME` ≠ `MEMO` em todas. Logo o c2 literal só passa com o OFX sintético só com `MEMO` (D2); com o OFX real passaria se comparasse `MEMO`, não a descrição que o `read_ofx` entrega. Limitação confirmada, sem mexer no OFX (contexto §9).
- **Reaproveitar:** `extract_lines`, `PDF_INCOMPLETE`/`PDF_UNKNOWN` (`pdf_text.py`); `ParsedStatement`, `ParsedTransaction` (validam centavos `int`); `MSG_NO_TRANSACTIONS`; `write_text_pdf`, `texto_pdf` (cp1252); `demo_world` (`tests/conftest.py:505`), `app_at`/`issue_link` (`tests/uploads/env01_support.py:19,26`); conta "Conta reserva" 077 do EMP-1 em `fixtures_sinteticas.py:84`.
- **`uploads` já aceita o PDF:** `external_id` None não quebra a deduplicação (só por hash do arquivo e um extrato por conta e mês); `bank_code` "077" = banco da conta; período do mês inteiro → sem aviso de cobertura (ENV-05).
- **Não criar:** segundo extrator de texto, segundo detector de PDF, mensagens novas de recusa, OFX fora do gerador, mudança no `ofx.py` ou no `uploads`.
- **Pesquisa externa:** sem pesquisa externa necessária (biblioteca decidida na D-H e na NUC-05/D1).

## 5. Decisões (já resolvidas)
- 06/12 · Medida no PDF e no OFX reais feita e registrada na seção 4 (resposta à pergunta 2, por caio-nascime, que rodou com o agente só com contagens).
- 06/12 · Não há outras amostras (outro mês, saldo bloqueado ≠ 0, dia entre páginas, Inter PJ). **O plano fecha assim para o MVP**, com estas limitações declaradas: (a) leitor testado só com PF; PJ depende de amostra, e o cliente PJ usa o OFX; (b) o saldo bloqueado ≠ 0 pode causar recusa (`PDF_INCOMPLETE`) de um arquivo bom, que é o lado seguro; (c) dia entre páginas provado só no sintético; (d) primeira linha removida não é detectável. Cada uma vai para `docs/modulos/parsing.md` (T5) e para o PR (pergunta 2 e 4, por caio-nascime).
- 06/12 · Perguntas 1 e 3 e decisões D1–D6: padrões aceitos na aprovação do plan (por caio-nascime).
- 06/12 · T6 deixa de pedir amostras novas: fica só a prova do leitor pronto no PDF e no OFX já medidos.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | "Tipo e contagem" do log sem definição (pergunta 1) | ATENÇÃO | c7 |
| 2 | Remover a primeira linha não é detectável (pergunta 3) | ATENÇÃO | c4 |
| 3 | c2 compara descrição: só passa com OFX sintético sem `NAME`; **medido no real:** o `read_ofx` entrega `NAME MEMO`, que difere do PDF em 57 de 57 linhas (D2). Sugestão de ficha: c2 comparar (data, valor) e a descrição do PDF com o `MEMO` | ATENÇÃO | c2 |
| 4 | O contexto descreve "Saldo total" numa linha com o valor; o real tem rótulos e 3 valores em duas linhas (seção 4). O gerador e o leitor seguem o real; ficha e contexto não mudam | ATENÇÃO | c1, c4 |
| 5 | Todas as amostras do Inter (inclusive a medida em 06/12) são de pessoa física; o MVP é PJ. O leitor pode recusar um PDF PJ de layout diferente (`PDF_UNKNOWN`/`PDF_INCOMPLETE`). Declarar "testado com PF; PJ depende de amostra" no PR e em `docs/modulos/parsing.md` (`leitores_pdf.md` §13) | ATENÇÃO | — |
| 6 | "N" do c1 e do c6 vem do gabarito do gerador; ok, mas a ficha não diz | ATENÇÃO | c1, c6 |
| 7 | Dono divergente entre ficha e contexto (pergunta 2) | ATENÇÃO | — |
| 8 | Dependência NUC-05 `passing` (evidência `1c7b7f8`, mergeada em `629c2e9`) | ok | — |
| 9 | 7 critérios e teste ponta a ponta que passa por `uploads`/`api`: coberto pela F3, não é achado | — | — |

## 7. Riscos
- PDF real diferente do sintético → a medida de 06/12 cobre formato, ordem e saldo negativo; o resto (outro mês, bloqueado ≠ 0, dia entre páginas) fica na T6, e as travas recusam em vez de errar.
- "Saldo total" com saldo bloqueado → recusa falsa (pergunta 4); limitação escrita.
- Dado real: nenhum PDF/OFX real no repositório, nos testes ou no PR; nomes fictícios e CPF/CNPJ com DV inválido no cabeçalho sintético; `hx check-clean` antes do PR.
- Log com conteúdo → c7 varre todos os registros do `caplog`, não só os do leitor.
- Descrição OFX (`NAME MEMO`) × PDF (`MEMO`): o histórico pode não reconhecer a contraparte entre meses de formatos diferentes → limitação aceita no plano (contexto §9).

## 8. Aprovação
- [x] Perguntas respondidas: 2 e 4 na seção 5; 1 e 3 com o padrão sugerido, aceito na aprovação
- [x] Decisões do agente confirmadas (D1–D6)
- [x] Plan e tasks revisados por caio-nascime em 06/12
