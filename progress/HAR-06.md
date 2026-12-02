# HAR-06 · Preparar o material da demo: mundo de teste comum, cadastro pela API, PDF de recusa, prévia da anonimização e placar

- Responsável: arthurlleite · Branch: `feat/HAR-06-preparar-o-material-da-demo-mundo-de-tes` · Início: 02/12/2026
- Ficha: `features/HAR-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Material da demo: `demo_world` (cadastro sintético e sessões para os testes), `hx demo setup` (cadastro pela API), `hx demo pdf` (recusa), `hx demo preview` (texto que vai à IA) e `hx demo score` (acerto por origem).

## Próxima ação
Acompanhar a revisão do PR #123 (o #122 da LEI-01 já entrou na `developer`). Quando a REV-01 existir, rodar `hx demo score` de verdade.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 02/12 · S1 · Ficha assumida de RaissaOliveira19 no modo intenso (janela das 8h às 12h vencida sem branch); plan e tasks aprovados por arthurlleite.
- 02/12 · S1 · Empilhada sobre a LEI-01: o c6 espera a TED com `CPF [CPF] CNPJ [CNPJ]`, que depende da lista nova.
- 02/12 · S1 · Testes de c1 a c7, commit só de testes `c0c8444`.
- 02/12 · S1 · `demo_world` em `tests/conftest.py`, empurrado logo depois do c1 e c2 (`8d89fb5`).
- 02/12 · S1 · `tools/demo.py` (setup, PDF, prévia, placar, `ler_quadro`) e subcomandos `hx demo`; seção Demo em `docs/modulos/harness.md`.

## Rodei
- 02/12 · S1 · Testes antes do código → c1/c2 sem a fixture `demo_world`; c3 a c7 sem o módulo `demo`.
- 02/12 · S1 · Ensaio real num projeto Docker separado (`COMPOSE_PROJECT_NAME=lastrodemoensaio`, apagado depois com `down -v`): `hx demo setup` sem senha → saída 2; com senha → dois escritórios em ~4 s, saída 0; de novo → "O ambiente já está pronto. Nada foi alterado."; pela API real, contador_a vê só o EMP-1, contador_b recebe 404 no EMP-1, chefe vê os responsáveis; API parada → ERRO/MOTIVO/CORREÇÃO e saída 2. A senha não apareceu em `ps`.
- 02/12 · S1 · `hx demo pdf` duas vezes → mesmo SHA-256; `pdfinfo` 1 página, PDF 1.4; `pdftotext` lê o texto com acento.
- 02/12 · S1 · `hx demo preview` → 30 linhas; TED `TED ENVIADA CPF [CPF] CNPJ [CNPJ] [AGENCIA] [CONTA]`; sócio como `PESSOA_001`.
- 02/12 · S1 · `hx check-clean` → 0 achados. `hx verify` → OK. `hx feature verify HAR-06` → c1 a c7 OK.
- 02/12 · S2 · Revisão do PR: no HEAD `5cb12a9` o `check-clean` da CI falhou (1 achado) na própria anotação de "Falhou" deste arquivo, que citava a constante antiga com o valor. O 0 achados da S1 foi antes dessa anotação. Anotação reescrita sem a forma "constante = valor".

## Falhou
- 02/12 · S1 · `check-clean` acusou "possível segredo" nas constantes que guardavam o nome da variável de ambiente da demo: a regra pega identificador com senha/password seguido de atribuição a um valor de 16+ caracteres, mesmo quando o valor é só o nome da variável. Renomeadas (`ACCESS_VARIABLE`, `VARIAVEL_DE_ACESSO`); no teste, em commit próprio (`964b0bd`), sem mudar asserção.
- 02/12 · S1 · `ruff format` reformatou linhas antigas de `tools/harness.py` e `tests/conftest.py`; desfeito, ficou só o acréscimo da HAR-06.
- 02/12 · S1 · Ensaio: a API não subiu numa recriação rápida do projeto (DNS do Docker não resolveu `db`); `up --force-recreate` resolveu. Sem relação com o código.

## Decisões
- 02/12 · S1 · D1 a D3 e perguntas 1 e 2 do plan aprovadas por arthurlleite.
- 02/12 · S1 · `hx demo score` lê `GET /clients/{id}/review?period=MM/AAAA` (contexto da REV-01); ajuste em `demo.placar` se a REV-01 mudar nomes.
- 02/12 · S1 · `hx fixtures build` apaga `fixtures/demo/`; registrado como armadilha, sem mudar o fixtures build (fora do escopo).

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações