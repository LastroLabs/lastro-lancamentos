# Módulo `classification`

Guarda a conta sugerida para cada movimentação e o que o escritório aprendeu. Tabelas (migração `0009`, ficha DB-05), todas com RLS forçada e chave `(escritorio_id, cliente_id, id)`:

- `sugestao` (`SuggestionRow`): a conta sugerida, a origem (regra, histórico, parecidas, IA ou nenhuma) e a confiança. Só uma sugestão por movimentação é a atual.
- `regra_historico` (`HistoryRule`): padrão de descrição aprendido de um aceite ou de uma correção. Só uma regra ativa por padrão e cliente.

A tabela `conta_regra_cliente` (`RuleAccount`) é deste fluxo, mas o dono é o `registry`. Contratos: ver ficha produtora (CLA-01); estão em versão 0.

## Classificação de movimentações (CLA-01)

`classify_transactions` recebe movimentações já gravadas e as contas do plano atual de um
cliente autorizado. Tenta palavra-chave com conta configurada, histórico ativo do cliente e
IA, nessa ordem. Regras e histórico têm confiança alta. Uma resposta válida da IA tem
confiança média. Uma movimentação sem conta fica com confiança baixa. Se o tipo da regra
é reconhecido e não há uma conta analítica configurada, a sugestão guarda esse tipo.

O gateway de IA recebe apenas as movimentações restantes, com as descrições anonimizadas
e as contas analíticas como candidatas. Falha da IA preserva as sugestões obtidas pelas
camadas anteriores. O log registra só a classe do erro.

Cada reclassificação preserva a sugestão antiga e grava uma nova como atual.
`current_suggestions` consulta as atuais por movimentação. `learn` normaliza a descrição e
troca a regra ativa do cliente. A revisão controla o commit do aprendizado.
`current_suggestions` ignora ids malformados, como as leituras do `registry`.

`models.py` carrega `uploads.models`, porque `sugestao` aponta para `movimentacao`. Sem
isso, usar o módulo sozinho falha com `NoReferencedTableError` (amplia a exceção F4 do
`DECISIONS.md`). O travamento do cliente vem de `registry.service.lock_client`.

## Camadas (NUC-06, versão 0)

A classificação é uma fila de camadas, em `classification/layers/`, chamada nesta ordem
(plano da onda final, seção 4.2):

| Ordem | Camada | Arquivo | Ficha que preenche | Origem e confiança |
|---|---|---|---|---|
| 1 | Palavra-chave | `keyword.py` | CLA-01 (+ maquininha, CLA-04) | `regra`, alta |
| 2 | Sócio | `partner.py` | CLA-04 | `regra`, alta |
| 3 | Transferência própria | `own_transfer.py` | CLA-04 | `regra`, alta |
| 4 | Histórico | `history.py` | CLA-01 | `historico`, alta |
| 5 | Parecidas | `similar.py` | CLA-02 | `parecidas`, média |
| 6 | Regra por tipo de operação | `operation.py` | CLA-04 | `regra`, média |
| 7 | IA | `ai.py` | CLA-01 (+ transitória, CLA-03) | `ia`, média |
| — | Sobrou | orquestração em `service.py` | — | `nenhuma`, baixa |

As camadas 2, 3, 5 e 6 só resolvem sob uma condição; sem ela, a linha segue para a
próxima. Toda conta sugerida é analítica do plano atual.

- Sócio (2): precisa de sócio ativo e da conta de entrada ou de saída de sócio, conforme o
  sinal. O nome do sócio tem de vir logo depois de um prefixo de `TRANSFER_PREFIXES` (é a
  contraparte), inteiro ou cortado no fim pelo banco. `PRO LABORE SOCIO …` não casa.
- Transferência própria (3): precisa da conta da regra `transferencia`. Casa a frase
  `TRANSFERENCIA ENTRE CONTAS` ou o nome do cliente, inteiro ou cortado no fim, nos dois
  sinais.
- Parecidas (5): precisa de regras de histórico ativas do cliente. Compara por trigramas,
  com limiar 3/5, e só sugere se o melhor resultado aponta para uma conta só. Padrões com
  prefixo de transferência ficam fora dos dois lados.
- Regra por operação (6): precisa da conta da regra `receita`. Só entrada que começa por
  `PIX RECEBIDO`, `PIX RECEBIDA` ou `TED RECEBIDA`. Pula a linha de sócio ou de
  transferência própria, mesmo quando a camada dela não tinha conta, e a de maquininha
  marcada sem conta (D8).

Cada camada expõe
`async def suggest(context, pending) -> dict[int, Suggestion]` e só recebe as linhas que
as anteriores não resolveram. `keyword.missing_rule_kind` marca a linha cujo tipo de regra
não tem conta analítica; a marca segue nas sugestões das camadas seguintes e no `nenhuma`.

`layers/base.py` (interno ao módulo): `PendingLine(index, transaction_id, description,
amount_cents, missing_rule_kind)`, imutável, descrição fora do `repr`; `LayerContext` com
`db`, `firm_id`, `client_id`, `candidates` (analíticas), `rule_accounts`, `partners`,
`partner_accounts`, `transitory_code`, `client_name`, `llm_client`, `level` e os campos
mutáveis `sent_to_ai` e `ai_failed`, que a camada de IA preenche.

A camada de IA (CLA-03) nunca recebe a conta transitória: envia uma cópia das candidatas
sem `transitory_code`. Sem `transitory_code` configurado, tira também as contas cujo nome
normalizado contém `TRANSITORI` (reserva até o contador configurar; com a configuração, ela
não roda). A resposta é validada pela mesma lista filtrada, então `9999` vira "não sei"
(`nenhuma`). Sem candidatas depois do filtro, a IA não é chamada. Não há aviso na revisão.

`classify_transactions` mantém a assinatura da CLA-01 e ganha três opcionais:
`partner_accounts=None`, `transitory_code=None`, `client_name=""`. Nos padrões, a camada de
sócio e o reconhecimento pelo nome do cliente não resolvem nada. A transferência própria
pela frase `TRANSFERENCIA ENTRE CONTAS`, a regra por operação e as palavras-chave dependem
só de `rule_accounts`. A orquestração grava as
sugestões e faz `commit`, como antes. A camada `ai.py` usa o logger
`lastro.classification.service`.

`SuggestionSource` ganhou `CLIENT = "cliente"` (resposta do cliente, PER-01 e CAD-09).
`service.py` publica `TRANSFER_PREFIXES` (18 prefixos de transferência a contraparte, já na
forma de `normalize_pattern`, do mais longo ao mais curto) e reexporta `normalize_pattern`,
para a CLA-02 e o agrupamento das perguntas. A regra de imports (só `service.py` e
`contracts.py` de outro módulo) vale também dentro de `layers/`.
