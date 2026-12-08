# Plan — CAD-09 · Contas das regras e dos sócios, e a resposta reaplicada

**Status:** aprovado
**Branch:** feat/CAD-09-contas-das-regras-e-dos-socios-e-a-respo · **Data:** 07/12/2026 · **Responsável:** caio-nascime
**Tasks:** planos/CAD-09/tasks.md

## 1. A decidir (humano)
Nenhuma pergunta aberta: as 4 do rascunho foram respondidas (seção 5).

Mudanças na ficha: **já aplicadas em 07/12 com autorização de caio-nascime** (só `criterios` e `verificacao`; `estado` intocado): c2 e c6 `1104` → `1103`; c9 "linha aceita" → "linha revisada (trocada ou deixada pendente)"; c10 novo (aviso de conta faltando) com seu comando.

## 2. Decisões tomadas pelo agente
### D1 · A seção começa recolhida e só chama a API ao abrir
- **Alternativas:** A) recolhida, como `ChartOfAccountsPanel` (ORQ-TELAS onda 3, D1) · B) buscar ao abrir a página.
- **Escolhida:** A — com B, `ClientDetails` faz um `GET …/rule-accounts` novo, e as APIs falsas de vários testes de outras fichas lançam erro ou devolvem 404 para rota desconhecida (`web02_contador`, `orq_onda1`, `orq_onda3`, `nuc07_foundation`, `web03_link`, `cad10_*` …): seria R16 em massa. A também evita duas chamadas em toda abertura da página.
- **Impacto:** T1, T4 (c6 abre a seção antes de contar as 11 linhas). [x] confirmar (caio-nascime, 07/12)

### D2 · Salvar linha a linha, com botão pequeno
- **Alternativas:** A) seletor + botão "Salvar" (`.btn.s`) por linha · B) `PUT` no `onChange` · C) um "Salvar mapeamentos" para todas (protótipo c6).
- **Escolhida:** A — B dispara `PUT` a cada seta do teclado no seletor fechado (Windows); C precisa tratar falha parcial de 11 `PUT`. A rota é por tipo, e a ficha diz "escolher → PUT".
- **Impacto:** T4, c6. [x] confirmar (caio-nascime, 07/12)

### D3 · Recusas da rota, sem mudar os modelos publicados
- `kind` e `direction` como `str` no caminho (não enum), validados na rota **depois** do P-09: fora de `RuleKind` ou de `entrada`/`saida` → 422 "Dados inválidos" / "Escolha um dos tipos da lista." (português, como o 422 da PER-01). `account_code` vazio → 422 "Escolha uma conta do plano." (senão o serviço diria "A conta  não está…").
- `InvalidRuleAccountError` → 422 "Dados inválidos" + `error.message` (traduzido na própria rota; sem handler global novo). `ClientNotFoundError` já tem handler (404).
- `member_id` = `access.member_id`; `now` = `routes.get_clock`. Modelos de resposta da NUC-07 mantidos → sem issue `contrato:`; gerados regerados (R11).
- **Impacto:** T2, c2 a c5. [x] confirmar (caio-nascime, 07/12)

### D4 · Leitura: código salvo + nome do plano atual; código que saiu do plano
- `rules`: 9 itens na ordem de `RuleKind`. Código de `registry.get_configured_rule_codes` (sem filtro, feita para a CAD-09, `registry/service.py:1081`); nome por `list_ledger_accounts`. Código fora do plano atual (ou que virou grupo) → `account_code`/`account_name` nulos e `missing_code` com o código: a tela mostra "Não indicada (a conta 4101 saiu do plano)". Resolve o `[planejar]` do plano 9.14; provado dentro do c1 (um caso a mais no mesmo teste).
- `partner_accounts`: códigos de `get_partner_accounts` (id remapeado pela carga, P-11/T7: nunca "saiu do plano"); a tela acha o nome na lista do plano que já buscou.
- **Impacto:** T1, T2, T4, c1. [x] confirmar (caio-nascime, 07/12)

### D5 · `reapply_answers` só em `reapply.py`
- Linhas do extrato (`uploads.list_transactions(statement_id=…)`) → linhas de pergunta `respondida` (`questions.repository.list_answered_lines`) → ficam só as de sugestão atual `nenhuma` (exclui `cliente` e as que outra camada resolveu), resposta ≠ `nao_sei`, conta analítica do plano atual para (tipo, sinal) e não revisadas.
- Contas lidas **uma vez** (`registry.get_rule_accounts`, `get_partner_accounts`; `socio` pelo sinal). Repete as 6 linhas de `service._answer_account` (`questions/service.py:344`) em vez de importá-la: `service.py` importa `reapply.py` (ciclo) e o contexto §9 proíbe editar `service.py`. Alternativa para depois: mover a função para `reapply.py` e reexportar.
- `reviewed_ids` só é chamado se sobrar candidata: `test_nuc06_c10_contratos_publicados` passa um `lambda` síncrono e espera 0.
- `registry.lock_client` → `classification.set_client_suggestion` (uma chamada por conta) → `commit`; erro → `rollback` e repassa (o `_questions_step` já registra só o tipo). Não ensina o histórico (D-N). Log só com contagens.
- **Impacto:** T3, c7 a c9. [x] confirmar (caio-nascime, 07/12)

### D6 · Textos da tela
- Chaves novas no fim de `web/src/copy/accountant.json` (mesma página da CAD-10) e seção nova "### Contas das regras e dos sócios (CAD-09)" no `microcopy.md` (a NUC-07 não a criou, R20).
- Rótulos das 11 linhas: os do plano 9.14. Vazio: "Não indicada". Sucesso: "Conta salva. Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão." Sem plano: "Este cliente ainda não tem plano de contas. Carregue o plano para indicar as contas das regras." Títulos: "Contas das regras e dos sócios", "Mostrar contas"/"Ocultar contas". Rótulo do seletor (leitor de tela): "Conta para {tipo}".
- **Impacto:** T4, T5, c6. [x] confirmar (caio-nascime, 07/12)

### D7 · Rótulos do aviso (c10): só acrescentar ao fim do `_RULE_LABELS`
- **Alternativas:** A) acrescentar os 5 tipos novos no fim do dicionário · B) só `maquininha` e `transferencia` · C) derivar o rótulo do `RuleKind` por regra geral.
- **Escolhida:** A — a ordem e o texto dos 4 avisos atuais não mudam (`test_review_transactions.py:416` e `web05_revisao.test.tsx:16` seguem iguais: sem R16). Rótulos: "vendas na maquininha de cartão", "transferência entre contas da empresa", "vendas e recebimentos de clientes", "despesas gerais", "empréstimos e financiamentos" (mesmos nomes da tela, plano 9.14). C esconde texto de tela num cálculo.
- **Atenção:** hoje nada gera esses tipos: `classification/rules.py::match_rule_kind` só reconhece tarifa, imposto, IOF e aplicação; maquininha só aparece com a CLA-04. Por isso o c10 grava `sugestao.tipo_regra_sem_conta` direto no banco. `review/service.py` é da REV-02 (mergeada) e da ENV-06 (`review_progress`, no fim): mexer só no dicionário evita conflito.
- **Impacto:** T1, T4 (c10). [x] confirmar (caio-nascime, 07/12)

