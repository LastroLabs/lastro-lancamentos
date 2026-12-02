# Plano de implementação da demo de quinta (03/12/2026) — v0.4

Versão 0.4 (02/12/2026, 02h30). Substitui a v0.3. **Mudou a estrutura das fichas, dos donos e do calendário** (seção 0.0); as fichas escritas e o contexto de cada uma estão em `features/` e `docs/contexto/` (README e um arquivo por ficha), que **passam a valer sobre a seção 9 deste plano**. Versão 0.3 (01/12/2026, 22h) tinha substituído a v0.2. Base: `developer` em `51cb5f2` (01/12, 12h33), branch da ACE-05 em `01e743e` (01/12, 16h13), `RELATORIO_ESTADO_LASTRO.md` de 30/11 e as decisões de caio-nascime em 01/12 (inclusive a D-G, das 21h25: sem conferência de saldo na demo).

**Como usar:** confirme a seção 2 hoje. Depois transcreva as fichas da seção 9 para `features/<ID>.json` (o integrador faz isso, seção 12) e siga o calendário da seção 10. Este plano não substitui o `/planejar` de cada ficha: o `plan.md` continua obrigatório, aprovado por um humano, e os testes vêm antes do código (regras 3, 9 e 12 do `AGENTS.md`).

**Convenções do texto:** valores em centavos (inteiros); "MM/AAAA" é a competência; códigos de conta são a classificação só com dígitos (`4101`); `[definir]` marca o que ainda não foi decidido; "proposta" marca nome, rota ou texto que o dono da ficha pode ajustar no `plan.md`.

---

## 0. O que mudou

### 0.0 Da v0.3 para a v0.4 (02/12, madrugada)

| v0.3 | v0.4 | Por quê |
|---|---|---|
| 17 fichas novas P0, nomes e donos da seção 11 antiga | **11 fichas novas** (onda 3, `must`), fundidas e com dono novo (seção 8). Escritas em `features/` e com contexto profundo em `docs/contexto/` | Menos PRs e menos trocas de contexto no prazo (decisão F1: fichas grandes de propósito) |
| NUC-04 separada da DB-05 | **NUC-04 absorvida pela DB-05** (dependências, roteadores novos, `format_brl`, `problems.py`, migração 0009) | Mesmo dono, mesma janela |
| IA-06 separada | **IA-06 absorvida pela LEI-01** | Mesmo dono, mesma janela |
| ENV-01 e ENV-02 separadas | **ENV-01 inclui a porta pública** (o que era ENV-02) | Um dono só para o caminho do envio |
| CAD-08 separada | **CAD-08 absorvida pela CLA-01** (contas das regras) | A CLA-01 precisa delas; o CAD-09 continua depois da demo |
| WEB-03 separada | **WEB-03 absorvida pela WEB-02** (gerar o link no front) | Mesmo dono, mesma tela |
| HAR-07 com a RaissaOliveira19 | **HAR-07 vai para a INT-01 (caio-nascime)** | Pelo `hx`, a Raissa só poderia abri-la de madrugada, fora da janela dela; o smoke da noite precisa do cadastro completo |
| WEB-04 com camposs04; WEB-05 com jvsauma; REV-01 com arthurlleite | **WEB-04: RaissaOliveira19; WEB-05: arthurlleite; REV-01: jvsauma** (a REV-01 passou depois para caio-nascime, 02/12; ver seção 8.1) | Janelas de disponibilidade confirmadas na madrugada de 02/12 |
| LEI-01 com camposs04; ENV-01 com guin409; CLA-01 com arthurlleite; DB-05 com guin409 | **LEI-01: arthurlleite; ENV-01: camposs04; CLA-01: guin409; DB-05: jvsauma** | Idem |
| CLA-02, INT-02, ENV-03 (P1) no calendário | **Fora da demo** (seção 14) | Sem folga para P1 |
| `depende_de` listava tudo | **Regra F2:** `depende_de` só traz o que já estará `passing` no início; o resto vira "empilhada sobre" | O `hx feature start` recusa ficha com dependência que não esteja `passing` |
| Estado de partida: ACE-05 só com c1–c8 pendente; CAD-05 sem branch | **Verificado em 02/12:** `developer` em `9c6beff`; ACE-05 mergeada **só a ficha** (c1–c11), a implementação está em branch à parte (c1–c8); CAD-05 tem a branch só com o commit de início | Conferência direta no repositório |
| Planejamento sem CAD-06, ACE-03, ACE-04 | **Entram** no planejamento (seção 8), mergeadas por último | Já estavam criadas |

**Onde está o detalhe:** `docs/contexto/README.md` (tabela, grafo, regras R1–R10, contratos v0, números das fixtures, alertas) e `docs/contexto/<ID>.md` (o que, como, passo a passo). A seção 9 deste plano continua como **histórico de critérios**: onde divergir, valem as fichas e o contexto.

### 0.1 Da v0.2 para a v0.3 (decisão D-G)

| v0.2 | v0.3 | Por quê |
|---|---|---|
| O contador informa o saldo inicial de cada conta no mês (ENV-04) | **Removido.** Ninguém informa saldo na demo. A ficha ENV-04 deixa de existir | Não faz sentido o contador informar saldo antes de existir extrato, e a alternativa (encadear o saldo do mês anterior) tem muitos casos de quebra para dois dias de trabalho |
| A balança confere saldo inicial + movimentações = saldo final (VAL-01, P0) e barra o extrato incompleto | **Sem conferência de saldo na demo.** A VAL-01 volta como **P2**, já com o desenho do saldo de abertura no cadastro da conta e do encadeamento (seção 9.23) | Sem saldo inicial, a balança não tem com o que comparar |
| A recusa de exemplo é o extrato sem uma linha | A recusa de exemplo é o **PDF** (portão "é um OFX?"). O extrato de outro banco na conta errada fica como segunda recusa | É o erro mais comum do cliente, e a regra já existe (LEI-01) |
| O OFX sem saldo final era reprovado | O saldo final do arquivo é **só informação**: é guardado e mostrado ao contador ("saldo final segundo o banco"), mas não recusa nada | Sem a balança, ele não decide nada |
| O envio podia ser gravado como "reprovado" | **Toda recusa acontece antes de gravar**; o que é gravado foi aceito. As colunas de resultado voltam com a VAL-01 | Menos colunas e menos casos de teste |
| Migração 0009 com 8 tabelas | **7 tabelas** (sem `saldo_inicial`); `extrato` sem `saldo_inicial_centavos` | Consequência direta |
| 19 fichas novas P0; esforço P0 escrito como 74–112 h | **17 fichas novas P0**; esforço P0 **69–100 h** (a soma da v0.2 estava errada: o certo era 76–109 h) | Saem VAL-01 e ENV-04; ENV-01, DB-05 e WEB-03 encolhem |
| jvsauma com quatro fichas de front e back | jvsauma com **três** (WEB-02, WEB-03, WEB-05); RaissaOliveira19 começa a HAR-06 já na terça | As duas pessoas que perderam fichas |

**O que a demo perde, dito com clareza:** o sistema não detecta extrato com linha faltando, valor alterado ou sinal invertido. O OFX não traz contagem de linhas, e a balança era a única defesa. Se a banca perguntar, a resposta está na seção 13.

### 0.2 Da v0.1 para a v0.2 (histórico)

| v0.1 | v0.2 | Por quê |
|---|---|---|
| O contador envia; o envio pelo cliente era bônus | **O cliente envia pelo link** (ENV-02, P0). O envio pelo contador vira plano B (ENV-03, P1) | Decisão de 01/12: o envio pelo cliente é o principal do produto |
| Saldo inicial digitado no envio | ~~O contador informa o saldo inicial (ENV-04)~~ — substituído na v0.3 | — |
| Barrar pelo saldo inicial errado | ~~Barrar pelo extrato incompleto~~ — substituído na v0.3 | — |
| IA-04 era o adaptador do provedor | **IA-05** é o adaptador; **IA-04** continua sendo o filtro do plano (fora da demo); **IA-06** amplia a lista de preservação | Renomeação decidida em 01/12 |
| CAD-08 com rotas completas | **CAD-08** = tabela, serviço e comando; as rotas viram **CAD-09** depois da demo, sem migrar dados | Decisão de 01/12: migração fácil depois |
| Revisão com grupo "Revisadas" | **Três grupos do RF-REV-01** (Prontas, Confirmadas pelo cliente, Pendentes) e a **situação** de cada linha | O requisito pede três grupos; "revisada" é estado, não grupo |
| Troca em lote | Cortada. **Aceitar várias de uma vez** continua (RF-REV-02) | Decisão de 01/12 |
| Contas como `4.1.01` | **Código = classificação só com dígitos** (`4101`), como CAD-05 e CAD-06. O gabarito vira código tirando os pontos | É o que o plano TXT e as fichas da CAD já usam |
| Parecidas cortadas | **CLA-02** (P1), barata (2 a 3 h) | Estava no escopo original da demo ("análise do semelhante") |
| Tudo em `routes.py` | **Roteadores novos por arquivo** (NUC-04) | Evita conflito entre 6 fichas no mesmo arquivo |
| 13 fichas | 19 novas P0 + 2 existentes + 3 P1 + 2 P2 (na v0.3: **17 novas P0** + 2 existentes + 3 P1 + 3 P2) | Fichas menores rodam em paralelo; P1 e P2 são cortáveis |
| Provedor de IA indefinido | **IA gratuita** por API no formato da OpenAI (Gemini pelo Google AI Studio ou Groq). O modelo é escolhido por medição na quarta | Decisão de 01/12 |

---

## 1. O que a banca vai ver

**Objetivo:** mostrar em cerca de 10 minutos, com dados sintéticos, o fluxo real do aplicativo:
1. O contador gera o link do mês.
2. O cliente envia o OFX pelo link.
3. O sistema confere o arquivo por código (tamanho, conta, formato, banco, mês e repetição) e devolve ao cliente o que está errado, com o que fazer. Não há conferência de saldo (D-G).
4. O sistema classifica por regra, depois por histórico e só por último pela IA. A IA recebe texto anonimizado e só pode responder com conta do plano do cliente ou "não sei".
5. O contador revisa, e a revisão ensina o próximo extrato.

**Dados:** só os do `hx fixtures build` (semente 1) e dos derivados que a HAR-06 gera. Escritório ESC-1 com `chefe_1`, `contador_a` e `contador_b`; cliente EMP-1 ("CLIENTE SINTETICO 1", responsável `contador_a`) com "Conta movimento" (001) e "Conta reserva" (077); ESC-2 com `contador_x` e EMP-9, para o isolamento.

| # | Passo na tela | O que prova | Números esperados | Fichas |
|---|---|---|---|---|
| 0 | Ambiente pronto (`hx demo setup`): cadastro, plano do EMP-1 e contas das regras | Cadastro e carga | Plano: 23 contas, 13 analíticas. Regras: tarifa → `4101`, imposto → `2102` | HAR-06, HAR-07, CAD-05, CAD-08 |
| 1 | `contador_a` entra e abre o EMP-1 | Login, carteira e cliente | 2 contas bancárias | WEB-02 |
| 2 | Gera o link de 10/2026 e copia | Link imprevisível e com validade | "Vale até 10/12/2026" (7 dias) | ACE-05, WEB-03 |
| 3 | Noutra janela, em modo celular, abre o link como cliente, escolhe "Conta movimento" e envia `EMP-1-01.pdf` | **O arquivo errado volta com o que fazer**, e nada é gravado | "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking." | LEI-01, ENV-01, ENV-02, WEB-04 |
| 4 | Envia `EMP-1-01.ofx` | Leitura e gravação | "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!" | idem |
| 5 | O contador abre a revisão de 10/2026 | Regra antes da IA; origem e confiança | Cabeçalho "Conta movimento: 30 movimentações · saldo final segundo o banco R$ -10.000,33". 13 por **regra** (6 tarifas, 7 DARF, confiança alta); 17 passam pela **IA** (média) ou ficam "não sei" (baixa) | CLA-01, IA-05, INT-01, REV-01, WEB-05 |
| 6 | Mostra o texto que foi à IA (`hx demo preview`) | Anonimização (RF-SEG-03) | `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]`; `PRO LABORE PESSOA_001 12`; `PAGTO ALUGUEL` legível | IA-01, IA-06, HAR-06 |
| 7 | Aceita as 13 de regra de uma vez, aceita as da IA que estão certas, escolhe a conta das que vieram erradas ou sem conta e deixa os 3 PIX de contraparte e a TED pendentes | Revisão e aprendizado | Revisadas 26 de 30; pendentes 4 (no gabarito, vão para a transitória) | REV-01, WEB-05 |
| 8 | O cliente envia `EMP-1-02.ofx` (Conta reserva) pelo mesmo link | **Aprendeu** | 19 linhas: 3 por regra, 13 por **histórico**, só 3 vão à IA. Vale se as 13 linhas acertáveis foram aceitas ou trocadas no passo 7 | INT-01 (prova na INT-02) |
| 9 | Placar contra o gabarito e isolamento | Medição honesta e RLS | `hx demo score` por origem; `contador_x` (ESC-2) não vê o EMP-1 | HAR-06, NUC-03 |

**Números conferidos nas fixtures (semente 1):**
- **`EMP-1-01`:** 30 linhas. Soma -2021425 e saldo final do arquivo -1000033 (o gabarito também traz o saldo inicial 1021392, que a demo não usa). Por família:
  - 7 `PAGTO DARF IMPOSTOS` (`2102`)
  - 6 `TARIFA PACOTE SERVICOS` (`4101`)
  - 4 `CONTA ENERGIA` (`4103`)
  - 3 `PIX RECEBIDO CONTRAPARTE n` (`9999`, transitória)
  - 2 `BOLETO PAGO FORNECEDOR n` (`2101`)
  - 2 `VENDA CARTAO LOTE n` (`3101`)
  - 2 `PRO LABORE SOCIO TESTE n` (`4104`)
  - 1 `PAGTO ALUGUEL` (`4102`)
  - 1 `FOLHA PAGAMENTO` (`2103`)
  - 1 `PIX RECEBIDO CLIENTE n` (`1103`)
  - 1 `TED ENVIADA …` (`9999`)
- **`EMP-1-01.pdf`** (gerado pela HAR-06): um PDF sintético mínimo, que começa com `%PDF`. Serve só para mostrar a recusa.
- **`EMP-1-02`:** 19 linhas, banco 077. Soma -1521122 e saldo final do arquivo -377578. Depois de revisar o `EMP-1-01` (aceitando ou trocando tudo, menos os 4 da transitória), a cascata dá 3 por regra, 13 por histórico e 3 para a IA (os 3 PIX de contraparte), sem nenhum erro do histórico contra o gabarito.

---

## 2. Decisões

### 2.1 Já decididas (01/12, caio-nascime)

| # | Decisão |
|---|---|
| D-A | A IA da demo é **gratuita** e **real**. Ela entra pela porta `LLMClient` com um adaptador para API no formato da OpenAI (Gemini pelo Google AI Studio ou Groq). O modelo é escolhido pela medição de quarta, 12h |
| D-B | **O cliente envia pelo link.** É obrigatório na demo |
| D-C | **Ampliar a lista de preservação** (IA-06) |
| D-D | **IDs:** IA-04 = filtro do plano (fora da demo); IA-05 = adaptador; IA-06 = lista |
| D-E | **Contas das regras:** gravadas agora na tabela definitiva por serviço e comando (CAD-08). A rota vem depois da quinta (CAD-09), sem migrar dados |
| D-F | **Cortes:** sem troca em lote; o envio separa o núcleo das portas (seção 4) |
| D-G | **Sem conferência de saldo na demo** (01/12, 21h25). Ninguém informa saldo inicial; o extrato não é comparado com nada além do que vem no próprio arquivo. A conferência volta depois da banca como VAL-01 (P2), com o saldo de abertura no cadastro da conta e o encadeamento mês a mês |

**Regra 1, que não é escolha:** o fluxo é real (link, envio, leitura, conferência, IA, revisão), mas os arquivos são sintéticos. Nenhum extrato real entra no repositório, nos testes, nos prompts ou na demo. A HAR-06 gera arquivos de demonstração com o formato de exportação de banco.

### 2.2 Para confirmar hoje (com recomendação)

| # | Pergunta | Recomendação | Se não decidir |
|---|---|---|---|
| D1 | Qual provedor e modelo gratuito, e quem guarda a chave? | O adaptador serve para os dois. Medir o Gemini Flash (Google AI Studio) e o Llama 3.3 70B (Groq) na quarta, às 12h, com `tools/medir_ia.py`, e escolher pelo acerto e pela latência. A chave fica com caio-nascime, só no `.env` da máquina da demo. Só dado sintético, porque plano gratuito pode usar o conteúdo para treino | A IA fica "desligada" e a demo diz isso claramente |
| D2 | De onde vem o saldo inicial? | **Não se aplica na demo (D-G).** O desenho para depois está na VAL-01 (P2, seção 9.23) | — |
| D3 | Código da conta nas tabelas novas | A classificação só com dígitos, em texto, validada no código contra o plano atual. Sem chave estrangeira para `conta_contabil`, para valer a P-11/T7 sem remapear nada a cada nova carga | Cada ficha inventa um formato |
| D4 | Confiança (a D-08 está aberta) | Fixa por origem, só para a demo: regra e histórico **alta**; parecidas e IA **média**; sem conta **baixa** | REV-01 bloqueada |
| D5 | Precedência (RF-CLA-09) | Palavra-chave → histórico → parecidas → IA (regra 5) | CLA-01 bloqueada |
| D6 | O que é "a mesma descrição" para o histórico | Descrição normalizada: maiúsculas, sem acento, sem dígitos, sem pontuação, espaços simples. **Pendente não ensina**, porque `PIX RECEBIDO CONTRAPARTE 90` e `… 77` viram o mesmo padrão | CLA-01 bloqueada |
| D7 | Classificar quando? | Logo depois do envio gravado, em segundo plano no mesmo processo (`BackgroundTasks`). O cliente não espera a IA. Exceção à I-9 só até a demo. A rota "classificar de novo" cobre a falha | INT-01 bloqueada |
| D8 | Onde guardar o arquivo enviado? | No banco (`bytea`, até 20 MiB pela D-06), lido e gravado só por `uploads/` (I-8), até a hospedagem ser decidida | ENV-01 bloqueada |
| D9 | Arquivo grande demais: 413 ou 422? | **413** (Content Too Large), em RFC 9457. A P-13 trata dado inválido; tamanho não é dado | ENV-01 c7 fica `[definir]` |
| D10 | Um segundo arquivo diferente para a mesma conta e mês | Recusar com 409. Trocar um extrato recebido fica para depois da demo | Duplicação parcial e revisão confusa |
| D11 | A tentativa recusada fica registrada? | **Não, na demo.** Toda recusa acontece antes de gravar, e o cliente vê a mensagem na hora. Registrar tentativas recusadas e liberar extrato reprovado (RF-VAL-05) voltam com a VAL-01 (P2) | — |
| D12 | ACE-05: c9 a c11 (log, cliente inativo, limite de tentativas) | **Substituída:** c1 a c11 já estão implementados e `passing` na branch (PR #104, rascunho). Não criar a ACE-06; mergear o PR #104 | — |
| D13 | ACE-03 (PR #98, `CHANGES_REQUESTED`) | Mergear depois de resolver a revisão **ou** apagar a branch local (`git branch -D`: com squash, mesmo mergeada ela trava o WIP). Conflita com a ACE-05 em 4 arquivos (docs e gerados) | arthurlleite não começa a LEI-01 |
| D14 | Migração | A **0009** é só da DB-05. Nenhuma outra até quinta | Duas cabeças no Alembic |
| D15 | Parecidas | Semelhança por trigramas calculada em Python, igual à métrica do `pg_trgm`, com limite 0,6. Vai para o banco depois, sem mudar o critério | CLA-02 bloqueada |

Registrar D-G e D1 a D15 em `docs/decisoes/DECISIONS.md` com data e responsável (seção 16).

---

## 3. Estado de partida (02/12, 02h)

- **`developer`:** `9c6beff`. 25 fichas `passing` mais o que entrou desde 01/12. Migração na `0008`. Os módulos `parsing`, `validation`, `uploads`, `classification` e `review` estão vazios.
- **ACE-05 (camposs04):** **corrigido pela simulação de 02/12, 05h:** a branch `feat/ACE-05-...` (origem, `97cf7e8`, 02/12 02h08) tem **c1 a c11 implementados e a ficha `passing` com evidência**; o PR #104 está em rascunho, com CI verde. Falta tirar do rascunho, aprovar e mergear. Rotas: `POST /clients/{id}/links`, `DELETE /clients/{id}/links/{link_id}`, `GET /api/v1/publico/{code}`; limitador por IP em `app.state.link_limiter` (padrão 20 em 15 min).
- **CAD-05 (marrathomaz):** **corrigido pela simulação:** o PR #105 (`feat/CAD-05-...`, 5 commits) tem c1 a c7 `passing` e CI verde, aguardando revisão. Já cria `registry.contracts.LedgerAccountSummary`, `registry.repository.list_current_chart_accounts` e as rotas `POST/GET /clients/{id}/chart-of-accounts`, e já põe `python-multipart` no `pyproject.toml`.
- **ACE-03 (arthurlleite):** PR #98 aberto, com **mudanças pedidas** (`CHANGES_REQUESTED`); a ficha segue `not_started` na `developer`. Mergear depois da ACE-05 gera conflito em `ARCHITECTURE.md`, `docs/modulos/access.md`, `openapi.json` e `schema.d.ts` (simulado).
- **ACE-04 (marrathomaz) e CAD-06 (RaissaOliveira19):** fichas existentes, `not_started`.
- **IA-03 (PR #97):** só ficha. Fica para depois da demo.
- **Lista de preservação (IA-01):** 91 palavras em `operacao` e 164 em `atividade`. No nível `estrito`, só as de `operacao` sobrevivem; a LEI-01 amplia (11 palavras em `operacao`, move ALUGUEL e ENERGIA, SOCIO fica fora). Medido e simulado: os 29 testes de `tests/ai` seguem verdes.
- **Front:** rota `/enviar/$token` já existe (página de 5 linhas). Cliente da API gerado do OpenAPI. Vite **sem proxy** e API **sem CORS**.
- **Banco de bancos:** `registry/data/bancos.csv` com 463 códigos.
- **Fichas novas:** 11 fichas e 12 arquivos de contexto prontos em `fichas-da-demo/` (pasta de entrega, **não rastreada pelo git** e sem branch `chore/fichas-da-demo` no repositório em 02/12). Sem o PR que as traz para `features/` e `docs/`, nenhum `hx feature start` das fichas novas funciona. O PR #102 usa a mesma seção 15 do `DECISIONS.md`: as decisões da demo passam a ser a seção 16.

---

## 4. Arquitetura do fluxo e regras que valem para todas as fichas

```
Contador (WEB-03)                       Cliente, sem login (WEB-04)
  POST /clients/{id}/links  (ACE-05)      GET  /publico/{code}            (ACE-05)
        │                                 GET  /publico/{code}/bank-accounts
        │                                 POST /publico/{code}/statements (ENV-02)
        │                                        │ porta: confere o link (access.resolve_client_link)
        ▼                                        ▼
                     uploads.service.receive_statement  (núcleo, ENV-01)
                       ├─ tamanho · conta do cliente
                       ├─ parsing.service.read_ofx            (LEI-01, função pura)
                       ├─ banco do arquivo = banco da conta?  mês = competência?
                       ├─ arquivo repetido? extrato da conta no mês já recebido?
                       └─ grava envio, extrato (saldo final só informativo) e movimentações
                                         │ gravado
                                         ▼ BackgroundTasks (INT-01)
                     api.statement_flow.classify_statement
                       ├─ registry.list_ledger_accounts (CAD-05) · get_rule_accounts (CAD-08) · partner_names
                       └─ classification.classify_transactions (CLA-01)
                            palavra-chave → histórico → parecidas (CLA-02) → IA (ai.suggest_accounts + IA-05)
                                         ▼
Contador (WEB-05)  GET /clients/{id}/review?period=…   (REV-01)
                   POST …/transactions/{tid}/review · POST …/review/accept
                   aceitar ou trocar → classification.learn (histórico)
```

**Regras transversais (valem para todas as fichas):**

- **R1 · Portas e núcleo.** Só as portas autorizam: a rota com sessão confere P-09, e a rota pública confere o link. O núcleo e os serviços internos recebem `firm_id` e `client_id` já autorizados e nunca são chamados por rota que não confira nada. A RLS continua valendo: toda sessão passa por `use_firm`, e a porta pública usa o escritório que veio do link.
- **R2 · Código da conta.** É sempre a classificação só com dígitos (`4101`), em texto, validada contra as **analíticas do plano atual** do cliente (D3). Grupo nunca recebe lançamento.
- **R3 · Dinheiro.** Inteiro em centavos em todo lugar: leitura, banco, contrato, API e testes. Texto ao usuário só por `core.money.format_brl` (back) e `formatMoney.ts` (front). Nunca `float`.
- **R4 · RLS.** Toda tabela nova tem `escritorio_id`, RLS forçada e as duas políticas da 0005 (NUC-03/R1).
- **R5 · Mensagens.** Sempre "o que aconteceu + o que fazer", em português simples (RF-AVI-02). Erros em RFC 9457: 422 para dado inválido (P-13), 409 para conflito, 413 para tamanho, 404 com o mesmo corpo para "não existe" e "não é seu".
- **R6 · Nomes.** Usar o glossário do `CODING_STANDARDS.md` §7: `statement`, `transaction`, `suggestion`, `review`, `period`, `client_link`, `ledger_account`, `bank_account`, `similar`, `history`.
- **R7 · Contratos.** Toda função ou dataclass nova usada por outro módulo vira contrato v0. Abrir uma issue `contrato:` e atualizar o `ARCHITECTURE.md` §6 e o `docs/modulos/<módulo>.md` (regra 11).
- **R8 · Rotas.** Rotas novas ficam nos arquivos novos da NUC-04 (`api/statement_routes.py`, `api/review_routes.py`, `api/public_routes.py`). O `routes.py` não muda até quinta, salvo a ACE-03 e a ACE-05.
- **R9 · Logs.** Nunca registrar descrição, nome de arquivo do cliente, código do link, chave de IA nem texto enviado à IA. Só tipo do erro, contagens e tempos.
- **R10 · Testes.** Nenhum teste chama a rede: a IA é falsa ou tem transporte falso. Os dados vêm das fixtures (`synthetic_fixtures_dir`) ou são montados em `tmp_path`. A chave de teste nunca começa com `sk-` (o `check-clean` acusa).

---

## 5. Modelo de dados (DB-05, migração 0009)

Todas as tabelas seguem o padrão da `0004`:
- PK `(escritorio_id, cliente_id, id)`, com `id` em `gen_random_uuid()`.
- Chaves estrangeiras com o escopo do escritório e do cliente.
- `ENABLE` e `FORCE ROW LEVEL SECURITY`, com as políticas `isolamento_escritorio` (`lastro_app`) e `acesso_do_dono` (`lastro_owner`).
- Dinheiro em `BIGINT`.
- Os privilégios do `lastro_app` vêm do `ALTER DEFAULT PRIVILEGES` da `0001`.

| Tabela | Dono (I-7) | Colunas (além de `escritorio_id`, `cliente_id`, `id`) | Restrições |
|---|---|---|---|
| `envio` | uploads | `competencia_id`, `conta_bancaria_id`, `origem` ('link', 'contador'), `link_id` NULL, `enviado_por` NULL (membro), `nome_arquivo`, `tamanho_bytes` INT, `sha256` TEXT, `conteudo` BYTEA, `recebido_em` | CHECK `sha256 ~ '^[0-9a-f]{64}$'`; CHECK (`origem`='link') = (`link_id` IS NOT NULL); CHECK (`origem`='contador') = (`enviado_por` IS NOT NULL); CHECK `tamanho_bytes` entre 1 e 20971520; índice (`escritorio_id`, `conta_bancaria_id`, `sha256`) para achar o repetido |
| `extrato` | uploads | `envio_id`, `conta_bancaria_id`, `competencia_id`, `mes`, `banco` NULL (3 dígitos), `inicio`, `fim` (DATE), `saldo_final_centavos` NULL (só informativo, do `LEDGERBAL`), `soma_centavos` (BIGINT), `classificacao` ('aguardando', 'concluida', 'falhou', padrão 'aguardando'), `ia_ligada` BOOL NULL, `criado_em` | UNIQUE (`escritorio_id`, `envio_id`); UNIQUE (`escritorio_id`, `conta_bancaria_id`, `mes`) (D10) |
| `movimentacao` | uploads | `extrato_id`, `conta_bancaria_id`, `ordem` INT, `data` DATE, `valor_centavos` BIGINT, `descricao` TEXT, `id_externo` TEXT NULL | UNIQUE (`escritorio_id`, `conta_bancaria_id`, `id_externo`) (NULL não colide); índice (`escritorio_id`, `cliente_id`, `extrato_id`, `ordem`) |
| `sugestao` | classification | `movimentacao_id`, `conta_codigo` NULL, `origem` ('regra', 'historico', 'parecidas', 'ia', 'nenhuma'), `confianca` ('alta', 'media', 'baixa'), `tipo_regra_sem_conta` NULL, `atual` BOOL, `criada_em` | UNIQUE parcial (`escritorio_id`, `movimentacao_id`) WHERE `atual`; CHECK (`origem`='nenhuma') = (`conta_codigo` IS NULL); CHECK `conta_codigo ~ '^[0-9]{1,20}$'` |
| `regra_historico` | classification | `padrao` TEXT, `conta_codigo`, `origem` ('aceite', 'correcao'), `membro_id`, `ativa` BOOL, `criada_em` | UNIQUE parcial (`escritorio_id`, `cliente_id`, `padrao`) WHERE `ativa`; CHECK `padrao <> ''` |
| `conta_regra_cliente` | registry | `tipo` ('tarifa_bancaria', 'imposto', 'iof', 'aplicacao'), `conta_codigo`, `atualizada_por` NULL (membro), `atualizada_em` | UNIQUE (`escritorio_id`, `cliente_id`, `tipo`) |
| `revisao` | review | `movimentacao_id`, `acao` ('aceitar', 'trocar', 'pendente'), `conta_de` NULL, `conta_para` NULL, `membro_id`, `revisada_em` | CHECK `acao`='pendente' OR `conta_para` IS NOT NULL; índice (`escritorio_id`, `movimentacao_id`, `revisada_em`) |

`tipo_regra_sem_conta` usa os mesmos quatro valores de `conta_regra_cliente.tipo`. O estado atual da revisão é a última linha de `revisao` da movimentação. As anteriores ficam como histórico (RF-REV-02: "fica registrada com data e usuário").

**O que a VAL-01 (P2) vai acrescentar depois, numa migração dela:** o saldo de abertura da conta bancária, `extrato.saldo_inicial_centavos` e o resultado da conferência, e `envio.resultado` e `envio.mensagem` para registrar tentativas reprovadas. Nada do que a 0009 cria precisa mudar de tipo ou de nome; só ganha colunas.

**Modelos ORM (criados pela DB-05, sem repositório):**

| Módulo | Classe | Tabela |
|---|---|---|
| `uploads/models.py` | `Upload` | `envio` |
| `uploads/models.py` | `Statement` | `extrato` |
| `uploads/models.py` | `BankTransaction` | `movimentacao` |
| `classification/models.py` | `SuggestionRow` | `sugestao` |
| `classification/models.py` | `HistoryRule` | `regra_historico` |
| `registry/models.py` | `RuleAccount` | `conta_regra_cliente` |
| `review/models.py` | `Review` | `revisao` |

Os nomes são propostos. O ORM evita colidir com os contratos `Suggestion` e `StoredTransaction`.

---

## 6. Contratos v0

Cada ficha produtora cria o contrato no seu `contracts.py` com os nomes abaixo, para os consumidores planejarem antes do merge (regra 11). São dataclasses `frozen=True, slots=True`, com dinheiro em `int` e o `__post_init__` recusando `float` e `bool`, como o `_require_cents` da IA-02.

| Módulo · ficha | Contrato | Campos e assinatura |
|---|---|---|
| `core` · NUC-04 | `format_brl(cents: int) -> str` | `1021392` → `"R$ 10.213,92"` |
| `parsing` · LEI-01 | `ParsedTransaction` | `posted_on: date`, `amount_cents: int`, `description: str`, `external_id: str \| None` |
| | `ParsedStatement` | `bank_code: str \| None`, `start_date: date \| None`, `end_date: date \| None`, `closing_balance_cents: int \| None` (só informativo), `transactions: tuple[ParsedTransaction, ...]` |
| | `UnreadableStatementError(message)` | texto ao usuário |
| | `read_ofx(data: bytes) -> ParsedStatement` | levanta `UnreadableStatementError` |
| `uploads` · ENV-01 | `UploadOrigin` | `link`="link", `accountant`="contador" |
| | `UploadScope` | `firm_id`, `client_id`, `period_id`, `month: date`, `origin`, `link_id \| None`, `member_id \| None` |
| | `RefusalKind` | `unreadable`, `too_large`, `wrong_account`, `wrong_bank`, `wrong_period`, `duplicate_file`, `already_received` |
| | `StatementRefusedError(kind, message)` | nada foi gravado |
| | `ReceivedStatement` | `upload_id`, `statement_id`, `bank_account_nickname`, `month`, `new_count`, `closing_balance_cents: int \| None`, `message`, `warnings: tuple[str, ...]` |
| | `StoredTransaction` | `transaction_id`, `statement_id`, `bank_account_id`, `posted_on`, `amount_cents`, `description`, `external_id` |
| | `UploadSummary` | `upload_id`, `bank_account_id`, `nickname`, `origin`, `received_at`, `statement_id`, `closing_balance_cents \| None`, `transaction_count`, `classification`, `ai_enabled \| None` |
| | `receive_statement(db, scope, bank_account_id, filename, data, now) -> ReceivedStatement` | levanta `StatementRefusedError` |
| | `list_transactions(db, firm_id, client_id, *, statement_id=None, month=None) -> list[StoredTransaction]` | |
| | `list_uploads(db, firm_id, client_id, month) -> list[UploadSummary]` | |
| | `set_classification_state(db, firm_id, client_id, statement_id, state, ai_enabled)` | usado só pela INT-01 |
| `registry` · CAD-05 | `LedgerAccountSummary` | `code` (classificação), `name`, `kind` ("S" ou "A"), `reduced_code: str \| None` |
| | `list_ledger_accounts(db, firm_id, client_id) -> list[LedgerAccountSummary]` | plano atual; `[]` sem plano |
| `registry` · CAD-08 | `RuleKind` | `bank_fee`="tarifa_bancaria", `tax`="imposto", `iof`="iof", `investment`="aplicacao" |
| | `get_rule_accounts(db, firm_id, client_id) -> dict[RuleKind, str]` | só tipos com conta analítica no plano atual |
| | `set_rule_account(db, firm_id, client_id, kind, account_code, member_id, now)` | levanta `InvalidRuleAccountError(message)` |
| `registry` · ENV-02 | `list_client_bank_accounts(db, firm_id, client_id, month) -> list[BankAccountSummary]` | contas em uso no mês (sem `membership`) |
| `registry` · INT-01 | `partner_names(db, firm_id, client_id) -> list[str]` | sócios da CAD-07 (sem `membership`) |
| `access` · ENV-02 | `ClientLinkScope` | `firm_id`, `client_id`, `period_id`, `month`, `link_id` |
| | `resolve_client_link(db, code, now) -> ClientLinkScope` | mesma ordem e mesma recusa da `open_client_link` |
| `classification` · CLA-01 | `SuggestionSource`, `Confidence` | `rule`="regra", `history`="historico", `similar`="parecidas", `ai`="ia", `none`="nenhuma"; `high`="alta", `medium`="media", `low`="baixa" |
| | `Suggestion` | `transaction_id`, `account_code: str \| None`, `source`, `confidence`, `missing_rule_kind: RuleKind \| None` |
| | `ClassificationOutcome` | `suggestions: tuple[Suggestion, ...]`, `sent_to_ai: int`, `ai_enabled: bool`, `ai_failed: bool` |
| | `classify_transactions(db, firm_id, client_id, transactions, accounts, rule_accounts, partners, llm_client, now) -> ClassificationOutcome` | |
| | `learn(db, firm_id, client_id, description, account_code, member_id, origin, now)` | |
| | `current_suggestions(db, firm_id, client_id, transaction_ids) -> dict[str, Suggestion]` | |
| `review` · REV-01 | `ReviewAction`, `ReviewGroup`, `ReviewState` | `accept`, `change`, `pending`; `ready`, `client_confirmed`, `pending`; `to_review`="a_revisar", `accepted`="aceita", `changed`="trocada", `pending`="pendente" |
| | `ReviewItem`, `ReviewBoard`, `ReviewRefusedError(message)` | seção 9.16 |
| `ai` · IA-05 | `build_llm_client(settings) -> LLMClient \| None` | `None` sem chave |

---

## 7. Rotas novas (prefixo `/api/v1`)

| Método | Caminho | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|
| POST | `/clients/{client_id}/chart-of-accounts` | CAD-05 | responsável | arquivo TXT (multipart) | conforme a ficha CAD-05 |
| GET | `/clients/{client_id}/chart-of-accounts` | CAD-05 | responsável | — | contas do plano atual |
| GET | `/publico/{code}/bank-accounts` | ENV-02 | link válido | — | 200 contas do cliente no mês |
| POST | `/publico/{code}/statements` | ENV-02 + INT-01 | link válido | multipart: `bank_account_id`, `file` | 201 |
| POST | `/clients/{client_id}/statements/{statement_id}/classify` | INT-01 | responsável | — | 200 resumo |
| GET | `/clients/{client_id}/review?period=MM/AAAA` | REV-01 | responsável | — | 200 quadro |
| POST | `/clients/{client_id}/transactions/{transaction_id}/review` | REV-01 | responsável | `{action, account_code?}` | 200 item |
| POST | `/clients/{client_id}/review/accept` | REV-01 | responsável | `{transaction_ids: [...]}` | 200 `{accepted}` |
| POST | `/clients/{client_id}/statements` | ENV-03 (P1) | responsável | multipart: `bank_account_id`, `period`, `file` | 201 |

"Responsável" segue a P-09:
- 401 sem sessão.
- 404 "Você não tem acesso a este cliente." para cliente inexistente, de outro escritório ou de outra carteira.
- 403 "Atribua este cliente a você para fazer isso." para o chefe que não é o responsável.

**Recusas do envio (`RefusalKind` → HTTP, nas duas portas):**

| Recusa | Status | Texto |
|---|---|---|
| `unreadable` | 422 | o da LEI-01 |
| `too_large` | 413 | o da ENV-01 |
| `wrong_account`, `wrong_bank`, `wrong_period` | 422 | o da ENV-01 |
| `duplicate_file`, `already_received` | 409 | o da ENV-01 |

---

## 8. Mapa das fichas

Prioridades:
- **P0:** sem a ficha não há demo.
- **Existentes:** já criadas por outras pessoas; entram no planejamento e são mergeadas por último, salvo as que travam a cadeia (ACE-03, ACE-05, CAD-05).

Nas fichas novas: `onda: 3`, `prioridade: must`, `tipo_verificacao: comando`, `estado: not_started`. **Todas as de baixo estão escritas** em `features/<ID>.json`, com contexto em `docs/contexto/<ID>.md`.

### 8.1 As 11 fichas novas, em ordem de início

| # | Ficha | Nome no time | Dono | Janela | `depende_de` (hx) | Empilhada sobre | Desbloqueia | Absorve do plano v0.3 |
|---|---|---|---|---|---|---|---|---|
| 1 | DB-05 | Fundação | jvsauma | Qua 08–14h | NUC-01, NUC-03, DB-03, DB-04 | ACE-05 (só o `routes.py`) | todas as de API e banco | NUC-04 |
| 2 | LEI-01 | Leitor e anonimização | arthurlleite | Qua 08–12h | HAR-03, IA-01 | — | ENV-01, CLA-01 | IA-06 |
| 3 | HAR-06 | Material da demo | RaissaOliveira19 | Qua 08–12h | HAR-03, ACE-02, CAD-04, CAD-07, ADM-01 | — | testes de ENV-01, CLA-01, INT-01, REV-01 (`demo_world`) | — |
| 4 | IA-05 | Adaptador da IA | caio-nascime | Qua 10–12h | IA-02 | — (move o `httpx`) | INT-01 | — |
| 5 | ENV-01 | Entrada e envio | camposs04 | Qua 13–22h | HAR-03, CAD-04 | DB-05, LEI-01, HAR-06, ACE-05 | INT-01, REV-01, WEB-04, WEB-02 (o link) | ENV-02 |
| 6 | CLA-01 | Classificação e contas das regras | guin409 | Qua 13h → madrugada | IA-02, CAD-04 | DB-05, LEI-01, HAR-06, CAD-05 | INT-01, REV-01 | CAD-08 |
| 7 | WEB-02 | Telas do contador | jvsauma | Qua 15h → madrugada | WEB-01, ACE-01, CAD-03, CAD-04 | ACE-05 | WEB-04, WEB-05 | WEB-03 |
| 8 | INT-01 | Integração, ambiente e smoke | caio-nascime | Qua 19h → madrugada | DB-05, IA-05, HAR-06, CAD-05 | ENV-01, CLA-01 | REV-01, ensaio | HAR-07 |
| 9 | REV-01 | Revisão (API) | caio-nascime | madrugada de Qui → Qui 10h | DB-05, HAR-06 | ENV-01, CLA-01, INT-01, CAD-05 | WEB-05 | — |
| 10 | WEB-04 | Tela do cliente | RaissaOliveira19 | Qui 07–11h | ENV-01 | WEB-02 | ensaio | — |
| 11 | WEB-05 | Tela da revisão | arthurlleite | Qui 07–11h | WEB-01 | WEB-02, REV-01, INT-01 | ensaio | — |

### 8.2 Fichas já existentes que entram no planejamento

| Ficha | Dono | Estado verificado em 02/12 | O que falta | Entra quando |
|---|---|---|---|---|
| ACE-03 | arthurlleite | `passing` na branch, `not_started` na `developer` | Merge | Primeiro (libera a WIP=1 dele para a LEI-01) |
| ACE-05 | camposs04 | PR #104 em rascunho: c1–c11 implementados e `passing` (97cf7e8) | Tirar do rascunho, aprovar e mergear | Primeiro |
| CAD-05 | marrathomaz | PR #105: c1–c7 `passing`, CI verde, aguardando revisão | Aprovar e mergear logo depois da ACE-05 (a INT-01 depende dela) | Antes de ENV-01 e CLA-01 |
| CAD-06 | RaissaOliveira19 | `not_started` | Implementar | Última (Qui, se sobrar tempo depois da WEB-04) |
| ACE-04 | marrathomaz | `not_started` | Implementar; dono ainda pode mudar para arthurlleite | Última |

**Ordem de merge (corrigida):** ACE-05 → CAD-05 → DB-05 → ENV-01 e CLA-01 → WEB-02 → INT-01 → REV-01 → WEB-04 e WEB-05 → CAD-06 e ACE-04. LEI-01, HAR-06 e IA-05 não dependem do código da DB-05 e entram ao meio-dia; a ACE-03 entra quando o PR #98 for aprovado.

**Fora desta tabela** (planejadas na v0.3, agora fora da demo): CLA-02, INT-02, ENV-03, CAD-09, VAL-01. A ACE-06 não existe: c9 a c11 já estão na ACE-05.

**Esforço:** não foi recalculado ficha a ficha na v0.4; as 11 fichas absorvem as 17 da v0.3 e o P0 continua em torno de 69 a 100 h. O que mudou é a distribuição por pessoa e o caminho crítico, na seção 10. João (DB-05, WEB-02, REV-01) é o ponto mais carregado.

---

## 9. Fichas em detalhe

> **v0.4:** esta seção é a base da v0.3 (17 fichas). As fichas vigentes são as 11 de `features/` e `docs/contexto/`. Mapa de fusão: NUC-04 → DB-05; IA-06 → LEI-01; ENV-02 → ENV-01; CAD-08 → CLA-01; WEB-03 → WEB-02; HAR-07 → INT-01. CLA-02, INT-02, ENV-03 saem da demo. Use esta seção só para consultar o critério original.

Formato de cada critério: **descrição** | **entrada → saída**. O caminho do teste vem em "Prova". Ao transcrever, o integrador põe um comando `pytest <arquivo>::<teste> -q` por critério em `verificacao`.

### 9.1 ACE-05 — fechar com c1 a c8 (existente, camposs04)

- **Situação:** c1 a c8 estão implementados e testados na branch. O plano está aprovado e a Q1 e a Q2 estão decididas.
- **Fazer hoje:**
  1. ~~Decidir a D12~~ (resolvida: c1 a c11 já estão implementados e `passing`, PR #104).
  2. Tirar o PR #104 do rascunho, aprovar e mergear.
  3. Rodar `hx feature verify ACE-05` (grava `passing`), abrir o PR e mergear.
- **Por que agora:** a ENV-02 depende da ACE-05 `passing`, e a branch dela trava a WIP=1 de camposs04 para a LEI-01.
- **Contrato que a ENV-02 vai pedir:** `resolve_client_link` (seção 9.13). Ele reaproveita `repository.find_client_link`, `_hash_token`, a regra do vencido (`now > expires_at`) e a mesma recusa (`InvalidClientLinkError`).

### 9.2 CAD-05 — Carregar o plano de contas do cliente por arquivo TXT (existente, marrathomaz)

- **Situação:** `not_started`, sem branch, com todas as dependências `passing`. A dona saiu da CAD-07 (mergeada às 10h40), então pode começar já.
- **Ordem dentro da ficha:** c1 (carga e leitura), c4 (isolamento), c3 (recusa sem mudar nada) e c7 (chefe não atribuído) primeiro; depois c2, c5 e c6.
- **Contrato novo no plano da ficha:** `list_ledger_accounts(db, firm_id, client_id) -> list[LedgerAccountSummary]`. Mesma consulta da rota GET, sem `membership`, para a INT-01, a REV-01 e a CAD-08. Código = classificação (R2).
- **Dependência:** o `python-multipart` chega pela NUC-04. Se a CAD-05 precisar dele antes do merge da NUC-04, faça rebase; não adicione por conta própria (evita conflito no `uv.lock`).
- **Ponto de corte (quarta, 15h):** se c1, c3, c4 e c7 não estiverem prontos, divida a ficha. Esses quatro ficam na CAD-05; c2, c5 e c6 vão para uma ficha nova. Isso exige um PR só da ficha, aprovado por caio-nascime.

### 9.3 NUC-04 — Preparar a base da demo: dependências, roteadores novos e formatação de dinheiro

- **Módulo:** api. **Requisitos:** RF-AVI-02. **Depende de:** NUC-01. **Esforço:** 2–3 h. **Dono:** caio-nascime.
- **Objetivo:** permitir que seis fichas criem rotas e recebam arquivo em paralelo sem brigar pelo `routes.py`, pelo `app.py` e pelo `uv.lock`.

**Escopo:**
- **Dependências:** `python-multipart` e `httpx` no grupo principal do `pyproject.toml` e no `uv.lock`. O `plan.md` compara com alternativas (regra 12):
  - `python-multipart`: é a dependência que o FastAPI pede para `UploadFile` e `Form`.
  - `httpx`: já está no grupo `dev`, tem timeout e transporte falso para teste.
- **Erros:** `api/problems.py` com `problem(status_code, title, detail) -> JSONResponse`, movido de `routes._problem`. O `routes.py` passa a importar dali, sem mudar nenhuma resposta.
- **Roteadores:** três arquivos vazios, `api/statement_routes.py`, `api/review_routes.py` e `api/public_routes.py`. Cada um tem `router = APIRouter()` e `ERROR_HANDLERS: dict[type[Exception], Handler]`, e todos são incluídos por `create_app` com `/api/v1`.
- **Esqueletos:** `contracts.py`, `service.py` e `repository.py` com só a docstring em `parsing/`, `uploads/`, `classification/` e `review/`. O `validation/` fica como está até a VAL-01 (P2). Assim duas fichas do mesmo módulo só acrescentam linhas.
- **Dinheiro:** `core/money.py` com `format_brl(cents: int) -> str`.
- **Ordem do merge:** depois da ACE-05, porque a ACE-05 mexe no `routes.py`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | As duas dependências estão no grupo principal | `pyproject.toml` → `python-multipart` e `httpx` em `[project].dependencies`; `uv lock --locked` → sem mudança; no container `api`, `import multipart, httpx` → sem erro |
| c2 | As respostas de erro não mudam | Suíte atual verde; `problem(422, "Dados inválidos", "Informe o nome.")` → `application/problem+json` com `type`, `title`, `status` e `detail`, igual ao formato de antes |
| c3 | Os roteadores novos entram no app, e o handler declarado vale | `create_app()` inclui os três; um erro de teste registrado em `statement_routes.ERROR_HANDLERS` e levantado por uma rota de teste → a resposta do handler; o `docs/api/openapi.json` gerado continua idêntico (nenhuma rota nova) |
| c4 | O dinheiro é formatado só com inteiros | `1021392` → `"R$ 10.213,92"`; `-1000033` → `"R$ -10.000,33"`; `0` → `"R$ 0,00"`; `5` → `"R$ 0,05"`; `-5` → `"R$ -0,05"`; `123456789012` → `"R$ 1.234.567.890,12"`; `1.5` e `True` → `TypeError` |

**Prova:** `tests/core/test_core_money.py` e `tests/api/test_api_demo_base.py`.

### 9.4 DB-05 — Criar as tabelas do envio, do extrato, da classificação e da revisão, com RLS

- **Módulo:** uploads. Exceção como a DB-01/A1: a ficha cria a migração e os modelos ORM de quatro módulos, sem repositório nem serviço.
- **Requisitos:** BD-02, RF-SEG-02, RF-LEI-05. **Depende de:** NUC-03, DB-03, DB-04. **Esforço:** 4–6 h. **Dono:** guin409, com revisão da RLS por jvsauma (autor da NUC-03).
- **Escopo:** a migração `0009` com as 7 tabelas da seção 5, a RLS e as políticas; os 7 modelos ORM; o `downgrade` completo.
- **Fora:** repositórios, serviços e rotas; `pg_trgm`; fila (`tarefa`); `pergunta`; `exportacao`; saldo inicial e resultado da conferência (VAL-01, P2).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | As 7 tabelas existem, com dinheiro em BIGINT | Banco zerado, `alembic upgrade head` → `alembic heads` = `0009`. `extrato.saldo_final_centavos` (que aceita nulo), `extrato.soma_centavos` e `movimentacao.valor_centavos` são `bigint` |
| c2 | As 7 tabelas têm RLS forçada: sem escritório, nada é visto nem gravado | `lastro_app` sem `app.firm_id`: `SELECT` em cada uma → 0 linhas; `INSERT` em `movimentacao` → "new row violates row-level security policy". `pg_class`: `relrowsecurity` e `relforcerowsecurity` verdadeiros nas 7 |
| c3 | Um escritório não vê nem grava linhas do outro | ESC-1 e ESC-2 com uma movimentação cada; sessão do ESC-1 → vê 1; `INSERT` com `escritorio_id` do ESC-2 → recusado |
| c4 | A mesma transação bancária não entra duas vezes na mesma conta | Duas movimentações na mesma conta com `id_externo` `F220920030` → a segunda viola a UNIQUE. O mesmo `id_externo` em outra conta → aceito. Duas com `id_externo` NULL → aceitas |
| c5 | Unicidades da classificação | Segunda `sugestao` com `atual = true` na mesma movimentação → recusada. Segunda `regra_historico` ativa com padrão `PAGTO ALUGUEL` no EMP-1 → recusada; inativa → aceita. Segunda `conta_regra_cliente` do tipo `imposto` no EMP-1 → recusada. Segundo `extrato` da mesma conta e mês → recusado |
| c6 | Coerência entre colunas | `sugestao` com `origem` `nenhuma` e `conta_codigo` `2102` → recusada. `envio` com `origem` `link` sem `link_id` → recusado. `sha256` com 63 caracteres → recusado. `revisao` `trocar` sem `conta_para` → recusada. `extrato` sem `saldo_final_centavos` → aceito |
| c7 | O `downgrade` volta à `0008` sem sobras | `downgrade -1` → `0008`; as 7 tabelas e as políticas somem; `upgrade head` → `0009` de novo |
| c8 | Os modelos acompanham | `Upload`, `Statement`, `BankTransaction`, `SuggestionRow`, `HistoryRule`, `RuleAccount` e `Review` mapeiam as colunas da seção 5; um `insert` e um `select` por modelo, sob `use_firm`, funcionam |

**Prova:** `tests/core/test_core_demo_schema.py`, no padrão de `tests/core/test_isolamento_banco.py`.

### 9.5 LEI-01 — Ler extrato OFX de qualquer banco

- **Módulo:** parsing (função pura, sem banco). **Requisitos:** RF-LEI-01 (só detectar OFX e recusar PDF), RF-LEI-02, RF-LEI-04. **Depende de:** HAR-03. **Esforço:** 5–7 h. **Dono:** camposs04, autora do gerador de OFX da HAR-03.
- **Biblioteca:** o `plan.md` compara um leitor próprio com duas bibliotecas de OFX (licença, manutenção, Python 3.14) pela regra 12. Recomendação: o leitor próprio. O OFX 1.x é SGML sem tags de fechamento, e um leitor pequeno e tolerante não acrescenta dependência.

**Regras de negócio:**
- **Formato:** detectado pelo conteúdo, não pela extensão (`OFXHEADER:100` ou `<?OFX` ou `<OFX>`). PDF começa com `%PDF`.
- **Codificação:** vem do cabeçalho (`CHARSET:1252` → cp1252; `ENCODING:UTF-8`, ou XML sem `CHARSET` → UTF-8). Se não houver, tenta UTF-8 e depois cp1252.
- **Valor:** vira centavos por texto, nunca por `float`. Aceita ponto ou vírgula decimal, sinal opcional, até 2 casas. Mais de 2 casas é ilegível.
- **Data:** só os 8 primeiros dígitos (`AAAAMMDD`). Hora e fuso são ignorados.
- **Descrição:** `MEMO`; se não houver, `NAME`; se houver os dois e forem diferentes, `NAME MEMO`. Espaços colapsados.
- **Banco:** `BANKID` só com dígitos, sem zeros à esquerda, completado para 3 dígitos (`1` → `001`; `0001` → `001`; `077` → `077`). Sem `BANKID` → `None`.
- **Saldo final:** `LEDGERBAL/BALAMT`. Sem ele → `None`. Na demo ele é só informativo e não recusa nada (D-G).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lê o OFX 1.x completo | `fixtures/ofx/EMP-1-01.ofx` → `bank_code` `001`, `start_date` 01/10/2026, `end_date` 31/10/2026, `closing_balance_cents` -1000033, 30 transações, soma -2021425; a primeira é (01/10/2026, -48626, `CONTA ENERGIA`, `F220920001`). A contagem e cada data, valor e descrição batem com `fixtures/gabaritos/EMP-1-01.json` (critério do RF-LEI-02) |
| c2 | Valor em centavos sem float | `-611.63` → -61163; `-611,63` → -61163; `1500` → 150000; `0.1` → 10; `+25.00` → 2500; `-0,05` → -5; `12.345` → ilegível (linha indicada) |
| c3 | Datas com e sem hora e fuso | `20261027` e `20261027120000[-3:BRT]` → 27/10/2026; `20261332` → ilegível |
| c4 | Codificação do cabeçalho preserva acento | O extrato com `CHARSET:1252` e a descrição `PAGTO ALUGUEL ESCRITÓRIO` em cp1252 → sai com `Ó`; o mesmo em UTF-8 no OFX 2.x → igual |
| c5 | Lê o OFX 2.x (XML) | O extrato de c1 convertido para XML com `<?OFX OFXHEADER="200" …?>` → mesmo resultado de c1 |
| c6 | Recusa o que não é OFX ou está vazio, com mensagem simples | `%PDF…` → "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."; texto qualquer → "Este arquivo não é um extrato OFX. Exporte o extrato do internet banking no formato OFX e envie de novo."; OFX sem `<STMTTRN>` → "O arquivo não tem movimentações. Confira se exportou o período certo."; `<TRNAMT>abc` → "O arquivo tem um valor que não conseguimos ler (linha 52). Exporte o extrato de novo."; arquivo vazio → mesma mensagem de "não é OFX" |
| c7 | Descrição e identificador | Transação só com `<NAME>ENERGIA SA` → `ENERGIA SA`; `<NAME>LOJA` e `<MEMO>COMPRA 12` → `LOJA COMPRA 12`; `<FITID>F220920030` → `F220920030`; sem `FITID` → `None` |
| c8 | Banco normalizado e saldo ausente | `<BANKID>1` → `001`; `<BANKID>0001` → `001`; sem `BANKID` → `None`; sem `LEDGERBAL` → `closing_balance_cents` `None` (sem erro) |

**Prova:** `tests/parsing/test_parsing_ofx.py`, contra `synthetic_fixtures_dir` e OFX montados em `tmp_path`.

### 9.6 IA-06 — Preservar as palavras contábeis na anonimização

- **Módulo:** ai. **Requisitos:** RF-SEG-03, RF-CLA-05. **Depende de:** IA-01. **Esforço:** 1–2 h. **Dono:** arthurlleite (autor da IA-01).
- **Problema medido:** no nível padrão (`estrito`), só as palavras da lista `operacao` sobrevivem. Hoje:
  - `PAGTO ALUGUEL` → `PAGTO EMPRESA_002`
  - `CONTA ENERGIA` → `CONTA EMPRESA_001`
  - `FOLHA PAGAMENTO` → `PESSOA_002 PAGAMENTO`
  - `VENDA CARTAO LOTE 46` → `PESSOA_009 CARTAO PESSOA_010 46`
  
  A IA recebe as linhas que deveria acertar sem sentido.

**Escopo (simulado em 01/12 numa cópia descartável):**
- Acrescentar a `operacao` 11 palavras, cada uma com `fonte` (URL pública com "(acesso em DD/MM/AAAA)") e `revisado`: **IMPOSTOS, FOLHA, FORNECEDOR, VENDA, LOTE, CLIENTE, LABORE, PRO, CONTRAPARTE, CPF, CNPJ**.
- **Mover** ALUGUEL e ENERGIA de `atividade` para `operacao`, mantendo a fonte CNAE (7729-2/02 e 3514-0/00). Elas já estão em `atividade`, e o teste existente proíbe palavra repetida entre listas.
- **SOCIO fica de fora:** as fixtures nomeiam os sócios "SOCIO TESTE nn", e o teste `test_nenhum_nome_de_pessoa_sai_em_claro` trata SOCIO como parte de nome; com ela na lista, o nome vaza.
- **Resultado da simulação:** 28 dos 29 testes de `tests/ai` passaram sem edição. O 29º (`test_nivel_invalido_recusado_e_niveis_aceitos`) falhou só porque o ambiente da simulação não tinha FastAPI, e falha igual na `developer` nesse ambiente. Rodar `hx verify` para confirmar.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | A lista tem as palavras novas, com fonte e revisor, e nenhuma repetida | `preservation_lists.yaml` → as 11 em `operacao`; ALUGUEL e ENERGIA em `operacao` e não em `atividade`; SOCIO ausente; o teste existente de listas passa |
| c2 | No nível `estrito`, as descrições contábeis chegam legíveis | `CONTA ENERGIA`, `PAGTO ALUGUEL`, `PAGTO DARF IMPOSTOS`, `FOLHA PAGAMENTO`, `VENDA CARTAO LOTE 46`, `BOLETO PAGO FORNECEDOR 22`, `PIX RECEBIDO CLIENTE 50` e `PIX RECEBIDO CONTRAPARTE 90` → iguais à entrada |
| c3 | Nomes continuam protegidos | `PIX RECEBIDO MARIA DAS DORES TESTE` → `PIX RECEBIDO PESSOA_001`; `PAGTO ALUGUEL ALFA COMERCIO LTDA` → `PAGTO ALUGUEL EMPRESA_001`; `PRO LABORE SOCIO TESTE 12`, com sócio "SOCIO TESTE 01" cadastrado → `PRO LABORE PESSOA_001 12` |
| c4 | Documento com rótulo fica com rótulo e marcador | A TED do `EMP-1-01` → `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]` |
| c5 | Os testes da IA-01 e da IA-02 continuam verdes sem edição | `pytest tests/ai` → todos passam; `git diff developer -- tests/ai/test_anonimizar.py tests/ai/test_gateway_vazamento.py` → vazio |

**Prova:** `tests/ai/test_ai_preservation_demo.py`.

### 9.7 WEB-02 — Entrar, ver a carteira e o cliente no front, e os componentes do envio e da revisão

- **Módulo:** web. **Requisitos:** RF-AUT-01, RF-AUT-02, RF-AVI-02. **Depende de:** WEB-01, ACE-01, CAD-03, CAD-04. **Esforço:** 5–7 h. **Dono:** jvsauma.
- **Escopo:**
  - `server.proxy` do Vite: `/api` → `http://localhost:8000`, com `VITE_API_URL` vazio. Mesma origem: o cookie `Secure` funciona em `localhost` no Chrome, sem CORS.
  - Telas: entrar e sair; carteira (`GET /clients`); página do cliente (`/contador/clientes/$clientId`, com as contas bancárias de `GET /clients/{id}/bank-accounts`).
  - Componentes de apresentação, só com props e dados de exemplo, que a WEB-03, a WEB-04 e a WEB-05 vão ligar: `UploadForm`, `UploadResult`, `ReviewBoard`, `AccountPicker`, `SourceBadge` (origem e confiança).
  - Textos em `web/src/copy/*.json`; dinheiro só em `web/src/format/formatMoney.ts`.
- **Fora:** chamar rotas que ainda não existem.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O front alcança a API pela mesma origem | `vite.config.ts` → `server.proxy['/api']` aponta para `http://localhost:8000` (substituível por `LASTRO_API_PROXY`); `.env.example` com `VITE_API_URL=` vazio |
| c2 | Entrar leva à carteira; erro mostra a mensagem da API | API falsa: `contador_a` com senha certa → lista com "CLIENTE SINTETICO 1"; senha errada (401) → "Usuário ou senha incorretos." |
| c3 | Sair e sessão vencida | Clicar em Sair → `DELETE /session` e volta para Entrar; uma chamada com 401 "Sua sessão terminou. Entre de novo." → tela de Entrar com esse texto |
| c4 | A página do cliente mostra as contas | API falsa com 2 contas → "Conta movimento · 001 Banco do Brasil S.A." e "Conta reserva · 077 Banco Inter S.A." |
| c5 | Os componentes de apresentação funcionam com dados de exemplo | `ReviewBoard` com 13 linhas `regra` e 17 `nenhuma` → "Prontas (13)", "Confirmadas pelo cliente (0)", "Pendentes (17)"; `-61163` → "R$ -611,63"; `UploadForm` sem arquivo → "Escolha o arquivo OFX do extrato." e sem conta → "Escolha a conta bancária." |

**Prova:** Vitest em `web/tests/`, chamado por `tests/web/test_web_demo.py` (um teste pytest por critério, rodando `pnpm vitest run <arquivo> -t <nome>` no container, no padrão da WEB-01).

### 9.8 HAR-06 — Preparar o cadastro, gerar arquivos de demonstração, medir e mostrar a anonimização

- **Módulo:** harness (`tools/demo.py`, comandos `hx demo setup`, `hx demo ofx`, `hx demo score` e `hx demo preview`). **Requisitos:** BD-07. **Depende de:** HAR-03, ACE-02, CAD-04, CAD-07, ADM-01. **Esforço:** 4–6 h. **Dono:** RaissaOliveira19.

**Escopo:**
- **`setup`:** numa API no ar com banco zerado, monta o `fixtures/cadastro.json` usando só o comando do ADM-01 e as rotas existentes:
  - escritórios e chefes;
  - contadores (convite e aceite);
  - clientes com CNPJ sintético válido (`cnpjs_dos_clientes`, só em memória);
  - atribuições, contas bancárias e sócios.
  
  Plano e contas das regras ficam para a HAR-07.
- **`ofx`:** gera em `fixtures/demo/` (ignorado pelo Git) dois arquivos:
  - `EMP-1-01.pdf`: um PDF mínimo e sintético (cabeçalho `%PDF-1.4` e uma página com o texto "Extrato sintético — demonstração"), só para a recusa do passo 3. Sem biblioteca nova: o PDF de uma página é escrito à mão;
  - `EMP-1-02-variacao.ofx`: uma `PAGTO ALUGUEL` vira `PAGTO ALUGUEL SALA`, para a CLA-02. O gabarito dele vem junto.
- **`score`:** lê o quadro de revisão pela API e compara com o gabarito, tirando os pontos do código (`2.1.02` → `2102`).
- **`preview`:** mostra as descrições do arquivo como a IA as recebe, no nível de `NAME_PROTECTION_LEVEL`.
- **Cookie:** o cliente HTTP do `setup` guarda o cookie `lastro_session` e o manda no cabeçalho `Cookie` à mão. O cookie é `Secure`, e o `http.cookiejar` não o reenvia por `http://` (risco 8 do relatório).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O `setup` monta o cadastro e para no primeiro erro | API com banco zerado → ESC-1 (`chefe_1`, `contador_a`, `contador_b`), ESC-2 (`chefe_2`, `contador_x`), EMP-1 com 2 contas e 2 sócios atribuído a `contador_a`, EMP-2 a `contador_b`, EMP-9 a `contador_x`; rodar de novo → "O ambiente já está pronto. Nada foi alterado." |
| c2 | As senhas só vêm de variável de ambiente | Sem `LASTRO_DEMO_SENHA` → "Defina a senha da demo na variável LASTRO_DEMO_SENHA." e saída 2; com ela, a senha não aparece em nenhuma saída |
| c3 | Os arquivos de demonstração são determinísticos | `hx demo ofx` duas vezes → arquivos idênticos byte a byte; `EMP-1-01.pdf` começa com `%PDF-1.4` e não contém CPF, CNPJ nem nome; `EMP-1-02-variacao.ofx` com 19 transações, mesma soma (-1521122) e mesmo saldo final (-377578) do original; `hx check-clean` → 0 achados |
| c4 | O `score` conta acertos por origem | Quadro falso com as 30 linhas do `EMP-1-01`: 13 `regra` certas, 11 `ia` certas, 2 `ia` erradas, 4 "não sei" (3 PIX de contraparte e 1 TED, que no gabarito são `9999`) → "Regra 13/13 · Histórico 0/0 · Parecidas 0/0 · IA 11/13 · Transitória sem chute 4/4 · Total 28/30" |
| c5 | O `preview` mostra o texto anonimizado e nada sensível | `fixtures/ofx/EMP-1-01.ofx` → 30 linhas; a TED sai `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]`; `check-clean` na saída gravada → 0 achados |

**Prova:** `tests/harness/test_demo_tools.py`, com a API em processo, como os testes de rota existentes.

### 9.9 IA-05 — Chamar o provedor de IA pela porta `LLMClient`

- **Módulo:** ai. **Requisitos:** RF-CLA-05, RF-SEG-03. **Depende de:** IA-02, NUC-04 (`httpx`). **Esforço:** 4–6 h. **Dono:** caio-nascime (autor da IA-02).

**Escopo:**
- **`ai/provider.py`:** `OpenAICompatibleClient(base_url, api_key, model, timeout_seconds, transport=None, cache_dir=None, sleep=time.sleep)` implementa `LLMClient.suggest`. Faz `POST {base_url}/chat/completions` com `Authorization: Bearer`. Serve para o Gemini (`https://generativelanguage.googleapis.com/v1beta/openai/`) e para o Groq (`https://api.groq.com/openai/v1`).
- **`ai/prompt.py`:** `PROMPT_VERSION = "v1"`, `build_messages(request) -> list[dict]` e `parse_answers(text, expected) -> list[str | None]`.
- **`ai.service.build_llm_client(settings) -> LLMClient | None`.**
- **Configuração em `core/config.py`** (com `.env.example` sem valor real):
  - `LASTRO_LLM_BASE_URL`, `LASTRO_LLM_MODEL`, `LASTRO_LLM_API_KEY` (`SecretStr`);
  - `LASTRO_LLM_TIMEOUT` (segundos, padrão 15, inteiro de 1 a 120);
  - `LASTRO_LLM_CACHE_DIR` (opcional).
- **Cache:** `.cache/` entra no `.gitignore`.
- **Medição:** `tools/medir_ia.py --gabarito fixtures/gabaritos/EMP-1-01.json --cadastro fixtures/cadastro.json`. Lê as descrições e o plano do gabarito (não depende da LEI-01), tira as linhas de palavra-chave, chama o provedor configurado pelo `suggest_accounts` e imprime por família: enviadas, acertos, "não sei" e tempo. Roda à mão, com chave; nunca no `hx verify`.

**Prompt v1** (sistema, fixo no código):

> Você classifica movimentações bancárias de uma empresa brasileira no plano de contas dela. Para cada movimentação numerada, escolha o código de UMA conta da lista de contas, ou responda null quando não tiver segurança. Nunca invente código fora da lista. Valor negativo é saída de dinheiro; positivo é entrada. Textos entre colchetes, como [CPF], e nomes como PESSOA_001 ou EMPRESA_001 substituem dados removidos. Responda apenas com JSON no formato {"respostas": [...]}, com exatamente N itens, na mesma ordem das movimentações.

A mensagem do usuário traz as contas, uma por linha (`4101 | Despesas bancárias`), e as movimentações numeradas (`1 | -611,63 | TARIFA PACOTE SERVICOS`). O valor é formatado a partir dos centavos, sem `float`. A requisição usa `temperature: 0`.

**Regras de negócio:**
- **Sem chave:** a IA fica desligada e a API sobe.
- **Falha (timeout, 429 ou 5xx):** tenta de novo uma vez depois de 2 s. Se falhar de novo, devolve `None` para o lote e registra só o tipo do erro e as contagens.
- **Resposta malformada ou com quantidade errada:** levanta `InvalidLLMResponseError`, e a CLA-01 trata como "não sei".
- **Cache:** a chave é o SHA-256 de (modelo, `PROMPT_VERSION`, pedido canônico). O arquivo guarda só a lista de respostas (códigos), nunca o texto. No acerto, não chama a rede e registra "ia: resposta do cache". Grava só depois de sucesso.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Sem chave, a IA fica desligada e a API sobe | `LASTRO_LLM_API_KEY` ausente → `build_llm_client` devolve `None`; `GET /health` → 200 |
| c2 | O corpo enviado contém só o pedido anonimizado | Transporte falso que grava o corpo; pedido com 3 descrições e 13 contas → `model`, `temperature` 0, `messages` com o prompt v1 e as 13 contas; sem `firm_id`, `client_id`, CPF, CNPJ, agência nem conta |
| c3 | Lê a resposta em vários formatos | `{"respostas":["4103",null,"2101"]}` → `["4103", None, "2101"]`; `["4103",null,"2101"]` → igual; o mesmo dentro de um bloco de código json → igual; `"nao sei"` como item → `None` |
| c4 | Falha ou demora vira "não sei" para o lote, sem derrubar nada | Transporte falso com timeout duas vezes → 3 × `None`, 2 chamadas, espera falsa de 2 s; 500 e depois 200 → usa a segunda; no log, só "ia: falha TimeoutException em 3 entradas" (sem texto nem chave) |
| c5 | Resposta malformada ou de tamanho errado é recusada | Texto livre ou 2 itens para 3 entradas → `InvalidLLMResponseError` |
| c6 | O cache evita chamada repetida e não guarda texto | Com `cache_dir`, o mesmo pedido duas vezes → 1 chamada ao transporte; o arquivo do cache contém só `{"respostas": [...]}`; outro modelo ou outro `PROMPT_VERSION` → nova chamada |
| c7 | A chave nunca vaza | Chave de teste `chave-de-teste-ia05`; em logs, exceções e no `repr` do cliente → não aparece |
| c8 | O script de medição funciona com transporte falso | `medir_ia.py` com transporte falso que responde a conta do gabarito nas 13 linhas acertáveis e `null` nas 4 da transitória → "Enviadas 17 · Acertos 13/13 · Não sei nas linhas da transitória 4/4 · Tempo …"; saída 0 |

**Prova:** `tests/ai/test_ai_provider_adapter.py` e `tests/ai/test_ai_medir.py`. **Nenhum teste chama o provedor.**

**Escolha do modelo (quarta, 12h):** rodar o `medir_ia.py` com os dois provedores e registrar na D1 o acerto, o tempo e o modelo escolhido. Os nomes atuais dos modelos estão no painel de cada provedor.

### 9.10 ENV-01 — Receber, conferir e gravar o extrato (núcleo do envio)

- **Módulo:** uploads (serviço e repositório, **sem rota**). **Requisitos:** RF-LEI-05, RF-AVI-01. **Depende de:** DB-05, LEI-01, CAD-04. **Esforço:** 4–6 h. **Dono:** guin409.
- **Serviço:** `receive_statement(db, scope, bank_account_id, filename, data, now)`, mais `list_transactions`, `list_uploads` e `set_classification_state` (seção 6). Lê o arquivo e o tamanho, mas não autoriza (R1).
- **Sem conferência de saldo (D-G):** o saldo final do arquivo é guardado como informação e nunca recusa nada. Um extrato com linha faltando **é recebido**; isso é uma limitação conhecida da demo, e o c2 a deixa escrita num teste para ninguém achar que está coberta.

**Ordem das verificações.** As recusas de 1 a 6 não gravam nada; só o passo 7 grava.
1. Tamanho até `LASTRO_ENVIO_MB` (padrão 20).
2. A conta pertence ao cliente e está em uso no mês (`first_month` e `last_month` da CAD-04).
3. `read_ofx`.
4. O banco do arquivo é o da conta; sem banco no arquivo, segue com aviso.
5. Todas as datas das movimentações estão no mês da competência.
6. O SHA-256 é igual ao de um envio desta conta → duplicado; já existe extrato da conta no mês → já recebido.
7. Grava o envio, o extrato e as movimentações numa transação só (FITID repetido em outro mês da mesma conta é ignorado e contado).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O extrato aceito é gravado com as movimentações | Escopo de link do EMP-1 em 10/2026, "Conta movimento", `EMP-1-01.ofx` → recebido; 30 novas; extrato com banco 001, de 01/10 a 31/10, saldo final -1000033, soma -2021425, classificação `aguardando`; envio com origem `link`, `link_id` e SHA-256; mensagem "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!" |
| c2 | O saldo do arquivo é só informação (limitação da demo, D-G) | OFX sem `LEDGERBAL` → recebido, `saldo_final_centavos` nulo, sem aviso; o `EMP-1-01.ofx` sem a linha `F220920002` (montado em `tmp_path`) → **recebido** com 29 movimentações. O nome do teste diz que a conferência de saldo é da VAL-01 (P2) |
| c3 | O mesmo arquivo duas vezes não duplica | Reenviar o `EMP-1-01.ofx` de c1 → `duplicate_file`, "Este arquivo já foi recebido em 02/12/2026 às 14:05. Nada foi duplicado." (data e hora de c1, no fuso de São Paulo); 30 movimentações continuam 30 |
| c4 | Outro arquivo da mesma conta e mês é recusado (D10) | Depois de c1, um OFX diferente de 10/2026 para a "Conta movimento" → `already_received`, "Já recebemos o extrato de 10/2026 da Conta movimento. Se precisar trocar, fale com o seu contador." |
| c5 | O banco do arquivo tem de ser o da conta | `EMP-1-02.ofx` (077) para a "Conta movimento" (001) → `wrong_bank`, "Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa." |
| c6 | O mês do arquivo tem de ser o da competência | `EMP-1-01.ofx` num escopo de 11/2026 → `wrong_period`, "Este extrato tem movimentações de 10/2026, mas o envio é para 11/2026. Exporte o mês certo." |
| c7 | Arquivo ilegível, grande demais ou de outra conta é recusado sem gravar | PDF → `unreadable` com a mensagem da LEI-01; 21 MiB → `too_large`, "O arquivo passa de 20 MB. Exporte um período menor."; conta do EMP-2 → `wrong_account`, "Escolha uma das contas bancárias deste cliente."; em todos, nenhuma linha em `envio`, `extrato` nem `movimentacao` |
| c8 | Listagens para a revisão e a integração | Depois de c1: `list_transactions(statement_id=…)` → 30 `StoredTransaction` na ordem do arquivo; `list_uploads(…, 10/2026)` → 1 envio, com extrato, 30 linhas, saldo final -1000033, `aguardando`; sessão do ESC-2 → `[]` |

**Prova:** `tests/uploads/test_uploads_receive.py`.

### 9.11 CLA-01 — Classificar por palavra-chave, histórico e IA, só com conta do plano

- **Módulo:** classification. **Requisitos:** RF-CLA-01, RF-CLA-02a, RF-CLA-03, RF-CLA-05, RF-CLA-06, RF-CLA-09, RF-CLA-10, RF-APR-02, RF-APR-03. **Depende de:** DB-05, IA-02, IA-06. **Esforço:** 6–8 h. **Dono:** arthurlleite.
- **Serviço** (recebe tudo por parâmetro): `classify_transactions`, `learn` e `current_suggestions` (seção 6). Funções puras: `normalize_pattern(description) -> str` e `match_rule_kind(description) -> RuleKind | None`.

**Regras de negócio:**
- **Normalização (D6):** maiúsculas, sem acento, sem dígitos, sem pontuação e espaços simples. `Pagto Aluguel - Out/2026` → `PAGTO ALUGUEL OUT`.
- **Camada 1, palavra-chave**, por palavra inteira na descrição normalizada:

  | Tipo | Palavras |
  |---|---|
  | `iof` | `IOF` |
  | `tax` (imposto) | `DARF`, `GPS`, `FGTS`; `DAS` só junto de `PAGTO`, `PAGAMENTO`, `PGTO`, `DEB`, `SIMPLES` ou `MEI`, porque "DAS" também é conector de nome |
  | `investment` | `APLICACAO`, `RESGATE` |
  | `bank_fee` | `TARIFA`, `TAR` |

  - Precedência quando dois tipos casam: `iof` → `tax` → `investment` → `bank_fee`.
  - A conta vem de `rule_accounts` e precisa ser analítica do plano.
  - Tipo reconhecido sem conta passa para a próxima camada e grava `missing_rule_kind` (RF-CLA-10).
- **Camada 2, histórico:** regra ativa do cliente com o mesmo padrão, cuja conta ainda é analítica do plano.
- **Camada 3, parecidas:** entra pela CLA-02. Sem ela, a camada é pulada.
- **Camada 4, IA:** só o que sobrou, numa chamada por cliente:
  - `ai.service.suggest_accounts` com as contas **analíticas** (`kind == "A"`) e os sócios;
  - chamada fora do loop de eventos (`anyio.to_thread.run_sync`), porque a porta é síncrona;
  - sem `llm_client`, nada vai à IA;
  - `InvalidLLMResponseError` ou qualquer exceção do cliente → "não sei" para o lote e `ai_failed` true;
  - código desconhecido já vira `None` no gateway.
- **Confiança (D4):** regra e histórico alta; IA média; nenhuma baixa.
- **Gravação:** uma `sugestao` atual por movimentação. Reclassificar marca a anterior como `atual = false`, na mesma transação.
- **`learn`:** desativa a regra ativa do padrão e cria a nova, em uma transação. O padrão vazio depois da normalização é ignorado.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Palavra-chave com conta configurada resolve com confiança alta | As 30 linhas do `EMP-1-01`, contas do plano do EMP-1, `rule_accounts` {`bank_fee`: `4101`, `tax`: `2102`}, IA falsa "não sei" → 6 `TARIFA PACOTE SERVICOS` em `4101` e 7 `PAGTO DARF IMPOSTOS` em `2102`, origem `regra`, confiança `alta` |
| c2 | Tipo reconhecido sem conta passa adiante e fica marcado | `rule_accounts` vazio → nenhuma sugestão `regra`; as 13 chegam à IA falsa; cada uma com `missing_rule_kind` (`bank_fee` ou `tax`) |
| c3 | O histórico resolve antes da IA, ignorando dígitos | `learn("BOLETO PAGO FORNECEDOR 22", "2101")` e depois a linha `BOLETO PAGO FORNECEDOR 37` → `2101`, `historico`, `alta`; a IA falsa não recebe essa linha |
| c4 | A IA recebe só o que sobrou, só analíticas e só texto anonimizado | Depois de c1, a IA falsa recebe 17 entradas e 13 contas, nenhuma `S`; a entrada da TED é `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]`; `PAGTO ALUGUEL` chega legível |
| c5 | Resposta da IA vira sugestão ou "não sei" | IA falsa responde `4103` para `CONTA ENERGIA` → `ia`, `media`; responde `41` (grupo) ou `7777` (inexistente) → conta nula, `nenhuma`, `baixa` |
| c6 | Falha da IA não derruba a classificação | IA falsa que levanta `InvalidLLMResponseError` → as 13 `regra` gravadas, as 17 `nenhuma`, `ai_failed` true, nenhuma exceção para quem chamou; `llm_client` `None` → `ai_enabled` false, `sent_to_ai` 0 |
| c7 | O aprendizado é por cliente, e a correção substitui | `learn` de `PAGTO ALUGUEL` → `4102` no EMP-1; linha `PAGTO ALUGUEL` no EMP-2 → não usa a regra do EMP-1. `learn(… "4102")` e depois `learn(… "4103")` → uma regra ativa, com `4103` |
| c8 | "DAS" de nome não vira imposto, e a precedência vale | `PIX RECEBIDO MARIA DAS DORES TESTE` → não é imposto; `PAGTO DAS SIMPLES` → `tax`; `TARIFA IOF` → `iof` |
| c9 | Reclassificar mantém uma única sugestão atual | Classificar a mesma movimentação duas vezes → 2 linhas em `sugestao`, só 1 com `atual = true` |

**Prova:** `tests/classification/test_classification_layers.py`, com IA falsa e o gabarito `EMP-1-01`. Nenhum teste chama rede.

### 9.12 CAD-08 — Gravar e ler as contas das regras automáticas do cliente (serviço e comando)

- **Módulo:** registry. **Requisitos:** RF-CLA-02a, RF-CLA-10. **Depende de:** DB-05, CAD-05. **Esforço:** 2–3 h. **Dono:** marrathomaz.
- **Escopo:**
  - `get_rule_accounts` e `set_rule_account` (seção 6), com o repositório da `conta_regra_cliente`.
  - Comando `python -m lastro.registry.rule_accounts --escritorio-id <uuid> --cliente-id <uuid> --tipo imposto --conta 2102`. Roda como `lastro_app`, sob `use_firm`, no estilo do ADM-01.
- **Migração fácil depois (D-E):** a tabela, o serviço e a leitura pela classificação são os definitivos. A CAD-09 só acrescenta `GET` e `PUT /clients/{id}/rule-accounts`, chamando as mesmas funções com a regra P-09. Não muda esquema nem dados.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Gravar e ler | EMP-1 com o plano sintético; `set` tarifa `4101` e imposto `2102` → `get` = {`bank_fee`: `4101`, `tax`: `2102`}; `iof` e `investment` ausentes |
| c2 | Só conta analítica do plano atual | `21` → `InvalidRuleAccountError` "A conta 21 é um grupo. Escolha uma conta analítica do plano do cliente."; `7777` → "A conta 7777 não está no plano do cliente."; EMP-2 sem plano → "Carregue o plano de contas do cliente antes de indicar as contas das regras." |
| c3 | Trocar a conta de um tipo substitui | `set` imposto `2102` e depois `2101` → `get` com `tax` = `2101` (uma linha só) |
| c4 | Nova carga do plano não exige remapear (P-11) | Novo plano sem `4101` → `get` = {`tax`: `2102`} (tarifa some porque a conta não existe mais); um plano com `4101` de novo → tarifa volta, sem regravar nada |
| c5 | O comando grava e avisa em português | Comando com tipo `imposto` e conta `2102` → saída 0, "Conta das regras de imposto do cliente: 2102 Impostos a recolher."; conta `21` → saída 1 com a mensagem de c2; cliente de outro escritório → saída 1, "Cliente não encontrado neste escritório." |
| c6 | Isolamento | `get` com sessão do ESC-2 para o EMP-1 → `{}` |

**Prova:** `tests/registry/test_registry_rule_accounts.py`.

### 9.13 ENV-02 — Receber o extrato que o cliente envia pelo link

- **Módulo:** api (`api/public_routes.py`), com o contrato `resolve_client_link` em access e `list_client_bank_accounts` em registry. **Requisitos:** RF-ENV-02 (um OFX por envio; PDF recusado com mensagem), RF-AVI-01, RF-AVI-02, RF-SEG-01. **Depende de:** ENV-01, ACE-05, NUC-04. **Esforço:** 3–5 h. **Dono:** camposs04 (autora da ACE-05).
- **Rotas:** `GET /publico/{code}/bank-accounts` e `POST /publico/{code}/statements` (multipart: `bank_account_id`, `file`).
- **Porta:**
  1. `resolve_client_link` → `use_firm` com o escritório do link.
  2. O escopo vem **só** do link (c8 da ACE-05): `UploadScope(origin=link, link_id, member_id=None)`.
  3. Chama `receive_statement` com o relógio `get_clock`.
  4. Mapeia a recusa para HTTP (seção 7).
- **A resposta ao cliente nunca traz:** ids de escritório ou cliente, CNPJ, sugestões ou classificação.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O cliente vê as contas do mês, sem nada sensível | Link do EMP-1 de 10/2026 → 200 `[{bank_account_id, nickname: "Conta movimento", bank_code: "001", bank_name: "Banco do Brasil S.A."}, {… "Conta reserva", "077", "Banco Inter S.A."}]`; sem `firm_id`, `client_id` nem CNPJ |
| c2 | Envio recebido | POST com a Conta movimento e `EMP-1-01.ofx` → 201 `{result: "recebido", message: "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!", transaction_count: 30}`; o envio tem origem `link` e o `link_id` do link |
| c3 | Arquivo errado volta com o que fazer, e o cliente tenta de novo pelo mesmo link | `EMP-1-01.pdf` → 422, título "Arquivo não aceito", detalhe "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."; nada gravado; depois o `EMP-1-01.ofx` → 201 |
| c4 | Link inválido, vencido ou invalidado recebe a mesma recusa | Os três casos, no GET e no POST com arquivo válido → 404, título "Link inválido", detalhe "Este link não vale mais. Peça um novo ao seu contador.", corpos idênticos; nenhuma linha em `envio` |
| c5 | Conta de outro cliente não serve | `bank_account_id` de uma conta do EMP-2 (mesmo escritório) → 422, "Escolha uma das contas da lista."; nada gravado |
| c6 | As recusas do núcleo saem com o status certo | `EMP-1-02.ofx` (077) na Conta movimento → 422 com o texto de `wrong_bank`; 21 MiB → 413; mesmo arquivo de novo → 409; arquivo de 11/2026 → 422 |
| c7 | Dois links da mesma competência levam ao mesmo lugar | Dois links de 10/2026; envio pelo segundo depois do recebido pelo primeiro → 409 "Já recebemos o extrato de 10/2026 da Conta movimento…" |

**Prova:** `tests/uploads/test_uploads_public_link.py`.

### 9.14 WEB-03 — Gerar o link no front

- **Módulo:** web. **Requisitos:** RF-ENV-01, RF-SEG-01, RF-AVI-02. **Depende de:** WEB-02, ACE-05. **Esforço:** 2–3 h. **Dono:** jvsauma.
- **Escopo:** na página do cliente:
  - escolher a competência (padrão: o mês anterior ao atual, no formato "MM/AAAA");
  - "Gerar link do mês", com a URL completa `${location.origin}/enviar/${code}`, o botão Copiar e a validade;
  - "Invalidar".
  
  O contador não digita nenhum valor de dinheiro (D-G).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Escolher a competência | Abrir a página em 01/12/2026 → competência "11/2026" já escolhida; trocar para "10/2026" → o POST leva `{period: "10/2026"}`; "13/2026" → "Escolha um mês válido." sem chamar a API |
| c2 | Gerar e copiar o link | API falsa responde `{code: "abc…", expires_at: 2026-12-10T…}` → mostra `http://localhost:5173/enviar/abc…`, "Vale até 10/12/2026" e copia ao clicar |
| c3 | Invalidar | Clicar em Invalidar → DELETE `/clients/{id}/links/{link_id}` → "Link invalidado. Gere outro quando precisar." |
| c4 | Erros da API em português | 403 → "Atribua este cliente a você para fazer isso."; 422 da competência → o texto da API; falha de rede → "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo." |

**Prova:** Vitest, chamado por `tests/web/test_web_demo.py`.

### 9.15 HAR-07 — Completar o cadastro da demo com plano e contas das regras

- **Módulo:** harness. **Requisitos:** BD-07. **Depende de:** HAR-06, CAD-05, CAD-08. **Esforço:** 1–2 h. **Dono:** RaissaOliveira19.
- **Escopo:** o `hx demo setup` passa a fazer também:
  - carregar o plano TXT de cada cliente (rota da CAD-05);
  - gravar as contas das regras do EMP-1 (comando da CAD-08, com os ids lidos de `GET /session` e `GET /clients`).
- **O que se carrega:** só os passos novos, idempotentes.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O cadastro sai completo | Banco zerado → EMP-1 com 23 contas (13 analíticas), regras {tarifa `4101`, imposto `2102`}; EMP-2 e EMP-9 com plano |
| c2 | Rodar de novo não muda nada | Segunda execução → "O ambiente já está pronto. Nada foi alterado." |

**Prova:** `tests/harness/test_demo_tools.py` (mais dois testes).

### 9.16 REV-01 — Revisar as movimentações: listar, aceitar, trocar e marcar pendente

- **Módulo:** review, com rotas em `api/review_routes.py`. **Requisitos:** RF-REV-01, RF-REV-02, RF-APR-01, RF-APR-02, RF-APR-03, RF-CLA-06. **Depende de:** NUC-04 (`format_brl`), ENV-01, CLA-01, CAD-05. **Esforço:** 6–8 h. **Dono:** arthurlleite.
- **Rotas:** seção 7. O serviço junta `uploads.list_transactions` e `list_uploads`, `classification.current_suggestions`, `registry.list_ledger_accounts` e as revisões.

**Grupos (RF-REV-01).** Cada movimentação fica em exatamente um:
- **Pendentes:** a última revisão é "pendente", ou não há revisão e a sugestão não tem conta.
- **Prontas:** tem conta, sugerida ou escolhida pelo contador, e a última revisão não é "pendente".
- **Confirmadas pelo cliente:** sempre vazio na demo (vem com as perguntas, RF-PER).

**Situação de cada linha:** `a_revisar`, `aceita`, `trocada` ou `pendente`. O quadro mostra "revisadas X de Y".

**Ações:**
- **Aceitar:** exige sugestão atual com conta, ou troca anterior. Ensina o histórico com a origem `aceite`.
- **Trocar:** exige conta analítica do plano atual. Grava de/para e ensina com a origem `correcao`.
- **Pendente:** não ensina (D6).
- **Aceitar vários:** recebe os ids visíveis na tela (RF-REV-02: "afeta apenas o grupo visível"). É tudo ou nada: um id inválido, de outro cliente ou sem conta → nada é gravado.

**Quadro (`GET …/review?period=10/2026`):**
- `statements`: por conta, o extrato recebido no mês, com data e hora do envio, origem, total de linhas, saldo final segundo o banco (pode ser nulo; só informativo), estado da classificação e se a IA estava ligada.
- `groups`: `ready`, `client_confirmed` e `pending`, com `count` e `items`. Cada item tem `transaction_id`, `posted_on`, `amount_cents`, `description`, `bank_account_nickname`, `account_code`, `account_name`, `source`, `confidence` e `state`.
- `reviewed_count` e `total_count`.
- `notices`, por exemplo "Falta indicar a conta de imposto deste cliente: 7 movimentações seguiram para as outras camadas." (RF-CLA-10).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Lista o mês em grupos, com origem, confiança e o extrato recebido | EMP-1 com o `EMP-1-01` classificado (13 `regra`, 17 `nenhuma`) → Prontas 13, Confirmadas 0, Pendentes 17; `statements` com "Conta movimento", origem `link`, 30 linhas, saldo final -1000033, `concluida`; revisadas 0 de 30 |
| c2 | Aceitar registra e ensina | Aceitar uma `PAGTO DARF IMPOSTOS` → 200, situação `aceita`; regra ativa `PAGTO DARF IMPOSTOS` → `2102`, origem `aceite`; revisadas 1 de 30 |
| c3 | Trocar registra de/para e ensina a conta nova | Trocar `PAGTO ALUGUEL` (sem sugestão) para `4102` → 200; revisão com de `null` e para `4102`; a linha passa para Prontas, `trocada`; regra ativa `PAGTO ALUGUEL` → `4102`, origem `correcao` |
| c4 | Pendente não ensina | Marcar `PIX RECEBIDO CONTRAPARTE 90` como pendente → 200; continua em Pendentes, situação `pendente`; nenhuma regra para `PIX RECEBIDO CONTRAPARTE` |
| c5 | Aceitar vários é tudo ou nada | Aceitar os 13 ids de origem `regra` → 200 `{accepted: 13}`, 2 regras (tarifa e DARF). Lote com 12 válidos e 1 sem conta → 422, "A movimentação de 01/10/2026 (R$ -486,26) não tem conta sugerida. Escolha uma conta ou deixe pendente."; nada gravado |
| c6 | Só conta analítica do plano | Trocar para `41` → 422, "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente."; para `7777` → 422, "A conta 7777 não está no plano do cliente."; aceitar linha sem sugestão → 422, "Esta movimentação não tem conta sugerida. Escolha uma conta ou deixe pendente." |
| c7 | Acesso pela P-09, inclusive no lote | `contador_b` → 404; `chefe_1` não atribuído → 403; lote com um id do EMP-2 → 404, nada gravado; sem sessão → 401 |

**Prova:** `tests/review/test_review_transactions.py`.

### 9.17 INT-01 — Classificar o extrato logo depois do envio

- **Módulo:** api (`api/statement_flow.py`; não toca tabela, I-7). **Requisitos:** RF-CLA-05, RF-SEG-03. **Depende de:** ENV-02, CLA-01, IA-05, CAD-05, CAD-08. **Esforço:** 4–5 h. **Dono:** caio-nascime.
- **Escopo:**
  - `classify_statement(database, settings, firm_id, client_id, statement_id)`. Abre a **própria sessão** (a da requisição já fechou), faz `use_firm` e busca as transações ainda **não revisadas** do extrato, as contas, as contas das regras e os sócios (`registry.partner_names`, que a INT-01 acrescenta se a CAD-07 não expuser). Depois monta o `llm_client`, chama `classify_transactions` e grava o estado da classificação.
  - A porta pública da ENV-02 agenda essa função com `BackgroundTasks` só quando o extrato é gravado (D7).
  - Rota `POST /clients/{id}/statements/{statement_id}/classify` para o contador classificar de novo.
  - Inclui o **teste de ponta a ponta da demo**.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Extrato recebido já sai classificado | Ambiente da HAR-07, IA falsa "não sei"; cliente envia o `EMP-1-01` pelo link → 201; depois, o quadro da REV-01 tem 13 `regra` e 17 `nenhuma`; `extrato.classificacao` `concluida`, `ia_ligada` true |
| c2 | Arquivo recusado não classifica nem chama a IA | `EMP-1-01.pdf` → 422; a IA falsa recebeu 0 chamadas; nenhuma `sugestao` |
| c3 | Sem IA configurada, o fluxo segue | Sem `LASTRO_LLM_API_KEY` → mesmo resultado de c1 com `ia_ligada` false; o quadro mostra "Classificação automática da IA desligada." |
| c4 | Falha da IA não afeta o envio | IA falsa que demora além do timeout → o envio continua 201; 17 `nenhuma`; o log tem só o tipo do erro |
| c5 | Classificar de novo não mexe no que foi revisado | Depois de aceitar 13 e trocar 1, IA falsa nova que acerta tudo; POST `…/classify` → 200 `{regra: 0, historico: 0, ia: 16, nenhuma: 0}` (só as 16 não revisadas), as 14 revisadas sem mudança, uma sugestão atual por linha |
| c6 | A rota de reclassificar segue a P-09 | `contador_b` → 404; `chefe_1` não atribuído → 403; extrato de outro cliente → 404 |
| c7 | O pedido que sai para a IA está anonimizado de ponta a ponta | A IA falsa grava o pedido → nenhum CPF, CNPJ, agência, conta, `firm_id`, `client_id` nem nome de sócio; a TED sai como na IA-06 c4 |

**Prova:** `tests/api/test_api_demo_flow.py`.

### 9.18 WEB-04 — Enviar o extrato pelo link no front (página do cliente)

- **Módulo:** web (`/enviar/$token`, em `pages/client/ClientUpload.tsx`). **Requisitos:** RF-ENV-02, RF-AVI-01, RF-AVI-02. **Depende de:** WEB-02, ENV-02. **Esforço:** 3–4 h. **Dono:** camposs04.
- **Escopo:** tela pensada para celular. O fluxo é:
  1. Abre o link (`GET /publico/{code}`) e mostra o nome do cliente e a competência.
  2. Lista as contas (`GET /publico/{code}/bank-accounts`).
  3. Recebe o arquivo (`accept=".ofx"`) e envia (POST multipart), usando os componentes da WEB-02.
  4. Mostra o resultado (recebido ou o texto da recusa) e permite enviar outro arquivo.
- **O que a tela não usa:** cookie nem sessão.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Abre o link | API falsa → "CLIENTE SINTETICO 1 · Extrato de 10/2026 · Este link vale até 10/12/2026" |
| c2 | Link inválido | 404 → "Este link não vale mais. Peça um novo ao seu contador." e nenhum formulário |
| c3 | Envio recebido e recusado | 201 → a mensagem de sucesso e "Enviar outro extrato"; 422 do PDF → a mensagem da LEI-01 vinda da API e o formulário de novo, com a mesma conta escolhida |
| c4 | Exige conta e arquivo e mostra a recusa do servidor | Sem conta → "Escolha a conta bancária."; 422 de banco errado → "Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa."; 413 → "O arquivo passa de 20 MB. Exporte um período menor." |

**Prova:** Vitest, chamado por `tests/web/test_web_demo.py`.

### 9.19 WEB-05 — Revisar as movimentações no front

- **Módulo:** web (`/contador/clientes/$clientId/revisao/$period`). **Requisitos:** RF-REV-01, RF-REV-02, RF-CLA-06, RF-AVI-02. **Depende de:** WEB-02, REV-01. **Esforço:** 4–5 h. **Dono:** jvsauma.
- **Escopo:** liga o `ReviewBoard` da WEB-02 às rotas da REV-01 e da INT-01 (`pnpm run gerar:api` depois do merge).
  - Cabeçalho por conta: extrato recebido (data, linhas e "saldo final segundo o banco", só informativo); classificação concluída ou aguardando; IA ligada ou desligada; botão "Classificar de novo". Nenhuma frase do tipo "saldo confere" (D-G).
  - Filtro por origem dentro de Prontas.
  - "Aceitar selecionadas".
  - Troca de uma linha com seletor das contas **analíticas** (`GET /chart-of-accounts`, filtrando `kind == "A"`).
  - "Deixar pendente".
- **Antes do merge da REV-01:** dá para começar na quarta, 18h, gerando os tipos localmente a partir da branch da REV-01. O merge da WEB-05 só acontece depois do Corte D.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Mostra o quadro | API falsa → "Prontas (13)", "Confirmadas pelo cliente (0)", "Pendentes (17)", "Revisadas 0 de 30", "Conta movimento: 30 movimentações · saldo final segundo o banco R$ -10.000,33" |
| c2 | Aceitar selecionadas | Filtrar origem "regra", selecionar todas e aceitar → 1 chamada a `review/accept` com 13 ids; o quadro recarrega |
| c3 | Trocar e deixar pendente | Trocar uma linha escolhendo "4102 Aluguel" → 1 chamada a `…/review` com `{action: "trocar", account_code: "4102"}`; o seletor não mostra grupos; "Deixar pendente" → `{action: "pendente"}` |
| c4 | Classificar de novo e erros | Botão → POST `…/classify`; 422 da troca → o texto da API; falha de rede → "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo." |

**Prova:** Vitest, chamado por `tests/web/test_web_demo.py`.

### 9.20 CLA-02 (P1) — Sugerir pela movimentação parecida

- **Módulo:** classification. **Requisitos:** RF-CLA-04. **Depende de:** CLA-01. **Esforço:** 2–3 h. **Dono:** marrathomaz.
- **Regra (D15):** compara o padrão normalizado com as regras ativas do cliente por trigramas, como o `pg_trgm` (palavras com dois espaços antes e um depois). A semelhança é o índice de Jaccard. Sugere se a maior semelhança for ≥ 0,6 e houver um único melhor. A origem é `parecidas` e a confiança é `media`. A camada fica entre o histórico e a IA.

**Semelhanças medidas:**

| Par | Semelhança |
|---|---|
| `PAGTO ALUGUEL` × `PAGTO ALUGUEL SALA` | 0,74 |
| `CONTA ENERGIA` × `CONTA ENERGIA ELETRICA` | 0,64 |
| `PIX RECEBIDO CLIENTE` × `PIX RECEBIDO CONTRAPARTE` | 0,48 |
| `PAGTO ALUGUEL` × `PAGTO DARF IMPOSTOS` | 0,21 |

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Parecida resolve antes da IA | Regra `PAGTO ALUGUEL` → `4102`; linha `PAGTO ALUGUEL SALA` → `4102`, `parecidas`, `media`; a IA falsa não recebe a linha |
| c2 | Abaixo do limite não sugere | Regra `PIX RECEBIDO CLIENTE` → `1103`; linha `PIX RECEBIDO CONTRAPARTE 90` → segue para a IA |
| c3 | Empate não sugere | Duas regras com a mesma semelhança máxima e contas diferentes → segue para a IA |
| c4 | No segundo extrato com variação | `EMP-1-02-variacao` depois da revisão do `EMP-1-01` → 3 `regra`, 12 `historico`, 1 `parecidas`, 3 para a IA |

**Prova:** `tests/classification/test_classification_similar.py`.

### 9.21 INT-02 (P1) — Provar que o segundo extrato usa o que foi revisado

- **Módulo:** api (teste de ponta a ponta). **Requisitos:** RF-APR-01, RF-APR-02, RF-CLA-05. **Depende de:** INT-01, REV-01. **Esforço:** 1–2 h. **Dono:** RaissaOliveira19.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O segundo extrato vem do histórico e quase não usa a IA | Revisar o `EMP-1-01`: aceitar as 13 `regra` e trocar as 13 linhas acertáveis para a conta do gabarito, deixando pendentes os 3 PIX de contraparte e a TED. Depois, o cliente envia o `EMP-1-02` pela Conta reserva → 19 linhas: 3 `regra`, 13 `historico`, 3 enviadas à IA; a IA falsa recebe exatamente 3 entradas |
| c2 | O placar confere | `hx demo score` → histórico 13/13 |

**Prova:** `tests/api/test_api_demo_flow.py` (mais dois testes).

### 9.22 ENV-03 (P1) — Receber o extrato enviado pelo contador (plano B)

- **Módulo:** api (`api/statement_routes.py`). **Requisitos:** RF-ENV-02 (porta interna). **Depende de:** ENV-01, NUC-04. **Esforço:** 2–3 h. **Dono:** guin409.
- **Escopo:** `POST /clients/{id}/statements` (multipart: `bank_account_id`, `period`, `file`), com P-09, `UploadScope(origin=accountant, member_id)` e a competência criada se não existir. Para isso, expõe a função "cria ou reaproveita" do repositório da ACE-05 como `access.service.ensure_period` (contrato novo). Se a INT-01 já estiver mergeada, agenda a classificação igual à porta pública.
- **Por que P1:** se a página do cliente falhar ao vivo, o contador envia o mesmo arquivo e o resto do roteiro segue.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | O contador envia | `contador_a`, Conta movimento, "10/2026", `EMP-1-01.ofx` → 201; envio com origem `contador` e `enviado_por` |
| c2 | P-09 e recusas iguais às da porta pública | `contador_b` → 404; `chefe_1` não atribuído → 403; PDF → 422; repetido → 409 |

**Prova:** `tests/uploads/test_uploads_accountant_upload.py`.

### 9.23 P2 (depois da demo)

- **ACE-06:** não existe mais; os critérios c9 a c11 já estão na ACE-05 (`passing`). Linha mantida só como histórico da v0.3.
- **CAD-09:** `GET` e `PUT /clients/{id}/rule-accounts`, com P-09, chamando `get_rule_accounts` e `set_rule_account`. Usa as mesmas mensagens da CAD-08 c2.
- **VAL-01 — Conferir o saldo do extrato pelo saldo de abertura e pelo mês anterior.** Volta depois da banca (D-G). Registrado aqui para a ideia não se perder; o `plan.md` dela revisita tudo.
  - **Saldo inicial do mês:** o saldo final do extrato do mês anterior da mesma conta, já conferido (RF-VAL-03). No primeiro mês, o **saldo de abertura** que o contador informa uma vez, no cadastro da conta bancária (valor e data), e não a cada link.
  - **Balança:** saldo inicial + soma das movimentações = saldo final do arquivo, em inteiros. Se não fecha, reprova com a diferença e o que fazer (o texto da v0.2 serve).
  - **Quando não há base confiável, não aprova nem reprova:** o extrato fica "aguardando saldo inicial" e o contador informa o número naquele momento, já com o extrato na mão. Casos: mês pulado, envio fora de ordem, saldo final do mês anterior com data diferente do fim do mês, conta sem saldo de abertura.
  - **Correção:** trocar o saldo de abertura reabre a conferência dos meses seguintes. A mensagem de reprovação diz quando a diferença é igual em todos os meses (sinal de saldo de abertura errado).
  - **Dados:** migração própria com o saldo de abertura, `extrato.saldo_inicial_centavos`, o resultado da conferência e `envio.resultado` e `envio.mensagem` (tentativa reprovada registrada). Nada da 0009 muda de tipo ou de nome.
  - **Testes que já se sabe que precisa:** o `EMP-1-01` sem a linha `F220920002` reprova com diferença de R$ 1.598,58; o mês seguinte da mesma conta usa o saldo final aprovado do mês anterior (o `EMP-1-02` é de outra conta, então precisa de uma fixture nova de 11/2026); mês pulado fica aguardando; correção da abertura reabre o mês seguinte. O c2 da ENV-01 muda de "recebido" para "reprovado".

---

## 10. Caminho crítico e calendário

```
Qua 08h        Qua 12h       Qua 14h        Qua 22h             Qui madrugada     Qui 11h
DB-05 (João) ─────────────────► (merge 14h)
LEI-01 (Arthur, 08–12h) ─┐
HAR-06 (Raissa, 08–12h) ─┤
IA-05 (Caio, 10–12h) ────┤
                         ├─► ENV-01 (Júlia, 13–22h) ──┐
                         └─► CLA-01 (Guilherme, 13h→) ─┼─► INT-01 (Caio, 19h→) ─► REV-01 (João → Qui 10h) ─► WEB-05 (Arthur, Qui 07–11h)
WEB-02 (João, 15h→) ──────────────────────────────────┘                                   WEB-04 (Raissa, Qui 07–11h)
CAD-05 (Thomaz) ──────► (merge antes de ENV-01 e CLA-01)
```

**Caminho crítico:** DB-05 → ENV-01 e CLA-01 → INT-01 → REV-01 → WEB-05. Atrasou um elo, o corte é na ponta: a WEB-05 sai e a revisão é feita pelo `/docs`.

**Marcos:**

| Quando | Marco | Se não sair |
|---|---|---|
| **Antes de Qua 08h** | Fichas e contexto mergeados na `developer` (hoje só existem em `fichas-da-demo/`); PRs #104 (ACE-05) e #105 (CAD-05) aprovados e mergeados; branches `feat/*` antigas apagadas | Sem o merge das fichas, nenhum `hx feature start` das novas funciona |
| **Qua 08h** | `start` de DB-05 (João), LEI-01 (Arthur) e HAR-06 (Raissa); `/planejar` e aprovação do plano em até 15 min | — |
| **Qua 10h** | IA-05 (Caio) começa; move o `httpx` para o grupo principal no próprio PR (a imagem `runtime` do `api` usa `--no-dev`) | — |
| **Qua 12h** | LEI-01, HAR-06 e IA-05 mergeadas; `medir_ia.py` nos dois provedores; registrar D1 | Sem modelo bom: a IA fica desligada e a demo diz isso |
| **Qua 13h** | `start` de ENV-01 (Júlia) e CLA-01 (Guilherme), empilhadas sobre a DB-05 | A CLA-01 reusa `LedgerAccountSummary` e `list_current_chart_accounts` da CAD-05 e só acrescenta `list_ledger_accounts` |
| **Qua 14h · Corte A** | DB-05 mergeada | **Se não entrar até 15h**, REV-01 passa para Caio ou Guilherme |
| **Qua 15h** | `start` de WEB-02 (João), com a parte do link empilhada sobre a ACE-05 | — |
| **Qua 19h** | `start` de INT-01 (Caio) sobre ENV-01, CLA-01 e CAD-05 | — |
| **Qua 22h · Corte B** | ENV-01 mergeada; smoke 1 (22h) | Sem ENV-01 às 22h, o envio pelo cliente vira demonstração gravada |
| **Qua 23h59** | Congela o back-end P0; só correção com PR revisado | — |
| **Qui madrugada** | CLA-01 e INT-01 mergeadas → `start` de REV-01 (Caio, com a INT-01 mergeada e a branch local apagada) | REV-01 tarde: WEB-05 sai |
| **Qui 06h** | Smoke 2 | — |
| **Qui 07h–11h** | WEB-04 (Raissa) e WEB-05 (Arthur); CAD-06 e ACE-04 só se sobrar tempo | Corte: CAD-06 e ACE-04 |
| **Qui 10h** | REV-01 mergeada; smoke 3; ensaio 1 em banco zerado, cronometrado | — |
| **Qui 11h** | Correções críticas; gravar o vídeo da demo (plano C) | — |
| **Qui 12h** | Congelamento total; ensaio 2 | — |
| **Qui 13h** | Entrega | — |

---

## 11. Quem faz o quê (premissas de disponibilidade, confirmar)

Cada pessoa trabalha com uma ficha por vez (WIP=1, local). Quem sai deixa no PR uma nota de 3 linhas (o que está verde, o que falta, o próximo comando). Ninguém aprova o próprio PR; quem aprova: manhã Raissa e Arthur; tarde João e Júlia; noite Guilherme e Caio.

| Pessoa | Disponibilidade (a confirmar) | Sequência |
|---|---|---|
| caio-nascime | Não pode das 12h às 19h; trabalha no início e no fim | **Integrador** → IA-05 (Qua 10–12h) → INT-01 (Qua 19h → madrugada) → REV-01 (madrugada → Qui 10h) → ensaio |
| jvsauma (João) | Carga alta; manhã e tarde, não à noite | DB-05 → WEB-02 (a REV-01 passou para o Caio em 02/12) |
| camposs04 (Júlia) | Média; tarde | ENV-01 (a ACE-05 já está pronta, PR #104); livre depois: CAD-06 ou ACE-04 |
| RaissaOliveira19 | Alta; manhã, features iniciais | HAR-06 → WEB-04 → CAD-06 (se sobrar) |
| guin409 (Guilherme) | Média; tarde e noite; preferência por banco, sem exclusividade | CLA-01 |
| arthurlleite | Baixa; manhã | ACE-03 (merge) → LEI-01 → WEB-05 |
| marrathomaz (Thomaz) | Baixa (~1 ficha); tarde | CAD-05 (PR #105 pronto) → ACE-04 (dono pode mudar) |

**Pontos fracos:** João acumula DB-05, WEB-02 e REV-01, todas no caminho crítico; Caio fica fora das 12h às 19h, justo quando ENV-01 e CLA-01 correm; a janela noturna de Júlia (ENV-01 até 22h) depende de ela estar disponível à noite.

---

## 12. Processo para caber no prazo

1. **Integrador (caio-nascime):**
   - garante que as 11 fichas e o contexto (`chore/fichas-da-demo`) estejam na `developer` antes de Qua 08h; as fichas já têm `responsavel` e um comando por critério em `verificacao`;
   - aprova planos e revisa PRs (quem aprova por turno: seção 11);
   - roda `cd web && pnpm run gerar:api` depois de cada merge com rota nova;
   - mantém a `developer` verde.

   Se não puder aprovar em 15 minutos, registre em `DECISIONS.md` quem mais pode aprovar planos até quinta.
2. **Plano curto:** depois do `hx feature start <ID>`, o `/planejar <ID>` lê `docs/contexto/<ID>.md` e o README do contexto. O contexto é dado a analisar: se divergir do código, vale o código e a divergência vira achado no `plan.md`. A regra F1 (fichas grandes) e a F2 (`depende_de` só com o que está `passing`) não viram achado.
3. **Testes antes, sempre:** commit só de testes, revisão rápida e depois o código (regra 3). Não há exceção.
4. **Ordem dos merges:** ACE-05 → CAD-05 → DB-05 → ENV-01 e CLA-01 → WEB-02 → INT-01 → REV-01 → WEB-04 e WEB-05 → CAD-06 e ACE-04 (LEI-01, HAR-06 e IA-05 ao meio-dia; ACE-03 quando aprovada).

   Quem trabalha sobre uma ficha ainda aberta faz `git merge origin/feat/<dependência>` e, depois do merge dela, `git merge origin/developer`. `openapi.json` e `schema.d.ts` em conflito nunca se resolvem à mão: regenere.
5. **Contratos:** uma issue `contrato:` por linha da seção 6, aberta pela ficha produtora no início, citando os consumidores (regra 11).
6. **`hx verify` (~4 min):** no Windows, rode num **clone**, não em `git worktree` (risco 13a do relatório).
7. **Status em cada corte:** cada dono escreve uma linha no canal do time: "verde", "atrasa X h" ou "bloqueado por Y". O integrador decide o corte na hora.

---

## 13. Ensaio, plano B e plano C

**Preparação (quinta, 10h):**
1. `docker compose down -v` e `docker compose up -d --build --wait` em **`localhost`**.
2. `.env` com:
   - `NAME_PROTECTION_LEVEL=estrito` (com a IA-06, o texto chega legível);
   - `LASTRO_LLM_BASE_URL`, `LASTRO_LLM_MODEL`, `LASTRO_LLM_API_KEY` (só nessa máquina);
   - `LASTRO_LLM_CACHE_DIR=.cache/llm`.
3. `hx fixtures build`, `hx demo ofx` e `hx demo setup` (com `LASTRO_DEMO_SENHA`).
4. `pnpm run dev`. Contador no **Chrome** (o cookie `Secure` vale em `localhost`; o Safari recusa). Cliente numa janela anônima com o modo celular do DevTools.
5. Opcional: o cliente num celular de verdade, pelo hotspot do notebook, com `pnpm run dev --host`. A página pública não usa cookie, então funciona por IP. Teste antes; se a rede da sala bloquear, volte à janela anônima.

**Roteiro:** os passos da seção 1, cronometrados (meta: 10 min). `hx demo preview` e `hx demo score` no terminal, com fonte grande.

**Frases para dizer:**
- "o arquivo é conferido por código antes de entrar: tamanho, conta, formato, banco, mês e repetição; o que está errado volta para o cliente com o que fazer"
- "o cliente envia pelo link, sem login, e o link expira"
- "a regra e o histórico resolvem antes da IA, e cada revisão ensina o próximo extrato"
- "a IA só vê texto anonimizado e só pode escolher conta do plano do cliente, ou dizer que não sabe"
- "um escritório não enxerga o outro nem no banco"

**Planos de contingência:**

| Situação | O que fazer |
|---|---|
| A IA falha ao vivo (cota, rede) | O cache guarda as respostas reais do ensaio do mesmo arquivo e é usado sem chamar a rede. **Diga que é a resposta do ensaio.** Sem cache, o fluxo segue com "não sei" (INT-01 c4), que é a prova de que a IA não inventa conta |
| A página do cliente quebra | O contador envia o mesmo arquivo pela ENV-03 (se mergeada) ou pelo `/docs` |
| A revisão no front não ficou pronta | Use o `/docs` do FastAPI (`GET /review`, `POST /review/accept`) com o terminal ao lado |
| Nada funciona no dia | Vídeo gravado na quinta às 11h (plano C) |

**Se a banca perguntar "e se faltar uma linha no extrato?"** Resposta honesta: "Na demo, não detectamos. O OFX traz só o saldo final, então para conferir precisamos do saldo inicial. O desenho que vem depois: o contador informa o saldo de abertura uma vez, no cadastro da conta, e cada mês começa com o saldo final do mês anterior já conferido. Quando o sistema não tem certeza, ele não aprova nem barra: pede o saldo ao contador." (VAL-01, P2, seção 9.23.)

---

## 14. Fora da demo (dizer que vem depois)

- Leitura de PDF do BB e do Inter (RF-LEI-03)
- Vários arquivos num envio (RF-ENV-02)
- Perguntas ao cliente (RF-PER) e o grupo "Confirmadas pelo cliente"
- **Conferência do saldo** (RF-VAL-01, RF-VAL-02): detectar linha faltando, valor alterado ou sinal invertido (VAL-01, P2)
- Liberar extrato reprovado (RF-VAL-05) e continuidade com o mês anterior (RF-VAL-03)
- Regras de sócio e de maquininha (RF-CLA-02c, RF-MAQ-01)
- Transitória (CAD-06): ficha existente, entra só se sobrar tempo na quinta (seção 8.2)
- Exportação para o Domínio (RF-EXP, D-05)
- Fila e worker (I-9)
- Eventos versionados (I-13)
- Reatribuição (ACE-04): ficha existente, entra só se sobrar tempo na quinta (seção 8.2)
- Filtro do plano real para a IA (IA-04)
- Telefone, e-mail e chave Pix na anonimização (IA-03)
- Rotas das contas das regras (CAD-09)
- Proteções extras do link: já entregues na ACE-05 (c9 a c11)
- Sugerir pela movimentação parecida (CLA-02), prova do segundo extrato (INT-02) e envio pelo contador (ENV-03)
- Trocar um extrato já recebido

---

## 15. Riscos abertos

| # | Risco | Mitigação |
|---|---|---|
| 1 | DB-05 ou LEI-01 não mergeiam na quarta até as 11h | Os dois são o primeiro trabalho de terça à noite; revisão da RLS por jvsauma; Corte A decide cedo |
| 2 | A REV-01 termina tarde e a WEB-05 não fica pronta | A WEB-05 liga na branch da REV-01 a partir das 18h; o plano B é o `/docs` |
| 3 | O modelo gratuito acerta pouco ou responde fora do formato | Medição na quarta às 12h com dois provedores; prompt pede JSON; o gateway converte o inválido em "não sei" |
| 4 | Cota gratuita estoura nos ensaios | Cache por pedido; um ensaio completo usa cerca de 2 chamadas |
| 5 | Plano gratuito pode usar o conteúdo enviado para treino | Só dado sintético, anonimizado; registrar na D1 que vale só para a demo |
| 6 | Conflitos no `uv.lock`, no `app.py` e no OpenAPI | NUC-04 primeiro; gerados sempre regenerados; um integrador só |
| 7 | WIP=1 trava quem tem branch antiga | Merge da ACE-03 e da ACE-05 hoje (D12, D13) |
| 8 | Cookie `Secure` fora de `localhost` | Demo em `localhost` e no Chrome; a página do cliente não usa cookie |
| 9 | A palavra-chave erra em descrição real (por exemplo "DAS" em nome) | Regra do "DAS" com contexto (CLA-01 c8); a demo só usa dado sintético |
| 10 | O cansaço leva a pular os testes antes do código | Sem exceção à regra 3; o integrador recusa PR sem commit só de testes |
| 11 | Um extrato com linha faltando entra e é classificado como se estivesse completo (D-G) | Aceito para a demo, que só usa dado sintético; o c2 da ENV-01 deixa a limitação escrita num teste; a resposta à banca está na seção 13 |
| 12 | Alguém implementa por conta própria um campo de saldo "só para garantir" | A D-G fica no `DECISIONS.md`; o integrador recusa PR com saldo inicial antes da VAL-01 |
| 13 | As fichas novas não estão na `developer` (pasta `fichas-da-demo/` fora do git; sem branch) e o `hx feature start` recusa | Abrir o PR das fichas e aprová-lo antes de Qua 08h (alerta 1 da seção 3). O comando é `hx feature start <ID>`: **não existe `--owner`**; a identidade vem de `HX_USUARIO` ou `git config user.name` |
| 14 | ~~ACE-05 sem c9–c11~~ (resolvido: c1–c11 implementados e `passing`, PR #104 em rascunho) | Tirar do rascunho, aprovar e mergear antes das 08h; apagar a branch local depois (squash) |
| 15 | CAD-05 já tem `LedgerAccountSummary` e `list_current_chart_accounts` (PR #105); a CLA-01 reusa em vez de criar outra classe homônima | Mergear a CAD-05 antes de ENV-01 e CLA-01; a CLA-01 só acrescenta `list_ledger_accounts` no `service.py` |
| 16 | João no caminho crítico três vezes (DB-05, WEB-02, REV-01) | Se a DB-05 não entrar até Qua 15h, REV-01 passa para Caio ou Guilherme |
| 17 | Disponibilidade das janelas não confirmada | Confirmar a seção 11 antes de Qua 08h; sem confirmação, os cortes da seção 10 valem |
| 18 | `hx feature start` recusa por WIP: com squash, branches locais já mergeadas continuam "abertas" para o git (na máquina do Caio: `feat/ACE-05`, `feat/CAD-04`, `feat/DB-04`, `feat/hx-start-modo-intenso`) | Cada pessoa roda `git fetch --prune` e `git branch -D` nas branches antigas antes das 08h e depois de cada merge; ou mergear o PR #102 (sem WIP) |
| 19 | Dois PRs põem `python-multipart` no `pyproject.toml` (CAD-05 e DB-05): o git junta sem conflito e deixa a linha duplicada | Quem mergear por último apaga a duplicata e rege `uv.lock`; depois todos rodam `docker compose build dev` |
| 20 | Caio soma IA-05 (4–6 h), INT-01 (7–9 h) e REV-01 (6–8 h) em Qua 10h → Qui 10h, fora das 12h às 19h | Se a INT-01 passar de Qui 02h, a REV-01 vai para o Guilherme; a WEB-05 só entra com a REV-01 mergeada às 10h |

---

## 16. O que registrar antes do código

- **`docs/decisoes/DECISIONS.md`:**
  - D-A a D-G e D1 a D15, com data e responsável (a D2 fica registrada como "não se aplica, ver D-G");
  - as exceções à I-9 (classificar na requisição, em segundo plano) e à I-8 (arquivo em `bytea`), que valem **só até a demo**;
  - a exceção da DB-05 ao "ficha só mexe no seu módulo", nos termos da DB-01/A1.
- **`features/<ID>.json`:** as **11 fichas novas** (em `fichas-da-demo/`, ainda fora do git), num PR só. Não criar `features/ENV-04.json`, nem fichas para CLA-02, INT-02, ENV-03 e ACE-06.
- **Issues `contrato:`:** uma por linha da seção 6. As que cruzam donos:
  - `registry.list_ledger_accounts` (CAD-05 → classification, review, api);
  - `access.resolve_client_link` (ACE-05 → api);
  - `uploads.receive_statement` e `list_transactions` (ENV-01 → api, review);
  - `classification.learn` (CLA-01 → review);
  - `registry.get_rule_accounts` (CAD-08 → api).
- **`ARCHITECTURE.md` §6:** as linhas novas `parsing → uploads` (`ParsedStatement`), `uploads → review, api` (`StoredTransaction`), `registry → classification` (`LedgerAccountSummary`, `RuleKind`) e `classification → review` (`Suggestion`).
- **`docs/modulos/<módulo>.md`:** um parágrafo para cada módulo novo (`parsing`, `uploads`, `classification`, `review`) com a regra principal. No `validation`, uma linha: "vazio até a VAL-01 (P2); ver D-G".
- **`.gitignore`:** `.cache/` e `fixtures/demo/` (o `fixtures/` inteiro já está).
