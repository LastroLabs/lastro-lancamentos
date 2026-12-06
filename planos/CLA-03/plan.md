# Plan — CLA-03 · Transitória de verdade

**Status:** pronto para revisão
**Branch:** feat/CLA-03-transitoria-de-verdade · **Data:** 06/12/2026 · **Responsável:** jvsauma
**Tasks:** planos/CLA-03/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| — | Nenhuma em aberto: perguntas 1 a 4 resolvidas na seção 5 | — | — | — |

Mudanças sugeridas na ficha (o humano aplica em PR):
- `requisitos`: RF-CLA-06 trata de origem e confiança, não de transitória. O comportamento vem da D-L, do RF-CLA-05 (IA só no resto) e do RF-CAD-04 (transitória do cliente). Sugestão: `["RF-CLA-05", "RF-CAD-04"]` (ou manter e anotar).
- c4: acrescentar "exceto o teste do R16" (pergunta 1, resposta A, aceita em 06/12).
- c1 a c3: `entrada` e `saida` já trazem exemplo; ok.

## 2. Decisões tomadas pelo agente
### D1 · A camada `ai` filtra uma cópia das candidatas; `context.candidates` não muda
- **Alternativas:** A) filtrar numa cópia local de `ai.py` · B) tirar a conta de `context.candidates` na orquestração (`service.py`) · C) filtrar em `ai/provider.py`.
- **Escolhida:** A — as outras camadas (histórico, parecidas, operação) usam `context.candidates` e não são desta ficha; B muda o comportamento delas; C só pega o provider real e não o `LLMClient` falso dos testes. Arquivo único: `classification/layers/ai.py` (R11).
- **Impacto:** T2, T3, c1 a c3. [x] confirmar

### D2 · A resposta da IA é validada contra a lista **filtrada**
- **Motivo:** hoje `ai.py` confere `code in context.candidates`. Se eu só filtrasse o envio e mantivesse essa conferência, uma resposta `9999` seria aceita. Usar o mesmo mapa filtrado para enviar e para validar faz o c2 valer sozinho, sem teste de código extra.
- **Impacto:** T2, c2. [x] confirmar

### D3 · Reserva pelo nome com `normalize_pattern` e a marca `TRANSITORI`
- **Alternativas:** A) `normalize_pattern` (`classification/rules.py`) · B) `fold` de `lastro.ai.anonymization` (o provider usa) · C) comparar `.upper()` solto.
- **Escolhida:** A — B é interno de `ai/` e o teste de fronteira (`test_classification_boundaries.py:62`) só admite `service` e `contracts` de outro módulo. A tira acento e pontuação, então "CONTA TRANSITORIA" e "Transitória" casam. A constante fica duplicada em `ai.py` (a do provider é privada e `provider.py` não muda), com comentário apontando a outra.
- **Impacto:** T3, c3. [x] confirmar

### D4 · Sem candidatas depois do filtro, a IA não é chamada
- Lista vazia → devolve `{}` antes de `sent_to_ai` e de qualquer envio (mesmo efeito de hoje com `candidates` vazio; o gateway já trata cliente sem contas). Teste extra na T1.
- **Impacto:** T2. [x] confirmar

### D4b · Testes diretos na camada, sem banco
- Os testes dos critérios montam `LayerContext` e `PendingLine` à mão e chamam `layers.ai.suggest` (padrão de `test_classification_layers_base.py:60-95`); `db` não é usado pela camada de IA. c1 também roda por `classify_transactions` com `transitory_code="9999"` para provar a fiação. Sem fixture nova.
- **Impacto:** T1. [x] confirmar

## 3. Resumo e abordagem
A IA nunca deve ver a conta transitória (D-L). Hoje `classification/service.py:74-78` monta as candidatas com todas as analíticas e a camada `ai` as envia; só o filtro de resposta do provider real (por nome) anula a `9999`.

Ordem: (1) testes dos três critérios e o ajuste R16 (pergunta 1) do teste de 13 contas; commit só de testes; (2) em `layers/ai.py`, montar `allowed` = candidatas sem `transitory_code`; sem `transitory_code`, tirar também as de nome normalizado com `TRANSITORI`; enviar e validar a resposta só com `allowed`; (3) atualizar `docs/modulos/classification.md`. Sem aviso no quadro da revisão (`notices == []`; o aviso é da EXP-01). Sem rota, tela, migração ou biblioteca.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/CLA-03.md` e `README.md`; plano v1.4 §2, 4, 8, 9.12 e 17 (as §5 a 7 não tocam a ficha); `docs/decisoes/onda_final_para_colar.md` (D-L). Todos existem. Base visual: sem tela, não aplicável.
- **DECISIONS:** D-L (`DECISIONS.md:342`, "Onda final") → núcleo da ficha; F3 e exceções de fundação → ficha densa não é achado; D-O → sem migração. NUC-06 não tem entrada própria além delas.
- **Planos lidos:** `planos/NUC-06/plan.md` (**aprovado**) e `progress/NUC-06.md`. Herdado e conferido: D1 (`LayerContext` em `layers/base.py`, **confere**), D5/D7 (interface `suggest(context, pending)`, `transitory_code` no contexto, **confere**); `registry.classification_context` devolve `transitory_code` (`registry/contracts.py:305`, `statement_flow.py:98` o repassa, **confere**). NUC-06 `passing`, mergeada (`e3d9553`).
- **Conferência do contexto com o código:** `_TRANSITORY_MARK` em `ai/provider.py:31` e filtro por nome em `:133-139` — confere · candidatas sem filtro (`service.py:74-78`) — confere · `demo_world` sem transitória (`tests/conftest.py`, `_seed_demo_chart`) — confere · `notices == []` em `test_review_transactions.py:~140` — confere · "nenhum teste de outra ficha a atualizar" (§7) — **divergente** (pergunta 1) · `ai/provider.py` "edita" (§5) × "não muda" (§6) — contradição interna (pergunta 4).
- **Outros achados do código:** `docs/modulos/classification.md` já cita "IA (+ transitória, CLA-03)" na tabela. `ai/prompt.py:21` pede "nunca escolha a conta transitória" e o teste `tests/ai/test_ai_provider_adapter.py:398` fixa o texto: não mexer.
- **Reaproveitar:** `layers/ai.py` (`suggest`), `LayerContext.transitory_code`, `normalize_pattern`, `CandidateAccount`; padrão de teste de `tests/classification/test_classification_layers_base.py` e o `FakeAI` de `test_classification_layers.py`.
- **Não criar:** filtro novo no provider, campo novo no contexto, aviso na revisão, helper compartilhado com `ai/`.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 06/12 · Pergunta 1 (BLOQUEANTE): opção A. R16: `test_cla01_ia_recebe_so_o_resto_analiticas_anonimizado` passa a esperar 12 contas, sem a `9999`, no commit de testes da CLA-03; revisão pelo dono da CLA-01 ou pelo integrador; ficha ganha a exceção no c4 (por jvsauma)
- 06/12 · Pergunta 2: a reserva pelo nome só vale sem `conta_transitoria_id` (por jvsauma)
- 06/12 · Pergunta 3: histórico, parecidas e operação ficam fora do escopo (por jvsauma)
- 06/12 · Pergunta 4: `ai/provider.py` não muda (por jvsauma)

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | c3 × c4: o teste de 13 contas quebra com a reserva (resolvido: pergunta 1, seção 5) | ATENÇÃO | c3, c4 |
| 2 | `requisitos` aponta RF-CLA-06, que não descreve a feature | ATENÇÃO | todos |
| 3 | c2 passa "de graça" depois do c1 (a resposta `9999` deixa de estar entre as válidas); o teste deve falhar hoje porque a conta ainda está na lista | ATENÇÃO | c2 |
| 4 | c4 é regressão; `ruff` não está no comando, mas entra na T-final | ATENÇÃO | c4 |
| 5 | Histórico/parecidas ainda podem sugerir a transitória (pergunta 3) | ATENÇÃO | c1 |
| 6 | Dependência NUC-06 `passing`; 4 critérios; 1 módulo; 2 a 4 h: ficha no tamanho | — | — |
| 7 | Dado real: só contas e descrições inventadas | — | — |

## 7. Riscos
- Teste atual quebra e a ficha diz "sem edição" → R16 na T1 (pergunta 1); o revisor confere que só esse teste de outra ficha mudou.
- Filtrar só o envio e esquecer a validação da resposta → D2 e o c2.
- Reserva por nome tirar conta legítima ("Transitória" usada de verdade pelo cliente sem configurá-la) → só roda sem configuração (pergunta 2); o contador configura a transitória (RF-CAD-04).
- Prompt continua dizendo "nunca escolha a transitória" sem ela estar na lista → inofensivo; fora do escopo (`ai/` e IA-07).
- Conflito de arquivo: só `layers/ai.py`; CLA-02 e CLA-04 mexem em outros arquivos de `layers/` (R11).

## 8. Aprovação
- [x] Pergunta BLOQUEANTE (1) respondida (jvsauma, 06/12)
- [x] Perguntas 2 a 4 aceitas no padrão (jvsauma, 06/12)
- [x] Decisões do agente D1 a D4b confirmadas
- [ ] Plan e tasks revisados por <nome> em DD/MM
