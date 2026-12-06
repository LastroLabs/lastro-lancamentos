# Plan — FIX-01 · Correções herdadas

**Status:** pronto para revisão (0 BLOQUEANTE; 5 ATENÇÃO respondidas em 05/12, aguardando aprovação)
**Branch:** feat/FIX-01-correcoes-herdadas · **Data:** 05/12/2026 · **Responsável:** jvsauma
**Tasks:** planos/FIX-01/tasks.md

## 1. A decidir (humano)
Nenhuma pergunta aberta. As 5 foram respondidas em 05/12 (ver seção 5).

**Mudanças sugeridas na ficha (o humano aplica em PR):**
- c1: o `exemplo` repete a descrição. Trocar a entrada por `None` e `123` no lugar do id de escritório ou de cliente, e a saída por `[]`, `[]`, `{}` e `None` (o que o teste de `2a10ae6` afirma).
- c3: idem; a entrada repete a descrição. Sugestão: "dois testes da WEB-05 no mesmo grupo do xdist, com a suíte `tests/web` inteira".
- `verificacao` do c3 não pode provar estabilidade com uma execução (intermitente); fica como está (R21) e a prova das 20 execuções vai na nota do PR.

## 2. Decisões tomadas pelo agente
### D1 · O c2 é provado de forma estática
- **Alternativas:** A) `docker compose config` por `subprocess` · B) ler o `docker-compose.yml`, simular a interpolação `${VAR:-padrão}` e instanciar `Settings`
- **Escolhida:** B — **motivo:** o contêiner `dev` só instala `git` (Dockerfile:29-31) e não tem o CLI do Docker; B roda na CI e no `hx feature verify`. A é evidência manual no PR.
- **Fontes:** `tests/core/test_ambiente.py` (padrão do NUC-01 c1) · `Dockerfile`
- **Impacto:** T1 e T3 · [x] confirmar

### D2 · Os três valores no compose levam padrão igual ao de `Settings`
- **Alternativas:** A) `${VAR}` sem padrão · B) `${VAR:?erro}` · C) `${VAR:-padrão}`
- **Escolhida:** C (`7`, `20`, `20`) — **motivo:** com A, a variável ausente do `.env` chega ao contêiner como texto vazio e `Settings` recusa (`int` vazio), derrubando a API; B obriga o `.env` de quem já tem o seu. C é o padrão das outras variáveis do serviço (`LASTRO_CONVITE_HORAS:-48`). O teste trava a igualdade com os padrões de `core/config.py:46-52` para não divergirem.
- **Fontes:** `docker-compose.yml`, `.env.example` (linhas 26, 30 e 32), `core/config.py`
- **Impacto:** T1, T3 · [x] confirmar

### D3 · Item 3 começa por medir, não por mudar
- **Alternativas:** A) copiar partes do #150 · B) medir e só então corrigir · C) subir timeouts às cegas
- **Escolhida:** B — **motivo:** o #150 já entrou, então o cenário do contexto mudou. Sem falha reproduzida não há teste vermelho para o c3 (regra 3), e C esconderia a causa.
- **Fontes:** `DECISIONS.md` §17 (W2, W3) · `tests/web/conftest.py`
- **Impacto:** T4; o c3 pode terminar sem mudança · [x] confirmar

### D4 · Cherry-pick dos dois commits, na ordem testes e código
- **Escolhida:** `2a10ae6` em T1 e `c16e44c` em T2, preservando autoria (camposs04). **Motivo:** o c1 exige o teste "sem edição"; a regra 3 pede testes antes do código. `git apply --check` dos dois passou em 05/12 no HEAD `7904adf`.
- **Impacto:** T1, T2 · [x] confirmar

## 3. Resumo e abordagem
Três correções herdadas, sem requisito novo. (1) Trazer da branch da CLA-01 o teste e as 4 linhas que fazem as leituras do `registry` devolverem vazio quando o id não é texto. (2) Passar `LASTRO_LINK_DIAS`, `LASTRO_LINK_TENTATIVAS` e `LASTRO_ENVIO_MB` ao serviço `api` do compose, com padrão. (3) Medir se a instabilidade da WEB-05 ainda existe depois do #150 e só então corrigir.
Ordem: T1 (commit só de testes: cherry-pick do teste e o teste novo do compose) → revisão humana → T2 (código do c1) → T3 (compose) → T4 (medição e correção da WEB-05) → T5 (verificação).

## 4. Contexto encontrado
- **Lidos:** `AGENTS.md`, `docs/SECURITY.md`, `features/FIX-01.json`, `progress/FIX-01.md` (modelo vazio), `docs/templates/{plan,tasks}.md`, `lastro_onda_final/docs/contexto/{FIX-01,README}.md`, `plano_onda_final_v1_4.md` (§2, 4 a 8, 9.3, 17), `onda_final_para_colar.md` (D-U), `DECISIONS.md` §17 (as duas seções 17). Sem `depende_de`: nenhum plan de dependência. Sem plan de outra feature herdado como decisão. Base visual: sem tela, base visual não aplicável. Sem pesquisa externa necessária.
- **Decisões lidas:** `DECISIONS.md` §17 "Tempo do hx verify" W2 e W3 (afetam o c3: teste do front compartilha um Vitest e o `xdist_group` volta a funcionar) e §17 "Onda final" (D-U, nota de 05/12 que dá o #150 por mergeado). A D-U foi colada no `DECISIONS.md` (linha 351).
- **Conferência com o código:** `c16e44c`/`2a10ae6` existem, aplicam limpo no HEAD e o teste falha hoje com `TypeError` (conferido) → **confere**. Compose sem as 3 variáveis, `.env.example` (linhas 26, 30 e 32) com elas, `Settings.upload_max_mb` em `core/config.py:51-53` (`le=20`; o contexto diz `:52`) → **confere**. "#150 fora" (contexto §3, plano 0.0b, D-U) → **divergente**: `345f6fb` está no HEAD; vale o código; ver pergunta 1. Os 2 testes `test_web05_*` existem em `tests/web/test_web05_tela_da_revisao.py` e leem o relatório do Vitest; "falham no `hx verify`" → **não verificável** (rodei o arquivo Vitest da WEB-05 uma vez, 9/9 verdes, isolado, 12 s).
- **Outros achados:** `DECISIONS.md` tem duas seções numeradas "17" (ajuste de numeração, fora desta ficha). O teste do c1 se chama `test_cla01_…`, fora do padrão R21 (`test_fix01_c1_…`), mas "sem edição" manda mantê-lo; o nome é único no repositório.
- **Reaproveitar:** `tests/core/test_ambiente.py::_compose`/`_environment` (padrão a seguir; os helpers são locais daquele arquivo, copiar o mínimo); `tests/web/conftest.py::vitest_run`; `classification/service.py:184` (mesma sintaxe `except A, B, C:`, já aceita pelo Python 3.14 do projeto).
- **Não criar:** helper novo de compose fora do teste; segundo runner de Vitest.

## 5. Decisões (já resolvidas)
- 05/12 · A D-U ("#150 fica para depois") está superada pela nota de 05/12 na `DECISIONS.md`.
- 05/12 · Pergunta 1, por jvsauma (padrão aceito): se as 20 execuções não falharem, o c3 fecha sem mudança de código, com a evidência no PR; se falhar, corrige a causa medida (T4).
- 05/12 · Pergunta 2, por jvsauma (padrão aceito): mudar teste do front só em commit de testes novo, antes do código, revisado por Caio (R16); preferir correção fora de `tests/`.
- 05/12 · Pergunta 3, por jvsauma (padrão aceito): um PR só. Se a T4 atrasar, PR parcial só com os itens 1 e 2, sem `hx feature verify`, confirmando antes com o integrador.
- 05/12 · Pergunta 4, por jvsauma (padrão aceito): o c2 tem prova estática; a conferência no contêiner `api` é evidência manual no PR.
- 05/12 · Pergunta 5, por jvsauma (padrão aceito): "estável" = 20 de `pytest tests/web -q` e 3 `hx verify` completos, sem falha.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | O `exemplo` do c1 e do c3 repete a descrição; não diz entrada nem saída | ATENÇÃO | c1, c3 |
| 2 | O c3 pode já estar verde; sem falha reproduzida não há teste vermelho (regra 3) | ATENÇÃO | c3 |
| 3 | "no contêiner `api`" não é testável no `dev`; prova estática (D1) | ATENÇÃO | c2 |
| 4 | Contexto e D-U dizem "#150 fora"; o código tem o #150 | ATENÇÃO | c3 |
| 5 | A ficha mistura 3 itens de módulos diferentes (registry, compose, web); coberto pela decisão F3 | — | não é achado |
| 6 | Risco de dado real: baixo. Os testes usam ids e valores inventados; o teste do c2 não lê o `.env` real | — | regra 1 |

## 7. Riscos
- Instabilidade intermitente: uma execução verde não prova nada → T4 mede 20 execuções e registra no PR.
- Conflito com a NUC-06 em `registry/service.py` → só 4 linhas trocadas; mergear antes da NUC-06 (janela: sáb H_PR + 5 h = 20h).
- Se a causa estiver em `tests/web/` → exceção à regra 3 só com aprovação (pergunta 2).
- `hx verify` local leva 4 a 8 min; rodar uma vez no fim.

## 8. Aprovação
- [x] Perguntas respondidas em 05/12 (nenhuma BLOQUEANTE)
- [x] Decisões do agente confirmadas (D1 a D4)
- [x] Plan e tasks revisados por <João> em 05/12