## 3. Resumo e abordagem
O contador indica, na página do cliente, a conta de cada um dos 9 tipos de regra e das duas direções do sócio; na próxima classificação, as respostas do cliente que estavam sem conta viram sugestão `cliente`.
Ordem: (1) commit só de testes (c1 a c10 + R16 das rotas); (2) corpo das 3 rotas em `api/rule_account_routes.py` e `pnpm run gerar:api`; (3) `questions/reapply.py` e os rótulos do aviso em `review/service.py` (D7); (4) `RuleAccountsSection.tsx` e a passagem de props em `ClientDetails.tsx`; (5) copy, `microcopy.md` e `docs/modulos/{registry,questions,web}.md`; (6) `hx verify` e `hx feature verify CAD-09`. Os serviços de gravação já existem: nada novo em `registry`.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/CAD-09.md` e `README.md`; plano v1.4 §2, 4–7, 8 (8.1–8.3), 9.14 e 17; `docs/decisoes/onda_final_para_colar.md` — colado no `DECISIONS.md` §17 (confere). `AGENTS.md`, `docs/SECURITY.md`, templates, ficha e `progress/CAD-09.md` (vazio, do `start`). Ficha `in_progress`, dependências NUC-06, NUC-07, PER-01 e REV-02 `passing` e mergeadas (`4a03fc0`).
- **Planos das dependências:** NUC-06 **aprovado** (D2: `statement_flow` importa `questions` como módulo; D4/D5: `set_partner_account` com `ValueError` para direção inválida — confere). NUC-07 "pronto para revisão" (aprovado no chat pelo progress): D1 `AuthorizedClient` — confere (`api/client_access.py`). PER-01 "pronto para revisão", D1–D6 confirmadas por caio-nascime: D4 `set_client_suggestion` sem `commit` (`classification/service.py:177`) e ordem de trava cliente → pergunta — confere. REV-02: plan sem status (aprovado no chat pelo progress) → intenção; `_group` devolve `client_confirmed` para linha sem revisão com resposta e conta (`review/service.py:451`) — confere.
- **DECISIONS lidas:** D-E (rota das contas vem na CAD-09, sem migrar) · D3 da demo (código em texto, sem FK, não remapeado → `missing_code`) · P-09 (401 → 404 → 403; recusa antes do corpo) e D25 · P-11/T7 (contas de sócio remapeadas pela carga) · D-J/D21 (sem conta ou "não sei" → pendente) · D-N (resposta não ensina) · D-O (sem migração) · D28 (demo configura `despesa` e `receita`) · F3 (ficha densa: não é achado).
- **Conferência do contexto com o código:** `set_rule_account` com `commit` e mensagens (`registry/service.py:789`, `:825`) — confere · `set_partner_account` (`:1029`) — confere · `RuleKind` com 9 (`registry/contracts.py:255`) — confere · stub `reapply.py` devolvendo 0, chamado pelo `_questions_step` depois do `create_questions` (`api/statement_flow.py:149`) — confere · rotas 501 com `RuleAccountResponse.missing_code` já no modelo (`api/rule_account_routes.py`) — confere · `_kept_out` tira da reclassificação as linhas de pergunta respondida (`statement_flow.py:117`): por isso o reaplicar é necessário — confere.
- **Divergências:** (a) §7 "nenhum teste de outra ficha" — falso: `test_api_final_stubs.py` (pergunta 4). (b) R20: não há seção da CAD-09 no `microcopy.md` (D6). (c) §5/8.3 lista 3 arquivos; faltam `ClientDetails.tsx` (a seção não recebe props hoje, `ClientDetails.tsx:213`), copy, `microcopy.md`, gerados e docs. (d) Dono no contexto: Guilherme/guin409; na ficha: caio-nascime (quem rodou o `start`). (e) `1104` (pergunta 1).
- **Base visual:** lidos `DESIGN.md` (inteiro), MIV (15 páginas, texto extraído no contêiner), `docs/design/microcopy.md` e `docs/modulos/web.md`. `Lastro_site.html` e `Lastro_cliente.html` são o mesmo arquivo (muda só a tela inicial); lidos o CSS e as telas c1–c7 e c15 sem as linhas base64; as demais telas, só por busca. A tela se apoia na **c6 "Mapeamentos"** do protótipo (tabela "Tipo | Conta do plano", seletor por linha com rótulo oculto, aviso âmbar de "sem conta"). Não copiar: "Comece por um modelo", "Copiar de outro cliente", tipos de resposta que o produto não tem.
- **Reaproveitar:** `get_configured_rule_codes`, `list_ledger_accounts`, `get_partner_accounts`, `set_rule_account`, `set_partner_account`, `lock_client`; `set_client_suggestion`; `uploads.list_transactions`; `questions.repository.list_answered_lines`; `api.problems.problem`, `routes.INVALID_DATA_TITLE`, `routes.get_clock`; front: `Banner`, `ListSkeleton`, `Feedback` (`client/feedback.ts`), padrão de `ChartOfAccountsPanel` (recolher) e de `PartnersSection`; testes: `tests/nuc06_support.py`, `demo_world`, `vitest_run` e o padrão de `tests/questions/test_questions_flow.py` (copiar, não importar).
- **Não criar:** serviço novo em `registry`; handler global de erro; `AccountPicker` novo (o atual tem `id` fixo `ledger-account`: 11 linhas repetiriam o id — usar `<select>` próprio com `id` por tipo, só analíticas); migração (D-O); nada em `questions/service.py`.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 07/12 · Pergunta 1 (`1104`): **alterar a ficha** (`1104` → `1103` em c2 e c6), em vez de semear a conta no teste: o plano sintético fica como está e o teste usa conta real do EMP-1 ("Clientes a receber"; o nome não importa para a prova). Avaliado: a alternativa de criar `1104` por SQL no teste duplicaria o plano e só serviria ao c2 (por caio-nascime)
- 07/12 · Pergunta 2 (c9): revisão `trocar` para `4103` gravada no banco; texto da ficha corrigido (por caio-nascime)
- 07/12 · Pergunta 3 (aviso): **entra nesta ficha** como c10, com `_RULE_LABELS` ampliado (D7) (por caio-nascime)
- 07/12 · Pergunta 4 (R16): as 3 rotas entram em `IMPLEMENTED` de `test_api_final_stubs.py`, revisão da dona da NUC-07 ou do integrador (por caio-nascime)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | `1104` ausente do plano sintético: ficha alterada para `1103` (resolvido) | ATENÇÃO | c2, c6 |
| 2 | "Aceita" impossível em linha sem conta: texto da ficha corrigido (resolvido) | ATENÇÃO | c9 |
| 3 | R16 em `test_api_final_stubs.py`, que o contexto não lista (pergunta 4) | ATENÇÃO | c1–c5 |
| 4 | Textos do c6 ("aviso", rótulos) sem seção no `microcopy.md` (D6) | ATENÇÃO | c6 |
| 5 | Arquivos fora da 8.3: `ClientDetails.tsx` (1 trecho), copy, gerados, docs | ATENÇÃO | c6 |
| 6 | RF-CLA-10 sem critério do aviso: c10 acrescentado (resolvido). Só alcançável depois da CLA-04 para maquininha | ATENÇÃO | c10 |
| 7 | c5: entrada e saída partidas pela "última seta" (README): lê-se 404, 403 e 401 | ATENÇÃO | c5 |
| 8 | Ficha densa (F3), dependências `passing`, só dado sintético | — | — |

## 7. Riscos
- Prazo: hoje é 07/12, teto de merge 20h; a CAD-09 é `should` e cai antes da CLA-04 ("fica o comando", `rule_accounts.py --tipo/--socio`). T2 e T3 primeiro; a tela (T4) por último.
- Reaplicar sobrescrever o que não deve → só sugestão `nenhuma`, só não revisada, nunca `nao_sei` (c8, c9).
- Corrida com a resposta do cliente → mesma ordem de trava (cliente primeiro).
- `hx verify` no worktree falha nos testes de `git ls-files` (`docs/modulos/web.md`) → rodar em clone comum.
- Dado real: só EMP-1 sintético; descrições inventadas (`PIX ENVIADO CONTRAPARTE 31`).

## 8. Aprovação
- [x] Perguntas 1 a 4 respondidas (caio-nascime, 07/12)
- [x] Decisões D1 a D7 confirmadas (caio-nascime, 07/12)
- [x] Plan e tasks revisados e aprovados por caio-nascime em 07/12
