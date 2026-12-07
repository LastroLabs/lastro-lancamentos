# Tasks — CLA-04 · Sócio, transferência, maquininha e regra por operação

**Plan:** planos/CLA-04/plan.md · **Ficha:** features/CLA-04.json
**Ordem:** T1 → revisão humana dos testes → commit só de testes, com o hash anotado → T2 em diante, em sessão nova e sem editar `tests/`
**Comando base** (container como o uid do host): `docker compose run --rm --user "$(id -u):$(id -g)" dev pytest …`

---

## [x] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c8 (o c9 usa as pastas atuais)
- **Regra de negócio (em linguagem simples):** cada linha do extrato passa pelas camadas em ordem: palavra-chave, sócio, transferência própria, histórico, parecidas, operação e IA. As camadas novas só sugerem conta quando o escritório configurou a conta daquele tipo para o cliente. Sem a conta, a linha segue para a próxima camada.
- **Critérios de aceite:**
  - [x] Arquivo `tests/classification/test_classification_partner_transfer_machine.py` com as 8 funções `test_cla04_c1_maquininha` … `test_cla04_c8_ordem`, nomes exatos da ficha
  - [x] Um plano publicado com `nuc06_support.publish_chart` contém 1.1.04, 2.3.01, 1.1.99, 3.1.01, 1.1.03 e 4.1.04 (D7), sem mexer em `tools/fixtures_sinteticas.py`
  - [x] Uma IA falsa conta as linhas recebidas. "Não vai à IA" = 0 linhas; "segue" = a IA recebeu a linha
  - [x] c2 inclui o caso negativo de pró-labore: `PRO LABORE SOCIO TESTE`, saída, com conta de saída de sócio configurada → não cai na retirada (pergunta 2)
  - [x] R16 (pergunta 1): em `tests/questions/test_questions_flow.py`, só a descrição da linha sem resposta do `test_per01_c10` muda (`PIX RECEBIDO OUTRA FONTE` → `DOC RECEBIDO OUTRA FONTE`), com o motivo na mensagem do commit
  - [x] Os testes novos falham hoje porque o comportamento ainda não existe (as camadas devolvem `{}`), e não por erro de import ou montagem
  - [x] Só dados inventados
- **Exemplos:**
  - c1: regra `maquininha` 1104. `PIX RECEBIDO CIELO` +30000 → (1104, `regra`, alta). `PIX ENVIADO CIELO` −30000 → não é `regra`. `VENDA CARTAO LOTE 46` +5000 → não é `regra`
  - c2: sócio "SOCIO TESTE DA SILVA OLIVEIRA", contas 2301 (entrada) e 4104 (saída). `PIX RECEBIDO SOCIO TESTE DA SILVA OLIV` + → 2301. `PIX ENVIADO SOCIO TESTE DA SILVA OLIVEIRA` − → 4104. Sócio "SOCIO TESTE 01" com saída 4104: `PRO LABORE SOCIO TESTE 1` − → não é `regra`; `PIX ENVIADO SOCIO TESTE 01` − → 4104 (controle)
  - c3: sócio "ANA TESTE". `PIX RECEBIDO ANA TESTEMUNHA LTDA` + → não é `regra`
  - c4: cliente "CLIENTE SINTETICO 1", regra `transferencia` 1199. `Pix enviado: "Cp :00000000-CLIENTE SINTETICO 1"` → 1199; `TRANSFERENCIA ENTRE CONTAS` → 1199; `TRANSF VALOR P/ CONTA DIF TITULAR` → não
  - c5: regra `receita` 3101. `PIX RECEBIDO NOME FICTICIO` +20000 → (3101, `regra`, média), IA com 0 linhas
  - c6: regra `receita` 3101 e `learn` de `PIX RECEBIDO NOME FICTICIO` → 1103. A mesma linha → (1103, `historico`, alta)
  - c7: sem `receita`. `PIX RECEBIDO NOME FICTICIO` + → a IA recebe 1 linha
  - c8: um lote com os 9 casos do D7 → origem e confiança de cada linha
