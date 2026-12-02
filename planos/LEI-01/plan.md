# Plan — LEI-01 · Ler o extrato OFX de qualquer banco e preservar as palavras contábeis na anonimização

**Status:** aprovado
**Branch:** feat/LEI-01-ler-o-extrato-ofx-de-qualquer-banco-e-pr · **Data:** 02/12/2026 · **Responsável:** arthurlleite
**Tasks:** planos/LEI-01/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | Leitor próprio ou biblioteca de OFX (regra 12)? | ATENÇÃO | Leitor próprio (D1). | arthurlleite |
| 2 | As fontes das 11 palavras novas (D3) servem? | ATENÇÃO | Sim: três documentos públicos, abertos em 02/12/2026, com a palavra inteira no texto. | arthurlleite |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma.

## 2. Decisões tomadas pelo agente
### D1 · Leitor de OFX próprio, sem dependência nova
- **Alternativas:** A) leitor próprio em `parsing/ofx.py` · B) `ofxparse` · C) `ofxtools` · D) `ofx-br`
- **Escolhida:** A — **motivo:** a ficha pede regras próprias (valor por texto com recusa de 3 casas, data pelos 8 primeiros dígitos, mensagens em português com o número da linha, `NAME`+`MEMO`), que uma biblioteca não dá sem embrulho. `ofxparse` 0.21 não tem versão desde 31/05/2021; `ofxtools` 1.1.2 é GPL-3.0-only (a arquitetura pede evitar GPL); `ofx-br` 0.1.0 é de 29/07/2026, nova demais para a demo.
- **Fontes:** https://pypi.org/pypi/ofxparse/json, https://pypi.org/pypi/ofxtools/json, https://pypi.org/pypi/ofx-br/json (acesso em 02/12/2026); `docs/contexto/LEI-01.md` §6.
- **Impacto:** T2, T3
- [x] confirmar

### D2 · Contrato `parsing/contracts.py` como no contexto, publicado antes dos testes
- **Alternativas:** A) `ParsedTransaction`, `ParsedStatement`, `UnreadableStatementError(message)` do contexto §4.1, com `read_ofx` levantando `NotImplementedError` no primeiro push · B) desenhar outro
- **Escolhida:** A — **motivo:** ENV-01 e CLA-01 empilham sobre este contrato hoje. `amount_cents` recusa `float` e `bool` como o `_require_cents` da IA-02; `description` fica fora do `repr` (R9, sem descrição em log).
- **Impacto:** T1, T2; issue `contrato:` para a ENV-01 (T5)
- [x] confirmar

### D3 · Fontes das palavras novas da lista de preservação
- **Alternativas:** citar páginas de serviço do gov.br (mudam com frequência) · citar leis e normas estáveis
- **Escolhida:** normas estáveis, todas abertas em 02/12/2026 e conferidas com o mesmo `fold` do anonimizador (palavra inteira):
  - LC 123/2006, https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm: IMPOSTOS ("recolhimento dos impostos"), FOLHA ("folha de salários"), PRO e LABORE ("retiradas de pró-labore"), VENDA.
  - Pix, requisitos mínimos de experiência do usuário (já citado na lista): FORNECEDOR, LOTE ("registro em lote"), CLIENTE ("código do cliente"), CPF, CNPJ.
  - Lei 14.286/2021, https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14286.htm: CONTRAPARTE ("a contraparte seja concessionária").
- **Fontes descartadas:** o PDF do Pix tem "labore" só em texto de preenchimento (lorem ipsum); a LC 123 só tem "contrapartes" no plural.
- **Impacto:** T4; c8
- [x] confirmar

## 3. Resumo e abordagem
Duas entregas independentes. (1) `read_ofx(bytes) -> ParsedStatement`, função pura que lê OFX 1.x SGML de qualquer banco, com valor em centavos por texto, e recusa com frase simples o que não lê. (2) 11 palavras novas em `operacao` e ALUGUEL e ENERGIA movidas de `atividade` para `operacao`, para a IA receber `PAGTO ALUGUEL` e não `PAGTO EMPRESA_002`.
Ordem: contrato e push → T1 testes → T2 formato e codificação → T3 tags, valor, data, descrição, banco, saldo → T4 lista → T5 docs, contrato, verificação.

## 4. Contexto encontrado
- **Planos lidos:** `planos/IA-01/plan.md` (rascunho: decisões só como intenção), `planos/HAR-03/plan.md` (aprovado). Contexto `docs/contexto/LEI-01.md` e `README.md` (F1, F2).
- **DECISIONS.md:** RF-SEG-03/A1 (telefone, e-mail e Pix são da IA-03, fora daqui), §16 F1/F2 (ficha grande de propósito; empilhamento).
- **Conferência com o código:** `tools/fixtures_sinteticas.py::_ofx` — **divergente** num ponto: grava com `\r\n` (o contexto §7 diz `\n`); o leitor trata os dois. `ALUGUEL` e `ENERGIA` em `atividade` com fonte CNAE — **confere**. `test_listas_versionadas_com_fonte_e_sem_conflito` proíbe palavra repetida entre listas — **confere** (por isso mover). `ai.service.anonymize(..., level=...)` e `NameProtectionLevel.STRICT` — **confere**.
- **Dependências:** HAR-03 e IA-01 `passing`.
- **Reaproveitar:** `synthetic_fixtures_dir` (gabarito do EMP-1-01), `anonymize`, padrão de `_require_cents` (IA-02).
- **Não criar:** dependência nova, leitura de `fixtures/` da raiz, log com descrição, palavra SOCIO na lista.
- **Pesquisa externa:** PyPI (D1) e as três normas (D3), acesso em 02/12/2026.

## 5. Decisões (já resolvidas)
- 02/12 · Pergunta 1: leitor próprio (D1) (arthurlleite).
- 02/12 · Pergunta 2: fontes de D3 aceitas (arthurlleite).
- 02/12 · Na implementação (D4, decisão do agente registrada para a revisão): o contexto §4.2 diz na regra 5 que `BALAMT` ilegível é recusado e na regra 9 que o saldo final nunca recusa (D-G). Vale a regra 9: o saldo só informa, então `BALAMT` ausente ou ilegível vira `None` e não derruba o arquivo do cliente. Só `TRNAMT` é recusado.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | 11 critérios e dois módulos (`parsing`, `ai`): autorizado pela F1 | ATENÇÃO | — |
| 2 | Contexto diz que o OFX do gerador usa `\n`; usa `\r\n` | ATENÇÃO | c1 |
| 3 | c10 cita a TED do EMP-1-01: o teste lê a descrição do gabarito, sem CPF/CNPJ literal | ATENÇÃO | c10 |

## 7. Riscos
- Palavra nova em `operacao` sai em claro em todos os níveis → as 11 não são prenome comum; o c10 prova que nomes continuam protegidos, e o c11 roda a IA-01 inteira.
- ENV-01 e CLA-01 escreverem contra um contrato que muda → contrato empurrado antes dos testes e congelado nesta ficha.
- Descrição em log → `repr=False` e mensagens de erro só com o número da linha.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Decisões do agente confirmadas
- [x] Plan e tasks revisados por arthurlleite em 02/12
