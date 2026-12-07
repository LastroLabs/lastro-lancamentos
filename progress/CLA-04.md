# CLA-04 · Sócio, transferência, maquininha e regra por operação

- Responsável: camposs04 · Branch: `feat/CLA-04-socio-transferencia-maquininha-e-regra-p` · Início: 07/12/2026
- Ficha: `features/CLA-04.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Maquininha na palavra-chave (só entrada), camadas de sócio (contraparte de transferência, nome truncado no fim), transferência própria por texto e regra por operação (receita, média), cada uma só com a conta configurada.

## Próxima ação
PR aceito na revisão (9/12, sem bloqueante), com a doc corrigida e o verify verde. Falta o merge, que cabe a um humano. Depois, abrir a issue das pendências (b) e (c).

## Bloqueios e perguntas
- (nenhum bloqueio). Pendências pós-entrega:
  - (a) maquininha sem conta vira pergunta ao cliente (`questions/service.py:60-62`); dono caio-nascime (PER-01). Já registrada no PR.
  - (b) a docstring de `classification/service.py:67-68` diz que, nos padrões, as camadas não resolvem nada; a transferência própria pela frase `TRANSFERENCIA ENTRE CONTAS` resolve com `client_name=""` se a regra `transferencia` tiver conta.
  - (c) `docs/modulos/classification.md:64-65` chama os opcionais de "neutros", com a mesma ressalva.

## Feito
- 07/12 · S1 · Plano aprovado; T1 a T7 feitas (commits b2298e7, 059dde8 testes, f45e055, 6634998, abec20e, 017ca2e).
- 07/12 · S2 · PR aceito na revisão (9/12, sem bloqueante). A pedido do revisor, `docs/modulos/classification.md:47` passou a descrever quando as camadas 2, 3, 5 e 6 resolvem (commit a4ab460).

## Rodei
- 07/12 · S1 · `pytest tests/classification tests/review tests/api tests/questions -q` → 112 passed
- 07/12 · S1 · `test_per01_c10` original (`PIX RECEBIDO OUTRA FONTE`) em cópia temporária fora do repositório → falha com `regra` em vez de `ia` (evidência do R16)
- 07/12 · S1 · `hx check-clean` → OK (0 achados) · `hx verify` → OK (3 min 20 s) · `hx feature verify CLA-04` → OK
- 07/12 · S2 · CI no head a4ab460 (`gh pr checks --watch`, `gh run view`): `verify` e `check-clean` → pass, nos eventos push e pull_request. `hx verify` local não rodou nesta sessão (só mudou doc).

## Falhou
- 07/12 · S1 · T1: dois `_run` no mesmo teste repetiam a competência; resolvido com mês e versão de plano distintos (antes do commit dos testes)

## Decisões
- 07/12 · S1 · Respostas às perguntas 1 a 3 e D1–D7 confirmadas por camposs04 (ver `planos/CLA-04/plan.md` §5)
- 07/12 · S2 · Commit só de doc não exige nova evidência da ficha (o AGENTS.md não pede); `hx feature verify` não rodou de novo

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações