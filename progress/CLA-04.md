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
Aguardar o ok de camposs04 para o push e abrir o PR (revisores: caio-nascime pelo R16 e o integrador pelo pró-labore).

## Bloqueios e perguntas
- (nenhum). Pendência pós-entrega: maquininha sem conta vira pergunta (`questions/service.py:60-62`), dono caio-nascime.

## Feito
- 07/12 · S1 · Plano aprovado; T1 a T7 feitas (commits b2298e7, 059dde8 testes, f45e055, 6634998, abec20e, 017ca2e).

## Rodei
- 07/12 · S1 · `pytest tests/classification tests/review tests/api tests/questions -q` → 112 passed
- 07/12 · S1 · `test_per01_c10` original (`PIX RECEBIDO OUTRA FONTE`) em cópia temporária fora do repositório → falha com `regra` em vez de `ia` (evidência do R16)
- 07/12 · S1 · `hx check-clean` → OK (0 achados) · `hx verify` → OK (3 min 20 s) · `hx feature verify CLA-04` → OK

## Falhou
- 07/12 · S1 · T1: dois `_run` no mesmo teste repetiam a competência; resolvido com mês e versão de plano distintos (antes do commit dos testes)

## Decisões
- 07/12 · S1 · Respostas às perguntas 1 a 3 e D1–D7 confirmadas por camposs04 (ver `planos/CLA-04/plan.md` §5)

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações