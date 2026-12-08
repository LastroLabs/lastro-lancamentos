# Plano de implementação da onda final (entrega 07/12/2026) — v1.4

Versão 1.4 (05/12/2026, 14h). **Substitui a v1.3:** entrega ampliada até segunda 23h59, calendário parametrizado por `H_PR` e correções listadas na seção 0.0b. A v1.3 substituiu a v1.2 juntando fichas para ficar com 20 (seção 0.0a). A v1.2 substituiu a v1.1. Incorpora a segunda auditoria do Claude Code (`relatorio_auditoria_onda_final_v1_1.md`, 05/12), com três pontos em que este plano não segue o relatório (seção 0.0). A v1.1 já tinha incorporado a primeira auditoria (`relatorio_auditoria_onda_final.md`; seção 0.1). Base: `origin/developer` em `85e3101` (04/12, 20h27; a auditoria confirmou que não avançou). Documentos de apoio: `leitores_pdf.md` (leitores de PDF), `respostas_onda_final.md`, `demo-plan-v0.4.md` (regras da onda anterior que continuam valendo quando não forem contrariadas aqui).

**Para que serve.** É a especificação que vira fichas (`features/<ID>.json`) e contexto (`docs/contexto/<ID>.md`). Cada afirmação sobre o código está marcada como **✔** (conferida no código em `85e3101`, por mim ou pela auditoria) ou como **[planejar]** (o `/planejar` da ficha confirma). Onde o plano divergir do código, **vale o código**, e a divergência vira achado no `plan.md`.

**Como usar:** (1) cumprir os pré-requisitos da seção 10 (decisões e requisitos registrados); (2) o integrador transcreve as fichas da seção 9 num PR só; (3) cada dono faz `hx feature start <ID>` → `/planejar` → aprovação humana → commit só de testes → código (regras 3, 9 e 12 do `AGENTS.md`).

**Convenções:** valores em centavos (inteiros); "MM/AAAA" é a competência; código de conta é a classificação só com dígitos (`4101`); `[definir]` marca o que ainda não foi decidido; `[confirmar]` marca suposição que depende de resposta de alguém; "proposta" marca nome ou texto que o dono pode ajustar. Dados de exemplo são inventados.

---

## 0. O que mudou

### 0.0b Da v1.3 para a v1.4

Mesmas 20 fichas e mesmos `depende_de`. **O calendário agora é parametrizado** pela hora do merge do PR das fichas (`H_PR`); o default de 15h foi aplicado (seção 10). As propostas que estavam em aberto foram aceitas em 05/12.

| v1.3 | v1.4 | Origem |
|---|---|---|
| Entrega de segunda a confirmar; congelamento às 20h | **Entrega segunda 23h59** (D20 decidida); `should` até 20h de merge; congelamento 21h; ensaio 2 às 21h30 | C1 |
| D28: `receita` "só para a conta Santander" (o sistema não faz regra por conta bancária) | Setup configura **`despesa` e `receita`** no EMP-1 | C2 |
| PR #150 entrava se mergeado até sábado 12h | **#150 fica para depois da entrega** | C3 |
| REV-02 só ficava `passing` depois da PER-01 (c11 lia a lista pública) | c11 prova no banco; a lista pública é conferida no c3 da PER-01; **REV-02 independe da PER-01** | C4 |
| HAR-07 numa janela de 4 h | Segunda 08–14h; **pode começar no domingo** | C5 |
| Passos da demo sem dizer o que cai | Passos 0, 1, 5 e 9 condicionados às `should`; versão enxuta (passos 2 a 8) | C6 |
| "Extrato parcial" falso em arquivo sem período | Sintéticos declaram o mês inteiro; c3 da ENV-06 cobre o inverso; risco 24 | C7 |
| IA-07 do Arthur ou do Caio | **Guilherme** (ou Arthur, se disser sim até sáb 18h) | C8 |
| Calendário de sábado a partir das 08h | `H_PR`, Corte A em `H_PR` + 7 h, A2 domingo 12h, B domingo 18h, C segunda 06h, D segunda 14h | C9 |
| PER-01 com 12–15 h num dia | **Decidido não mover** (05/12): resolvida (c11) e teto (c14) ficam na PER-01 | D-A |
| 8 perguntas à contadora, janela de segunda de manhã | **15 perguntas**; EXP-02 de segunda 08h às 18h; mensagens prontas em `mensagem_contadora.md` | D-B, D-C |
| c1 da EXP-01 contradizia o código reduzido; setas de import incompletas | Acertos de texto na EXP-01, nas setas (R17, §16) e nos nomes de arquivo | Menores |

### 0.0a Da v1.2 para a v1.3 (fichas mais densas)

Mesmo escopo, menos fichas: de 25 (sem a IA-08) para **20**, com contexto detalhado por ficha (como a F1 da onda anterior). Cada ficha a menos economiza 1 a 1,5 h de processo (`/planejar`, PR, revisão, `verify`, merge). A numeração das seções 9.x foi mantida da v1.2 para não quebrar referências; as seções que saíram deixam lacuna.

| v1.2 | v1.3 |
|---|---|
| WEB-06 + ACE-07 | **WEB-06** — página do cliente responsiva e link público (João) |
| PER-01; teto na PER-02 | **PER-01** com o teto (Caio) |
| WEB-07 + REV-02; cancelar na PER-02 | **REV-02** — as perguntas nas duas telas: o cliente responde, o contador vê e cancela (Raissa) |
| CAD-09; reaplicar na PER-02 | **CAD-09** — contas das regras e dos sócios, e a resposta do cliente reaplicada quando a conta é configurada (Guilherme) |
| CAD-10 + CAD-11 | **CAD-10** — cadastro do cliente na tela: sócios, contas bancárias, editar e inativar (João) |
| PER-02 | Dissolvida nas três acima |
| IA-08, EXP-02 | **Reserva** (fora do PR de sábado): a EXP-02 só entra se a contadora responder; a IA-08 só se sobrar tempo |
| `cancel_question` e `reapply_answers` em `questions/service.py` | Em arquivos próprios, `questions/cancel.py` e `questions/reapply.py`, criados como stub pela NUC-06 e reexportados pelo `service.py`: a REV-02 e a CAD-09 não editam o arquivo da PER-01 (R11) |
| Linha com pergunta aberta sem marca na revisão | `ReviewItem.open_question_id` (leitura `questions.open_questions_for`, real na NUC-06) e o botão "Cancelar pergunta" |

**Regra das junções:** só fichas do mesmo dono e da mesma janela; obrigatória com obrigatória e `should` com `should`. Duas exceções pequenas: o teto (~1 h) entra na PER-01 e o cancelar (~1–2 h) entra na REV-02. O custo: a tela de perguntas do cliente (antes WEB-07) só mergeia com a REV-02, depois da PER-01 (domingo ~22h), ainda antes do Corte C.

### 0.0 Da v1.1 para a v1.2 (segunda auditoria)

| v1.1 | v1.2 | Origem |
|---|---|---|
| Critérios com evidência manual, "sem edição" ou 20 execuções | **R21:** todo critério tem um comando que o `hx` aceita (`pytest` com `-q`, `-x` ou `-k`, ou `ruff check`); o **nome da função** de teste é único entre todas as fichas (`test_<id sem hífen>_c<N>_<resumo>`); evidência manual vai no `plan.md` ou no PR; "sem edição" é conferido na revisão (regra 3) | B1, H-44, H-45 |
| IA-07: `NO` sem aspas no YAML | **`"NO"` entre aspas** (sem aspas, o PyYAML lê `False`); novo c5 confere | B2, H-43 |
| R16 com 6 linhas | Mais `test_uploads_receive.py:192` (ENV-05), `test_api_demo_flow.py:338` (NUC-06) e `test_demo_tools.py:334` (HAR-07, só se mudar o PDF da recusa); o `read_ofx` **mantém** o `MSG_PDF` | B3, D-05 |
| "Não sei" e tipo sem conta → "Confirmadas pelo cliente" | → **Pendentes**, com a nota da resposta (RF-PER-04); "Confirmadas" = sugestão `cliente` sem revisão | B4 |
| NUC-07 com `depende_de: ENV-05` | **Sem `depende_de`**; o conflito em `public_routes.py` se resolve por rebase | A-02 |
| R17 proíbe `questions → classification` | `questions` pode importar `classification.service` (prefixos e `set_client_suggestion`); só as funções de `review` vêm por parâmetro | A-03 |
| Parecidas comparam o resto depois do prefixo | **Com prefixo de transferência, a camada não sugere**; lista ampliada (`TRANSF …`, `PIX TRANSF`) e publicada pela NUC-06 em `classification.service.TRANSFER_PREFIXES` | A-01 |
| Grupo `TED ENVIADA CPF CNPJ AG CC` junta contrapartes diferentes | Padrão **sem nome** → uma pergunta por linha; a pergunta pública mostra a descrição de cada linha | H-48, A-07 |
| Pergunta aberta sobrevive quando a reclassificação resolve a linha | A `create_questions` tira a linha; pergunta sem linha viva vira **`resolvida`** (estado novo na `0010`) | A-04, com correção desta versão |
| Reaplicar resposta, cancelar e teto dentro da PER-01 | **PER-02** (`should`, segunda): reaplicar a resposta quando a conta for configurada, cancelar e teto | A-06, A-11 |
| Falha nas perguntas sem `rollback` | `rollback` antes de marcar `concluida`; as três etapas são transações separadas | A-05 |
| HAR-07 com números escritos; merge depois de LEI-02, LEI-03 e EXP-01 | Merge também depois de CLA-02, CLA-03 e PER-01; números **gerados** pelo `hx demo score`; `_ORIGENS` em `tools/demo.py` | A-08, A-09 |
| `SourceBadge` sem as origens novas | REV-02 acrescenta "Parecida" e "Cliente" | A-09 |
| "A revisar" sem definição | = sem nenhuma revisão do contador (inclui "Confirmadas pelo cliente" e as linhas sem pergunta) | A-12 |
| Exceção F4 de imports entre modelos só para `uploads`, `classification`, `review` | Estendida a `questions/models.py` e `export/models.py` | A-13 |
| Regra cujo código saiu do plano | `classification_context` descarta códigos que não são analíticos no plano atual | D-10 |
| Horas sem o processo; NUC-06 com 5–7 h; Corte A às 14h; Corte A2 às 20h | +1 a 1,5 h de processo por ficha; NUC-06 com 7–9 h; **Corte A às 15h; NUC-06 mergeada domingo 09h**; Caio fora da revisão de sábado de dia | A-11, seção 6 do relatório |
| `hx verify` de ~13 min | **~7–8 min** medidos (801 testes em 6 min 41 s, sem o `ruff`) | Adendo do relatório |
| PR #150 sem conflito com os pré-requisitos | Se entrar até 12h, faz o rebase sobre o PR de pré-requisitos (os dois mexem em `DECISIONS.md`) | H-49 |
| FIX-01 com `.env.example` e `envio_mb` | O `.env.example` já tem as três variáveis; o campo é `upload_max_mb` | D-03 |
| `.gitignore` na seção 16 | Removido (já cobre `fixtures/` e `.cache/`) | D-02 |

**Onde este plano não segue o relatório:**
1. **A-04 manda "cancelar" a pergunta que ficar sem linha.** A `0010` exige `cancelada_por` (um membro) em pergunta cancelada, e a reclassificação não tem membro. Seguir o texto do relatório daria `CheckViolation`. Por isso há o estado novo `resolvida`.
2. **A-10 manda trocar CPF, CNPJ, agência e conta por rótulos na planilha.** Não adotado por padrão: o contador já tem o extrato inteiro, o RF-EXP-01 pede o fornecedor, e a troca criaria a seta `export → ai`. Fica registrado no `SECURITY.md` e vira a 8ª pergunta à contadora.
3. **Seção 6 do relatório: c11 e c12 da PER-01 como `could` dentro da ficha, e CAD-10 para o Guilherme.** O `hx` não tem critério opcional (todo critério precisa passar), e o Guilherme fica acima da capacidade com a CAD-10. Por isso cancelar, teto e reaplicar vão para a ficha nova **PER-02**, e a CAD-10 fica com quem terminar primeiro (João ou Guilherme).

**Conta honesta da capacidade:** só as 16 fichas `must` somam 93 a 132 h, ou **109 a 156 h** com o processo, contra **cerca de 133 h** de capacidade (seção 11). A entrega ampliada até segunda 23h59 (v1.4) **não** entra nessa conta como capacidade nova para as `must`: é folga de integração. As `should` são o colchão: conte com perder parte delas (ordem de corte em 15.1).

### 0.1 Da v1.0 para a v1.1 (primeira auditoria)

| v1.0 | v1.1 | Origem |
|---|---|---|
| Uma fundação (NUC-05, 6–8 h, Caio) | **Três fundações** pequenas e paralelas: **NUC-05** (leitura e banco, Caio), **NUC-06** (classificação e contratos, Caio), **NUC-07** (rotas e telas, Raissa). O `hx` só aceita IDs `^[A-Z]{2,4}-\d{2}$`, por isso não há "NUC-05a/b" | Auditoria: NUC-05 tinha 12–16 h; H-01 |
| "Testes atuais verdes sem edição" | **R16:** quem muda um comportamento atualiza, no próprio commit de testes, os testes de outra ficha que o fixam; a lista conhecida está na seção 3 | B1 |
| `questions` importa `review` | **R17:** `questions` recebe as funções de revisão por parâmetro; a `api/` faz a ponte | B2 (ciclo de import) |
| `GET /clients/situation` | **`GET /portfolio/situation`** | B3 (provado: capturada por `/clients/{client_id}`) |
| Reclassificar refaz tudo que não foi revisado | **PER-01 edita o `statement_flow`:** linhas com sugestão `cliente` ou com pergunta respondida ficam fora | B4 (provado) |
| Prioridade E/A/C; dependências encadeadas | `prioridade` **must/should/could**, `essencial: false`, um `modulo` da lista do `hx`; HAR-07 e ENV-06 com `depende_de` só das fundações | B5, H-38 |
| Uma pergunta por linha | **Uma pergunta por grupo de linhas com o mesmo padrão** (RF-PER-01); reabrir mostra só as que faltam (RF-PER-06); resposta única | B6, A-5 |
| Requisitos alterados sem registro | **Decisões D-H, D-J, D-R, D-S registram as restrições** (RF-LEI-03, RF-PER-02, RF-CLA-02b, RF-ENV-03) antes do código (regra 9) | B6 |
| FIX-01: diagnóstico suposto | **FIX-01 com o diagnóstico certo** (cherry-pick `2a10ae6` e `c16e44c`; `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS`, `LASTRO_ENVIO_MB`); 2–3 h | B7, H-21, H-22 |
| Exportação sem hash; colunas no código | **`sha256` (I-10)** e **`layouts/dominio.yaml` (I-11)**; pendentes marcadas (RF-EXP-02); totais de entradas e saídas (RF-EXP-03) | B6, B8 |
| Perguntas criadas depois de marcar "concluída" | Ordem: **classificar → criar perguntas → marcar `concluida`** | B9 |
| Parecidas com o padrão inteiro | **Sem parecidas entre nomes de contraparte** (seção 9.13) | A-1, com correção desta versão |
| IA-07 com `NO, NA, EM, P` em `operacao` | `NO, NA, EM` em **`conector`**; `P/` tratado como token; sem as 15 palavras que já existem | A-2 (provado) |
| Conta 033 nas fixtures | **Só no `hx demo setup`** | H-18 (sorteio sequencial) |
| Maquininha com `VENDA CARTAO` e `ANTECIPACAO` | **Só adquirentes** (RF-MAQ-01), com `PAGBANK` | H-30, H-41 |
| CLA-03 com aviso de transitória na revisão | **Cortado** (quebra a REV-01; o aviso fica na prontidão da exportação) | B1 |
| Donos: Caio com 26–39 h; Júlia com LEI-03 e EXP-01 | **Redistribuído** (seção 11) | Seção 5 da auditoria |

**Onde a auditoria se contradizia, e como ficou:**
1. **Parecidas (A-1).** O texto proposto mandava tirar "as palavras da lista `operacao` no começo do padrão". Mas `ALUGUEL`, `ENERGIA` e `PAGTO` estão nessa lista desde a LEI-01. `PAGTO ALUGUEL` ficaria sem resto e o c1 (`PAGTO ALUGUEL SALA` → `4102`) falharia, embora a auditoria cite `ALUGUEL × ALUGUEL SALA` = 0,62 como se o `ALUGUEL` ficasse. **Correção:** o corte usa uma **lista fixa de prefixos de transferência a contraparte** (`PIX RECEBIDO`, `TED ENVIADA`…), não a lista da IA. Medido em 05/12: `PAGTO ALUGUEL` × `PAGTO ALUGUEL SALA` = 0,74 (padrão inteiro); `ANA LIMA` × `JOAO LIMA` = 0,36 (só o resto). O c6 da auditoria passa.
2. **Nome da ficha dividida.** A auditoria sugere "NUC-05a/NUC-05b", mas a mesma auditoria mostra que o `hx` recusa esse formato (H-01). Por isso são três IDs.

### 0.2 Da demo (v0.4) para a onda final

| Demo (v0.4) | Onda final | Por quê |
|---|---|---|
| Só OFX; PDF recusado | **PDF do Inter e do Santander (consolidado PJ) lidos por código**; outros PDFs recusados | Os bancos dos clientes reais |
| `read_ofx` chamado direto | **`read_statement`** escolhe o leitor pelo conteúdo | Um ponto de entrada |
| "Confirmadas pelo cliente" vazio | **Perguntas ao cliente** pelo mesmo link | RF-PER |
| Sem exportação | **Planilha de importação do Domínio** (layout em YAML) e layout final se a contadora responder | Fecha o fluxo |
| Transitória pelo nome | **Pela conta configurada** | Nome não é confiável |
| Palavra-chave → histórico → IA | **Palavra-chave → sócio → transferência própria → histórico → parecidas → regra por operação → IA → pergunta** | RF-CLA-02c, RF-MAQ-01, RF-CLA-04 |
| Contas das regras só por comando | **Rota e tela** | O contador configura sem terminal |
| Conferência de saldo fora (D-G) | **Continua fora**; os leitores de PDF só verificam a integridade do próprio arquivo | Risco de falso bloqueio |

---

## 1. O que a banca vai ver (terça, 08/12)

**Objetivo:** cerca de 12 minutos do extrato ao arquivo de lançamentos, com dados sintéticos no layout real dos bancos.

**Regra 1 (continua):** nenhum extrato real no repositório, nos testes, nos prompts, na IA ou na apresentação. Os PDFs reais servem só para validação manual, local, com a IA desligada (D-M).

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 0 | `hx demo setup`: cadastro, plano, conta Santander, regras, contas de sócio, transitória, conta contábil de cada banco. A tela de regras e sócios (CAD-09, CAD-10) só **se entrarem**; sem elas, `hx demo setup` e `registry/rule_accounts.py --socio` fazem a configuração | Configuração | HAR-07 |
| 1 | Carteira: "Situação de 11/2026: Link do mês não gerado" (**se a ENV-06 entrar**; sem ela, pular) | Situação do mês | ENV-06 |
| 2 | Gera o link; o link usa o endereço público | Link acessível de fora | WEB-06 |
| 3 | No celular, o cliente abre o link e envia um PDF de outro banco | Recusa com o que fazer | WEB-06, NUC-05 |
| 4 | Envia o PDF sintético do Santander e o do Inter | Leitura de PDF por código, com integridade; aviso de período incompleto | LEI-02, LEI-03, ENV-05 |
| 5 | Classificação: regras, sócio, transferência, histórico, parecidas, IA (sócio, transferência e maquininha **se a CLA-04 entrar**) | Cascata; a IA só vê texto anonimizado e nunca a transitória | CLA-02, CLA-03, CLA-04, IA-07 |
| 6 | O cliente, no mesmo link, responde as perguntas (uma por contraparte) | Perguntas sem texto livre | PER-01, REV-02 |
| 7 | O contador revisa: Prontas, **Confirmadas pelo cliente** (com a resposta), Pendentes | Revisão e aprendizado | REV-02 |
| 8 | Exporta: vê linhas, entradas e saídas; baixa a planilha | Saída utilizável | EXP-01, WEB-08, EXP-02 |
| 9 | Carteira: "Exportado em …"; `hx demo preview`; isolamento (**se a ENV-06 entrar**; sem ela, pular) | Anonimização e RLS | ENV-06, IA-07 |

**Números esperados:** definidos pela HAR-07 a partir das fixtures da demo. O setup configura `despesa` e `receita` (D28), o que muda o roteiro (seção 9.18).

---

## 2. Decisões

### 2.1 Já decididas (Caio, 04 e 05/12; incorporam a auditoria)

| # | Decisão |
|---|---|
| D-H | **PDF lido por código** (`pdfplumber`), sem OCR e sem IA. Só o Inter (modelo com "Saldo do dia") e o Santander "Extrato Consolidado Inteligente" PJ (`Extrato_PJ_A4_Inteligente`). **Atualiza o RF-LEI-03** ("Inter e BB" → "Inter e Santander"; BB fora), registrado na D-04 antes do código |
| D-I | **Sem conferência de saldo** (continua a D-G). Cada leitor verifica a integridade do próprio arquivo e recusa se falhar. Não é a VAL-01 |
| D-J | **Perguntas ao cliente:** opções fixas filtradas pelo sinal, **sem texto livre** (restringe o RF-PER-02, que prevê "outro" com texto; motivo: texto livre não vira conta); **uma pergunta por grupo** de linhas da mesma competência, com o mesmo padrão normalizado e o mesmo sinal (RF-PER-01); ao reabrir o link, **só as que faltam** (RF-PER-06); **resposta única** (o cliente não troca; o contador decide na revisão); o tipo vira conta pela configuração do cliente; sem conta ou com "não sei", a linha fica **pendente** com a nota da resposta (RF-PER-04, seção 4.3) |
| D-K | **Exportação em duas camadas:** EXP-01 gera a planilha no formato público do Domínio, com o layout em `layouts/dominio.yaml` (I-11) e o hash do arquivo (I-10); EXP-02 ajusta ao layout que a contadora confirmar |
| D-L | **Transitória pela conta configurada.** A IA nunca a recebe; a linha sem conta é exportada nela com a marca `PENDENTE - ` (RF-EXP-02) |
| D-M | **Arquivos reais nunca** no repositório, nos testes, nos prompts, na IA nem na banca. Validação manual com `LASTRO_LLM_API_KEY` vazio |
| D-N | **O histórico não muda.** Contrapartes novas: regra por tipo de operação (CLA-04) e perguntas |
| D-O | **Uma migração na onda: a `0010`** (NUC-05). Coluna a mais passa pelo integrador numa `0011` |
| D-P | Agência e conta do extrato **não** são conferidas contra o cadastro (só o banco) |
| D-Q | **Fora da onda:** home alinhada, recuperar ou trocar senha, botão de copiar mensagem, quantidade de clientes por pessoa, limite de tentativas no convite, histórico de versões do plano, ações extras do plano de contas |
| D-R | **Transferência própria por texto**, não por par de movimentações de mesmo valor e data (simplifica o RF-CLA-02b; o par fica para depois) |
| D-S | **RF-ENV-03 "parcial"** = extrato aceito com aviso de cobertura incompleta (ENV-05) |
| D-T | **Prioridades no formato do `hx`:** essencial → `must`, alta → `should`, corte → `could`; `essencial: false` em todas (o `hx` só aceita `false`) |
| D-U | **Pré-requisitos antes das fichas:** registrar D-H a D-U e as restrições de requisito. **PR #150 fica para depois da entrega.** Sem ele: testes de front novos seguem o padrão atual (WEB-01/WEB-05), `hx verify` de ~7–8 min local (medido em 05/12; o CI é mais rápido), e a instabilidade da WEB-05 fica na FIX-01 |
| D20 | **Entrega ampliada: segunda 07/12 até 23h59**; a banca é terça 08/12 (Caio, 05/12). Congelamento total às 21h; de 23h a 23h59, só correção crítica com PR revisado por duas pessoas. O tempo a mais é folga de integração, **não** capacidade nova para as `must` |

### 2.2 Para confirmar (com recomendação)

| # | Pergunta | Recomendação | Se não decidir |
|---|---|---|---|
| D21 | Opções das perguntas | As da seção 4.3 | Ficam as da seção 4.3 |
| D22 | Quando criar perguntas e quantas | **Automática**, um grupo por (competência, padrão normalizado, sinal) entre as linhas `nenhuma`; **teto de 30 grupos por competência**, os de maior valor absoluto somado primeiro; o contador pode cancelar (teto na PER-01; cancelar na REV-02) | Fica a recomendação |
| D23 | Código de conta na planilha | **Reduzido quando o plano tiver** (`reduced_code` ✔), senão a classificação; definido no `dominio.yaml` | Fica a recomendação |
| D24 | Linha "a revisar" bloqueia a exportação? | **Sim** (exporta com tudo aceito, trocado ou pendente) | Fica a recomendação |
| D25 | O chefe cadastra sócios e contas de cliente que não é dele? | **Não nesta onda** (P-09) | CAD-10 só tela |
| D26 | Teto de linhas por chamada à IA (IA-08) | 25 `[medir]` | IA-08 é `could` |
| D27 | Quem faz a IA-07? (decidido em 05/12) | **Guilherme**, domingo à noite ou segunda de manhã, a menos que o Arthur responda "sim" até sábado 18h; nesse caso volta para o Arthur. O Caio não pega | Guilherme |
| D28 | Quais regras de resposta o `hx demo setup` configura? (decidido em 05/12) Opções: (a) o default; (b) só `despesa` (as perguntas de crédito aparecem e, respondidas, caem em Pendentes com a nota, mostrando o RF-PER-04; a regra por operação não aparece); (c) nenhuma das duas | No `hx demo setup`, configurar para o EMP-1 as regras **`despesa` e `receita`**. Motivo: a demo precisa mostrar "Confirmadas pelo cliente"; as perguntas de débito (`despesa`) cobrem isso com ou sem a CLA-04; `receita` faz a regra por operação (CLA-04) aparecer. Se a CLA-04 for cortada, as perguntas de crédito aparecem e, respondidas, viram "Confirmadas pelo cliente". O placar do gabarito do OFX de 10/2026 deixa de ser a referência da demo (a HAR-07 usa gabarito próprio dos PDFs de 11/2026, passo 2) | HAR-07 segue a recomendação |
| D29 | O convite do contador também usa `VITE_PUBLIC_APP_URL`? | **Sim** (mesmo motivo do link do cliente) | WEB-06 inclui |

Registrar D-H a D-U e D20 a D29 em `docs/decisoes/DECISIONS.md`, seção "Onda final", com data e responsável, **e** atualizar no `docs/requisitos/requisitos_lastro.json` (ou na fonte que o gera) a observação de cada requisito restringido: RF-LEI-03, RF-PER-02, RF-CLA-02b, RF-ENV-03.

---

## 3. Estado de partida (verificado em `85e3101`; auditoria de 05/12)

**Fichas:** existem ACE-01 a ACE-06, ADM-01, CAD-01 a CAD-07, CLA-01, DB-01 a DB-05, ENV-01, HAR-02 a HAR-06, HX-10 a HX-12, IA-01, IA-02, IA-03, IA-05, INT-01, LEI-01, NUC-01 a NUC-03, REV-01, WEB-01, WEB-02, WEB-04, WEB-05 ✔. Os IDs novos da seção 8 não colidem ✔.

**`hx` (✔ `tools/harness.py`):** ID `^[A-Z]{2,4}-\d{2}$`; `onda` de 1 a 4; `prioridade` must, should ou could; `essencial` só `false`; `modulo` único da lista `MODULOS`; campo extra é recusado; o **nome da função** de teste (o texto depois de `::`) não pode aparecer em duas fichas, mesmo em arquivos diferentes (351 nomes em uso); `verificacao` só aceita `pytest` (com `-q`, `-x` ou `-k`) ou `ruff check`, e todo critério precisa de ao menos um comando; o `start` exige as dependências `passing` **no arquivo local**.

**PR #150 (aberto):** muda `tests/conftest.py`, `tests/web/*` (Vitest uma vez por sessão), `web/src/copy/general.json` e reescreve os testes da WEB-05; leva o `hx verify` de volta a ~4 min ✔. Também mexe em `docs/decisoes/DECISIONS.md`, `features/ACE-05.json`, `planos/ACE-05/*`, `tests/access/test_link_cliente.py`, `tests/core/test_banco_de_teste.py` e `docs/modulos/harness.md` ✔ (segunda auditoria). **Não entrou antes das fichas; fica para depois da entrega** (D-U). Mergeá-lo no meio da onda obrigaria todo PR de front a rebasear `tests/conftest.py` e `tests/web/*`.

**Migrações:** até a `0009` ✔. `RULE_TYPES` é texto literal na `0009` (não importável) e está **duplicado no ORM** (`classification/models.py`) ✔. `migrations/env.py` sem `target_metadata`: nomes de constraint literais ✔. Não há função de apoio para RLS: cada migração repete o laço `ENABLE/FORCE/CREATE POLICY` ✔. `tests/core/test_core_demo_schema.py` fixa `HEAD="0009"` e `PREVIOUS="0008"` ✔.

**Cadastro (`registry`):** `cliente` tem `ativo`, `conta_transitoria_id`, `conta_entrada_socio_id`, `conta_saida_socio_id` ✔. `conta_bancaria.conta_contabil_id` tem FK para `conta_contabil.id`, e a carga de um plano novo a remapeia pelo código (vira `NULL` se a conta sumir) ✔. `RuleKind` com 4 tipos; `get_rule_accounts`/`set_rule_account` (com `commit` dentro) sem rota ✔. `LedgerAccountSummary.reduced_code` ✔. `list_clients` aplica o recorte (chefe: escritório; contador: carteira) e filtra `ativo` ✔. Link de cliente inativo já é recusado (ACE-05 c10) ✔. `formatCnpj` já existe no front ✔. `conta_regra_cliente.conta_codigo` guarda o **código** e não é remapeado na carga de um plano novo (só `conta_bancaria` e as contas do cliente são, `registry/service.py:881-883`) ✔.

**Correção perdida da CLA-01:** commits `c16e44c` (4 linhas em `registry/service.py`: tratar `TypeError` e `AttributeError` nas leituras para outros módulos) e `2a10ae6` (teste `tests/registry/test_registry_reads_for_modules.py`), na branch órfã `origin/feat/CLA-01-…` ✔.

**Compose:** as `LASTRO_LLM_*`, `NAME_PROTECTION_LEVEL` e o cache já chegam ao contêiner; **faltam** `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS` e `LASTRO_ENVIO_MB` ✔. O `.env.example` já tem as três (`:26`, `:30`, `:32`); o campo do `Settings` é `upload_max_mb` (`core/config.py:52`, `le=20`) ✔. O `.gitignore` já ignora `/fixtures/` e `.cache/` ✔.

**Fixtures:** `tools/fixtures_sinteticas.py` sorteia o cadastro em sequência com uma semente; acrescentar uma conta muda os números de todos os clientes seguintes ✔. O `demo_world` dos testes não configura a transitória ✔. Os sócios sintéticos "SOCIO TESTE 01/02" ficam iguais depois da normalização ("SOCIO TESTE") ✔.

**Leitura e envio:** `uploads/service.py` importa `read_ofx` direto ✔; `ofx._is_pdf` reconhece PDF com BOM e espaços ✔; `ParsedStatement.transactions` nunca é vazio ✔; movimentação fora da competência recusa o arquivo ✔; `ReceivedStatement.warnings` existe (banco ausente; FITIDs já recebidos) ✔, mas `StatementResponse` (pública) não traz `warnings` ✔. As rotas públicas chamam `_live_scope` (privada), que aplica o limitador e a recusa de link ✔.

**Classificação:** palavra-chave, histórico e IA no corpo de `classify_transactions`, com `commit` dentro ✔. Dividir em camadas mantendo a assinatura passou nos 56 testes de `tests/classification`, `tests/api` e `tests/review` sem edição (provado pela auditoria) ✔. `statement_flow.classify_statement` busca contas, regras e sócios, exclui só as linhas revisadas, e marca `concluida` logo depois de classificar ✔; `classify_transactions` (`classification/service.py:134`) e `set_classification_state` (`uploads/service.py:270`) fazem `commit` cada um, então as etapas são transações separadas, e o `except Exception` de `statement_flow.py:97` marca `falhou` em qualquer erro ✔. `_SOURCES` não conta `parecidas` nem `cliente` ✔; o `hx demo score` tem lista própria, `_ORIGENS` em `tools/demo.py:67` (regra, histórico, IA) ✔; `web/src/components/SourceBadge.tsx` só mapeia regra, histórico, IA e nenhuma ✔. Transitória filtrada pelo nome em `ai/provider.py` ✔. O teste de fronteira da CLA-01 usa `glob("*.py")` (não entra em subpastas) ✔.

**Revisão:** `ReviewGroup.CLIENT_CONFIRMED` existe ✔; `get_board` é pública e dá a conta efetiva e a situação de cada linha ✔; `notices: tuple[str, ...]` ✔.

**Anonimização (IA-01 + IA-03):** CPF, CNPJ, telefone, e-mail, chave Pix, agência e conta com rótulo ✔. 15 das palavras que a v1.0 propunha já estão na lista ✔. `conector` é lista simples (`preservation_lists.yaml:844`), sem `fonte` e `revisado`; o YAML é lido pelo PyYAML, que segue o YAML 1.1 (`NO` sem aspas vira `False`) ✔. `P/` separado por espaço vira o token `P/` e fica como está (o `_EDGE_PUNCTUATION` não tira a barra) ✔. Palavras bancárias fora da lista viram pseudônimo ✔.

**Front:** rotas em `web/src/router.tsx` ✔; o link do cliente é montado com `window.location.origin` em `ClientDetails.tsx`, e o convite também, em `InvitationPanel.tsx` ✔; `PhoneShell` só na `ClientUpload` ✔; `UploadForm.tsx` define o `accept` e `UploadResult.tsx` mostra o resultado ✔; `tests/web/test_web_foundation.py` exige que todo texto de `web/src/copy/` esteja em `docs/design/microcopy.md` ✔. O `hx demo pdf` já existe (HAR-06: grava o PDF da recusa) ✔.

**Imports (✔ segunda auditoria, grafo por regex):** hoje `review → classification, registry, uploads`; `classification → ai, registry`; `uploads → parsing, registry`. Com as setas da seção 16, inclusive `questions → classification`, não há ciclo, porque `classification` não importa `review` nem `questions`. A exceção F4 do `ARCHITECTURE.md` (`:180`, imports entre modelos) vale só para `uploads`, `classification` e `review`.

**Testes que fixam comportamentos que a onda muda (R16):**

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `tests/core/test_core_demo_schema.py` (c1 e c7 da DB-05) | `HEAD="0009"`, `PREVIOUS="0008"` | NUC-05 |
| `tests/uploads/test_uploads_public_link.py:96`, `tests/uploads/test_uploads_receive.py:208` | "Ainda não lemos PDF…" | NUC-05 |
| `tests/uploads/test_uploads_public_link.py:193`, `tests/uploads/test_uploads_receive.py:192` | "…Exporte o mês certo." | ENV-05 |
| `tests/api/test_api_demo_flow.py:338` (`test_int01_classificar_de_novo_preserva_revisado`) | resposta exata do "Classificar de novo" com 4 origens | NUC-06 (a `ClassifyResponse` ganha `parecidas` e `cliente`) |
| `tests/harness/test_demo_tools.py:334` e c5 da HAR-06 | o `hx demo pdf` grava o PDF da recusa | HAR-07, **só se** mudar esse arquivo (o plano manda manter) |
| `web/tests/web04_cliente.test.tsx:98` | `accept=".ofx"` | WEB-06 |
| `tests/classification/test_classification_boundaries.py:69` | `glob("*.py")` | NUC-06 (troca por `rglob`) |
| `tests/api/test_api_demo_base.py:175` | caminhos do OpenAPI iguais ao versionado | toda ficha com rota regenera `openapi.json` |

`tests/parsing/test_parsing_ofx.py:24` e `tests/harness/test_demo_tools.py:334` fixam o `MSG_PDF` do `read_ofx`, que **não muda**: só o `read_statement` usa `PDF_UNKNOWN` (provado: com a troca no `uploads`, os dois seguem verdes).

---

## 4. Arquitetura do fluxo e regras

```
Contador                                    Cliente, sem login (link)
  POST /clients/{id}/links  (ACE-05)          GET  /publico/{code}
  link com URL pública (WEB-06)               POST /publico/{code}/statements      (ENV-01, ENV-05)
        │                                            │  (_live_scope: limitador + link válido)
        ▼                                            ▼
                  uploads.service.receive_statement
                    ├─ parsing.read_statement  (NUC-05)
                    │     ├─ OFX → read_ofx                     (LEI-01)
                    │     ├─ PDF Inter → read_inter_pdf         (LEI-02)
                    │     ├─ PDF Santander → read_santander_pdf (LEI-03)
                    │     └─ outro → UnreadableStatementError
                    ├─ banco · mês (+ aviso de cobertura, ENV-05) · repetição
                    └─ grava
                                 │ BackgroundTasks
                                 ▼
                  api.statement_flow.classify_statement      (NUC-06 reorganiza; PER-01 filtra)
                    1. registry.classification_context        (NUC-06)
                    2. classification.classify_transactions   (camadas, NUC-06)
                       keyword → partner → own_transfer → history → similar → operation → ai
                    3. questions.create_questions(…, reviewed_ids)   (PER-01)
                    4. uploads.set_classification_state('concluida')
                                 │
            ┌────────────────────┴────────────────────────────┐
            ▼                                                 ▼
Cliente: GET/POST /publico/{code}/questions        Contador: GET /clients/{id}/review        (REV-02)
         (PER-01, REV-02)                                    POST /clients/{id}/exports        (EXP-01, WEB-08)
                                                             GET  /portfolio/situation         (ENV-06)
```

### 4.1 Regras transversais

Valem as R1 a R10 da demo. Acrescentam-se:

- **R11 · Um arquivo, um dono por dia.** As fundações criam os arquivos onde cada ficha trabalha (camadas da classificação, seções da página do cliente, roteadores, copy e seções do `microcopy.md`). Duas fichas do mesmo dia não editam o mesmo arquivo de código; a seção 8.3 lista os arquivos. Gerados (`openapi.json`, `schema.d.ts`) são sempre regerados.
- **R12 · Contrato antes do código.** NUC-06 publica dataclasses e assinaturas; NUC-07 publica as rotas com o formato final, respondendo **501** "Ainda não disponível." em RFC 9457 até a ficha dona implementar. A tela testa com API falsa.
- **R13 · Leitura simples é real desde a fundação.** `questions.answers_for`, `questions.count_open`, `export.last_export`, `registry.classification_context`, `registry.set_partner_account` são implementadas de verdade pela NUC-06.
- **R14 · Arquivos reais** nunca em teste nem em commit; `hx check-clean` no PR de cada leitor.
- **R15 · Dependências novas só na NUC-05** (`pdfplumber`, `openpyxl`).
- **R16 · Teste de outra ficha só muda no commit de testes da ficha que muda o comportamento**, listado no `plan.md` com o motivo e revisado pelo dono da ficha original (ou pelo integrador). Lista conhecida: seção 3.
- **R17 · Sem ciclo de import.** `questions` **não importa `review`**: recebe por parâmetro `reviewed_ids` e `is_reviewed`, e a `api/` as passa (padrão já usado: `access` recebe `registry.client_exists`). `questions` **pode** importar `classification.service` (que reexporta `normalize_pattern` e publica `TRANSFER_PREFIXES` e `set_client_suggestion`) e `registry.service`, porque nenhum dos dois importa `questions` nem `review` (provado). Setas: `review → questions` (leitura), `questions → classification`, `questions → registry`, `questions → uploads`, `api → questions`, `api → classification`, `export → review`, `export → registry`, `export → uploads`, `export → access` (nome do membro), `api → export`.
- **R18 · Escopo do link.** Toda consulta pública filtra por `escritorio_id`, `cliente_id` **e** `competencia_id` vindos do link (a RLS só isola o escritório). IDs de outra competência ou de outro cliente recebem o mesmo 404 de "não existe".
- **R19 · Rotas públicas novas** chamam `_live_scope` (limitador e recusa de link); a NUC-07 o expõe como `live_scope` para o roteador novo.
- **R20 · Copy:** cada página nova tem seu JSON em `web/src/copy/` e sua seção no `docs/design/microcopy.md`, criadas pela NUC-07; cada ficha só escreve na sua seção.
- **R21 · Critério e nome de teste.** Cada critério tem ao menos um comando em `verificacao` que o `hx` aceita: `pytest <arquivo>::<função> -q` (só `-q`, `-x` e `-k`), `pytest <pasta> -q` ou `ruff check`. O **nome da função** é único entre todas as fichas, mesmo em arquivos diferentes: `test_<id sem hífen>_c<N>_<resumo>` (ex.: `test_nuc05_c1_migracao_sobe_isola_desce`). Evidência manual (capturas, PDF real, execuções repetidas) vai no `plan.md` ou no PR, nunca como critério. "Sem edição" de testes de outra ficha é conferido na revisão (regra 3), não no comando.

### 4.2 Ordem das camadas de classificação

| Ordem | Camada | Arquivo (NUC-06) | Ficha | Origem | Confiança |
|---|---|---|---|---|---|
| 1 | Palavra-chave (tarifa, imposto, IOF, aplicação, **maquininha**) | `classification/layers/keyword.py` | CLA-01 (existente) + CLA-04 | `regra` | alta |
| 2 | Sócio | `layers/partner.py` | CLA-04 | `regra` | alta |
| 3 | Transferência própria | `layers/own_transfer.py` | CLA-04 | `regra` | alta |
| 4 | Histórico | `layers/history.py` | CLA-01 (existente) | `historico` | alta |
| 5 | Parecidas | `layers/similar.py` | CLA-02 | `parecidas` | média |
| 6 | Regra por tipo de operação | `layers/operation.py` | CLA-04 | `regra` | média |
| 7 | IA (sem a transitória) | `layers/ai.py` | CLA-01 (existente) + CLA-03 | `ia` | média |
| — | Sobrou | orquestração | — | `nenhuma` | baixa |

**Contrato das camadas (do rascunho que passou nos 56 testes):**
- `PendingLine(index, transaction_id, description, amount_cents, missing_rule_kind)`.
- `LayerContext` com `db`, ids, candidatas (analíticas), `rule_accounts`, `partners`, `partner_accounts`, `transitory_code`, `client_name`, `llm_client`, `level`, e os campos **mutáveis** `sent_to_ai` e `ai_failed`.
- A palavra-chave devolve `(resolvidas, missing_rule_kind por linha)`; as demais devolvem `dict[int, Suggestion]`.
- A **orquestração** preenche `nenhuma` com o `missing_rule_kind`, grava (`replace_suggestions` + `commit`, como hoje) e monta `ClassificationOutcome`.
- **`classify_transactions` mantém a assinatura pública atual** (os testes da CLA-01 e da REV-01 a chamam com `accounts, rule_accounts, partners`); os dados novos entram como parâmetros opcionais com padrão neutro (`partner_accounts=None`, `transitory_code=None`, `client_name=""`). Com o padrão neutro, as camadas novas não resolvem nada, e os testes atuais continuam iguais.
- A camada `ai.py` usa `logging.getLogger("lastro.classification.service")` (o nome do logger não muda).

### 4.3 Perguntas ao cliente

**Agrupamento (RF-PER-01):** uma pergunta por grupo = (competência, **padrão normalizado** de `normalize_pattern`, sinal do valor), entre as linhas com sugestão `nenhuma`, sem revisão e sem pergunta viva. Como o padrão mantém o nome da contraparte, o grupo é, na prática, "a mesma contraparte e o mesmo tipo de operação". Padrão vazio (descrição só com números) **ou sem nome** → uma pergunta por linha. "Sem nome" = tirado o prefixo de `TRANSFER_PREFIXES` e as palavras `CPF`, `CNPJ`, `AG` e `CC`, não sobra nada (como em `TED ENVIADA CPF CNPJ AG CC`, que junta contrapartes diferentes porque o padrão tira os dígitos; provado na segunda auditoria). A pergunta pública mostra a descrição de cada linha (RF-PER-03). Nas fixtures, isso dá 4 ou 5 perguntas por conta em vez de 7 a 9 (medido pela auditoria).

**Opções (D21), filtradas pelo sinal:**

| Valor | Opção | Tipo (`AnswerKind`) | Conta usada |
|---|---|---|---|
| Entrada | "Venda ou recebimento de cliente" | `receita` | regra `receita` |
| Entrada | "Dinheiro que o sócio colocou na empresa" | `socio` | `cliente.conta_entrada_socio_id` |
| Entrada e saída | "Transferência entre contas da própria empresa" | `transferencia` | regra `transferencia` |
| Entrada | "Empréstimo ou financiamento recebido" | `emprestimo` | regra `emprestimo` |
| Saída | "Pagamento de fornecedor ou despesa da empresa" | `despesa` | regra `despesa` |
| Saída | "Dinheiro que o sócio retirou" | `socio` | `cliente.conta_saida_socio_id` |
| Saída | "Pagamento de empréstimo ou financiamento" | `emprestimo` | regra `emprestimo` |
| Ambos | "Não sei" | `nao_sei` | — |

Crédito: 5 opções. Débito: 5 opções.

**Resultado da resposta (vale para todas as linhas do grupo ainda não revisadas):**
1. Tipo com conta **analítica do plano atual** → sugestão atual `cliente`, confiança média; a linha vai para "Confirmadas pelo cliente".
2. Tipo sem conta, conta fora do plano, ou "Não sei" → a sugestão continua `nenhuma`; a linha fica em **Pendentes**, com a nota da resposta ("O cliente disse: Não sei") (RF-PER-04). Se o contador a deixar pendente, sai na transitória com `PENDENTE - `.
3. A resposta **não ensina** o histórico; só a revisão do contador ensina.
4. Resposta única: a pergunta respondida some da lista do cliente (RF-PER-06); responder de novo → 409.
5. **Linha resolvida por outra camada (PER-01):** quando a reclassificação resolve uma linha de pergunta **aberta**, a linha sai da pergunta (`viva = false`); pergunta sem linha viva passa a `resolvida` e some do cliente.
6. **Reaplicar (CAD-09, `should`):** se o contador configurar depois a conta do tipo respondido, a próxima classificação (ou o "Classificar de novo") transforma a resposta em sugestão `cliente`. Sem a CAD-09, o contador escolhe a conta na revisão, vendo a nota da resposta.

---

## 5. Modelo de dados (NUC-05, migração `0010`)

Padrão da `0009`: PK (`escritorio_id`, `cliente_id`, `id`), `gen_random_uuid()`, FKs com escopo, dinheiro em `BIGINT`, e o **mesmo laço de RLS** da `0009` (ENABLE, FORCE, `isolamento_escritorio`, `acesso_do_dono`), copiado (não há função de apoio).

| Mudança | Detalhe |
|---|---|
| **`pergunta`** (o grupo) | `competencia_id`, `padrao` TEXT, `sinal` ('entrada','saida'), `situacao` ('aberta','respondida','cancelada','resolvida'; `resolvida` = todas as linhas resolvidas pela reclassificação, sem membro), `resposta` NULL ('receita','despesa','socio','transferencia','emprestimo','nao_sei'), `link_id` NULL (link pelo qual respondeu), `criada_em`, `respondida_em` NULL, `cancelada_por` NULL (membro), **`cancelada_em`** NULL (a Parte C da REV-02 grava a data). CHECK (`situacao`='respondida') = (`resposta` IS NOT NULL AND `respondida_em` IS NOT NULL); CHECK `situacao` <> 'cancelada' OR `cancelada_por` IS NOT NULL; CHECK resposta coerente com o sinal (`receita` só entrada; `despesa` só saída) |
| **`pergunta_movimentacao`** (linhas do grupo) | `pergunta_id`, `movimentacao_id`, `viva` BOOL (falso quando a pergunta é cancelada ou quando outra camada resolve a linha); UNIQUE parcial (`escritorio_id`, `movimentacao_id`) WHERE `viva` (uma pergunta viva por linha); FKs para `pergunta` e `movimentacao` |
| **`exportacao`** | `competencia_id`, `mes`, `formato` ('planilha_dominio','txt_dominio'), `nome_arquivo`, `conteudo` BYTEA, **`sha256`** TEXT NOT NULL CHECK `~ '^[0-9a-f]{64}$'` (I-10), `linhas` INT CHECK > 0, `linhas_transitoria` INT CHECK 0..`linhas`, **`entradas_centavos`** BIGINT CHECK ≥ 0, **`saidas_centavos`** BIGINT CHECK ≥ 0 (RF-EXP-03), `gerada_por` (membro), `gerada_em`; índice (`escritorio_id`, `cliente_id`, `mes`, `gerada_em`) |
| **CHECKs ampliados** | `ck_conta_regra_cliente_tipo` e `ck_sugestao_tipo_regra_sem_conta`: + `maquininha`, `transferencia`, `receita`, `despesa`, `emprestimo`; `ck_sugestao_origem`: + `cliente`. Drop e create com os literais (como no rascunho da auditoria, apêndice A6) |
| **`sugestao.candidatas`** | `TEXT[]` NULL (IA-09, `could`) |
| **ORM** | `questions/models.py` (`Question`, `QuestionLine`), `export/models.py` (`ExportRecord`), `SuggestionRow.candidates`, e **`classification/models.py`**: `RULE_TYPES` e o CHECK de `origem` do ORM atualizados |

**`downgrade`:** restaura os CHECKs da `0009`, remove a coluna e as três tabelas. Com linhas usando valores novos, o downgrade falha com `CheckViolation` (provado): é aceitável e fica escrito na docstring; o teste roda em banco sem linhas novas. O rascunho A6 da primeira auditoria **não** cobre `pergunta_movimentacao` nem `resolvida` (era o modelo da v1.0): a prova é o c1 e o c2 da NUC-05.

---

## 6. Contratos v0 novos e alterados

Dataclasses `frozen=True, slots=True`; dinheiro em `int`; descrição fora do `repr`.

| Módulo | Contrato | Campos e assinatura | Implementa |
|---|---|---|---|
| `parsing` | `read_statement(data) -> ParsedStatement` | PDF (por `ofx._is_pdf`) → leitor do banco pelo texto; senão `read_ofx` | NUC-05 |
| | `read_inter_pdf(data)`, `read_santander_pdf(data)` | `bank_code` "077" e "033" | LEI-02, LEI-03 (NUC-05: recusam com `PDF_UNKNOWN`) |
| | `PDF_UNKNOWN`, `PDF_NO_TEXT`, `PDF_INCOMPLETE` | Mensagens (9.1) | NUC-05 |
| `parsing` (interno) | `pdf_text.extract_lines(data) -> list[list[str]]` | Captura `PdfminerException` e senha → `PDF_UNKNOWN`; todas as páginas vazias → `PDF_NO_TEXT` | NUC-05 |
| `uploads` | `StatementResponse` (pública) | + `warnings: list[str]` | ENV-05 |
| `registry` | `RuleKind` | + `CARD_MACHINE`, `OWN_TRANSFER`, `INCOME`, `EXPENSE`, `LOAN` | NUC-06 |
| | `PartnerAccounts` | `inflow_code`, `outflow_code` (`str \| None`) | NUC-06 |
| | `ClassificationContext` | `accounts`, `rule_accounts` (só códigos analíticos do plano atual), `partners`, `partner_accounts`, `transitory_code`, `client_name`, `bank_accounts` | NUC-06 (real) |
| | `classification_context(db, firm_id, client_id)` | | NUC-06 (real) |
| | `get_partner_accounts`, `set_partner_account(db, firm_id, client_id, direction, account_code, member_id, now)` | `direction` 'entrada'/'saida'; analítica do plano atual; `commit` dentro, como `set_rule_account` | NUC-06 (real) |
| | `set_bank_ledger_account(db, firm_id, client_id, bank_account_id, account_code, member_id)` | Grava `conta_contabil_id` pelo código | EXP-01 |
| `classification` | `SuggestionSource` | + `CLIENT`="cliente" | NUC-06 |
| | `PendingLine`, `LayerContext` | Seção 4.2 | NUC-06 |
| | `classify_transactions(...)` | **Assinatura atual** + opcionais `partner_accounts`, `transitory_code`, `client_name` | NUC-06 |
| | `set_client_suggestion(db, firm_id, client_id, transaction_ids, account_code, now)` | Uma sugestão atual `cliente`/média por linha | PER-01 |
| | `TRANSFER_PREFIXES: tuple[str, ...]` e `normalize_pattern` reexportado em `service.py` | Seção 9.13; usados pela CLA-02 e pelo agrupamento das perguntas | NUC-06 |
| `questions` | `AnswerKind`, `QuestionState` | Seção 4.3 | NUC-06 |
| | `AnswerOption(kind, label)` | | NUC-06 |
| | `PublicQuestionLine(posted_on, amount_cents, description, bank_account_nickname)` | `description` da própria linha (RF-PER-03) | NUC-06 |
| | `PublicQuestion(question_id, description, total_cents, lines: tuple[PublicQuestionLine, ...], options)` | `description` = a da linha mais recente do grupo | NUC-06 |
| | `QuestionsView(status, questions)` | `status` 'classificando' ou 'pronto'; só as abertas | NUC-06 |
| | `ClientAnswer(transaction_id, kind, label, answered_at)` | | NUC-06 |
| | `create_questions(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | Também tira das perguntas abertas as linhas resolvidas (4.3, item 5) | PER-01 (NUC-06: devolve 0) |
| | `reapply_answers(db, firm_id, client_id, statement_id, now, reviewed_ids: Callable) -> int` | 4.3, item 6; em `questions/reapply.py`, reexportada pelo `service.py` | CAD-09 (NUC-06: stub que devolve 0) |
| | `list_public_questions(db, scope, reviewed_ids: Callable) -> QuestionsView` | | PER-01 |
| | `answer_question(db, scope, question_id, kind, now, is_reviewed: Callable) -> int` | Devolve quantas linhas mudaram; chama `classification.service.set_client_suggestion` direto (R17) | PER-01 |
| | `cancel_question(db, firm_id, client_id, question_id, member_id, now)` | Em `questions/cancel.py`, reexportada pelo `service.py` | REV-02 (NUC-06: stub que levanta `NotImplementedError`; a rota responde 501) |
| | `open_questions_for(db, firm_id, client_id, transaction_ids) -> dict[str, str]` | Linha → id da pergunta **aberta** viva; leitura | NUC-06 (real) |
| | `answers_for(db, firm_id, client_id, transaction_ids) -> dict[str, ClientAnswer]` | Leitura | NUC-06 (real) |
| | `count_open(db, firm_id, client_id, month) -> int` | Leitura | NUC-06 (real) |
| `export` | `ExportSummary` | `export_id`, `month`, `format`, `filename`, `lines`, `transitory_lines`, `inflow_cents`, `outflow_cents`, `sha256`, `generated_at`, `generated_by_name` | NUC-06 |
| | `ExportReadiness(ready, to_review, missing, bank_accounts)` | `to_review: int`; `missing: tuple[str, ...]`; `bank_accounts`: id, apelido e código contábil atual (ou nulo) de cada conta bancária do cliente (a tela da WEB-08 mostra) | NUC-06 |
| | `check_readiness`, `generate_export`, `export_file` | | EXP-01 |
| | `last_export(db, firm_id, client_id, month)` | Leitura | NUC-06 (real) |
| `review` | `ReviewItem` | + `client_answer: ClientAnswer \| None`, `open_question_id: str \| None` | REV-02 |
| | `review_progress(db, firm_id, client_id, month) -> ReviewProgress(reviewed, total)` | | ENV-06 |
| `access` | `months_with_link(db, firm_id, client_ids, month) -> set[str]` (nome proposto) | Clientes com link do mês | ENV-06 |
| `api` | `ClassifyResponse` | + `parecidas`, `cliente` (R16: `test_api_demo_flow.py:338`) | NUC-06 |
| | `MonthSituation` | `client_id`, `month`, `stage`, `statements_received`, `bank_accounts`, `coverage_partial`, `open_questions`, `reviewed`, `total`, `exported_at`; recorte de `registry.list_clients` | ENV-06 |

---

## 7. Rotas novas e alteradas (prefixo `/api/v1`)

Criadas pela NUC-07 com o formato final, respondendo 501 até a ficha dona implementar.

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| GET | `/publico/{code}/questions` | `api/public_question_routes.py` | PER-01 | link válido (`live_scope`) | — | 200 `QuestionsView` |
| POST | `/publico/{code}/questions/{question_id}/answer` | `api/public_question_routes.py` | PER-01 | link válido | `{kind}` | 200 `{updated}` |
| POST | `/clients/{id}/questions/{question_id}/cancel` | `api/question_routes.py` | REV-02 | responsável | — | 204 |
| GET | `/clients/{id}/rule-accounts` | `api/rule_account_routes.py` | CAD-09 | responsável | — | 200 `{rules: [...], partner_accounts: {inflow, outflow}}` |
| PUT | `/clients/{id}/rule-accounts/{kind}` | `api/rule_account_routes.py` | CAD-09 | responsável | `{account_code}` | 200 |
| PUT | `/clients/{id}/partner-accounts/{direction}` | `api/rule_account_routes.py` | CAD-09 | responsável | `{account_code}` | 200 |
| PUT | `/clients/{id}/bank-accounts/{account_id}/ledger-account` | `api/export_routes.py` | EXP-01 | responsável | `{account_code}` | 200 |
| GET | `/clients/{id}/exports/readiness?period=MM/AAAA` | `api/export_routes.py` | EXP-01 | responsável | — | 200 |
| POST | `/clients/{id}/exports` | `api/export_routes.py` | EXP-01 | responsável | `{period}` | 201 `ExportSummary` |
| GET | `/clients/{id}/exports?period=MM/AAAA` | `api/export_routes.py` | EXP-01 | responsável | — | 200 lista |
| GET | `/clients/{id}/exports/{export_id}/file` | `api/export_routes.py` | EXP-01 | responsável | — | 200 arquivo |
| GET | **`/portfolio/situation?period=MM/AAAA`** | `api/situation_routes.py` | ENV-06 | sessão (recorte de `list_clients`) | — | 200 lista |
| PATCH | `/clients/{id}` | `api/client_admin_routes.py` | CAD-10 | responsável | `{name}` | 200 |
| POST | `/clients/{id}/deactivate` | `api/client_admin_routes.py` | CAD-10 | chefe | — | 204 |
| POST | `/publico/{code}/statements` | `api/public_routes.py` | ENV-05 | link válido | igual | 201 + `warnings` |

O teste `test_api_demo_base.py:175` compara os caminhos com o `openapi.json` versionado: a NUC-07 o regenera com todas as rotas; cada ficha dona só muda modelos de resposta se precisar.

**Recusas novas do envio** (como `unreadable` → 422): PDF desconhecido, PDF sem texto, PDF incompleto.

---

## 8. Mapa das fichas

**Campos comuns (D-T):** `onda: 4`, `prioridade` must/should/could, `essencial: false`, `tipo_verificacao: comando`, `estado: not_started`, um só `modulo` da lista `MODULOS` do `hx` (`[planejar]` conferir o nome exato de cada um), ao menos um comando aceito pelo `hx` por critério em `verificacao` (R21: `pytest` com `-q`, `-x` ou `-k`, ou `ruff check`), e **nome de função** de teste único entre todas as fichas, mesmo em arquivos diferentes (`test_<id sem hífen>_c<N>_<resumo>`). Evidência manual vai no `plan.md` ou no PR, nunca como critério.

### 8.1 Tabela geral

| # | ID | Nome | Prioridade | `modulo` | Horas | `depende_de` (hx) | Dono | Janela |
|---|---|---|---|---|---|---|---|---|
| 1 | NUC-05 | Fundação: leitura de PDF, dependências e migração | must | core | 6–8 | — | Caio | Sáb H_PR → Corte A |
| 2 | NUC-06 | Fundação: camadas da classificação e contratos | must | classification | 7–9 | NUC-05 | Caio | Corte A → dom 12h (merge) |
| 3 | NUC-07 | Fundação: rotas 501, páginas e copy | must | api | 5–6 | — | Raissa | Sáb, quando chegar; merge até H_PR + 8 h |
| 4 | ENV-05 | Aviso de período e avisos ao cliente | must | uploads | 3–4 | — | Júlia | Sáb H_PR → H_PR + 4 h |
| 5 | FIX-01 | Correções herdadas | must | registry | 3–5 | — | João | Sáb (itens 1 e 2 até H_PR + 5 h) |
| 6 | IA-07 | Vocabulário real na anonimização | must | ai | 2–3 | — | Guilherme (Arthur, se disser sim até sáb 18h) | Dom noite → seg 12h |
| 7 | WEB-06 | Página do cliente responsiva e link público | must | web | 4–7 | NUC-07 | João | Sáb noite → dom 14h |
| 8 | LEI-02 | Ler o PDF do Inter | must | parsing | 6–8 | NUC-05 | Thomaz | Corte A → dom 15h |
| 9 | LEI-03 | Ler o PDF do Santander | must | parsing | 10–14 | NUC-05 | Júlia | Corte A → dom 18h |
| 10 | PER-01 | Perguntas ao cliente (back), com o teto | must | questions | 12–15 | NUC-06, NUC-07 | Caio | Dom 12h → 24h |
| 11 | REV-02 | Perguntas nas telas: o cliente responde, o contador vê e cancela | must | review | 10–15 | NUC-06, NUC-07 | Raissa | Dom 08h → seg 08h; merge assim que passar |
| 12 | CLA-02 | Parecidas | must | classification | 5–8 | NUC-06 | Guilherme | Dom 12h → seg 06h |
| 13 | CLA-03 | Transitória de verdade | must | classification | 2–4 | NUC-06 | João | Dom 12h → seg 06h |
| 14 | EXP-01 | Exportação: planilha do Domínio | must | export | 10–14 | NUC-05, NUC-06, NUC-07 | Thomaz | Dom 12h → seg 06h |
| 15 | WEB-08 | Tela de exportação | must | web | 4–6 | NUC-07 | Raissa | Seg 08–14h |
| 16 | HAR-07 | Material da demo final | must | harness | 5–7 | NUC-05 | Thomaz | Seg 08–14h |
| 17 | CLA-04 | Sócio, transferência, maquininha e regra por operação | should | classification | 9–14 | NUC-06 | Júlia | Dom 18h → seg 18h |
| 18 | CAD-09 | Contas das regras e dos sócios, e a resposta reaplicada | should | registry | 6–9 | NUC-06, NUC-07, PER-01, REV-02 | Guilherme | Seg, até 18h |
| 19 | CAD-10 | Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar | should | web | 7–11 | NUC-07 | João | Seg, até 18h |
| 20 | ENV-06 | Situação do mês na carteira | should | api | 6–8 | NUC-06, NUC-07, EXP-01 | Thomaz | Seg 14–18h |
| R1 | EXP-02 | Layout final do Domínio | could* | export | 4–6 | NUC-05 | Caio (seg manhã) ou Júlia (seg tarde) | Seg 08–18h, só com a resposta da contadora |
| R2 | IA-08 | Lotes e `max_tokens` | could | ai | 2–3 | — | sobra | — |
| — | IA-09 | Candidatas da IA nas perguntas | could | ai | 4–8 | NUC-06 | sobra (sem ficha) | — |
| — | ACE-08 | Acesso do contador e do responsável | could | access | 9–15 | — | sobra (sem ficha) | — |
| — | ENV-07 | Arquivo complementar | could | uploads | 3–5 | — | sobra (sem ficha) | — |
| — | WEB-09 | Acabamento e acessibilidade | could | web | 4–8 | — | sobra (sem ficha) | — |

\* A EXP-02 depende de resposta externa; sem ela, a EXP-01 é a entrega. **R1 e R2 são reserva:** as fichas existem (pasta `reserva/` do pacote) mas não entram no PR de sábado; entram num PR curto se a contadora responder (EXP-02) ou se sobrar tempo (IA-08). As linhas "—" não têm ficha.

**Dependências que o `hx` não vê** (o `hx` exige `passing` no arquivo local; colocar todas travaria o `start`): HAR-07 precisa de LEI-02, LEI-03, EXP-01, **CLA-02, CLA-03 e PER-01** mergeadas antes do merge dela (não do `start`; as que tiverem sido cortadas ficam de fora); ENV-06 precisa de PER-01 e REV-02 no merge (a EXP-01 está no `depende_de`); EXP-02 precisa da EXP-01; PER-01 e REV-02 só mergeiam depois da NUC-06; REV-02 mergeia **de preferência** depois da PER-01 (não é regra do `hx`); WEB-08 testa com API falsa e só fica útil depois da EXP-01; WEB-06 monta a `ClientQuestions`, que a REV-02 preenche; CAD-09 tem PER-01 e REV-02 no `depende_de` (conferência no código, 05/12). O revisor do PR confere essas dependências (seção 12).

**Total das 20 fichas:** 121 a 174 h, mais 1 a 1,5 h de processo por ficha: cerca de 141 a 204 h (a v1.2, com 25 fichas, dava 151 a 219 h). **Só as 16 `must`:** 93 a 132 h, ou 109 a 156 h com o processo, contra cerca de 133 h de capacidade (seção 11). As 4 `should` (CLA-04, CAD-09, CAD-10, ENV-06) são o colchão.

### 8.2 Grafo

```
ENV-05 (sem dependente no hx; cruza com NUC-05 e NUC-07 só por rebase)

NUC-07 ─────────────┬─ WEB-06 · WEB-08 · CAD-10
                    │
NUC-05 ──┬─ NUC-06 ─┼─ PER-01 ───────────────────────┐
         │          ├─ REV-02 (PER-01 antes, se der)  ┤
         │          ├─ CLA-02 · CLA-03 · CLA-04       │
         │          ├─ CAD-09 (depois PER-01 e REV-02)│
         │          └─ EXP-01 ──┬─────────────────────┤
         ├─ LEI-02 ─────────────┤                     ▼
         ├─ LEI-03 ─────────────┤                ENV-06 (merge)
         └─ HAR-07 (start) ◄────┘ (merge; também CLA-02, CLA-03 e PER-01)
Independentes: ENV-05, FIX-01, IA-07
```

**Nós:** só as fundações. NUC-05 → NUC-06 é uma corrente do Caio (o único trecho sem folga, seção 11); a NUC-07 não espera nenhuma ficha. HAR-07 e ENV-06 esperam várias no merge, mas não travam nenhuma ficha.

### 8.3 Arquivos de cada ficha

| Ficha | Arquivos de código e de teste que edita (além dos testes e docs próprios) |
|---|---|
| NUC-05 | `migrations/versions/0010_*.py`; `pyproject.toml`, `uv.lock`; `parsing/{service,pdf_text}.py`, `parsing/{inter_pdf,santander_pdf}.py` (só a recusa); `uploads/service.py` (só a troca para `read_statement`); `questions/models.py`, `export/models.py`, `classification/models.py`, `registry/models.py` (CHECK de `conta_regra_cliente`) (ORM); `tools/pdf_sintetico.py`; `tools/demo.py` (`MSG_PDF_RECUSADO` passa a ser o `PDF_UNKNOWN`: o smoke do `hx demo` envia um PDF pela API); **R16:** `tests/core/test_core_demo_schema.py` (c1/c7), `tests/uploads/test_uploads_public_link.py:96`, `tests/uploads/test_uploads_receive.py:208` |
| NUC-06 | `classification/service.py`, `classification/layers/*.py`, `classification/contracts.py`; `registry/{contracts,service}.py` (`RuleKind`, contexto, contas de sócio: funções novas **no fim**); `registry/rule_accounts.py` (`--socio`); `questions/{contracts,service}.py` (leituras e `create_questions` neutra); `export/{contracts,service}.py` (leitura); `access/service.py::member_names` (fim); `uploads/service.py::{statement_period,month_period}` (fim); `api/statement_flow.py` (contexto, ordem, `_SOURCES`); `ARCHITECTURE.md` §6; `docs/modulos/{questions,export}.md`; `questions/{cancel,reapply}.py` (stubs, reexportados pelo `questions/service.py`); `classification/service.py` (`TRANSFER_PREFIXES`, reexporta `normalize_pattern`); `ClassifyResponse` `[planejar: arquivo]`; **R16:** `tests/classification/test_classification_boundaries.py` (`rglob`), `tests/api/test_api_demo_flow.py:338` |
| NUC-07 | `api/{public_question,question,rule_account,export,situation,client_admin}_routes.py` (novos); `api/app.py`; `api/public_routes.py` (só expor `live_scope`); `docs/api/openapi.json`; `web/src/api/schema.d.ts`; `web/src/router.tsx`; `pages/accountant/ClientDetails.tsx` (composição por seções); seções vazias `pages/accountant/client/{ClientHeader,LinkSection,RuleAccountsSection,PartnersSection,BankAccountsSection}.tsx`, `pages/client/ClientQuestions.tsx`, `pages/accountant/ExportPage.tsx`, `pages/accountant/SituationColumn.tsx`, `pages/accountant/review/ClientAnswerNote.tsx`; um JSON de copy por página nova; uma seção por ficha no `docs/design/microcopy.md` |
| ENV-05 | `uploads/{service,contracts}.py` (bloco do período); `api/public_routes.py` (`warnings` na resposta); `docs/api/openapi.json` e `web/src/api/schema.d.ts` (regerados); **R16:** `tests/uploads/test_uploads_public_link.py:193`, `tests/uploads/test_uploads_receive.py:192` |
| FIX-01 | `registry/service.py` e `tests/registry/test_registry_reads_for_modules.py` (cherry-pick `c16e44c` e `2a10ae6`); `docker-compose.yml` |
| WEB-06 | `pages/client/ClientUpload.tsx`, `components/UploadForm.tsx` (`accept`), `components/UploadResult.tsx` (avisos), `copy/client.json` (sua parte); `pages/accountant/client/LinkSection.tsx`, `components/.../InvitationPanel.tsx`, `web/.env.example`; **R16:** `web/tests/web04_cliente.test.tsx:98` |
| IA-07 | `ai/preservation_lists.yaml` |
| LEI-02 | `parsing/inter_pdf.py`, `tools/pdf_sintetico_inter.py` |
| LEI-03 | `parsing/santander_pdf.py`, `tools/pdf_sintetico_santander.py` |
| PER-01 | `questions/{service,repository}.py` (inclui o teto); `api/public_question_routes.py` (corpo); `api/statement_flow.py` (filtro da reclassificação e chamada com `reviewed_ids`); `classification/service.py::set_client_suggestion` (função nova no fim) |
| REV-02 | `review/{service,contracts}.py`; `questions/cancel.py`; `api/question_routes.py` (corpo do cancelar); `api/review_routes.py` (`ReviewItemResponse` ganha `client_answer` e `open_question_id`); `docs/api/openapi.json` e `web/src/api/schema.d.ts` (regerados); `pages/accountant/review/ClientAnswerNote.tsx`; `components/ReviewBoard.tsx` (monta a `ClientAnswerNote` em cada linha); `components/SourceBadge.tsx` ("Parecida" e "Cliente"); filtro de origem na `ReviewPage` [planejar: arquivo exato]; `pages/client/ClientQuestions.tsx`; `copy/client.json` e `copy/accountant.json` (suas seções) |
| CLA-03 | `classification/layers/ai.py`, `ai/provider.py` |
| CLA-02 | `classification/layers/similar.py`, `classification/similarity.py` |
| EXP-01 | `export/{service,repository,spreadsheet}.py`; `layouts/dominio.yaml`; `api/export_routes.py` (corpo); `registry/service.py::set_bank_ledger_account` (fim do arquivo) |
| CLA-04 | `classification/layers/{partner,own_transfer,operation}.py`, `classification/rules.py` (maquininha) |
| WEB-08 | `pages/accountant/ExportPage.tsx`; `pages/accountant/ReviewPage.tsx` (botão "Exportar o mês") |
| HAR-07 | `tools/demo.py` (`_ORIGENS`, `hx demo pdf`, `hx demo setup`), `docs/demo/roteiro_final.md`; **R16**, só se mudar o PDF da recusa: `tests/harness/test_demo_tools.py:334` |
| CAD-09 | `api/rule_account_routes.py` (corpo); `pages/accountant/client/RuleAccountsSection.tsx`; `questions/reapply.py` |
| CAD-10 | `pages/accountant/client/{PartnersSection,BankAccountsSection,ClientHeader}.tsx`; `api/client_admin_routes.py`; `registry/{service,repository}.py` (fim) |
| ENV-06 | `api/situation_routes.py`; `review/service.py::review_progress`; `access/service.py::months_with_link`; `pages/accountant/SituationColumn.tsx`; `pages/PortfolioPage.tsx` (lista do contador) e `components/OfficeClients.tsx` (tabela do chefe), que montam a coluna |

**Conflitos esperados e ordem:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| FIX-01 × NUC-06 | `registry/service.py` | Sáb | FIX-01 até H_PR + 5 h; NUC-06 depois |
| NUC-05 × ENV-05 | `uploads/service.py` | Sáb | Quem mergear depois faz rebase (uma linha de import contra o bloco do período) |
| ENV-05 × NUC-07 | `api/public_routes.py` (trechos diferentes) | Sáb | Quem mergear depois faz o rebase (sem `depende_de`) |
| NUC-05 × ENV-05 | `tests/uploads/test_uploads_public_link.py` (`:96` e `:193`) | Sáb | Trechos diferentes; o git junta |
| NUC-06 × PER-01 | `api/statement_flow.py`, `classification/service.py` | Sáb → dom | NUC-06 → PER-01 |
| PER-01 × REV-02 × CAD-09 | `questions/` | Dom → seg | Arquivos separados: PER-01 em `service.py`/`repository.py`, REV-02 em `cancel.py`, CAD-09 em `reapply.py` (stubs da NUC-06) |
| WEB-06 × REV-02 | `copy/client.json` | Sáb → dom | Seções próprias (R20); WEB-06 → REV-02 |
| NUC-06 × HAR-07 | `statement_flow._SOURCES` × `tools/demo._ORIGENS` | Sáb / seg | Arquivos diferentes; a HAR-07 atualiza `_ORIGENS` |
| NUC-07 × WEB-06 | `ClientUpload.tsx`, `LinkSection.tsx` | Sáb → dom | NUC-07 → WEB-06 |
| EXP-01 × CAD-10 | `registry/service.py` | Dom/seg | Funções no fim; EXP-01 → CAD-10 |
| REV-02 × ENV-06 | `review/service.py` | Dom → seg | REV-02 → ENV-06 |
| Todas as telas | `microcopy.md`, copy, gerados | Todos | Seção própria (R20), separada da vizinha por ao menos uma linha fixa (o git acusa conflito em trechos vizinhos); gerados regerados, nunca resolvidos à mão |

---

## 9. Fichas em detalhe

Formato: cabeçalho, objetivo, passo a passo, regras, critérios (descrição | entrada → saída), prova e o que o `/planejar` confirma.

---

### 9.1 NUC-05 — Fundação: leitura de PDF, dependências e migração

- **Módulo:** core (exceção de fundação, como DB-05). **Requisitos:** BD-02, RF-SEG-02, RF-LEI-03. **Depende de:** —. **Esforço:** 6–8 h. **Dono:** caio-nascime. **Janela:** sábado H_PR → Corte A (seção 10).
- **Objetivo:** tudo que os leitores e as tabelas novas precisam, para LEI-02, LEI-03 e EXP-01 começarem.

**Passo a passo:**
1. **Dependências** (regra 12 no `plan.md`): `pdfplumber` (MIT; `pypdfium2` traz o pdfium, Apache/BSD; `PyMuPDF` descartado por ser AGPL) e `openpyxl` (MIT). Grupo principal; `uv lock`. Instalação limpa em Python 3.14, só *wheels* (provado pela auditoria); a imagem `runtime` ganha cerca de 20 MB `[planejar: medir]`.
2. **Migração `0010`** e ORM (seção 5), incluindo `classification/models.py` e o estado `resolvida`. O `plan.md` registra que o rascunho A6 da primeira auditoria não cobre `pergunta_movimentacao` nem `resolvida`.
3. **`parsing/pdf_text.py::extract_lines(data)`:** `pdfplumber.open(io.BytesIO(data))`, `page.extract_text() or ""` dividido por `\n`. Captura `pdfplumber.utils.exceptions.PdfminerException` e erro de senha → `UnreadableStatementError(PDF_UNKNOWN)`; todas as páginas com texto vazio → `PDF_NO_TEXT`. Nada do conteúdo em log.
4. **`parsing/service.py::read_statement(data)`:** `ofx._is_pdf(data)` → identifica o banco pelo texto (Inter: `Instituição: Banco Inter` e `Saldo do dia:`; Santander: `EXTRATO CONSOLIDADO INTELIGENTE` e `Extrato_PJ_A4_Inteligente`) e chama o leitor; nenhum → `PDF_UNKNOWN`. Não é PDF → `read_ofx`. `uploads/service.py` passa a chamar `read_statement`. Os dois leitores começam recusando com `PDF_UNKNOWN`. O `read_ofx` **mantém** o `MSG_PDF` (fixado por `tests/parsing/test_parsing_ofx.py:24` e `tests/harness/test_demo_tools.py:334`); só o `read_statement` usa `PDF_UNKNOWN`.
5. **Mensagens** (propostas):
   - `PDF_UNKNOWN`: "Não reconhecemos este PDF. Envie o extrato em OFX ou o PDF do extrato mensal do Inter ou do Santander."
   - `PDF_NO_TEXT`: "Este PDF é uma imagem e não dá para ler. Envie o extrato em OFX ou o PDF original baixado do banco."
   - `PDF_INCOMPLETE`: "Não conseguimos ler todas as movimentações deste PDF. Envie o extrato em OFX ou baixe o PDF de novo."
6. **Gerador sintético** `tools/pdf_sintetico.py::write_text_pdf(pages) -> bytes` (código de referência no apêndice A3 da auditoria): PDF 1.4, Helvetica com **`/Encoding /WinAnsiEncoding`**, texto em cp1252, posições `(x, y)`; documentar que linhas precisam de **ao menos 8 pt** de distância (com 3 pt o `pdfplumber` intercala o texto, provado).
7. **R16:** no commit de testes, atualizar os testes da seção 3 que fixam `HEAD="0009"` e "Ainda não lemos PDF…".

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | A `0010` sobe, isola e desce | Banco zerado → `alembic heads` = `0010`; `pergunta`, `pergunta_movimentacao` e `exportacao` com `relforcerowsecurity`; `conta_regra_cliente` aceita `maquininha`; `sugestao` aceita `cliente`; ESC-2 não vê linhas do ESC-1; `downgrade -1` em banco sem linhas novas → `0009` sem as tabelas |
| c2 | Restrições novas | Duas linhas vivas da mesma movimentação em `pergunta_movimentacao` → `UniqueViolation`; `pergunta` respondida sem `resposta` → `CheckViolation`; `receita` numa pergunta de `saida` → `CheckViolation`; `exportacao` com `linhas` 0 ou `sha256` de 63 caracteres → `CheckViolation`; `pergunta` `cancelada` sem `cancelada_por` → `CheckViolation`; `resolvida` sem `cancelada_por` → aceita |
| c3 | Dependências | `import pdfplumber, openpyxl` no contêiner `api`; `uv lock --locked` sem mudança |
| c4 | OFX continua igual pelo despachante | `read_statement(<EMP-1-01.ofx>)` = `read_ofx(...)`; `tests/parsing` e `tests/uploads` verdes, com as duas asserções de mensagem de PDF atualizadas para `PDF_UNKNOWN` (R16) |
| c5 | Recusas de PDF | PDF mínimo da HAR-06 → `PDF_UNKNOWN`; PDF com página sem texto → `PDF_NO_TEXT`; `%PDF` corrompido → `PDF_UNKNOWN` (sem `PdfminerException` escapando); PDF com BOM antes de `%PDF` → tratado como PDF |
| c6 | Gerador sintético | Duas páginas com "Período", "ação" e "débito" → `extract_lines` devolve as linhas na ordem e com os acentos certos |
| c7 | DB-05 continua válida | c1 e c7 da DB-05, atualizados (R16), verdes |

**Prova:** `tests/core/test_core_final_schema.py`, `tests/parsing/test_parsing_dispatch.py`.

**Ponto de corte (Corte A):** se a migração atrasar, mergear primeiro passos 1, 3 a 7 (destravam os leitores) e a migração em seguida, com PR só da ficha. **Atenção:** o corte não destrava o `hx`: LEI-02 e LEI-03 exigem a NUC-05 `passing` (c1 e c2 dependem da migração) e não há segundo `start` da mesma ficha. Júlia e Thomaz criam a branch à mão (sem `hx feature start` e sem o nome `feat/LEI-0x-*`) a partir da `developer` com a primeira parte, e rodam o `start` quando a NUC-05 estiver `passing`; a segunda parte vai numa branch criada à mão.

---

### 9.1.1 NUC-06 — Fundação: camadas da classificação e contratos

- **Módulo:** classification (exceção de fundação). **Depende de:** NUC-05. **Esforço:** 7–9 h. **Dono:** caio-nascime. **Janela:** Corte A → domingo 12h (revisado domingo de manhã por Júlia ou Thomaz).
- **Objetivo:** dividir a classificação em camadas sem mudar comportamento e publicar os contratos e leituras que PER-01, REV-02, CLA-02/03/04, CAD-09, EXP-01 e ENV-06 usam no domingo.

**Passo a passo:**
1. **Camadas** (seção 4.2; rascunho do apêndice A7 da auditoria): extrair `keyword`, `history`, `ai`; criar `partner`, `own_transfer`, `similar`, `operation` que devolvem `{}`; orquestração preenche `nenhuma`. **Assinatura pública de `classify_transactions` mantida**, com opcionais neutros.
2. `RuleKind` e `SuggestionSource` ampliados; `PartnerAccounts`; `classification_context` (real); `get_partner_accounts` e `set_partner_account` (reais, analítica do plano atual, `commit` dentro como `set_rule_account`). `classification_context` só devolve em `rule_accounts` os códigos que são analíticos no plano atual: `conta_regra_cliente.conta_codigo` não é remapeado na carga de um plano novo, e o código que sumiu vira "sem conta". `registry/rule_accounts.py` (comando) ganha `--socio entrada|saida`, que chama `set_partner_account`: é o caminho do `hx demo setup` e o plano B se a CAD-09 cair. Valores: `CARD_MACHINE`="maquininha", `OWN_TRANSFER`="transferencia", `INCOME`="receita", `EXPENSE`="despesa", `LOAN`="emprestimo". `get_rule_accounts` **já** filtra pelas analíticas do plano atual (`registry/repository.py::list_rule_accounts`); para a CAD-09 mostrar "a conta <código> saiu do plano", criar `get_configured_rule_codes` (sem filtro).
3. **`statement_flow.classify_statement`:** usa `classification_context` e passa os opcionais; nova ordem: `classify_transactions` → `questions.create_questions(…, reviewed_ids=review.reviewed_transaction_ids)` (neutra, devolve 0) → `questions.reapply_answers(…)` (stub que devolve 0; CAD-09) → `set_classification_state('concluida')`. As etapas são **transações separadas** (cada uma faz `commit`); não há atomicidade entre elas, e a classificação já está gravada quando as perguntas são criadas. Falha em `create_questions` ou `reapply_answers`: `try` próprio, **`await db.rollback()`** (senão a sessão fica "transaction aborted" depois de erro de banco), log só com o tipo do erro, e em seguida `set_classification_state('concluida')` na mesma sessão; o extrato **não** fica `falhou`. `_SOURCES` e a `ClassifyResponse` passam a contar `parecidas` e `cliente` (`counts["cliente"] = reapply_answers(...)`: nenhuma camada produz `cliente`) (R16: `test_api_demo_flow.py:338`).
4. Contratos de `questions` e `export` (seção 6) com as leituras reais (`answers_for`, `count_open`, `last_export`). Em `classification/service.py`: `TRANSFER_PREFIXES` (lista da 9.13) e a reexportação de `normalize_pattern`. Em `questions/`: `open_questions_for` (real) e os stubs `cancel.py::cancel_question` (levanta `NotImplementedError`) e `reapply.py::reapply_answers` (devolve 0), reexportados pelo `service.py`, para a REV-02 e a CAD-09 não editarem o arquivo da PER-01. `last_export` devolve `generated_by_name`: criar `access.service.member_names(db, firm_id, member_ids) -> dict[str, str]` (seta `export → access`). Criar também `uploads.service.statement_period(db, firm_id, client_id, statement_id) -> (competencia_id, mes)` e `month_period(db, firm_id, client_id, mes) -> competencia_id | None`: `create_questions` e `generate_export` precisam do `competencia_id` e nenhuma leitura pública o devolve (`UploadSummary` não o tem).
5. **R16:** `test_classification_boundaries.py` passa a usar `rglob`, para a regra de imports valer em `layers/`; `test_api_demo_flow.py:338` passa a esperar as 6 origens.
6. `ARCHITECTURE.md` §6 com as setas (R17) e `docs/modulos/{questions,export}.md`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Comportamento idêntico | `pytest tests/classification tests/api tests/review -q` verde; os únicos testes de outra ficha editados são o `rglob` do teste de fronteira e a `ClassifyResponse` de `test_api_demo_flow.py:338` (R16; conferido na revisão) |
| c2 | Camadas novas neutras | Com os opcionais no padrão, `partner`, `own_transfer`, `similar` e `operation` devolvem `{}` |
| c3 | A regra de imports vale nas camadas | Arquivo de teste em `layers/` importando `lastro.access` → o teste de fronteira acusa |
| c4 | Contexto | EMP-1 com transitória `9999`, sócios "SOCIO TESTE 01/02", contas de sócio vazias → `transitory_code` "9999", `partners` com os dois, `partner_accounts` (None, None), `client_name` "CLIENTE SINTETICO 1" |
| c5 | Contas de sócio | `set_partner_account(…, "saida", "4104", …)` → `get_partner_accounts` com `outflow_code` "4104"; `41` (grupo) → `InvalidRuleAccountError` com a mensagem de grupo; sem plano → mensagem de plano ausente |
| c6 | Ordem no `statement_flow` | Com um `create_questions` falso que registra o estado do extrato no momento da chamada → estado `aguardando` (ainda não `concluida`); depois → `concluida`. Com um `create_questions` que levanta `IntegrityError` → extrato `concluida`, sugestões gravadas |
| c7 | Leituras | Pergunta respondida semeada com duas linhas → `answers_for` devolve as duas; `count_open` só abertas do mês; `last_export` a mais recente ou `None`; `open_questions_for` devolve só linhas de pergunta aberta e viva |
| c8 | Regra que saiu do plano | Regra `tarifa` → `4101`; plano novo sem `4101` → `classification_context(...).rule_accounts` sem `tarifa`; a tarifa vira `nenhuma` com `missing_rule_kind` |
| c9 | Prefixos publicados | `from lastro.classification.service import TRANSFER_PREFIXES, normalize_pattern` funciona; a lista tem os prefixos da 9.13 |

**Prova:** `tests/classification/test_classification_layers_base.py`, `tests/registry/test_registry_partner_accounts.py`, `tests/api/test_api_flow_order.py`, `tests/questions/test_questions_reads.py`.

---

### 9.1.2 NUC-07 — Fundação: rotas 501, páginas e copy

- **Módulo:** api (exceção de fundação, inclui web). **Depende de:** — (o conflito com a ENV-05 em `public_routes.py` é em trechos diferentes e se resolve por rebase: quem mergear depois). **Esforço:** 5–6 h. **Dono:** RaissaOliveira19. **Janela:** sábado, quando a Raissa chegar; merge até H_PR + 8 h (teto domingo 09h).
- **Objetivo:** dar às telas de domingo os tipos gerados e os arquivos onde trabalhar, sem conflito.

**Passo a passo:**
1. Roteadores novos da seção 7, com modelos Pydantic de entrada e saída **finais** (os campos da seção 6), respondendo 501 "Ainda não disponível." em RFC 9457; incluídos no `create_app`. Os públicos chamam `live_scope` (nome público para `_live_scope`, R19). Formas fixadas: `GET …/rule-accounts` → `{rules: [{kind, account_code, account_name, missing_code}], partner_accounts: {inflow, outflow}}` (`account_code`/`account_name` nulos sem configuração; `missing_code` é o código configurado que saiu do plano); os três `PUT` → 200 `{account_code, account_name}`; `PATCH /clients/{id}` → o mesmo corpo de `GET /clients/{id}`; `readiness` → `{ready, to_review: int, missing: [str], bank_accounts: [{bank_account_id, nickname, account_code}]}`.
2. `pnpm run gerar:api`; `openapi.json` versionado atualizado (o teste do OpenAPI compara caminhos).
3. Front: rotas no `router.tsx`; `ClientDetails` composta das seções (`ClientHeader`, `LinkSection`, `RuleAccountsSection`, `PartnersSection`, `BankAccountsSection`) mostrando exatamente o que mostra hoje; páginas e componentes vazios da 8.3 com título; um JSON de copy por página nova e uma seção por ficha no `microcopy.md` (R20). A rota da exportação é `/contador/clientes/$clientId/exportacao/$period` (a mesma da WEB-08).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Rotas existem, com os modelos finais | O `openapi.json` regerado tem cada rota e modelo; cada rota nova privada sem sessão → 401; cada rota pública nova com link inválido → 404 "Este link não vale mais…". O teste **não** exige 501 (a ficha dona troca a resposta e o teste continua valendo); o 501 vai como evidência no PR |
| c2 | Rotas públicas novas passam pelo limitador e pela recusa de link | 21 códigos inválidos em `/publico/{code}/questions` → 429 na 21ª; link vencido → 404 "Este link não vale mais…" |
| c3 | `/portfolio/situation` é alcançável | `GET /api/v1/portfolio/situation` com sessão → nem 404, nem 405, nem 422 (501 hoje, 200 depois da ENV-06) |
| c4 | Telas atuais inalteradas | Testes atuais do front verdes; `ClientDetails` mostra o mesmo conteúdo |
| c5 | Páginas novas abrem | As rotas novas renderizam o título; `test_web_foundation` (copy no `microcopy.md`) verde |

**Prova:** `tests/api/test_api_final_stubs.py`, `tests/web/test_web_final_base.py`.

---

### 9.2 ENV-05 — Aviso de período e avisos ao cliente

- **Módulo:** uploads. **Requisitos:** RF-AVI-01, RF-AVI-02, RF-ENV-03 ("parcial", D-S). **Depende de:** —. **Esforço:** 3–4 h. **Dono:** camposs04 (Júlia). **Janela:** sábado H_PR → H_PR + 4 h.

**Regras:**
1. **Período declarado** = `start_date` e `end_date` do arquivo.
2. **Movimentação fora do mês:** continua recusando (`WRONG_PERIOD`); a mensagem passa a dizer o período exato: "Este extrato tem movimentações de 12/2026, mas o envio é para 11/2026. Exporte de 01/11/2026 a 30/11/2026." (descartada a alternativa de ignorar as linhas de fora: o PDF não tem FITID e elas sumiriam sem rastro).
3. **Cobertura incompleta:** período declarado começa depois do dia 1 ou termina antes do último dia → aceita com o aviso "O extrato vai de 05/11/2026 a 30/11/2026. Se houve movimentação de 01/11 a 04/11, envie também esse período." Sem período declarado, não avisa.
4. Os avisos vão em `ReceivedStatement.warnings` e em `StatementResponse.warnings` (campo novo, R16 da resposta pública).
5. **R16:** atualizar `tests/uploads/test_uploads_public_link.py:193` e `tests/uploads/test_uploads_receive.py:192`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Mês inteiro, sem aviso novo | `EMP-1-01.ofx` em 10/2026 → recebido, sem aviso de cobertura |
| c2 | Início depois do dia 1 | `DTSTART` 20261005 → aviso "O extrato vai de 05/10/2026 a 31/10/2026. Se houve movimentação de 01/10 a 04/10, envie também esse período." |
| c3 | Fim antes do último dia | `DTEND` 20261020 → aviso "… de 01/10/2026 a 20/10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período." |
| c4 | Fora do mês, recusa com o período certo | Linha de 01/11 num envio de 10/2026 → `wrong_period`, "… Exporte de 01/10/2026 a 31/10/2026." |
| c5 | O cliente recebe os avisos | `POST /publico/{code}/statements` com o OFX de c2 → 201 com `warnings` contendo o aviso; OFX sem `BANKID` → `warnings` com o aviso de banco ausente que já existe |

**Prova:** `tests/uploads/test_uploads_period_warning.py`.

---

### 9.3 FIX-01 — Correções herdadas

- **Módulo:** registry. **Depende de:** —. **Esforço:** 3–5 h (o item 3 é obrigatório sem o PR #150). **Dono:** jvsauma (João). **Janela:** sábado (itens 1 e 2 mergeados até H_PR + 5 h; o item 3 pode ir num segundo PR da mesma ficha depois, `[planejar: o hx aceita? senão a ficha inteira mergeia depois da NUC-06]`).

**Itens (diagnóstico confirmado pela auditoria):**
1. **Correção perdida da CLA-01:** cherry-pick de `2a10ae6` (teste) e `c16e44c` (código) da branch `origin/feat/CLA-01-…`: as leituras `list_ledger_accounts`, `partner_names`, `lock_client` e `get_rule_accounts` tratam `TypeError` e `AttributeError` de entrada inválida.
2. **Variáveis do compose:** `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS` e `LASTRO_ENVIO_MB` no `environment` do serviço `api` (o `.env.example` já tem as três ✔).
3. **Testes instáveis da WEB-05** (`test_web05_classificar_de_novo`, `test_web05_erros_em_portugues`, que falham dentro do `hx verify` e passam isolados): **obrigatório** (o PR #150 ficou para depois da entrega). Investigar a causa (provável disputa entre execuções do Vitest no mesmo `hx verify`) e corrigir sem copiar o #150 inteiro.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Leituras resistem a entrada inválida | O teste de `2a10ae6`, sem edição, verde |
| c2 | Variáveis chegam ao contêiner | `.env` com `LASTRO_ENVIO_MB=1` → no contêiner `api`, `Settings().upload_max_mb` = 1 (`core/config.py:52`) |
| c3 | WEB-05 estável no mesmo processo | `pytest tests/web -q` verde, com os dois testes da WEB-05 no mesmo processo, como no `hx verify` |

**Prova:** `tests/registry/test_registry_reads_for_modules.py`, `tests/harness/test_compose_env.py`. **Evidência no PR (não é critério, R21):** as 20 execuções seguidas dos dois testes da WEB-05. A instabilidade é intermitente (uma execução completa passou na segunda auditoria): uma execução não prova nada.

---

### 9.4 WEB-06 — Página do cliente responsiva e link público (junta a ACE-07)

- **Módulo:** web. **Requisitos:** RF-ENV-01, RF-ENV-02, RF-AVI-01, RF-AVI-02. **Depende de:** NUC-07. **Esforço:** 4–7 h. **Dono:** jvsauma. **Janela:** sábado à noite → domingo 14h. **Prioridade:** must.
- **Objetivo:** o cliente abre o link no celular, pela internet, envia OFX ou PDF e vê os avisos; o lugar das perguntas já está montado.

**Parte A · Página do cliente.** Tirar o `PhoneShell` da `ClientUpload` (só ela o usa ✔; o componente pode ser removido); layout fluido de 320 a 1280 px, coluna única, área de toque ≥ 44 px, sem rolagem horizontal em 320 px; `UploadForm` com `accept=".ofx,.pdf"` e ajuda "Envie o extrato em OFX ou o PDF do extrato mensal do banco."; `UploadResult` mostra os `warnings`; montar a `ClientQuestions` (vazia; a REV-02 preenche) abaixo do resultado. **R16:** `web04_cliente.test.tsx:98`.

**Parte B · Link e convite com endereço público.** `VITE_PUBLIC_APP_URL` configurada → `${url sem barra final}/enviar/${code}` no link do cliente (`LinkSection.tsx`) e o mesmo prefixo no link do convite (`InvitationPanel.tsx`, D29); sem a variável, `window.location.origin` (como hoje ✔). Documentar o túnel para a apresentação `[definir: cloudflared ou ngrok]`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Sem moldura | Nenhum elemento do `PhoneShell` |
| c2 | Aceita OFX e PDF | `accept` com `.ofx` e `.pdf`; ajuda visível |
| c3 | Mostra os avisos | API falsa 201 com um aviso → sucesso e aviso, na ordem |
| c4 | Monta as perguntas | A `ClientQuestions` está na página depois do envio e ao abrir o link |
| c5 | Link sem configuração, nada muda | Sem `VITE_PUBLIC_APP_URL` → link `http://localhost:5173/enviar/abc…` |
| c6 | Link com configuração | `https://exemplo.trycloudflare.com/` → `https://exemplo.trycloudflare.com/enviar/abc…`; o convite usa o mesmo prefixo |
| c7 | Variável documentada | `web/.env.example` com `VITE_PUBLIC_APP_URL=` vazio |

**Prova:** `tests/web/test_web_client_responsive.py` (c1 a c4), `tests/web/test_web_public_link_url.py` (c5 a c7). **Evidência manual no `plan.md` (não é critério, R21):** capturas em 320, 390 e 1280 px no Chrome, sem rolagem horizontal.

---

### 9.5 IA-07 — Vocabulário real na anonimização

- **Módulo:** ai. **Requisitos:** RF-SEG-03, RF-CLA-05. **Depende de:** —. **Esforço:** 2–3 h. **Dono:** guin409 (Guilherme), domingo à noite ou segunda de manhã; passa a arthurlleite se houver confirmação até sábado 18h (decidido em 05/12). O Caio não pega.
- **Problema medido** (nível `estrito`): `TARIFA MENSALIDADE PACOTE SERVICOS` → `TARIFA PESSOA_006 PACOTE SERVICOS`; `APLICACAO CONTAMAX` → `APLICACAO PESSOA_005`; `PAGAMENTO DARF EM CANAIS …` → `… PESSOA_007 …`; `Compra no débito: "LOJA EXEMPLO SP"` → `Compra PESSOA_003 débito: EMPRESA_001`.

**Passo a passo:**
1. **Em `operacao`**, só as que faltam: `MENSALIDADE`, `AVULSA`, `CANAIS`, `CONTAMAX`, `DEP`, `DINHEIRO`, `ATM`, `AG`, `CONTAS`, `DIF`, `OUTROS`, `BANCOS`, `DEVOLVIDO`, `CDB`, `FEDERAIS` `[planejar: conferir de novo contra a lista]`. Não repetir as 15 que já existem (`APLICACAO`, `AUTOMATICO`, `CARTAO`, `COMPRA`, `DEBITO`, `ENVIADO`, `ENVIO`, `FATURA`, `INTERNET`, `NACIONAL`, `RECEBIDA`, `RECEBIDO`, `RESGATE`, `SIMPLES`, `TRIBUTOS`).
2. **Em `conector`:** `"NO"` (**entre aspas**: sem aspas o PyYAML lê o booleano `False`, e a lista fica com `FALSE`; provado), `NA`, `EM` (como `DE`, `DA`, `DO`): "Compra no débito" fica legível e o nome não se parte (provado com as aspas).
3. **Fora da lista:** `CAIXA`, `VALOR`, `TITULAR` (são sobrenomes; na lista, partem nomes). O `P/` separado por espaço vira o token `P/` e fica como está (o `_EDGE_PUNCTUATION` não tira a barra) ✔; colado (`P/CONTA`), vira nome, troca conhecida aceita. Se o c1 mostrar `P/` trocado, acrescentar `P/` a `operacao`.
4. Cada palavra de `operacao` com `fonte` e `revisado`; o `conector` é lista simples (`preservation_lists.yaml:844`), sem esses campos.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Descrições bancárias legíveis | As quatro do problema, mais `TARIFA AVULSA ENVIO PIX`, `RESGATE CONTAMAX AUTOMATICO`, `DEP DINHEIRO ATM`, `TRANSF VALOR P/ CONTA DIF TITULAR` → nenhuma palavra da operação vira `PESSOA_` ou `EMPRESA_` (exceto `VALOR`, `CAIXA`, `TITULAR`, aceitas como troca conhecida) |
| c2 | Nomes inteiros | `TED RECEBIDA MARCOS NO TESTE` → um só pseudônimo para "MARCOS NO TESTE"; `PIX RECEBIDO JOAO CAIXA FICTICIO` → um só pseudônimo |
| c3 | Protegidos continuam | `PIX RECEBIDO MARIA EXEMPLO DA SILVA` → `PIX RECEBIDO PESSOA_001`; `Pix enviado: "Cp :60701190-JOAO EXEMPLO"` → sem nome e sem número |
| c4 | Testes da IA verdes | `pytest tests/ai -q` verde ("sem edição" do `test_anonimizar.py` é conferido na revisão, regra 3) |
| c5 | O YAML lê os conectores certos | `load_preservation_lists().connectors` contém `NO`, `NA` e `EM` e não contém `FALSE` |

**Prova:** `tests/ai/test_ai_preservation_real_banks.py` (script de simulação: apêndice A2 da auditoria).

---

### 9.7 LEI-02 — Ler o PDF do Inter

- **Módulo:** parsing. **Requisitos:** RF-LEI-03 (D-H), RF-LEI-04. **Depende de:** NUC-05. **Esforço:** 6–8 h. **Dono:** marrathomaz (Thomaz). **Janela:** Corte A → domingo 15h.
- **Especificação:** `leitores_pdf.md`, seções 4.2, 8, 9 e 12.

**Passo a passo:**
1. `tools/pdf_sintetico_inter.py` (com `write_text_pdf`): cabeçalho (`Solicitado em`, nome fictício, `CPF/CNPJ`, `Instituição: Banco Inter`, `Agência: 0001-9`, `Conta`, `Período`), "Saldo total", linhas de dia e de movimento em **3 páginas**, dia que continua na página seguinte, rodapé "Fale com a gente", linhas a 8 pt ou mais; e o OFX equivalente. Determinístico. O período é parâmetro; o par usado na demo declara o mês inteiro (01/11 a 30/11), no PDF e no OFX.
2. `parsing/inter_pdf.py::read_inter_pdf`: período → `start_date`/`end_date`; "Saldo total" → `closing_balance_cents`; linha de dia → data corrente; linha de movimento (`<Tipo>: "<texto>"  -R$ <valor>  R$ <saldo>`, numa linha só, provado) → transação com descrição de espaços colapsados, `external_id` None; ignora cabeçalho e rodapé; dinheiro por texto.
3. **Integridade (D-I):** saldo anterior + valor = saldo da linha (o anterior da primeira é derivado dela); última = "Saldo total"; linha com `R$` não reconhecida → `PDF_INCOMPLETE`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lê o sintético | 3 páginas → `bank_code` 077, período, saldo final e N linhas iguais ao gabarito |
| c2 | PDF = OFX | As linhas do PDF e do OFX equivalente, comparadas como **lista ordenada por (data, valor, descrição)**, são iguais |
| c3 | Dia que atravessa a página | A primeira linha da página 2 recebe a data do último dia da página 1 |
| c4 | Integridade | Valor trocado, linha removida ou "Saldo total" diferente → `PDF_INCOMPLETE` |
| c5 | Saldo negativo no meio do dia | Aceito |
| c6 | Ponta a ponta | Conta 077 do EMP-1, PDF de 10/2026 pelo link → 201 com N movimentações |
| c7 | Sem conteúdo em log | Erro → log com tipo e contagem |

**Prova:** `tests/parsing/test_parsing_inter_pdf.py`. **Validação manual:** o dono roda `extract_lines` e o leitor nos PDFs reais (dois meses), na máquina dele; registra no PR só a contagem e "igual ao OFX".

---

### 9.8 LEI-03 — Ler o PDF do Santander (Extrato Consolidado Inteligente PJ)

- **Módulo:** parsing. **Requisitos:** RF-LEI-03 (D-H), RF-LEI-04. **Depende de:** NUC-05. **Esforço:** 10–14 h. **Dono:** camposs04 (Júlia). **Janela:** Corte A → domingo 18h (Corte B; ela não está domingo de manhã).
- **Especificação:** `leitores_pdf.md`, seções 6 a 9 e 12.

**Passo a passo:**
1. `tools/pdf_sintetico_santander.py`: 7 páginas no padrão (propaganda; Resumo e início; movimentação; `SALDO EM` final e textos; informações), cabeçalho por página com o modelo e `Pagina: n/7`; data só na primeira linha do dia; dia que atravessa a página; complemento na linha de baixo (nome, número de 11 dígitos, competência de tarifa, tipo de tributo); débito com `-` no fim; "Nº Documento" com `-` e com número; saldo do dia na última linha do dia; uma página com espaçamento de 14 pt (as outras com 8 a 10 pt). Gabarito com linhas e totais. O mês é parâmetro; o sintético da demo declara 11/2026 inteiro.
2. `parsing/santander_pdf.py::read_santander_pdf`: confere o modelo; lê o Resumo (saldo inicial, totais, saldo final, mês e ano); lê do primeiro `SALDO EM dd/mm` até o seguinte e para (ignora Investimentos); linha com valor = movimentação; linha sem valor logo abaixo = complemento; sinal pelo `-` **depois** do valor; **o `-` isolado entre a descrição e o valor é o "Nº Documento" vazio e é ignorado** (provado: `01/10 PIX RECEBIDO - 200,00`); o `-` colado ao fim do nome também é tirado; primeiro valor = movimento, segundo = saldo do dia (ignorado); descrição = `<TIPO> <complemento>` com um espaço; data = dd/mm + ano do cabeçalho; mês diferente → `PDF_UNKNOWN`; `start_date` e `end_date` = primeiro e último dia do mês do cabeçalho (assim o período declarado cobre o mês).
3. **Integridade:** créditos e débitos lidos = totais do Resumo; saldo inicial + créditos − débitos = saldo final; linha com valor não reconhecida → `PDF_INCOMPLETE`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lê o sintético | Linhas, créditos e débitos = gabarito; 033; período do mês; saldo final do Resumo |
| c2 | Data herdada na virada de página | Primeira linha da página 3 recebe a última data da página 2 |
| c3 | Complemento | `PIX RECEBIDO` + `NOME FICTICIO` → `PIX RECEBIDO NOME FICTICIO`; `PAGAMENTO DARF EM CANAIS` + `INTERNET SIMPLES NACIONAL` → uma movimentação |
| c4 | Sinal e documento | `1.700,00-` → −170000; `200,00` → 20000; `- 200,00` com documento vazio → +20000; página de 14 pt lê igual |
| c5 | Integridade | Total adulterado ou linha removida → `PDF_INCOMPLETE` |
| c6 | Outros modelos | Sintético `Extrato_PF_A4_Inteligente` → `PDF_UNKNOWN`; formato do comprovante do Internet Banking → `PDF_UNKNOWN` |
| c7 | Investimentos fora | Tabela de investimentos depois do `SALDO EM` final → ignorada |
| c8 | Ponta a ponta | Conta 033 criada no teste, PDF pelo link → 201 |

**Prova:** `tests/parsing/test_parsing_santander_pdf.py`. **Validação manual:** PDF real de outubro → 124 linhas e totais impressos; só os números no PR.

---

### 9.9 PER-01 — Perguntas ao cliente (back)

- **Módulos:** questions, api. **Requisitos:** RF-PER-01, RF-PER-02 (restrito, D-J), RF-PER-03, RF-PER-04 ("não sei" mantém a linha pendente, 4.3), RF-PER-06, RF-AVI-02, RF-SEG-01. **Depende de:** NUC-06, NUC-07. **Esforço:** 12–15 h. **Dono:** caio-nascime. **Janela:** domingo 12h → 24h. **Prioridade:** must.

**Passo a passo:**
1. **`create_questions(…, reviewed_ids)`:** pega as linhas do extrato com sugestão atual `nenhuma`, sem revisão (`reviewed_ids`), sem linha viva em `pergunta_movimentacao` **e sem linha em pergunta `cancelada`** (o cancelamento do contador não volta no "Classificar de novo"); agrupa por (competência, padrão, sinal) (seção 4.3); se já existe pergunta **aberta** do mesmo grupo na competência (outro extrato), acrescenta as linhas a ela; senão cria. Padrão sem nome ou vazio → uma pergunta por linha (4.3), e essa pergunta **nunca** recebe linhas depois (nem de outro extrato). **Antes de agrupar**, tira das perguntas abertas as linhas que deixaram de ser `nenhuma` (`viva = false`); pergunta aberta sem linha viva passa a `resolvida` (4.3, item 5). **Teto (D22):** no máximo 30 grupos abertos por competência, os de maior soma absoluta primeiro; o resto fica sem pergunta, com sugestão `nenhuma`, contado no log; essas linhas são "a revisar" para a exportação (9.15).
2. **`statement_flow`** (8.3): (a) as linhas com sugestão atual `cliente` **ou** com pergunta respondida ficam fora de `to_classify` (vale também para o "Classificar de novo", que usa a mesma função); (b) passa `reviewed_ids` a `create_questions`.
3. **`list_public_questions(db, scope, reviewed_ids)`:** só perguntas **abertas** da competência e do cliente do link (R18); linhas já revisadas pelo contador não aparecem, e pergunta sem linha restante não aparece (a rota passa `review.reviewed_transaction_ids`, R17); `status` 'classificando' enquanto algum extrato da competência estiver `aguardando`; cada pergunta com descrição, total, linhas (data, valor, **descrição da linha**, conta; RF-PER-03) e as opções do sinal. Nunca código de conta.
4. **`answer_question(scope, question_id, kind, …, is_reviewed)`:**
   - Pergunta fora do escopo do link → 404 igual ao de inexistente.
   - Pergunta não aberta → 409 "Esta pergunta já foi respondida. Obrigado!"
   - Opção que não vale para o sinal → 422 "Escolha uma das opções da lista."
   - Grava a resposta, `respondida_em` e `link_id`.
   - Resolve a conta (seção 4.3; contas por `registry.service`) e chama `classification.service.set_client_suggestion` (import direto, R17) para as linhas do grupo ainda não revisadas (`is_reviewed`). Devolve quantas linhas mudaram.
5. **Cancelar** é da REV-02 (o contador cancela na tela da revisão).
6. **`set_client_suggestion`** em `classification/service.py` (função nova no fim).
7. Rotas (corpo dos stubs da NUC-07). Logs só com contagens.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O que sobrou vira pergunta agrupada | EMP-1-01, IA falsa "não sei", **sem contas de receita, maquininha e sócio configuradas** → N perguntas abertas, N = número de pares (padrão, sinal) distintos entre as linhas `nenhuma` (calculado no teste a partir do gabarito); `PIX RECEBIDO CONTRAPARTE 90` e `… 59` no mesmo grupo |
| c2 | Reclassificar não duplica | `POST …/classify` → continuam N |
| c3 | O cliente vê só as abertas, com as opções do sinal | `GET /publico/{code}/questions` → `status` 'pronto', N itens; crédito com "Venda ou recebimento de cliente", débito com "Pagamento de fornecedor…"; "Não sei" nos dois; sem código de conta no corpo; uma pergunta `cancelada` pelo contador, semeada direto no banco, não aparece |
| c4 | Enquanto classifica | Extrato `aguardando` → 'classificando' |
| c5 | Resposta com conta | Regra `receita` → `3101`; responder `receita` num grupo de 3 créditos → 200 `{updated: 3}`; as 3 com sugestão `3101`/`cliente`/média |
| c6 | Resposta sem conta | Sem regra `despesa`; responder `despesa` → `{updated: 0}`; `answers_for` devolve a resposta das linhas; as linhas continuam `nenhuma` (Pendentes, REV-02) |
| c7 | Sócio pela direção | Conta de saída do sócio `4104`; `socio` num grupo de débito → `4104` |
| c8 | Recusas | Opção de saída num crédito → 422; pergunta de outro cliente ou de outra competência → 404 igual ao de inexistente; já respondida → 409; link vencido → 404 do link |
| c9 | Linha revisada fica de fora | Grupo de 2 linhas, uma já aceita pelo contador → `{updated: 1}` |
| c10 | Reclassificar preserva a resposta | Depois de c5, `POST …/classify` com IA falsa que sugere `4101` → as 3 continuam `3101`/`cliente`; a linha de c6 (respondida, sem conta) não vai à IA |
| c11 | Linha resolvida sai da pergunta | Pergunta aberta de 2 linhas; `POST …/classify` com IA falsa que agora sugere `3101` → as 2 linhas `ia`; a pergunta fica `resolvida` e some de `GET /publico/{code}/questions` |
| c12 | Padrão sem nome | Duas linhas `TED ENVIADA CPF … CNPJ … AG … CC …` de contrapartes diferentes → duas perguntas |
| c13 | Descrição por linha | `GET …/questions` traz a descrição de cada linha do grupo |
| c14 | Teto | 35 grupos possíveis → 30 perguntas, os de maior soma absoluta; as 5 de fora continuam `nenhuma` e sem pergunta |

**Prova:** `tests/questions/test_questions_flow.py`.

---

### 9.11 REV-02 — Perguntas nas telas: o cliente responde, o contador vê e cancela (junta a WEB-07 e o cancelar)

- **Módulos:** review, web, questions (`cancel.py`), api (`question_routes.py`). **Requisitos:** RF-REV-01, RF-PER-01, RF-PER-03, RF-PER-04, RF-PER-06, RF-AVI-02. **Depende de:** NUC-06, NUC-07. **Esforço:** 10–15 h. **Dono:** RaissaOliveira19. **Janela:** domingo 08h → segunda 08h. **Merge:** assim que passar; de preferência depois da PER-01 (não é regra do `hx`: a ficha é `passing` sem ela). **Prioridade:** must.
- **Objetivo:** o momento central da demo. O cliente responde as perguntas no celular; o contador vê a resposta na revisão, junto da linha, e pode cancelar uma pergunta que não faz sentido.
- **Ordem de trabalho:** Parte B primeiro (só front, contra a API falsa no formato da NUC-07), depois a Parte A e a C, com dados semeados direto nas tabelas: **nenhum critério precisa da PER-01** (a sugestão `cliente` é inserida no banco; `set_client_suggestion` é da PER-01). O fluxo completo (cliente responde → contador vê) é provado no ensaio e no cenário integrado.

**Parte A · Revisão.**

Grupos (atualiza a REV-01):
- **Confirmadas pelo cliente:** sem revisão do contador **e** com sugestão atual `cliente` (resposta com conta).
- **Prontas:** tem conta, não está acima, e a última revisão não é "pendente".
- **Pendentes:** o resto, **inclusive** as linhas com resposta sem conta ou "Não sei", que mostram a nota da resposta (RF-PER-04).
- Depois da revisão do contador, a linha segue a regra da REV-01. Aceitar uma linha com sugestão `cliente` ensina o histórico (`aceite`).

Passo a passo: `ReviewItem.client_answer` por `questions.answers_for` e `ReviewItem.open_question_id` por `questions.open_questions_for` (seta `review → questions`, R17); `_group` atualizado; `ClientAnswerNote` mostra "O cliente disse: Venda ou recebimento de cliente (05/12, 14:32)" em qualquer grupo (em Pendentes, por exemplo, "O cliente disse: Não sei"); linha com pergunta aberta mostra "Pergunta enviada ao cliente" e o botão "Cancelar pergunta"; filtro de origem ganha "Cliente"; `SourceBadge` ganha "Parecida" (`parecidas`) e "Cliente" (`cliente`), com a copy na seção da REV-02.

**Parte B · Perguntas na página do cliente** (`ClientQuestions.tsx`, montada pela WEB-06):
1. Ao abrir o link e depois de cada envio aceito, `GET /publico/{code}/questions`.
2. 'classificando' → "Estamos lendo seu extrato. As perguntas aparecem aqui em instantes." e nova consulta a cada 3 s por até 60 s; depois, "Volte a este link mais tarde para ver se há perguntas."
3. Cada pergunta: descrição, total, as linhas (data, valor com `formatMoney`, descrição da linha, conta) e as opções como botões de largura total. Ao tocar, envia; com 200, mostra "Respondido. Obrigado!" no lugar das opções (até recarregar; ao reabrir, a pergunta não aparece mais, RF-PER-06).
4. 409 → texto da API e a pergunta encerrada; 422 → texto; rede → "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo."; sem perguntas → "Nenhuma pergunta por enquanto. Obrigado!"
5. Responsiva (limites da WEB-06).

**Parte C · Cancelar** (`questions/cancel.py::cancel_question`, stub da NUC-06; corpo de `POST /clients/{id}/questions/{question_id}/cancel`): só pergunta aberta; linhas com `viva = false`; `situacao` `cancelada` com `cancelada_por` e `cancelada_em`; some do cliente. Pergunta não aberta → 409 "Esta pergunta não está mais aberta."; P-09.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Resposta com conta | Linha `3101`/`cliente` → `client_confirmed`, `client_answer.kind` 'receita' |
| c2 | Resposta sem conta fica pendente | Resposta `despesa` sem conta → `pending`, conta nula, `client_answer.kind` 'despesa'; "Não sei" → `pending`, `client_answer.kind` 'nao_sei' |
| c3 | Sai do grupo depois da revisão | Trocar a linha de c2 para `4102` → `ready`, `trocada` |
| c4 | Aceitar em lote | Linhas do grupo com conta → aceitas; linha sem conta no lote → 422 (regra da REV-01) |
| c5 | Testes da REV-01 | Verdes sem edição (sem respostas, os grupos não mudam) |
| c6 | Tela da revisão | Item com `client_answer` → "O cliente disse: Venda ou recebimento de cliente"; origem `parecidas` → selo "Parecida"; `cliente` → selo "Cliente" |
| c7 | Cliente vê o grupo e as opções | API falsa com um grupo de 2 créditos e um débito → "R$ 1.500,00" e "R$ 300,00" no grupo, com a descrição de cada linha; 5 opções em cada pergunta |
| c8 | Cliente responde | Tocar "Venda ou recebimento de cliente" → `POST …/answer` com `{kind: "receita"}`; "Respondido. Obrigado!" |
| c9 | Consulta enquanto classifica | 'classificando' e depois 'pronto' com 1 pergunta → aparece sem recarregar (relógio falso) |
| c10 | Erros e vazio na página do cliente | 409 → texto da API; lista vazia → "Nenhuma pergunta por enquanto. Obrigado!" |
| c11 | Cancelar pela API | Pergunta aberta semeada no banco → `POST …/questions/{id}/cancel` → 204; `situacao` = `cancelada`, `cancelada_por` e `cancelada_em` preenchidos; `viva` = false nas linhas; `questions.open_questions_for` não devolve mais a linha; `ReviewItem.open_question_id` nulo; de novo → 409; `contador_b` → 404; `chefe_1` não atribuído → 403 |
| c12 | Cancelar pela tela | Linha com `open_question_id` → "Pergunta enviada ao cliente" e "Cancelar pergunta"; clicar → `POST …/cancel`; o quadro recarrega |

**Prova:** `tests/review/test_review_client_answers.py` (c1 a c5), `tests/web/test_web_review_client_answer.py` (c6, c12), `tests/web/test_web_client_questions.py` (c7 a c10), `tests/questions/test_questions_cancel.py` (c11).

---

### 9.12 CLA-03 — Transitória de verdade

- **Módulos:** classification (`layers/ai.py`), ai (`provider.py`). **Requisitos:** RF-CLA-06. **Depende de:** NUC-06. **Esforço:** 2–4 h. **Dono:** jvsauma. **Janela:** domingo 12h → segunda 06h.

**Passo a passo:** a camada `ai` tira `ctx.transitory_code` das candidatas enviadas; resposta igual ao código da transitória → `None`; quando o cliente **não** tem transitória configurada, a camada `ai` tira das candidatas as contas cujo nome normalizado contém "TRANSITORI" (reserva). `ai/provider.py` **não muda**: o filtro de resposta continua. **Sem aviso no quadro da revisão** (o aviso de transitória ausente fica na prontidão da EXP-01; o teste da REV-01 exige `notices == []`).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | A IA não recebe a transitória configurada | Transitória `9999` "Valores a classificar" → a IA falsa recebe as contas sem `9999` |
| c2 | Resposta com a transitória vira "não sei" | IA falsa responde `9999` → `nenhuma` |
| c3 | Reserva pelo nome | Sem `conta_transitoria_id` e conta "CONTA TRANSITORIA" → não enviada |
| c4 | Testes atuais | `tests/classification`, `tests/review` e `tests/ai` verdes sem edição |

**Prova:** `tests/classification/test_classification_transitory.py`.

---

### 9.13 CLA-02 — Parecidas

- **Módulo:** classification. **Requisitos:** RF-CLA-04. **Depende de:** NUC-06. **Esforço:** 5–8 h. **Dono:** guin409 (Guilherme). **Janela:** domingo 12h → segunda 06h.

**Regra (D15 da demo, ajustada pelas duas auditorias):**
1. Trigramas no estilo `pg_trgm` (palavra com dois espaços antes e um depois), índice de Jaccard, entre o padrão da linha e os padrões das regras de histórico ativas do cliente; sugere com semelhança ≥ 0,6 e um único melhor; origem `parecidas`, média.
2. **Prefixos de transferência a contraparte** (`classification.service.TRANSFER_PREFIXES`, publicada pela NUC-06 e usada também no agrupamento das perguntas; não é a lista da IA): `PIX RECEBIDO`, `PIX RECEBIDA`, `PIX ENVIADO`, `PIX ENVIADO DEVOLVIDO`, `PIX TRANSF`, `TED RECEBIDA`, `TED ENVIADA`, `DOC RECEBIDO`, `DOC ENVIADO`, `TRANSFERENCIA RECEBIDA`, `TRANSFERENCIA ENVIADA`, `TRANSF RECEBIDA`, `TRANSF ENVIADA`, `COMPRA NO DEBITO` `[planejar: completar com os tipos do leitores_pdf.md]`. **Quando o padrão da linha começa por um desses prefixos, a camada não sugere:** o resto é o nome da contraparte, e nomes diferentes passam de 0,6. Parecidas só valem para padrão **sem** prefixo, comparado inteiro.
3. Medido em 05/12 (as duas auditorias): `PAGTO ALUGUEL` × `PAGTO ALUGUEL SALA` = 0,74; `CONTA ENERGIA` × `CONTA ENERGIA ELETRICA` = 0,64 (padrão inteiro, sem prefixo: sugere). Comparando só o resto depois do prefixo (regra da v1.1), erravam: `JOAO EXEMPLO` × `JOSE EXEMPLO` = 0,62 (no Inter, com o `CP` do `Cp :…-NOME`, 0,68); `JOAO PEDRO SILVA` × `JOAO PEDRO SILVEIRA` = 0,68; com prefixo fora da lista, `TRANSF RECEBIDA MARIA SILVA` × `… MARIO SILVA` = 0,87. O que se perde: `MARIA SOUZA` × `MARIA SOUSA` (0,60); o histórico pega na segunda vez. Nas fixtures, nenhum par de padrões passa de 0,6.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Parecida antes da IA | Regra `PAGTO ALUGUEL` → `4102`; `PAGTO ALUGUEL SALA` → `4102`, `parecidas`, média; a IA falsa não recebe |
| c2 | Com prefixo, não sugere | Regra `PIX RECEBIDO CLIENTE` → `1103`; `PIX RECEBIDO CONTRAPARTE` → segue |
| c3 | Empate | Duas regras empatadas com contas diferentes → segue |
| c4 | Nomes diferentes | Regra `PIX RECEBIDO MARIA EXEMPLO SOUZA` → `3101`; `PIX RECEBIDO JOAO TESTE LIMA` → segue |
| c5 | Depois do histórico | Linha com histórico exato → `historico` |
| c6 | Sobrenome igual não basta | Regra `PIX RECEBIDO ANA LIMA` → `3101`; `PIX RECEBIDO JOAO LIMA` → segue |
| c7 | Prefixos diferentes não se comparam | Regra `PIX ENVIADO MARIA EXEMPLO` → `4104`; `PIX RECEBIDO MARIA EXEMPLO` → segue |
| c8 | Nome parecido no Inter | Regra `PIX ENVIADO CP JOAO EXEMPLO` → `4104`; `PIX ENVIADO CP JOSE EXEMPLO` → segue |
| c9 | Prefixo novo da lista | Regra `TRANSF RECEBIDA MARIA SILVA` → `3101`; `TRANSF RECEBIDA MARIO SILVA` → segue |

**Prova:** `tests/classification/test_classification_similar.py` (cálculo de referência: apêndice A1 da auditoria).

---

### 9.14 CAD-09 — Contas das regras e dos sócios, e a resposta reaplicada (junta o "reaplicar" da PER-02)

- **Módulos:** api, web. **Requisitos:** RF-CLA-02a, RF-CLA-02c, RF-CLA-10, RF-MAQ-01, RF-PER-05 (mapeamento do tipo respondido configurável pelo contador). **Depende de:** NUC-06, NUC-07, PER-01, REV-02. **Esforço:** 6–9 h (os serviços de conta já existem: `set_rule_account` ✔ e `set_partner_account` da NUC-06). **Dono:** guin409. **Janela:** segunda, até 18h (merge até 20h). **Prioridade:** should.
- **Objetivo:** o contador configura, pela tela, a conta de cada tipo de regra e de cada direção do sócio; com isso, as respostas do cliente que estavam sem conta passam a virar sugestão.
- **Escopo:** corpo das rotas da seção 7 com P-09 e as mensagens de `InvalidRuleAccountError` ✔; `RuleAccountsSection` com uma linha por tipo (nomes simples: "Tarifas bancárias", "Impostos (DARF, DAS, GPS, FGTS)", "IOF", "Aplicações e resgates", "Vendas na maquininha de cartão", "Transferências entre contas da empresa", "Vendas e recebimentos de clientes", "Despesas gerais (resposta do cliente)", "Empréstimos e financiamentos", "Entrada de dinheiro do sócio", "Retirada do sócio"), seletor só de analíticas, "Não indicada" quando vazio; regra cujo código saiu do plano atual → "Não indicada (a conta <código> saiu do plano)" `[planejar]`; sem plano → aviso e seletores desabilitados.
- **Reaplicar** (`questions/reapply.py::reapply_answers`, stub da NUC-06, que já a chama no `statement_flow` depois da `create_questions`): para cada linha de pergunta respondida, sem revisão e sem sugestão `cliente`, se o tipo respondido agora tem conta analítica do plano atual → `set_client_suggestion`. "Não sei" nunca é reaplicado. Ao salvar uma conta, a tela diz: "Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão."

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Ler | EMP-1 com tarifa `4101` → 9 tipos, tarifa com `4101` e nome; sócios nulos |
| c2 | Gravar regra | `PUT …/rule-accounts/maquininha` `{1104}` → 200; `get_rule_accounts` com `maquininha` |
| c3 | Gravar sócio | `PUT …/partner-accounts/saida` `{4104}` → 200 |
| c4 | Só analítica | `41` → 422 de grupo; `7777` → 422 de conta ausente |
| c5 | P-09 | `contador_b` → 404; `chefe_1` não atribuído → 403; sem sessão → 401 |
| c6 | Tela | 11 linhas; escolher "1104" na maquininha → `PUT`; sem plano → aviso |
| c7 | Reaplicar | Resposta `despesa` sem conta; o contador configura `despesa` → `4102`; `POST …/classify` → as linhas com `4102`/`cliente`, em "Confirmadas pelo cliente" |
| c8 | "Não sei" não reaplica | Resposta `nao_sei` → continua `nenhuma` depois do `classify` |
| c9 | Revisada fica de fora | Linha aceita pelo contador antes da configuração → não muda |

**Prova:** `tests/registry/test_registry_rule_routes.py` (c1 a c5), `tests/web/test_web_rule_accounts.py` (c6), `tests/questions/test_questions_reapply.py` (c7 a c9).

---

### 9.15 EXP-01 — Exportação: planilha do Domínio

- **Módulos:** export, api, registry (`set_bank_ledger_account`). **Requisitos:** RF-EXP-01 a 03; RF-EXP-04 (conta do banco e transitória por cliente). RF-EXP-05 é `could` e RF-EXP-06 é `won't` (fora). O "número do documento" e o "fornecedor" do RF-EXP-01 não estão no layout inicial: dependem da contadora (D-05). **Depende de:** NUC-05, NUC-06, NUC-07. **Esforço:** 10–14 h. **Dono:** marrathomaz (Thomaz). **Janela:** domingo 12h → segunda 06h.

**Layout (I-11):** `layouts/dominio.yaml` com as colunas, a ordem, o formato de cada uma e a regra do código de conta; `export/spreadsheet.py` lê o arquivo e não tem coluna fixa no código. Conteúdo inicial (Central de Atendimento Domínio, código 4707; a contadora confirma na EXP-02):

| Coluna | Conteúdo |
|---|---|
| Data | `DD/MM/AAAA` |
| Cód. Conta Débito | partidas abaixo; texto (preserva zeros) |
| Cód. Conta Crédito | partidas abaixo; texto |
| Valor | número com `number_format "0.00"`, de `Decimal(abs(cents)) / 100` (sem `float` no nosso código; provado) |
| Cód. Histórico | vazio `[definir com a contadora]` |
| Complemento Histórico | descrição como está, até 200 caracteres `[definir]`, inclusive nomes, CPF/CNPJ, agência e conta de terceiros (o contador já tem o extrato; o RF-EXP-01 pede o fornecedor) `[confirmar com a contadora: 8ª pergunta]`; **pendentes começam com `PENDENTE - `** (RF-EXP-02) |
| Inicia Lote | `1` em todas `[confirmar]` |

**Partidas:** cada conta bancária precisa de `conta_contabil_id` (gravada por `PUT …/ledger-account`; a carga de um plano novo a remapeia ou anula ✔). Saída: débito = conta da movimentação, crédito = banco. Entrada: débito = banco, crédito = conta da movimentação. Conta da movimentação = **conta efetiva de `review.get_board`** (aceita ou trocada); pendente → transitória. Código (D23): reduzido quando houver, senão a classificação.

**Prontidão:** "A revisar" (D24) = linha **sem nenhuma revisão do contador**, inclusive as "Confirmadas pelo cliente" e as que ficaram sem pergunta (teto da PER-01). Mensagens: "Faltam N movimentações para revisar em MM/AAAA."; "Indique a conta transitória deste cliente."; "Indique a conta contábil da conta bancária <apelido>." (também quando o remapeamento a anulou); "Nenhum extrato recebido em MM/AAAA."; "A conta <código> não está mais no plano. Revise a movimentação de <data> (<valor>)."; **débito igual ao crédito** (a movimentação classificada na própria conta do banco) → "A movimentação de <data> (<valor>) está na conta do próprio banco. Troque a conta."

**Gravação:** `generate_export` grava o arquivo, **`sha256`** (I-10), linhas, linhas na transitória, **total de entradas e de saídas** (RF-EXP-03; iguais à soma dos créditos e dos débitos dos extratos do mês), quem e quando. Nome `lancamentos_AAAA-MM.xlsx`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Mês pronto gera a planilha | EMP-1-01 revisado (26 com conta, 4 pendentes), banco `1101`, transitória `9999` → 201; 30 linhas na ordem do `dominio.yaml`; tarifa de −R$ 25,00: **débito = reduzido de `4101`**, crédito = reduzido de `1101`, 25,00; as 4 pendentes na transitória (reduzido de `9999`) com `PENDENTE - ` |
| c2 | Entrada inverte | `PIX RECEBIDO CLIENTE` +R$ 1.500,00 trocada para `1103` → débito = reduzido de `1101`, crédito = reduzido de `1103` |
| c3 | Código reduzido | Reduzido `0000045` para `4101` → a célula tem `0000045` (texto) |
| c4 | Faltas | 3 a revisar → 409 com a mensagem; sem transitória → falta; banco sem conta → falta; linha na conta do banco → falta |
| c5 | Totais e hash | `ExportSummary.inflow_cents` e `outflow_cents` = soma dos créditos e dos débitos do extrato; `sha256` = hash do conteúdo baixado |
| c6 | Valor sem float | O XML da planilha tem `<v>486.26</v>` para −48626 (o teste lê o XML, não o `openpyxl`) |
| c7 | Layout fora do código | Trocar a ordem de duas colunas no `dominio.yaml` de teste → a planilha segue a nova ordem |
| c8 | Baixar | `GET …/file` → `lancamentos_2026-10.xlsx`, mesmo conteúdo |
| c9 | P-09 e isolamento | `contador_b` → 404; `chefe_1` → 403; ESC-2 não vê |
| c10 | Conta do banco | `PUT …/ledger-account` `{1101}` → 200; grupo → 422; fora do plano → 422 |

**Prova:** `tests/export/test_export_spreadsheet.py`. **Registrar em `SECURITY.md`:** a planilha leva a descrição com nomes, CPF/CNPJ, agência e conta de contraparte (necessário ao lançamento, a confirmar com a contadora).

---

### 9.16 CLA-04 — Sócio, transferência, maquininha e regra por operação

- **Módulo:** classification. **Requisitos:** RF-CLA-02c, RF-MAQ-01, RF-CLA-02a, RF-CLA-02b (restrito, D-R). **Depende de:** NUC-06. **Esforço:** 9–14 h. **Dono:** camposs04 (Júlia). **Janela:** domingo 18h → segunda 18h (merge até 20h). **Prioridade:** should.

**Regras** (descrição original, só no servidor; cada camada só age com a conta configurada, por isso os testes atuais não mudam):
1. **Maquininha (palavra-chave, entrada):** palavras inteiras `CIELO`, `STONE`, `GETNET`, `REDE`, `PAGBANK`, `PAGSEGURO`, `MERCADOPAGO` / `MERCADO PAGO`, `SUMUP`, `SAFRAPAY` (RF-MAQ-01). **Sem** `VENDA CARTAO` e `ANTECIPACAO` (casariam `VENDA CARTAO LOTE nn` das fixtures e quebrariam o teste da CLA-01). Precedência: IOF → imposto → maquininha → aplicação → tarifa `[planejar]`. Sem conta → `missing_rule_kind` `maquininha`.
2. **Sócio:** o nome normalizado de um sócio ativo aparece na descrição normalizada **por palavras inteiras**; o **prefixo truncado** (Santander corta em 25 caracteres) só vale quando o trecho **termina no fim da descrição** e tem ao menos duas palavras completas. Entrada → conta de entrada; saída → conta de saída; sem a conta da direção → segue. (Nas fixtures, os sócios "SOCIO TESTE 01/02" ficam iguais depois da normalização; como as contas são por direção e não por sócio, o resultado não muda.)
3. **Transferência própria (por texto, D-R):** `TRANSFERENCIA ENTRE CONTAS`, ou o nome do próprio cliente como contraparte. `TRANSF VALOR P/ CONTA DIF TITULAR` não é própria. Conta: regra `transferencia`.
4. **Regra por operação:** `PIX RECEBIDO`, `PIX RECEBIDA`, `TED RECEBIDA` em entrada, não sócio nem transferência → regra `receita`, média; depois do histórico e das parecidas.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Maquininha | Regra `1104`; `PIX RECEBIDO CIELO` +R$ 300,00 → `1104`, `regra`, alta; como saída → não; `VENDA CARTAO LOTE 46` → não é maquininha; teste da CLA-01 com 13 marcadas continua com 13 |
| c2 | Sócio com truncamento no fim | Sócio "SOCIO TESTE DA SILVA OLIVEIRA"; `2301`/`4104`; `PIX RECEBIDO SOCIO TESTE DA SILVA OLIV` (fim da descrição) → `2301`; `PIX ENVIADO SOCIO TESTE DA SILVA OLIVEIRA` → `4104` |
| c3 | Nome parecido não é sócio | Sócio "ANA TESTE"; `PIX RECEBIDO ANA TESTEMUNHA LTDA` → não |
| c4 | Transferência própria | Cliente "CLIENTE SINTETICO 1"; regra `1199`; `Pix enviado: "Cp :00000000-CLIENTE SINTETICO 1"` → `1199`; `TRANSFERENCIA ENTRE CONTAS` → `1199`; `TRANSF VALOR P/ CONTA DIF TITULAR` → não |
| c5 | PIX de terceiro | Regra `receita` `3101`; `PIX RECEBIDO NOME FICTICIO` +R$ 200,00 → `3101`, `regra`, média; não vai à IA |
| c6 | Histórico ganha | Histórico do mesmo padrão → `1103`, `historico` |
| c7 | Sem conta, segue | Sem `receita` → vai à IA |
| c8 | Ordem | Uma linha de cada caso → origem de cada camada (seção 4.2) |
| c9 | Testes atuais | `tests/classification`, `tests/review`, `tests/api` verdes sem edição |

**Prova:** `tests/classification/test_classification_partner_transfer_machine.py`.

---

### 9.17 WEB-08 — Tela de exportação

- **Módulo:** web. **Requisitos:** RF-EXP-01 a 03, RF-AVI-02. **Depende de:** NUC-07. **Esforço:** 4–6 h. **Dono:** RaissaOliveira19. **Janela:** segunda 08–14h.
- **Acesso:** o cabeçalho da revisão (`ReviewPage.tsx`) ganha o botão "Exportar o mês", que leva à tela; sem ele ninguém chega a ela.
- **Tela** (`/contador/clientes/$clientId/exportacao/$period`): faltas com atalho; conta contábil de cada banco (seletor de analíticas e "Salvar"); "Gerar planilha do mês" (desabilitado com faltas) → resumo **com linhas, linhas na transitória, total de entradas e total de saídas** (RF-EXP-03) e "Baixar"; exportações anteriores.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Faltas | 2 faltas → as mensagens; botão desabilitado |
| c2 | Conta do banco | Escolher "1101" → `PUT …/ledger-account` |
| c3 | Gerar e baixar | Pronto → "30 lançamentos, 4 na transitória · Entradas R$ … · Saídas R$ …" e "Baixar" |
| c4 | Erros | 409 → faltas; rede → mensagem padrão |

**Prova:** `tests/web/test_web_export.py`.

---

### 9.18 HAR-07 — Material da demo final

- **Módulo:** harness. **Requisitos:** BD-07. **Depende de** (hx): NUC-05; **no merge:** LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01 (as que tiverem sido cortadas ficam de fora). **Esforço:** 5–7 h. **Dono:** marrathomaz. **Janela:** segunda 08–14h (6 h, cabe nas 5–7 h; o ensaio 1 é às 14h).
- **Pode começar no domingo** (decidido em 05/12): com o PR da EXP-01 já aberto, adiantar o que não depende de ninguém: a conta 033 no `hx demo setup`, o `_ORIGENS`, o esqueleto do `docs/demo/roteiro_final.md` e o `hx demo pdf` com o PDF da recusa. O `hx feature start HAR-07` só exige a NUC-05 `passing`; valem o plano aprovado e o commit de testes antes do código.

**Passo a passo:**
1. **Conta 033 fora do sorteio:** criada só pelo `hx demo setup` (nunca em `tools/fixtures_sinteticas.py`, que muda os números de EMP-2 e EMP-9 se ganhar uma conta).
2. `hx demo pdf` (já existe, da HAR-06, e grava o PDF da recusa; **manter esse arquivo** e acrescentar): PDFs sintéticos do Inter (conta 077 do EMP-1) e do Santander (conta 033) de 11/2026, e um PDF de outro banco para a recusa. **Os PDFs e OFX sintéticos da demo declaram o mês inteiro** (01/11 a 30/11): sem isso a ENV-06 mostraria "extrato parcial"; conteúdo cobre cada camada (tarifa, DARF, aplicação, maquininha, sócio, transferência própria, PIX de terceiro, um histórico do mês anterior, uma parecida, perguntas). Os geradores gravam também o **gabarito** dos PDFs de 11/2026 (os dois bancos num arquivo, com `data`, `valor_centavos`, `descricao` igual à que o leitor produz e `conta_correta`): o `hx demo score` atual só compara com o gabarito do OFX de 10/2026 e ignora o resto. O roteiro usa `hx demo score --gabarito <arquivo> --competencia 11/2026`.
3. `hx demo setup`: regras novas, contas de sócio (comando `--socio`, NUC-06), transitória, conta contábil dos bancos; **inclusive `despesa` e `receita` no EMP-1** (D28) (decidido em 05/12). Para existirem histórico e parecidas, o setup também **envia o OFX de 10/2026, classifica e aceita** (ou troca) as linhas que ensinam o histórico: sem revisão do mês anterior essas duas origens nunca aparecem. A conta de regra é **por cliente** (`conta_regra_cliente`, único por `cliente_id` e `tipo`), não por conta bancária: vale para as três contas do EMP-1. Com `despesa`, a pergunta de débito respondida vira "Confirmadas pelo cliente" com ou sem a CLA-04. Com `receita`, o PIX de terceiro sai pela regra por operação (CLA-04); sem a CLA-04, as perguntas de crédito aparecem e, respondidas, viram "Confirmadas pelo cliente". O placar do gabarito do OFX de 10/2026 deixa de ser a referência da demo (vale o gabarito dos PDFs de 11/2026, passo 2).
4. `hx demo score` conta `parecidas` e `cliente`: acrescentar as duas a `_ORIGENS` em `tools/demo.py:67` (lista própria do harness, não é o `_SOURCES` do `statement_flow`).
5. `docs/demo/roteiro_final.md` com os números **gerados pelo `hx demo score`**, nunca escritos à mão. O roteiro mostra uma pergunta de débito respondida com "Pagamento de fornecedor ou despesa da empresa" aparecendo em "Confirmadas pelo cliente". Depois do merge da CLA-04 (segunda à tarde), o integrador regenera o roteiro (commit só de docs); se a CLA-04 for cortada, o roteiro diz "sem sócio, transferência e maquininha". O roteiro é montado pelas camadas e fichas presentes: sem ENV-06, pula os passos 1 e 9 da banca; sem CAD-09 e CAD-10, não mostra a tela de regras e sócios.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Ambiente completo | Banco zerado → EMP-1 com 3 contas, plano, regras, contas de sócio, transitória, conta contábil; segunda execução → "O ambiente já está pronto. Nada foi alterado." |
| c2 | Fixtures intactas | `hx fixtures build` → mesmos números de EMP-1, EMP-2 e EMP-9 de antes |
| c3 | PDFs determinísticos e limpos | Duas vezes → idênticos; o período declarado cobre o mês (01/11 a 30/11); `hx check-clean` → 0 |
| c4 | Cada camada presente aparece | Fluxo com os PDFs da demo, IA falsa e as regras `despesa` e `receita` que o setup configura no EMP-1 → cada origem das camadas já mergeadas aparece ao menos uma vez no `hx demo score` (o teste descobre as camadas presentes; não compara com números escritos); com a PER-01 presente, uma pergunta de débito respondida com `despesa` faz aparecer a origem `cliente` |
| c5 | A recusa continua | O `hx demo pdf` ainda grava o PDF da recusa da HAR-06; `tests/harness/test_demo_tools.py:334` verde |

**Prova:** `tests/harness/test_demo_final.py`.

---

### 9.19 ENV-06 — Situação do mês na carteira

- **Módulos:** api, review, access, web. **Requisitos:** RF-ENV-03 (com "parcial", D-S). **Depende de** (hx): NUC-06, NUC-07, EXP-01; **no merge:** PER-01, REV-02. **Esforço:** 6–8 h. **Dono:** marrathomaz. **Janela:** segunda 14–18h (merge até 20h).

**Etapas** (a primeira que valer, de cima para baixo):

| Etapa | Condição | Texto |
|---|---|---|
| `exportado` | há exportação do mês | "Exportado em 07/12, 10:15" |
| `pronto_para_exportar` | prontidão sem faltas | "Pronto para exportar" |
| `em_revisao` | extrato recebido e classificado | "Em revisão: 26 de 30" (+ "· 3 perguntas abertas"; + "· extrato parcial" se houve aviso de cobertura) |
| `classificando` | extrato `aguardando` | "Lendo o extrato…" |
| `aguardando_extrato` | link do mês gerado, extrato não recebido em todas as contas | "Aguardando extrato (1 de 2 contas)" |
| `sem_link` | sem link do mês | "Link do mês não gerado" |

**Precedência:** quando há extrato recebido e falta extrato de alguma conta, o texto de `em_revisao` e `classificando` ganha "· 1 de 2 contas" (a etapa `aguardando_extrato` só vale sem nenhum extrato). Extrato `falhou` cai em `em_revisao` com "· classificação não terminou". "Parcial" é calculado pelo `inicio`/`fim` gravado: arquivo sem período declarado grava a primeira e a última data e aparece como parcial mesmo sem aviso no envio (aceito nesta onda).

**Regras:** `GET /portfolio/situation`; recorte de `registry.list_clients` (chefe: escritório; contador: carteira) ✔; link do mês por `access.service.months_with_link` (nova); N+1 aceito no MVP (dezenas de clientes) `[planejar: medir com 20 clientes]`; mês padrão = anterior ao atual. O aviso de cobertura precisa ser lembrado: `[planejar: guardar a marca "parcial" no extrato exigiria coluna; alternativa sem migração: recalcular pelo `inicio`/`fim` do `extrato` contra o mês]`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Etapas | Seis clientes, um por etapa → as seis etapas e textos |
| c2 | Recorte | `contador_a` → só os dele; `contador_x` → nenhum do ESC-1 |
| c3 | Parcial | Extrato com `inicio` 05/10 em 10/2026 → "· extrato parcial"; extrato que declara o mês inteiro (01/10 a 31/10) → **sem** "· extrato parcial" |
| c4 | Tela | Coluna "Situação de 11/2026" na carteira |

**Prova:** `tests/api/test_api_month_situation.py`, `tests/web/test_web_situation_column.py`.

---

### 9.20 CAD-10 — Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar (junta a CAD-11)

- **Módulos:** web (ficha), registry, api. **Requisitos:** RF-CLA-02c, RF-EXP-04. **Depende de:** NUC-07. **Esforço:** 7–11 h. **Dono:** jvsauma. **Janela:** segunda, até 18h (merge até 20h). **Prioridade:** should.
- **Objetivo:** o contador mantém o cadastro do cliente pela tela, sem `/docs`: sócios (que alimentam a camada de sócio), contas bancárias (que recebem a conta contábil da exportação), nome e inativação.

**Parte A · Sócios e contas bancárias.** `PartnersSection` e `BankAccountsSection` com as rotas existentes ✔ (`GET/POST …/partners`, `GET/POST/PATCH …/bank-accounts`); P-09 (D25: o chefe não cadastra em cliente que não é dele).

**Parte B · Editar e inativar** (antes CAD-11). `PATCH /clients/{id}` (nome); `POST /clients/{id}/deactivate` (chefe; `cliente.ativo = false` ✔; some de `list_clients` ✔; links já são recusados para inativo ✔, só testar); máscara do CNPJ com `formatCnpj` ✔ no `ClientHeader`. Funções novas no **fim** de `registry/service.py` (a EXP-01 também acrescenta no fim; quem mergear depois faz o rebase).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Sócios | Lista; adicionar → `POST`; vazio → mensagem da API |
| c2 | Contas | Banco por código com nome e apelido; meses; `PATCH` do apelido; troca de banco → `BANK_CHANGE_MESSAGE` |
| c3 | Erros | 409 de apelido → texto; 403 → texto |
| c4 | Editar o nome | `{name: "NOVO NOME"}` → 200; vazio → 422 |
| c5 | Inativar | Chefe → 204; some da carteira; link → 404; contador → 403 |
| c6 | Máscara do CNPJ | `11222333000100` → `11.222.333/0001-00` no `ClientHeader` |

**Prova:** `tests/web/test_web_partners_bank_accounts.py` (c1 a c3), `tests/registry/test_registry_client_admin.py` (c4, c5), `tests/web/test_web_client_header.py` (c6).

---

### 9.21 EXP-02 — Layout final do Domínio (reserva R1: só com a resposta da contadora)

- **Módulo:** export. **Depende de:** NUC-05 (hx); EXP-01 no merge. **Esforço:** 4–6 h. **Dono:** caio-nascime (segunda de manhã) ou camposs04 (segunda à tarde). **Janela:** segunda 08h–18h (merge até 20h).
- **Entrada:** arquivo de exemplo da contadora e as respostas das 15 perguntas (1 a 8: as 7 de `onda_final_escopo_v3.md` §5, que não está no repositório, mais a dos identificadores no complemento; 9 a 15: acrescentadas na v1.4; o texto está em `reserva/docs/contexto/EXP-02.md`).
- **Escopo:** **só `layouts/dominio.yaml`** (I-11) e, se for o TXT de lote (registro 6000), um `formato` novo e o gerador de texto; se a resposta 10 for "duas linhas por lançamento", muda o gerador da planilha.
- **Critério principal:** o arquivo gerado para o mês sintético tem a mesma estrutura do exemplo (colunas, tipos, ordem), conferida contra um gabarito sintético montado a partir do exemplo, sem dados reais.
- **Perguntas 9 a 15** (as 1 a 8 seguem como estão):

9. **Transferência entre contas do mesmo cliente:** como é lançada? Débito e crédito entre dois bancos, ou numa conta de transferências?
10. **Uma linha ou duas:** cada lançamento é uma linha com débito e crédito, ou duas linhas (uma de débito e uma de crédito)? (muda o gerador, não só o YAML)
11. **Número do documento e fornecedor:** o RF-EXP-01 pede os dois; existe coluna no layout? O que vai ali quando o extrato não traz?
12. **Conta transitória:** vocês já usam uma por cliente? Qual o costume (ativo ou passivo, nome e código)?
13. **Competência:** a data do lançamento é a do extrato (caixa)? Extrato que atravessa o mês precisa ser dividido?
14. **Opções da pergunta ao cliente:** as contas que usamos para "retirada do sócio", "fornecedor", "funcionário", "imposto" e "venda" estão certas? O que fazem quando o plano do cliente não tem uma delas?
15. **Retorno do erro:** quando o Domínio recusa a importação, que mensagem aparece? (a tela de falha usa o mesmo texto)

**Se ela responder só parte, a prioridade é 7, 10 e 1:** essas mudam código; as demais mudam só o YAML ou texto de tela.

---

### 9.23 IA-08 — Lotes e `max_tokens` (reserva R2, could)

- **Módulo:** ai. **Esforço:** 2–3 h. **Sem dono fixo.**
- Lotes de até D26 linhas na ordem; falha isolada vira "não sei" só no lote; cache por lote; `max_tokens` proporcional `[medir; a IA-05 decidiu não usar]`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Ordem | 60 linhas, lote 25 → 3 chamadas; ordem mantida |
| c2 | Falha isolada | Timeout duas vezes na segunda → linhas 26 a 50 "não sei" |
| c3 | Cache | Repetir → 0 chamadas |

---

### 9.24 Fichas de sobra (could)

- **IA-09 — Candidatas da IA:** até 3 códigos para linhas "não sei" (`sugestao.candidatas`), mostrados ao cliente pelo nome simples da conta `[definir quem escreve]`; escolher vira sugestão `cliente`. Só depois de medir o acerto.
- **ACE-08 — Acesso do contador:** editar nome e usuário; inativar contador (`membro.ativo` ✔); `DELETE …/invitation` depois da senha criada → 409; responsável inativado deixa o cliente "Sem responsável" também no `POST` de atribuição; painel do convite atualiza ao vencer; "voltar" não perde o link; aviso "Senha criada" não reaparece.
- **ENV-07 — Arquivo complementar:** segundo arquivo da mesma conta e mês (exige rever a UNIQUE de `extrato` e o c4 da ENV-01).
- **WEB-09 — Acabamento:** "Tentar de novo" nas listas; texto e teste do `emptyOffice`; foco, Tab, Esc e leitor de tela nos diálogos (no navegador real); contraste e teclado em 390 px e no tema escuro; barra de progresso no envio.

---

## 10. Caminho crítico e calendário

**Caminhos críticos:** NUC-05 → LEI-03 → HAR-07 → ensaio; e NUC-05 → NUC-06 → PER-01 → REV-02 → ENV-06. Os dois começam no Caio no sábado; a NUC-06 é a ficha sem folga (seção 11). Qualquer outro atraso só tira a própria ficha.

**Calendário parametrizado.** `H_PR` = hora de sábado (05/12) em que o PR das fichas é mergeado. Valor: **15h** (decidido em 05/12). Com outro `H_PR`, só mudam esta tabela e as válvulas da seção 11 (os horários entre parênteses). Os marcos de domingo e segunda são fixos.

| Quando | Marco | Se não sair |
|---|---|---|
| **Sáb até H_PR** (15h) | **Pré-requisitos (D-U):** DECISIONS e observações dos requisitos registradas; PR com as fichas e o contexto (inclui `leitores_pdf.md` em `docs/contexto/`) mergeado; `git pull` de todos | Ninguém dá `hx feature start` |
| **Sáb H_PR** (15h) | `start` de NUC-05 (Caio), ENV-05 (Júlia), FIX-01 (João); NUC-07 (Raissa) quando ela chegar | — |
| **Sáb H_PR → Corte A** | Thomaz roda `extract_lines` nos PDFs reais do Inter numa pasta fora do repositório, com `pdfplumber` num ambiente à parte; anota só contagens e a forma das linhas. A Júlia faz o mesmo com o Santander depois da ENV-05 | Os leitores começam sem essa medida |
| **Sáb 18h** | Prazo do Arthur para responder "sim" à IA-07 | A IA-07 é de Guilherme |
| **Sáb H_PR + 4 h** (19h) | ENV-05 mergeada. **#150 fora** (fica para depois da entrega) | — |
| **Sáb H_PR + 5 h** (20h) | FIX-01 itens 1 e 2 mergeados | Vão depois da NUC-06 |
| **Sáb H_PR + 7 h, no máximo 23h** (22h) · **Corte A** | NUC-05 `passing` na `developer` (evidência do `hx feature verify`); `git pull`; `start` de NUC-06 (Caio), LEI-02 (Thomaz), LEI-03 (Júlia) | Dividir a NUC-05 (9.1) |
| **Sáb H_PR + 8 h** (23h; teto dom 09h) | NUC-07 `passing`; `pnpm run gerar:api` → `start` de WEB-06 (João) | Telas de domingo começam com os tipos da branch da NUC-07 |
| **Dom 08h** | REV-02 (Raissa) começa pela tela do cliente, contra a API falsa, numa branch de trabalho **sem** o nome `feat/REV-02-*`; o `hx feature start REV-02` só passa depois do merge da NUC-06 (dependência `passing`) | — |
| **Dom 12h · Corte A2** | NUC-06 revisada de manhã (Júlia ou Thomaz) e mergeada → `start` de PER-01 (Caio), CLA-02 (Guilherme), CLA-03 (João), EXP-01 (Thomaz) | Começam quando ela mergear |
| **Dom 14h** | WEB-06 mergeada (página do cliente e link público) | A REV-02 monta a `ClientQuestions` contra a branch |
| **Dom 15h** | LEI-02 mergeada | A EXP-01 não depende dela e segue |
| **Dom 18h · Corte B** | LEI-03 mergeada; validação manual com os PDFs reais (fora do repositório) → `start` de CLA-04 (Júlia) | Santander não fechou: entrega com Inter e OFX e diz isso |
| **Dom 24h** | PER-01 mergeada | Ver válvulas |
| **Seg 06h · Corte C** | WEB-06, CLA-03, CLA-02, EXP-01 e PER-01 mergeadas; **back congelado para fichas novas** (as `should` de segunda já começaram ou caem) | Cai o que não entrou, na ordem da seção 15.1 |
| **Seg 08h** | REV-02 mergeada (antes, se passar; de preferência depois da PER-01); `start` de HAR-07 (Thomaz), WEB-08 (Raissa), CAD-09 (Guilherme), CAD-10 (João); EXP-02, se a contadora respondeu (08h–18h) | — |
| **Seg 12h** | IA-07 mergeada; o Caio passa a integração à Júlia | A IA-07 entra até o teto de merge das 20h |
| **Seg 14h · Corte D** | HAR-07 e WEB-08 mergeadas; **ensaio 1** em banco zerado, com o roteiro gerado pelo `hx demo score` | Demo montada à mão pelo `/docs` |
| **Seg até 18h** | CLA-04 (Júlia), ENV-06 (Thomaz), CAD-09, CAD-10, EXP-02. Depois do merge da CLA-04, o integrador regenera o roteiro | — |
| **Seg 20h** | **Teto de merge** de ENV-06, CAD-09, CAD-10, CLA-04 e EXP-02 | Fica fora da entrega |
| **Seg 21h** | **Congelamento total**; só correção crítica com PR revisado | — |
| **Seg 21h30** | Ensaio 2 e vídeo (plano C) | — |
| **Seg 23h–23h59** | Só correção crítica, com PR revisado por **duas** pessoas | — |
| **Seg 23h59** (D20) | **Entrega** | — |

---

## 11. Quem faz o quê

WIP = 1 por pessoa. Quem para deixa no PR uma nota de 3 linhas (o que está verde, o que falta, o próximo comando). Ninguém aprova o próprio PR.

**Capacidade estimada** (horas de trabalho efetivo, a partir da enquete): Caio ~26 (sáb 14, dom 14, seg 4, menos ~6 de integração); Júlia ~27 (sáb 12, dom 9, seg 6); Raissa ~22; Thomaz ~29; João ~12; Guilherme ~14 efetivas; Arthur ~3.

| Pessoa | Sequência | Horas de ficha | Com o processo | Folga |
|---|---|---|---|---|
| **caio-nascime** (integrador até seg 12h) | NUC-05 → NUC-06 → PER-01 | 25–32 | 28–36 | **Acima** (~26). A NUC-06 não tem folga; o Caio sai da revisão de sábado de dia |
| **camposs04 (Júlia)** (integradora seg à tarde) | ENV-05 → LEI-03 → CLA-04 → (EXP-02) | 22–32 | 25–36 | Acima no pior caso; CLA-04 é `should` |
| **RaissaOliveira19** | NUC-07 → REV-02 → WEB-08 | 19–27 | 22–31 | Justa (~22); a REV-02 ocupa o domingo inteiro |
| **marrathomaz (Thomaz)** | LEI-02 → EXP-01 → HAR-07 → ENV-06 | 27–37 | 31–43 | **Acima** (~29); a ENV-06 é a primeira dele a cair |
| **jvsauma (João)** | FIX-01 → WEB-06 → CLA-03 → CAD-10 | 16–27 | 20–33 | **Acima** (~12); a CAD-10 é `should` e cai se ele não chegar à segunda com folga (ou passa ao Arthur) |
| **guin409 (Guilherme)** | CLA-02 → IA-07 → CAD-09 | 13–20 | 16–24 | **Acima** (~14 efetivas) com a IA-07; a CAD-09 (`should`) é a primeira a cair para Guilherme |
| **arthurlleite** | IA-07 (só se disser sim até sáb 18h); depois, se sobrar, a CAD-10 | 0–3 | 0–4 | — |

**Revisores por turno:** sáb dia **Júlia e Thomaz** (o Caio só se ninguém puder: ele escreve o caminho crítico); sáb noite Caio; dom manhã Thomaz e Raissa (inclui a NUC-06, até 12h); dom tarde e noite Júlia e Caio; seg manhã Caio e Thomaz; seg tarde Júlia e Thomaz.

**Válvulas:**
- NUC-05 não está `passing` no Corte A (H_PR + 7 h, no máximo sábado 23h) → dividir (9.1); os leitores começam em branch criada à mão.
- NUC-07 não está `passing` em H_PR + 8 h (23h) → as telas geram os tipos da branch dela; teto domingo 09h.
- NUC-06 não está `passing` domingo 12h → PER-01, CLA-02, CLA-03 e EXP-01 começam quando ela mergear; a REV-02 segue na branch de trabalho e só roda o `start` depois. (Começar PER-01, CLA-02 e CLA-03 ao meio-dia de domingo já é o caso normal.)
- PER-01 passou de domingo 24h → a REV-02 não espera: é `passing` sem a PER-01 (Parte A e C com dados semeados, Parte B contra a API falsa) e mergeia assim que passar; a PER-01 tem até o Corte C (segunda 06h). O fluxo completo (cliente responde → contador vê) é provado no ensaio e no cenário integrado, não no critério da ficha.
- LEI-03 passou de domingo 18h → a CLA-04 vai para quem estiver livre na segunda (Guilherme depois da CAD-09) ou cai.
- EXP-01 passou de segunda 06h → a HAR-07 monta a demo sem exportação e a WEB-08 espera; a exportação é mostrada pelo `/docs`. (A gravação da conta contábil do banco é da EXP-01: sem ela o `hx demo setup` pula esse passo e o c1 da HAR-07 não passa.)
- IA-07: o Arthur respondeu "sim" até sábado 18h → é dele; senão é de Guilherme (domingo à noite ou segunda de manhã). O Caio não pega.
- Segunda sem folga → caem, nesta ordem, ENV-06, CAD-10, CAD-09 (fica o comando) e CLA-04 (seção 15.1).
- `should` ou EXP-02 não mergeada até segunda 20h → fica fora da entrega.

---

## 12. Processo para caber no prazo

1. **Pré-requisitos (D-U)** antes de qualquer `start`.
2. **Integrador:** caio-nascime até seg 12h; camposs04 depois. Mantém a `developer` verde, roda `pnpm run gerar:api` depois de cada merge com rota e decide os cortes.
3. **Portão do `hx`:** o `start` exige as dependências `passing` no arquivo **local**. Depois de cada merge de fundação, todos fazem `git pull` na `developer` antes do próximo `start`.
4. **Dependências que o `hx` não vê** (8.1): o revisor confere no PR, antes de aprovar, que as fichas exigidas "no merge" já estão na `developer`.
5. **Plano curto:** `/planejar <ID>` lê `docs/contexto/<ID>.md`, este plano e, nos leitores, o `leitores_pdf.md`. Divergência com o código vira achado.
6. **Testes antes, sempre** (regra 3); **R16** para testes de outra ficha.
7. **Gerados em conflito:** regerar, nunca resolver à mão. `microcopy.md`: cada ficha só na sua seção (R20).
8. **`hx verify`:** ~7–8 min local sem o PR #150 (medido em 05/12: 801 testes em 6 min 41 s, sem o `ruff`); cada ficha de front acrescenta uma execução do Vitest. Prefira o CI e rode local antes do merge. No Windows, num clone. Os testes de front novos seguem o padrão atual (Vitest chamado por pytest, como a WEB-01).
9. **Status em cada corte** no grupo: "verde", "atrasa X h" ou "bloqueado por Y".
10. **Branches antigas:** `git fetch --prune` e `git branch -D` nas já mergeadas, antes de cada `start`.
11. **Critérios (R21):** quem transcreve as fichas confere que cada critério tem comando aceito e que nenhum nome de função se repete (o `hx` recusa a ficha).

---

## 13. Ensaio, plano B e plano C

**Preparação (seg 14h e 21h30):** `docker compose down -v` e `up -d --build --wait`; `.env` com `NAME_PROTECTION_LEVEL=estrito`, `LASTRO_LLM_*` (só nessa máquina), `LASTRO_LLM_CACHE_DIR=.cache/llm`, `VITE_PUBLIC_APP_URL` do túnel; `hx fixtures build`, `hx demo pdf`, `hx demo setup`; túnel do front `[definir ferramenta]`, testado no celular **pela rede móvel**; contador no Chrome em `localhost`.

**Frases:**
- "O cliente manda o PDF ou o OFX que o banco dá; o sistema lê por código e confere se leu tudo antes de aceitar."
- "Regras, histórico e parecidas resolvem antes da IA; a IA só vê texto anonimizado e não escolhe a transitória."
- "O que ninguém sabe vira uma pergunta simples, uma por contraparte, sem conta contábil."
- "O contador revisa e exporta no formato de importação do Domínio, com os totais conferidos."

| Situação | O que fazer |
|---|---|
| Túnel ou rede falha | Cliente numa janela anônima do notebook em modo celular |
| A IA falha | Cache do ensaio (dizer que é a resposta do ensaio); sem cache, "não sei" e as perguntas mostram o resto |
| Leitor do Santander falha | Inter e OFX |
| Exportação falha | Revisão completa e a planilha gerada no ensaio |
| Nada funciona | Vídeo de seg 21h30 |

**"E se faltar uma linha no PDF?"** "O leitor confere se leu tudo: no Santander, a soma bate com os totais impressos; no Inter, o saldo depois de cada linha fecha. Se não fecha, o arquivo volta para o cliente. A conferência entre meses é a próxima etapa."


### Versão da demo sem as `should`

Se ENV-06, CLA-04, CAD-09 e CAD-10 não entrarem, o roteiro são os **passos 2 a 8** da seção 1: link, recusa do PDF de outro banco, os dois PDFs, classificação (regras, histórico, parecidas, IA), perguntas, revisão e exportação. A carteira não mostra situação, e a configuração é feita antes, pelo `hx demo setup` e por `registry/rule_accounts.py --socio`.

---

## 14. Fora da onda (dizer que vem depois)

- Conferência de saldo entre meses (VAL-01) e liberação de extrato reprovado
- PDF de outros bancos (BB, Itaú, Caixa…), PDF escaneado e CSV do Inter (RF-LEI-07)
- Agência e conta do extrato contra o cadastro (D-P)
- **Requisitos restringidos nesta onda:** RF-LEI-03 (BB fora), RF-PER-02 (sem "outro" com texto), RF-CLA-02b (transferência por texto, não por par)
- Vários arquivos num envio e arquivo complementar (ENV-07)
- Filtro do plano para a IA (IA-04), candidatas da IA (IA-09), lotes (IA-08)
- Fila e worker (I-9); eventos versionados (I-13); deploy definitivo
- Itens da D-Q

---

## 15. Riscos abertos

| # | Risco | Mitigação |
|---|---|---|
| 1 | Fundações atrasam | Três fichas pequenas e paralelas; sábado de manhã tem trabalho independente; cortes A e A2 |
| 2 | Refactor das camadas muda comportamento | Provado em rascunho (56/56); c1 da NUC-06 sem edição |
| 3 | LEI-03 não fecha | Especificação pronta; corte B; Inter e OFX seguem |
| 4 | PDFs sintéticos não representam o real | Validação manual com os reais em cada leitor (só contagens no PR) |
| 5 | Um mês por banco; Inter só de pessoa física | Integridade recusa em vez de errar; dizer na banca |
| 6 | Parecidas sugerem a conta de uma pessoa para outra | Com prefixo de transferência, a camada não sugere (9.13), medido |
| 7 | Conflitos em arquivos compartilhados | 8.3, R11, R16, R20; ordem de merge |
| 8 | Contadora não responde | EXP-01 é a entrega; layout em YAML facilita a troca |
| 9 | Testes pulados no cansaço | Regra 3 sem exceção; o integrador recusa PR sem commit só de testes |
| 10 | Disponibilidade real diferente | Válvulas (11); cortes. Calendário parametrizado por `H_PR` (10): com o default de 15h, o sábado à noite fica sem folga |
| 11 | Arquivo real vaza | D-M; `check-clean`; validação manual com a IA desligada |
| 12 | Túnel bloqueado | Plano B (13) |
| 13 | Perguntas demais | Agrupamento por padrão; teto de 30 grupos (PER-01); regra por operação |
| 14 | `hx` trava `start` por dependência não `passing` local | `git pull` depois de cada merge de fundação; dependências "no merge" conferidas no PR |
| 15 | Ciclo de import `review ↔ questions` | R17; teste de fronteira com `rglob` |
| 16 | PR #150 fora: `hx verify` de ~7–8 min e WEB-05 instável; cada ficha de front acrescenta execuções do Vitest | CI para o `verify`; FIX-01 item 3; testes de front enxutos (um arquivo Vitest por ficha) |
| 17 | Alguém mergeia o #150 no meio da onda | Proibido: fica para depois da entrega (D-U) |
| 18 | Capacidade: só as `must` ocupam 109 a 156 h com o processo, contra ~133 h | As `should` são o colchão; ordem de corte 15.1; ninguém pega `could` antes de as `should` do dia estarem prontas. A entrega até segunda 23h59 é folga de integração, **não** capacidade nova |
| 19 | Caio sem folga no caminho crítico (NUC-05 → NUC-06 → PER-01) | Caio fora da revisão de dia; cancelar e reaplicar fora da PER-01; Corte A2 domingo 12h |
| 23 | REV-02 grande (10–15 h) e no domingo inteiro | Parte B primeiro, contra a API falsa; Partes A e C com dados semeados: nenhum critério depende da PER-01 |
| 20 | Grupo de perguntas mistura contrapartes | Padrão sem nome → uma por linha; descrição de cada linha na pergunta |
| 21 | Planilha com CPF/CNPJ, agência e conta de terceiros | `SECURITY.md`; 8ª pergunta à contadora |
| 22 | Ficha recusada pelo `hx` na transcrição | R21; padrão de nomes; o integrador roda `hx state` no PR das fichas |
| 24 | A ENV-06 mostra "parcial" em arquivo sem período declarado (grava a primeira e a última data, sem aviso no envio) | PDFs e OFX sintéticos da demo declaram o mês inteiro (HAR-07 c3, LEI-02, LEI-03); o c3 da ENV-06 cobre o caso inverso; com arquivo real, explicar |

### 15.1 Ordem de corte (primeiro a cair → último)

Reserva e sobra (não estão no PR de sábado): IA-08, EXP-02 sem resposta, ACE-08, ENV-07, WEB-09, IA-09. Das 20 fichas: ENV-06 → CAD-10 → CAD-09 (fica o comando) → CLA-04. As 16 `must` não caem; se uma atrasar, cai o que depende dela. Cortar a CLA-04 não quebra a HAR-07 (o c4 lê as camadas presentes).

---

## 16. O que registrar antes do código

- **`docs/decisoes/DECISIONS.md`**, seção "Onda final": D-H a D-U e D20 a D29, com data e responsável; exceções de fundação da NUC-05, NUC-06 e NUC-07 (como DB-01/A1 e DB-05).
- **`ARCHITECTURE.md`, exceção F4 (`:180`):** estendida a `questions/models.py` e `export/models.py` (FKs para `uploads.models` e `registry.models`), com data e aval, "só até depois da entrega".
- **Requisitos:** observação de restrição em RF-LEI-03, RF-PER-02, RF-CLA-02b e RF-ENV-03 (regra 9).
- **`features/<ID>.json`** das 20 fichas (1 a 20 da tabela 8.1; as de reserva ficam fora), num PR só, no formato da 8 (campos do `hx`), com R21: comando aceito em cada critério e nome de função único (`test_<id>_c<N>_<resumo>`). Antes do merge, `hx state` no PR (o `hx` recusa ficha inválida).
- **`docs/contexto/README.md` e `docs/contexto/<ID>.md`** com o trecho deste plano de cada ficha, incluindo a lista R16 da ficha. **`docs/contexto/leitores_pdf.md`** (conferir antes que não tem nenhum dado real): a segunda auditoria não achou esse documento no repositório. O **`EXP-02.md`** (15 perguntas da contadora) fica em **`reserva/docs/contexto/`** e só vai para `docs/contexto/` no PR curto, se ela responder.
- **Issues `contrato:`:** `parsing.read_statement`; `registry.classification_context`, `RuleKind`, contas de sócio; `classification.SuggestionSource.CLIENT`, camadas, `set_client_suggestion`, `TRANSFER_PREFIXES`; `api.ClassifyResponse`; `questions.*` (inclusive `open_questions_for`, `cancel_question` em `cancel.py` e `reapply_answers` em `reapply.py`); `export.*`; `review.ReviewItem.client_answer`; `access.months_with_link`; `api.MonthSituation`.
- **`ARCHITECTURE.md` §6:** `parsing → uploads`; `registry → api, classification`; `review → questions` (leitura); `questions → classification` (service); `questions → registry` (service); `questions → uploads` (service); `export → uploads` (service); `export → access` (nome do membro); `api → questions`; `api → classification`; `api → export`; `export → review` (via `get_board`); `export → registry`; nunca `questions → review` (R17).
- **`SECURITY.md`:** a planilha exportada leva as descrições com nomes, CPF/CNPJ, agência e conta de contraparte.

---

## 17. Estado das auditorias e o que o `/planejar` ainda confirma

**Primeira auditoria (sobre a v1.0):** 32 hipóteses (13 confirmadas, 8 refutadas, 9 parciais, 2 sem como saber) e 10 novas (H-33 a H-42), incorporadas na v1.1 (seção 0.1). Scripts A1 a A10 em `relatorio_auditoria_onda_final.md`: A1 (trigramas, CLA-02), A2 (lista de preservação, IA-07), A3 (`write_text_pdf`, NUC-05), A4 (planilha, EXP-01), A6 (rascunho da `0010`, só o modelo da v1.0), A7 (camadas, NUC-06), A8 (reclassificação, PER-01).

**Segunda auditoria (sobre a v1.1, 05/12, 05h–06h30):** das 14 correções conferidas, 10 fecham (6 com ressalva), 2 não fecham (conector da IA-07 e R16) e 2 ficaram sem prova nova (`0010` e conta 033). Achou 4 bloqueios (B1 a B4), 13 pontos que atrapalham (A-01 a A-13), 10 detalhes (D-01 a D-10) e 7 hipóteses novas (H-43 a H-49). Tudo foi incorporado nesta versão (seção 0.0), menos três pontos em que o plano não segue o relatório (explicados na 0.0). Confirmou: `/portfolio/situation` sem colisão; nenhum ciclo de import; as três fundações e os `depende_de` aceitos pelo `hx`; o cherry-pick da FIX-01 limpo; os 13 nomes de `modulo` da tabela 8.1 existem em `MODULOS` (`tools/harness.py:402`); o tokenizador mantém o `P/`; maquininha sem falso positivo nas fixtures. Mediu: 801 testes em 6 min 41 s. Scripts B1 a B5 em `relatorio_auditoria_onda_final_v1_1.md` (trigramas com a regra de prefixo, IA-07 com o YAML, grafo de imports, R16 no contêiner, fichas de teste no `hx`).

**Ainda sem prova (cada uma com o dono que confirma):**

| Item | Quem confirma | Como |
|---|---|---|
| Ordem e colunas do texto extraído dos PDFs **reais** | Thomaz (Inter), Júlia (Santander) | `extract_lines` no PDF real, sábado antes do Corte A, fora do repositório; registrar só a contagem por página e se valor e saldo saem na mesma linha. O gerador sintético **não cobre**: fonte embutida com `ToUnicode` próprio, colunas com `x` muito próximos (o `extract_text` junta), linhas a menos de 8 pt, rotação, hifenização, espaço duplo dentro do valor |
| A `0010` com `pergunta_movimentacao` e `resolvida` | Caio (NUC-05) | c1 e c2 |
| O Domínio aceita a planilha | Contadora (EXP-02) | Arquivo de exemplo e as 15 perguntas |
| Tamanho da imagem `runtime` com as libs novas | Caio (NUC-05) | `docker image ls` antes e depois |
| Número de consultas da ENV-06 e o "parcial" pelo `inicio`/`fim` do `extrato` | Thomaz | Medir com 20 clientes no `/planejar` |
| Causa da instabilidade da WEB-05 (intermitente; uma execução completa passou) | João (FIX-01) | 20 execuções seguidas, nota no PR |
| O `hx` aceita um segundo PR da mesma ficha (FIX-01 item 3; corte da NUC-05) | Integrador | `/planejar` da FIX-01; senão, a ficha inteira mergeia depois |
| Maquininha × Pix de pessoa com conta PagBank ou Mercado Pago | Júlia | Validação manual do Santander (só contagem) |
| Quantas perguntas um extrato real de 124 linhas gera | Júlia | Validação manual do Santander, com a IA desligada (só contagem de grupos) |
