# EXP-01 · Exportação: planilha do Domínio

- Responsável: marrathomaz · Branch: `feat/EXP-01-exportacao-planilha-do-dominio` · Início: 06/12/2026
- Ficha: `features/EXP-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Exportação mensal em `.xlsx` no layout provisório do Domínio (`layouts/dominio.yaml`, D-05): conta contábil por conta bancária, checagem de prontidão (409 com a lista de faltas), fotografia imutável com `sha256` e totais em centavos, e 5 rotas sob P-09.


## Próxima ação
Rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida e pedir merge. Layout definitivo: EXP-02.


## Bloqueios e perguntas
- Issue `contrato:` aberta: #192 (conferida; cobre os contratos de `export` e `registry`).
- `hx check-clean` rodou sem `LASTRO_NOMES_PROIBIDOS`; repetir com a variável antes do merge.
- Layout é provisório (D-05); a contadora confirma na EXP-02.


## Feito
- 06/12 · S1 · Gerador `export/spreadsheet.py` dirigido por `layouts/dominio.yaml`; `export/service.py` (prontidão, geração, listagem, download); `registry.set_bank_ledger_account` e `bank_account_ledger_codes`; 5 rotas em `api/export_routes.py`; `COPY layouts/` no Dockerfile; OpenAPI e `schema.d.ts` regerados; docs de módulo, ARCHITECTURE e SECURITY.
- 06/12 · S1 · Revisão: plano marcado como aprovado e este progress preenchido.
- 06/12 · S1 · Pós-revisão: `check_readiness` trata transitória que não é conta analítica do plano como falta (409), em vez de `KeyError`/500 na geração (teste em `80023d2`, só testes); `media_type` do download no OpenAPI passou a `.xlsx`; `openapi.json` e `schema.d.ts` regerados com `pnpm run gerar:api` no container `dev`.

## Rodei
- 06/12 · S1 · `hx feature verify EXP-01` → c1 a c10 OK
- 06/12 · S1 · `hx check-clean` → 0 achados (verificação de nomes pulada: variável não definida)
- 06/12 · S1 · `hx verify` → verde, segundo o PR; CI remota (`verify`, `check-clean`) verde

## Falhou
- 06/12 · S1 · Em c4 e c5 a segunda revisão no mesmo instante falhava: `review/repository.py::latest_reviews` desempata timestamps iguais por UUIDv4 aleatório. Contornado nos testes com `+1 min` no relógio.

## Decisões
- 06/12 · S1 · D1 a D5 do `plan.md` (conta do banco exigida só com extrato no mês; `review` + `uploads`; formato de células; contratos novos; `layouts/` no Dockerfile e R16).
- 06/12 · S1 · Teste novo da transitória fora do plano adicionado em commit só de testes (80023d2) antes da correção; viu-se falhar (`ready` vinha True) e depois passar.
- 06/12 · S1 · Ajuste de `+1 min` em `tests/export/test_export_spreadsheet.py` (c4, c5) autorizado pelo dev após o commit só de testes; registrado no `plan.md` §5.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações