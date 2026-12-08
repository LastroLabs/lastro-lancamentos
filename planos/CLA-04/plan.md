# Plan — CLA-04 · Sócio, transferência, maquininha e regra por operação

**Status:** aprovado
**Branch:** feat/CLA-04-socio-transferencia-maquininha-e-regra-p · **Data:** 07/12/2026 · **Responsável:** camposs04
**Tasks:** planos/CLA-04/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | `test_per01_c10_reclassificar_preserva_resposta` (`tests/questions/test_questions_flow.py:609`) configura `receita` = 3101 e espera que `PIX RECEBIDO OUTRA FONTE` vá à IA na reclassificação. Com a CLA-04, a camada por operação resolve essa linha antes da IA (`regra`, média) e o teste deve quebrar. Pela leitura; confirmar rodando na T1. O contexto §7 diz "nenhum conhecido". | ATENÇÃO | R16: no commit de testes da CLA-04, trocar só a descrição da linha sem resposta por uma que a camada não pega (ex.: `DOC RECEBIDO OUTRA FONTE`). A intenção do teste (linha sem resposta vai à IA) continua. Motivo no PR; quem revisa é o dono da PER-01. | caio-nascime |
| 2 | **Pró-labore × sócio:** a fixture `PRO LABORE SOCIO TESTE {n}` (saída) contém o sócio sintético "SOCIO TESTE" por palavras inteiras. Com a conta de saída de sócio configurada (`--socio saida`, caminho do `hx demo setup`), a camada de sócio, que roda **antes** do histórico, manda o pró-labore para a conta de retirada, e o histórico ensinado não corrige. | ATENÇÃO | Sócio só quando a descrição normalizada começa por um prefixo de `TRANSFER_PREFIXES`: o nome é a contraparte de uma transferência (RF-CLA-02c fala em "contraparte"). Os exemplos c2 e c3 já têm prefixo. Acrescentar ao c2 um caso negativo de pró-labore. | camposs04 com o integrador |
| 3 | RF-MAQ-01: crédito de adquirente "não vira pergunta ao cliente". Hoje, maquininha **sem conta** sai `nenhuma` com `missing_rule_kind` `maquininha` e **vira pergunta**, porque `questions/service.py:60-62` não inclui `CARD_MACHINE` (o próprio comentário prevê incluir). | ATENÇÃO | Não mudar nesta ficha: o arquivo e os testes são da PER-01 (R11 e R16). Registrar como pendência para depois da entrega. Com a conta configurada, a linha nem chega às perguntas. | caio-nascime |

Mudanças sugeridas na ficha e no contexto (o humano aplica em PR):
- Contexto §5 (arquivos): acrescentar `classification/layers/keyword.py` e uma linha de `classification/service.py:94`. A maquininha depende do sinal, e hoje nenhum dos dois passa o valor (D1).
- Contexto §7 (R16): acrescentar `test_per01_c10` (pergunta 1).
- Ficha c6: o exemplo "Histórico do mesmo padrão" não diz a linha. Sugestão: "Regra `receita` 3101 e histórico `PIX RECEBIDO NOME FICTICIO` → 1103; a mesma linha → `1103`, `historico`, alta".
- Ficha c7 "Sem receita": "`PIX RECEBIDO NOME FICTICIO` +R$ 200,00 sem a regra `receita` → a IA falsa recebe a linha".
- Ficha c8 "Uma linha de cada caso": listar os casos (ver D7).

## 2. Decisões tomadas pelo agente
### D1 · Maquininha pelo sinal com parâmetro opcional em `match_rule_kind`
- **Alternativas:** A) `match_rule_kind(description, amount_cents=None)`; maquininha só com `amount_cents > 0`. B) Uma função à parte `is_card_machine`, chamada pela camada de palavra-chave. C) Uma camada nova.
- **Escolhida:** A. `test_cla01_tipo_por_palavra_inteira_das_e_precedencia` chama `match_rule_kind(description)` com um argumento: com `None`, nada muda. A precedência fica num lugar só. `keyword.suggest` e `keyword.missing_rule_kind` passam o valor, e `service.py:94` passa `transaction.amount_cents`.
- **Impacto:** T2, c1, c9. Mexe em `keyword.py` e `service.py`, fora da lista R11 do contexto. Não há conflito hoje: CLA-02 e CLA-03 já estão `passing`.
- [x] confirmar (camposs04, 07/12)

### D2 · Precedência IOF → imposto → maquininha → aplicação → tarifa
- **Alternativas:** A) a do plano 9.16, marcada `[planejar]`. B) Maquininha por último.
- **Escolhida:** A. Imposto e IOF ganham porque são mais específicos. `TARIFA CIELO` só aparece como saída, então continua tarifa.
- **Palavras:** `CIELO`, `STONE`, `GETNET`, `REDE`, `PAGBANK`, `PAGSEGURO`, `MERCADOPAGO`, `MERCADO PAGO` (as duas palavras seguidas), `SUMUP`, `SAFRAPAY`, sempre como palavras inteiras do padrão normalizado. Ficam fora `VENDA CARTAO` e `ANTECIPACAO`.
- **Impacto:** T2, c1. [x] confirmar (camposs04, 07/12)

### D3 · Um único casador de nomes em `rules.py`, para sócio e cliente
- **Alternativas:** A) Uma função pura em `classification/rules.py`, usada por `partner`, `own_transfer` e `operation`. B) Uma cópia em cada camada.
- **Escolhida:** A. Nome e descrição passam por `normalize_pattern` (os dígitos saem: "SOCIO TESTE 01" vira "SOCIO TESTE"). Casa em dois casos:
  - o nome inteiro aparece como palavras seguidas, em qualquer ponto da descrição;
  - **truncamento:** a descrição **termina** com as k primeiras palavras completas do nome (k ≥ 2), seguidas ou não do começo da palavra k+1. Esse trecho final tem de começar numa fronteira de palavra.
- **Exemplos:** `… SOCIO TESTE DA SILVA OLIV` (fim) casa; `ANA TESTEMUNHA LTDA` não casa com "ANA TESTE" (só uma palavra completa, e a descrição não termina ali). Nome com menos de 2 palavras só casa inteiro.
- **Impacto:** T3, T4, T5, c2 a c4. [x] confirmar (camposs04, 07/12)

### D4 · Transferência própria
- O nome do cliente usa o mesmo casador (D3), com truncamento. A outra forma é a frase `TRANSFERENCIA ENTRE CONTAS` por palavras inteiras. Vale nos dois sinais. A conta é a da regra `transferencia` (`OWN_TRANSFER`), analítica do plano atual; sem conta, a linha segue.
- `TRANSF VALOR P CONTA DIF TITULAR` não casa: não tem o nome nem a frase. O teste prova.
- **Impacto:** T4, c4. [x] confirmar (camposs04, 07/12)

### D5 · A regra por operação pula sócio e transferência própria, mesmo sem conta
- **Alternativas:** A) Pular a linha que o casador reconhece como sócio ou como transferência própria, mesmo que a camada anterior tenha seguido por falta de conta. B) Pular só o que já foi resolvido (efeito natural da ordem).
- **Escolhida:** A. RF-CLA-02c diz "entrada de sócio nunca entra como receita", e RF-CLA-02b diz "sem contar como receita". Com B, um aporte de sócio sem conta configurada viraria receita, um erro fiscal.
- **Regra:** padrão começando por `PIX RECEBIDO`, `PIX RECEBIDA` ou `TED RECEBIDA`, seguido de espaço ou fim; valor > 0; conta `receita` analítica; resultado `regra`, média. Sem conta, a linha segue sem marca de `missing_rule_kind`, para não mudar perguntas nem testes atuais.
- **Impacto:** T5, c5, c7. [x] confirmar (camposs04, 07/12)

### D6 · Sugestões novas repassam o `missing_rule_kind` da linha
- Sócio, transferência e operação repassam o `missing_rule_kind` da linha, como `layers/history.py` já faz. Nenhuma dessas camadas cria marca nova.
- **Impacto:** T3 a T5. [x] confirmar (camposs04, 07/12)

