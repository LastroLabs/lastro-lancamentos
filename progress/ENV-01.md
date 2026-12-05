# ENV-01 · Receber o extrato que o cliente envia pelo link: conferir o arquivo, gravar as movimentações e responder em português

- Responsável: camposs04 · Branch: `feat/ENV-01-receber-o-extrato-que-o-cliente-envia-pe` · Início: 02/12/2026
- Ficha: `features/ENV-01.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Receber OFX pelo link válido do cliente, conferir o arquivo e gravar envio, extrato e
movimentações atomicamente. Responder em português sem expor dados internos.

## Próxima ação
Revisar o PR da ENV-01 e integrar os contratos com INT-01, REV-01 e WEB-04.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 02/12 · S1 · Contratos publicados em `a31de4c`; 13 provas da ficha e extras publicados em `6835200` antes da lógica.
- 02/12 · S1 · Serviço, repositório, filtro de contas, escopo do link, rotas públicas, gancho da classificação, documentação e OpenAPI implementados.
- 02/12 · S1 · Issue de contrato #135 aberta para INT-01, REV-01 e WEB-04.

## Rodei
- 02/12 · S1 · `pytest tests/uploads/test_uploads_receive.py tests/uploads/test_uploads_public_link.py tests/access/test_link_cliente.py -q -n 0` → 38 passaram.
- 02/12 · S1 · `ruff check .` → passou.
- 02/12 · S1 · `cd web && PATH=/opt/venv/bin:$PATH pnpm run gerar:api` → gerou OpenAPI e schema TypeScript.
- 02/12 · S1 · `hx verify` → 704 passaram, 2 falharam antes do ajuste do teste legado e do commit do schema; repetir depois do commit.
- 02/12 · S1 · `hx verify` após o commit → ruff e pytest OK.
- 02/12 · S1 · `hx feature verify ENV-01` → c1 a c13 OK; ficha atualizada pelo harness.
- 02/12 · S1 · `hx check-clean` → 0 achados; checagem de nomes específicos pulada porque `LASTRO_NOMES_PROIBIDOS` não estava definida.

## Falhou
- 02/12 · S1 · Prova inicial de UUID comparou valor nativo do PostgreSQL com texto; corrigida a expectativa da prova.
- 02/12 · S1 · Prova de mês trocava 31/10 por 31/11, data inválida; entrada sintética corrigida para 30/11.
- 02/12 · S1 · `hx verify` viu o teste legado da DB-05 que exigia roteador público sem tratador e o schema gerado ainda sem commit; expectativa do teste legado ajustada.

## Decisões
- 02/12 · S1 · Mantidas D1 a D8 e as respostas da Julia no plano. A API ordena as contas por apelido para uma escolha estável; o repositório preserva sua ordem atual.
- 02/12 · S1 · `tests/` mudou após `6835200` apenas para corrigir UUID, data sintética impossível e expectativa legada da DB-05. Nenhum critério da ENV-01 foi relaxado.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
