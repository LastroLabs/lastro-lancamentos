# Plan — HAR-06 · Preparar o material da demo: mundo de teste, cadastro pela API, PDF de recusa, prévia e placar

**Status:** aprovado
**Branch:** feat/HAR-06-preparar-o-material-da-demo-mundo-de-tes · **Data:** 02/12/2026 · **Responsável:** arthurlleite (assumida de RaissaOliveira19 no modo intenso; janela das 8h às 12h vencida sem branch)
**Tasks:** planos/HAR-06/tasks.md

## 1. A decidir (humano)
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | O c6 espera a TED como `TED ENVIADA CPF [CPF] CNPJ [CNPJ] …`, o que só acontece com a lista da LEI-01 (CPF e CNPJ em `operacao`). O contexto diz que a HAR-06 não depende da LEI-01. | ATENÇÃO | Empilhar sobre a LEI-01 (PR #122): esta branch já trouxe a `feat/LEI-01-...`; o merge da HAR-06 vem depois do da LEI-01. | arthurlleite |
| 2 | Nome do escritório e nomes de exibição no `setup` | ATENÇÃO | Escritório com o id do cadastro (`ESC-1`); pessoas como "Chefe 1", "Contador A" (contexto §4.3). | arthurlleite |

Mudanças sugeridas na ficha (o humano aplica em PR): nenhuma; a pergunta 1 é só de ordem de merge.

## 2. Decisões tomadas pelo agente
### D1 · `demo_world` grava como superusuário e entrega `TestClient` por pessoa
- **Escolhida:** como o contexto §4.1: clona `head` com `database_templates`, lê `cadastro.json` de `synthetic_fixtures_dir`, grava escritórios, usuários (senha aleatória, `hash_password`), membros, clientes (CNPJ de `cnpjs_dos_clientes(1)`, só em memória), atribuições, contas, sócios e plano; importa `lastro` dentro da fixture. `client_as(handle, app=None)` faz `POST /session` num `TestClient` novo (`https://testserver`).
- **Sócio:** `nome_normalizado` com a mesma regra da CAD-07 (maiúsculas, sem acento, espaços colapsados), escrita de novo no teste para não importar função privada.
- **Impacto:** T2; c1, c2
- [x] confirmar

### D2 · `tools/demo.py` só com a biblioteca padrão; o `hx` injeta as dependências
- **Escolhida:** `Api` (protocolo), `UrllibApi`, `setup`, `comando_setup` (lê a senha do ambiente), `argumentos_criar_escritorio`, `escrever_pdf`, `linhas_da_previa`, `placar`, `DemoErro(mensagem, codigo)`. Nos testes, a `Api` é um embrulho de `TestClient` sem cookie guardado (o `setup` manda o `Cookie` à mão, como o `UrllibApi`); o `criar_escritorio` do c3 roda o comando real da ADM-01 (`python -m lastro.access.admin`) com a senha só no ambiente.
- **Impacto:** T3 a T6; c3 a c7
- [x] confirmar

### D3 · Quadro do placar
- **Escolhida:** formato do contexto §4.3 (`groups.*.items` com `account_code`, `source`, `posted_on`, `amount_cents`, `description`); códigos comparados sem pontos dos dois lados; casa por (data, valor, descrição), repetidos um a um. A REV-01 ainda não existe: se o quadro dela vier diferente, o ajuste é no `placar`, não nos testes de outras fichas.
- **Impacto:** T5; c7
- [x] confirmar

## 3. Resumo e abordagem
Cinco ferramentas para o time testar e a banca ver. Ordem por importância: `demo_world` primeiro (empurrado assim que c1 e c2 passarem), depois `setup`, `pdf`, `preview` e `score`.

## 4. Contexto encontrado
- **Contexto:** `docs/contexto/HAR-06.md` e `README.md` (F1, F2).
- **Conferência com o código:** `database_templates.cloned("head")`, `synthetic_fixtures_dir`, `cnpjs_dos_clientes`, `hash_password`, `create_firm_with_manager` e o comando `lastro.access.admin` — **confere**. Rotas `/session`, `/accountants` (201 já com `invitation_code`), `/invitations/accept`, `/clients`, `/clients/{id}/assignment`, `/clients/{id}/bank-accounts` (`bank`, `nickname`), `/clients/{id}/partners` (`name`) — **confere**. `plano_contas.importado_por` → `membro`; `situacao` `publicado` — **confere**. O c6 depende da lista da LEI-01 — **divergente** do §2 do contexto (pergunta 1).
- **Reaproveitar:** `harness.varrer`, `HarnessErro`, `montar_comando_docker`, padrão de `cmd_fixtures_build` (importar o módulo só dentro do comando).
- **Não criar:** código em `src/lastro/`, dependência nova, arquivo com CNPJ.
- **Pesquisa externa:** sem pesquisa externa necessária (PDF 1.4 escrito à mão, sem biblioteca).

## 5. Decisões (já resolvidas)
- 02/12 · Pergunta 1: empilhar sobre a LEI-01; merge da HAR-06 depois do #122 (arthurlleite).
- 02/12 · Pergunta 2: escritório com o id do cadastro e nomes "Chefe 1", "Contador A" (arthurlleite).
- 02/12 · O `demo_world` em `tests/conftest.py` é código da ficha e muda depois do commit só de testes; os arquivos de teste dos critérios não mudam (arthurlleite).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | c6 depende da LEI-01 (pergunta 1) | ATENÇÃO | c6 |
| 2 | c7 depende do formato do quadro da REV-01, que ainda não existe (D3) | ATENÇÃO | c7 |
| 3 | 7 critérios e dois lugares (`tests/`, `tools/`): F1 | ATENÇÃO | — |

## 7. Riscos
- Senha em argumento de processo → só no ambiente do filho; o c4 confere os argumentos.
- CNPJ gravado ou impresso → só `cnpjs_dos_clientes` em memória.
- `demo_world` lento → clone do modelo `head` (issue #93), escopo `function`.

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (não há)
- [x] Decisões do agente confirmadas
- [x] Plan e tasks revisados por arthurlleite em 02/12