- **Arquivos:** `tests/classification/test_classification_partner_transfer_machine.py`; R16 em `tests/questions/test_questions_flow.py` (só a descrição do `test_per01_c10`)
- **Reaproveitar:** `tests/nuc06_support.py` (`client_session`, `seed_statement`, `publish_chart`); o `FakeAI` do estilo de `test_classification_similar.py`
- **Fora do escopo:** código de produção
- **Pronto quando:** `docker compose run --rm --user "$(id -u):$(id -g)" dev pytest tests/classification/test_classification_partner_transfer_machine.py -q` mostra só as falhas esperadas, e um humano revisou os testes

## [x] T2 · Maquininha na palavra-chave
- **Critérios da ficha:** c1 (e c9)
- **Regra de negócio:** crédito de adquirente de cartão (Cielo, Stone…) é recebimento de vendas no cartão e vai para a conta de cartão do cliente. Só vale para **entrada**: um pagamento à Cielo não é venda.
- **Critérios de aceite:**
  - [x] `match_rule_kind(description, amount_cents=None)`; com `None`, o resultado é igual ao de hoje (D1)
  - [x] Ordem: IOF → imposto → maquininha → aplicação → tarifa; palavras inteiras do D2
  - [x] `keyword.suggest`, `keyword.missing_rule_kind` e `service.py:94` passam o valor
  - [x] Maquininha sem conta → `nenhuma` com `missing_rule_kind` `maquininha`, só em entrada
- **Exemplos:** `PIX RECEBIDO MERCADO PAGO` + → maquininha. `RECEBIMENTO STONE IOF` + → IOF. `VENDA CARTAO LOTE 46` + → nada. `PIX ENVIADO REDE` − → nada
- **Arquivos:** `src/lastro/classification/rules.py`, `layers/keyword.py` e a linha 94 de `service.py`
- **Reaproveitar:** `normalize_pattern`, `_rule_code` · **Não criar:** uma camada nova de maquininha
- **Fora do escopo:** `questions/service.py` (pergunta 3)
- **Decisões relacionadas:** D1, D2
- **Pronto quando:** `… pytest tests/classification/test_classification_partner_transfer_machine.py::test_cla04_c1_maquininha tests/classification/test_classification_layers.py -q` passa

## [x] T3 · Casador de nomes e camada de sócio
- **Critérios da ficha:** c2, c3
- **Regra de negócio:** dinheiro que entra de um sócio é aporte, e o que sai para ele é retirada. Nenhum dos dois é receita nem despesa. O banco às vezes corta o nome (o Santander corta em 25 caracteres), então um nome cortado **no fim** da descrição também vale, desde que tenha ao menos duas palavras completas. Um nome só parecido não vale.
- **Critérios de aceite:**
  - [x] Função pura em `rules.py` (D3): nome inteiro por palavras seguidas, ou truncado no fim com k ≥ 2 palavras completas
  - [x] `partner.suggest`: sócio ativo reconhecido → conta da direção (`inflow_code` se o valor for > 0, `outflow_code` se for < 0), `regra`, alta. Sem a conta da direção, ou com `partner_accounts` `None`, a linha segue
  - [x] Conta só vale se for analítica do plano atual (`code in context.candidates`)
  - [x] Só com a descrição normalizada começando por um prefixo de `TRANSFER_PREFIXES` (pergunta 2); a função "é sócio" (prefixo + casador) fica em `rules.py` e é a mesma que a operação usa para pular a linha (D5)
- **Exemplos:** "SOCIO TESTE DA SILVA OLIVEIRA" × `PIX RECEBIDO SOCIO TESTE DA SILVA OLIV` → casa. "ANA TESTE" × `PIX RECEBIDO ANA TESTEMUNHA LTDA` → não. "ANA TESTE" × `PIX ENVIADO ANA TESTE` → casa. Truncado no meio (`… SOCIO TESTE DA SIL OUTRO`) → não. `PRO LABORE SOCIO TESTE` → não (sem prefixo)
- **Arquivos:** `src/lastro/classification/rules.py`, `layers/partner.py`
- **Reaproveitar:** `normalize_pattern`, `TRANSFER_PREFIXES` · **Não criar:** outra normalização
- **Fora do escopo:** conta por sócio (as contas são por direção); tela de sócios (CAD-10)
- **Decisões relacionadas:** D3, D6; pergunta 2 (respondida em 07/12)
- **Pronto quando:** os testes `test_cla04_c2_socio_truncamento_fim` e `test_cla04_c3_nome_parecido_nao_socio` passam