### D7 · Como os testes montam o caso
- Chamam `classify_transactions` direto, com `partners`, `partner_accounts`, `client_name` e `rule_accounts` explícitos. A IA é uma falsa que conta as linhas (padrão de `test_classification_similar.py`).
- As contas 1104, 2301 e 1199 não existem no plano sintético. Os testes publicam um plano com elas usando `nuc06_support.publish_chart`. Não mexer em `tools/fixtures_sinteticas.py`: uma conta a mais muda o sorteio de todos os clientes.
- O c8 classifica um lote com uma linha de cada caso e confere origem e confiança de cada uma: tarifa (`regra`/alta), maquininha (`regra`/alta), sócio (`regra`/alta), transferência (`regra`/alta), histórico (`historico`/alta), parecida (`parecidas`/média), operação (`regra`/média), IA (`ia`/média) e sobra (`nenhuma`/baixa).
- **Impacto:** T1. [x] confirmar (camposs04, 07/12)

### D8 · A operação pula a maquininha sem conta, espelhando a D5
- **Origem:** segunda revisão do PR (07/12, ponto de atenção 1). `PIX RECEBIDO CIELO`, sem a conta de maquininha e com `receita` configurada, saía `regra`/média na conta de receita.
- **Escolhida:** a camada de operação pula a linha marcada com `missing_rule_kind == RuleKind.CARD_MACHINE`, como a D5 pula sócio e transferência própria. A linha segue marcada, igual ao caminho sem `receita`.
- **Motivo:** a demo configura `receita` (D28). Sem isso, toda venda de maquininha de um cliente sem a conta 1104 viraria receita com confiança média, e o aviso e a pergunta da maquininha nunca apareceriam.
- **Impacto:** `layers/operation.py`; teste `test_cla04_d8_maquininha_sem_conta_nao_vira_receita`. [x] confirmar (camposs04, 07/12)