## [x] T4 · Camada de transferência própria
- **Critérios da ficha:** c4
- **Regra de negócio:** dinheiro movido entre contas da própria empresa não é receita nem despesa. Nesta onda, a transferência é reconhecida pelo texto (D-R): a frase "TRANSFERENCIA ENTRE CONTAS" ou o nome do próprio cliente como contraparte. "TRANSF VALOR P/ CONTA DIF TITULAR" vai para **outro** titular, então não é própria.
- **Critérios de aceite:**
  - [x] Frase ou nome do cliente (casador da T3) → conta da regra `transferencia`, `regra`, alta, nos dois sinais
  - [x] Sem a conta, ou com `client_name` vazio para o caso do nome, a linha segue
- **Exemplos:** `Pix enviado: "Cp :00000000-CLIENTE SINTETICO 1"` → 1199. `TRANSF VALOR P/ CONTA DIF TITULAR` → segue
- **Arquivos:** `src/lastro/classification/layers/own_transfer.py`
- **Reaproveitar:** o casador da T3 e `_rule_code` (ou o mesmo filtro de analítica)
- **Fora do escopo:** o par de movimentações de mesmo valor e data (D-R, fica para depois)
- **Decisões relacionadas:** D4, D6
- **Pronto quando:** `test_cla04_c4_transferencia_propria` passa

## [x] T5 · Regra por tipo de operação
- **Critérios da ficha:** c5, c6, c7
- **Regra de negócio:** um Pix ou TED recebido de alguém que o sistema não conhece provavelmente é venda. Se o escritório configurou a conta de receita, ela é sugerida com confiança média, sem gastar IA. O histórico e as parecidas vêm antes, porque sabem mais. Aporte de sócio e transferência própria nunca viram receita, mesmo sem conta configurada (D5).
- **Critérios de aceite:**
  - [x] Padrão começando por `PIX RECEBIDO`, `PIX RECEBIDA` ou `TED RECEBIDA`, seguido de espaço ou fim, com valor > 0 e `receita` analítica → `regra`, média
  - [x] Linha reconhecida como sócio ou transferência própria (casador) → a camada não sugere
  - [x] Sem `receita`, a linha segue para a IA, sem marca de `missing_rule_kind`
- **Exemplos:** `PIX RECEBIDO NOME FICTICIO` +20000 com 3101 → 3101/média. A mesma linha com histórico 1103 → `historico`. `PIX RECEBIDO SOCIO TESTE DA SILVA OLIVEIRA` + sem conta de sócio → não vira 3101. `PIX ENVIADO NOME FICTICIO` − → segue
- **Arquivos:** `src/lastro/classification/layers/operation.py`
- **Não criar:** outra lista de prefixos (usar as três literais da regra 4, ou um subconjunto nomeado em `rules.py`)
- **Decisões relacionadas:** D5, D6
- **Pronto quando:** `test_cla04_c5_pix_terceiro`, `test_cla04_c6_historico_ganha` e `test_cla04_c7_sem_conta_segue` passam

## [x] T6 · Ordem e regressão
- **Critérios da ficha:** c8, c9
- **Regra de negócio:** a ordem da tabela 4.2 do plano decide qual camada responde primeiro. Sem configuração nova, a classificação de hoje não pode mudar.
- **Critérios de aceite:**
  - [x] `test_cla04_c8_ordem` passa sem mudar `_LAYERS` em `service.py` (a ordem já é a do 4.2)
  - [x] `tests/classification`, `tests/review` e `tests/api` verdes, sem edição
  - [x] `tests/questions` verde, com só a edição R16 da T1
  - [x] Docstrings de `keyword.py`, `partner.py`, `own_transfer.py` e `operation.py` sem o texto "neutral until CLA-04"
- **Arquivos:** só as docstrings das camadas, se faltar
- **Pronto quando:** `… pytest tests/classification tests/review tests/api tests/questions -q` passa

## [x] T7 · Verificação final
- **Critérios de aceite:**
  - [x] `git diff <hash-dos-testes> -- tests/` vazio
  - [x] `ruff check .` limpo
  - [x] `hx check-clean` e `hx verify` em OK
  - [x] `hx feature verify CLA-04` grava `passing`
  - [x] `progress/CLA-04.md` atualizado; PR com a nota de 3 linhas e o pedido de revisão do R16 ao dono da PER-01
- **Pronto quando:** os três comandos do `hx` terminam com código 0