## 3. Resumo e abordagem
Preencher as três camadas neutras da NUC-06 e pôr a maquininha na palavra-chave. Cada uma só age com a conta configurada, então sem configuração nada muda.
Ordem: testes (T1, mais o R16 da pergunta 1) → maquininha em `rules.py` e `keyword.py` (T2) → casador de nomes e sócio (T3) → transferência própria (T4) → operação (T5) → regressão de `tests/classification`, `tests/review`, `tests/api` **e `tests/questions`** (T6) → `hx` (T7). Sem migração (D-O já ampliou os CHECKs), sem rota e sem tela.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/CLA-04.md` e `README.md`; plano v1.4 §2, 4–7, 8 (8.3), 9.1.1, 9.13, 9.16 e 17; `docs/decisoes/onda_final_para_colar.md`. Todos existem. As decisões já estão no `DECISIONS.md` §"Onda final" (confere).
- **DECISIONS lidas:** D-R (transferência por texto → D4) · D-N (histórico não muda; contraparte nova pela regra por operação → D5) · D-O (sem migração) · D-L (transitória nunca vai à IA; não muda aqui) · D28 (demo com `despesa` e `receita` → a operação aparece na demo) · F3 (ficha densa: não é achado) · D4/D5/D6 da demo (confiança fixa por origem; precedência; normalização do padrão).
- **Plano da dependência:** `planos/NUC-06/plan.md` (**aprovado**), D1 a D7. Conferido com o código:
  - `PendingLine`/`LayerContext` em `layers/base.py`, com `partner_accounts` e `client_name` — confere.
  - Camadas `partner.py`, `own_transfer.py` e `operation.py` devolvem `{}` — confere.
  - `TRANSFER_PREFIXES` em `rules.py`, reexportado por `service.py` — confere.
  - `classification_context` dá `partners` (sócios ativos, `repository.list_partners`) e `client_name` — confere.
  - `statement_flow.py:92-98` passa os opcionais — confere.
  - NUC-06 está `passing`.
- **Contexto §3 conferido:** 13 marcadas em `tests/classification/test_classification_layers.py:172` — confere. Fixtures sem nome de adquirente (`VENDA CARTAO LOTE {n}` em `tools/fixtures_sinteticas.py:66`) — confere.
- **Divergências:**
  - (a) A lista de arquivos (§5) não traz `keyword.py` nem `service.py` (D1).
  - (b) O §7 diz "nenhum teste a atualizar", mas há o `test_per01_c10` (pergunta 1).
  - (c) RF-CLA-02c pede sócio "marcado a confirmar pelo contador", e o plano 4.2 dá confiança alta. Toda sugestão já passa pela revisão (regra 6), então segue o 4.2.
- **Reaproveitar:** `normalize_pattern`, `TRANSFER_PREFIXES`, `match_rule_kind` e `_rule_code` (`keyword.py`); `Suggestion`, `SuggestionSource.RULE` e `Confidence`; `nuc06_support.{client_session, seed_statement, publish_chart}`; `learn` (c6).
- **Não criar:** segunda normalização; migração; mudança em `questions/` (pergunta 3); mudança nas fixtures.
- **Pesquisa externa:** não foi necessária (sem biblioteca nem formato novo; a lista de adquirentes vem do RF-MAQ-01 e do plano 9.16).
- **Base visual:** sem tela, não se aplica.

## 5. Decisões (já resolvidas)
- 07/12 · Pergunta 1: no commit de testes da CLA-04, só a descrição da linha sem resposta do `test_per01_c10` muda (ex.: `DOC RECEBIDO OUTRA FONTE`); motivo no PR, revisor caio-nascime (R16) (por camposs04)
- 07/12 · Pergunta 2: sócio só é reconhecido quando a descrição normalizada começa por um prefixo de `TRANSFER_PREFIXES`; o c2 ganha o caso negativo de pró-labore (`PRO LABORE SOCIO TESTE`, saída, com conta de saída de sócio → não cai na retirada); registrar no PR para o integrador (por camposs04)
- 07/12 · Pergunta 3: não mexer em `questions/` nesta ficha; vira pendência pós-entrega, dono caio-nascime (por camposs04)
- 07/12 · D1–D7 confirmadas por camposs04 em 07/12

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Os exemplos de c6, c7 e c8 são vagos. As tasks completam com D7 e com as sugestões do item 1 | ATENÇÃO | c6, c7, c8 |
| 2 | O c9 não cobre `tests/questions`, que a CLA-04 afeta (pergunta 1). A T6 roda também essa pasta | ATENÇÃO | c9 |
| 3 | Arquivos fora da lista R11 (D1) | ATENÇÃO | c1 |
| 4 | Ficha densa (9 critérios), coberta pela F3; dependência `passing` | — | — |
| 5 | Prazo: teto de merge hoje (07/12) às 20h; `hx verify` local leva ~7–8 min | ATENÇÃO | — |

## 7. Riscos
- **Falso positivo de maquininha** (`REDE` como palavra comum; Pix de pessoa com conta PagBank ou Mercado Pago, plano §17) → só entrada; validação manual no Santander real, só contagem, fora do repositório.
- **Nome do cliente sem dígitos:** "CLIENTE SINTETICO 1" e "… 2" viram o mesmo padrão; razão social com `LTDA` pode não aparecer no extrato → o truncamento ajuda em parte; sem a regra `transferencia` configurada (D28 não configura), nada muda na demo.
- **Pró-labore como sócio** → pergunta 2.
- **Teste de outra ficha quebrando** → T6 roda as quatro pastas e o `hx verify`; quebra nova = parar e avisar (regra 3).

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não havia; as três ATENÇÕES foram respondidas com o padrão)
- [x] Decisões do agente confirmadas (D1 a D7)
- [x] Plan e tasks revisados por camposs04 em 07/12

## 9. Pendências pós-entrega
- **Maquininha sem conta vira pergunta ao cliente** (pergunta 3; RF-MAQ-01 diz que crédito de adquirente não vira pergunta). Incluir `RuleKind.CARD_MACHINE` em `RULE_KINDS_WITHOUT_QUESTION` (`questions/service.py:60-62`) e ajustar os testes da PER-01. Dono: caio-nascime.
