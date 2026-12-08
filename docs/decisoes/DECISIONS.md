# Lastro — DECISIONS.md

Registro das decisões do projeto. Uma linha por decisão: ID, data, decisão, motivo em uma linha e fichas afetadas.
Quem decide as perguntas de negócio (D-xx) é a líder. Decisão nova entra aqui antes de entrar no código (AGENTS.md, regras 9 e 12).

Legenda de status: **aprovada** (decidida pela líder) · **assumida** (recomendação da revisão aplicada sem mudar o escopo de nenhum RF; a líder pode reverter) · **pendente**.

## 1. Arquitetura e banco de dados

| ID | Data | Status | Decisão | Motivo | Fichas afetadas |
|---|---|---|---|---|---|
| ARQ-01 a ARQ-08 | 2026-11-18 | aprovada | Arquitetura do sistema como em `gitpages/src/content/docs/decisoes/arquitetura.md`: monólito modular em **Python 3.14** + FastAPI, SPA React, sessão no servidor, fila no PostgreSQL, gateway único de IA, API em `/api/v1`. | Estudo de arquitetura aceito; destrava a fundação da S1. | NUC-01, NUC-02, NUC-03, ACE-01..05, IA-02 |
| BD-01 a BD-08 | 2026-11-18 | aprovada | Banco de dados como em `gitpages/src/content/docs/decisoes/banco-de-dados.md`: **PostgreSQL 18**, migrações versionadas, isolamento por escritório e carteira com RLS, centavos em BIGINT, CI com PostgreSQL e fixtures sintéticas. | Estudo de banco aceito; destrava migrações e isolamento. | NUC-01, NUC-03, HAR-03 |
| BD-07 (emenda) | 2026-11-23 | assumida | O banco de teste do `hx verify` e da CI é um PostgreSQL 18 descartável, criado pelo Testcontainers a cada execução (imagem oficial `postgres:18`), e não um serviço fixo do Compose. O serviço `dev` fala com o Docker só pelo `docker-proxy` (`tecnativa/docker-socket-proxy`, fixado por digest), o **único** container que monta o socket do Docker; os dois ficam no perfil `dev`, e o `docker compose up` sobe só `api` e `db`. O proxy roda com `privileged: true` e monta o socket como somente leitura (`:ro`); o `:ro` não limita a API do Docker, quem limita são as permissões do proxy. O proxy libera só o que o Testcontainers usa (`POST`, `CONTAINERS`, `ALLOW_START`, `ALLOW_STOP`, `EXEC`, `IMAGES`, `NETWORKS`, `INFO`). O Ryuk fica desligado: a fixture remove o container. O banco de teste é alcançado por uma porta publicada no host (`host.docker.internal`). | Banco limpo por execução, sem configuração manual e sem montar o socket no `dev`. Riscos aceitos na NUC-01: o `EXEC` vale para qualquer container do host, a porta do banco de teste fica aberta durante a sessão e o proxy roda com `privileged` (sem o isolamento de SELinux/AppArmor do Docker), que o README do proxy exige. | NUC-01, HAR-03 |
| FER-01 | 2026-11-23 | assumida | Dependências Python com **uv**: `pyproject.toml` (grupo `dev` à parte, PEP 735) e `uv.lock` versionado; o build roda `uv sync --locked` e falha se o lock estiver desatualizado. Um só `Dockerfile`, em estágios `dev` e `runtime` (este sem o grupo dev). Sai o `requirements-dev.txt`. Versão do uv fixada na imagem (`0.13.9`, por digest). | Trava também as dependências transitivas e separa dev de produção sem ferramenta extra. Lock mudou → rebuild da imagem. | NUC-01 e todas as fichas com código Python |

Consequência: o AGENTS.md §1 deixa de listar o banco como "em aberto" e passa a dizer Python 3.14. O `Dockerfile` passou para `python:3.14.10-slim-trixie` na NUC-01; o Python 3.14 está coberto pela c1 e pela c6 da ficha. Ainda falta atualizar a regra 12 do AGENTS.md e a §10 do ARCHITECTURE.md, que citam Python 3.12 (PR separado, resposta 6 do plano da NUC-01).

## 2. Perguntas de negócio (D-xx)

Padrões provisórios e configuráveis, tirados de "Encaminhamento proposto pelos estudos" (`gitpages/src/content/docs/decisoes/index.md`). Valem até o piloto mostrar o contrário.

| ID | Data | Status | Decisão | Motivo | Fichas afetadas |
|---|---|---|---|---|---|
| D-02 | 2026-11-18 | aprovada (provisória) | Regra mínima de adquirente prevista, mas **desativada** até a confirmação; leitores extensíveis. | Padrão dos estudos; não muda o escopo agora. | — (nenhuma neste lote) |
| D-03 | 2026-11-18 | aprovada | **Todo** nome de contraparte, pessoa ou empresa, é pseudonimizado antes de ir à IA (`PESSOA_nnn` / `EMPRESA_nnn`). Ligado por padrão e configurável. Fecha a P-06 da revisão. | Protege dado de terceiros sem depender de lista de nomes. | IA-01, IA-02 |
| D-04 | 2026-11-18 | aprovada (provisória) | Terceiro banco parametrizado; nenhum banco novo como entrega confirmada. | Padrão dos estudos. | — |
| D-05 | 2026-11-18 | aprovada (provisória) | Layout do Domínio provisório (`layouts/dominio.yaml` marcado PROVISORIO) até o teste real de importação. | Padrão dos estudos. | — |
| D-06 | 2026-11-18 | aprovada (provisória) | Link do cliente vale **7 dias**; arquivo de no máximo **20 MiB**. Os dois configuráveis. | Padrão dos estudos, medido no piloto. | ACE-05 |
| D-07 | 2026-11-18 | aprovada (provisória) | Carteira individual: cada contador vê só os clientes atribuídos a ele. | Padrão dos estudos. | NUC-02, ACE-03, ACE-04, CAD-04..07, ACE-05 |
| D-09 | 2026-11-18 | aprovada (provisória) | Um responsável ativo por cliente (o modelo aceita vários vínculos); o chefe vê o escritório inteiro. | Padrão dos estudos. | NUC-02, ACE-02, ACE-03, ACE-04 |

D-01 e D-08 continuam pendentes.

## 3. Processo

| ID | Data | Status | Decisão | Motivo | Fichas afetadas |
|---|---|---|---|---|---|
| PROC-01 | 2026-11-18 | aprovada | Branch da verdade = `developer` (base das branches `feat/*`). | Alinha com o `hx feature start`. | todas |
| PROC-02 | 2026-11-18 | aprovada | Identidade = `HX_USUARIO` = handle do GitHub (o mesmo de `responsavel`). | Um só identificador entre ficha, harness e GitHub. Desde 02/12/2026 (§15, H7) o `hx feature start` não recusa mais quem não é o `responsavel`: grava quem iniciou como novo responsável. | todas |
| PROC-03 | 2026-11-18 | aprovada | Onda = semana, de 1 a 4. | Planejamento até 07/12. | todas |
| PROC-04 | 2026-11-18 | aprovada | `verificacao` lista 100% dos testes da ficha. | A evidência do `hx feature verify` cobre a ficha inteira. | todas |

## 4. Revisão das fichas da onda S1 (P-xx)

| ID | Data | Status | Decisão | Motivo | Fichas afetadas |
|---|---|---|---|---|---|
| P-01 | 2026-11-18 | aprovada | Status HTTP: **401** sem sessão ou com sessão encerrada; **403** com sessão, mas o papel não permite; **404** para recurso de outra carteira, de outro escritório ou inexistente, com corpo idêntico ao de um recurso inexistente, inclusive em rotas que alteram dados. | Impede descobrir se um recurso de outro escritório existe. | ACE-01..05, CAD-03..07 |
| P-02 | 2026-11-18 | aprovada | **Só o chefe cadastra cliente.** Um contador sozinho no escritório é o próprio chefe. | RF-AUT-03 (mais recente) e D-09. | ACE-02, CAD-03 |
| P-02a | 2026-11-18 | aprovada | **Releitura do RF-CAD-01:** "o chefe deve poder cadastrar um cliente com nome e CNPJ"; o critério passa a ser "o cliente aparece no escritório depois de salvo e, atribuído, na carteira do contador". | Consequência da P-02. | CAD-03 |
| P-03 | 2026-11-18 | aprovada | "Fichas encadeadas na mesma onda" conta só a dependência **direta**. CAD-04, CAD-05, CAD-07 e ACE-05 dependem de NUC-02 + ACE-02, e não de ACE-03. | ACE-03 é a tela de listagem; as outras só precisam da regra e da atribuição. | CAD-03..07, ACE-05 |
| P-05 | 2026-11-18 | superada | Python 3.14 (ARQ-08 aprovada). | Decidido acima. | NUC-01 |
| P-06 | 2026-11-18 | aprovada | Ver D-03. | — | IA-01, IA-02 |
| P-07 | 2026-11-18 | assumida | "Onda 1 = 6 fichas" conta só as fichas novas; as preexistentes passing não contam. | A líder já disse o mesmo na rodada 2. | HAR-02, HX-10 |
| P-08 | 2026-11-18 | assumida | HX-10 mantém o ID (preexistente); novas fichas de CI usam `CI-nn`. O validador trata HX-10 como exceção. | Renomear mexe em evidência e branch. | HX-10, HAR-04 |
| P-10 | 2026-11-18 | substituída (§11 T1) | Planilha do plano: cabeçalho `código` e `nome` na linha 1. É uma **suposição**, a confirmar com os pilotos. | Destrava CAD-02 sem esperar o modelo dos pilotos. | CAD-02, CAD-05, HAR-03 |
| P-11 | 2026-11-18 | assumida | Uma nova carga do plano **substitui** o plano anterior; se a conta transitória não estiver no plano novo, o cliente fica sem transitória. | Mais simples e auditável; segue o critério do RF-CAD-04 ("a conta precisa existir no plano"). | CAD-05, CAD-06 |
| P-12 | 2026-11-18 | assumida em parte | Criada a HAR-04 (alinhamento do validador e do check-clean). **Não** criada ficha de CI de banco: o banco de teste no ambiente de verificação entra na NUC-01 (c6). | Evita uma ficha nova; BD-07 fica coberta pela NUC-01. | HAR-04, NUC-01 |
| P-09 | 2026-11-22 | aprovada | **Chefe vê a lista; só o responsável acessa.** (1) **Lista:** o chefe vê todos os clientes do escritório, só com `id`, nome, CNPJ e responsável ativo (ou "sem responsável"); o contador vê só a própria carteira. (2) **Acessar** (abrir o cliente, ler o cadastro, alterar, gerar ou invalidar link e, no futuro, revisar e exportar) é **só do responsável ativo**, seja contador ou chefe. (3) O chefe pode **atribuir um cliente a si mesmo**; cliente sem responsável não é acessado por ninguém. (4) Chefe do mesmo escritório que não é o responsável recebe **403** "Atribua este cliente a você para fazer isso.", sem dado do cliente. (5) Ordem ao acessar: 401 sem sessão → 404 inexistente ou de outro escritório → permitido se responsável ativo → 403 se chefe do mesmo escritório → 404 nos demais; 403 e 404 saem antes de validar o corpo. (6) **Gestão de atribuição** (atribuir, consultar o responsável, reatribuir) só exige ser chefe do mesmo escritório, sem ser o responsável. (7) `GET /api/v1/contadores` passa a listar também o chefe, para ele poder se escolher como responsável. Exceção à P-01 só no caso (4). | Os estudos já diziam "o chefe revisa e exporta quando estiver atribuído"; resolve o escritório de uma pessoa só (P-02). | NUC-02, ACE-02, ACE-03, ACE-04, DB-01, CAD-04..07, ACE-05; consome a regra: CAD-03 e as futuras fichas de revisão e exportação |
| P-13 | 2026-11-25 | aprovada | Recusa por dado inválido (ex.: CNPJ inválido, nome vazio, conta fora do plano) é **422**, em RFC 9457 (`application/problem+json`), com a mensagem que diz o que corrigir. Decidido por caio-nascime no plano da CAD-03 (pergunta 1). Fichas com `[definir P-13]` passam a usar 422. | Surgiu ao aplicar a P-01. 422 separa dado recusado pela regra de pedido malformado. | CAD-03, CAD-04, CAD-06, CAD-07 |

## 5. Revisão documental da DB-01 — 23/11/2026

Decisões explícitas do responsável pela DB-01 nesta data. Não constituem aprovação do plano, nem mudança de critérios, estados ou evidências das fichas.

| Referência | Situação | Decisão e alcance |
|---|---|---|
| DB-01/B1 | Decidida pelo responsável | Manter os nomes físicos definidos na ficha DB-01; exceção ao inglês/plural do CODING_STANDARDS.md. Classes Python não foram nomeadas por essa decisão. |
| DB-01/B2 | Decidida pelo responsável | Políticas RLS na NUC-03; sua conclusão é obrigatória antes de usar dados de piloto. Não criar políticas permissivas de contorno. DB-01 não prova isolamento completo de acesso. |
| DB-01/B3 | Decidida pelo responsável | Enquanto `hx fixtures build` estiver indisponível, permitir dados sintéticos determinísticos nos testes DB-01: nomes fictícios, hashes inventados e CNPJs com DV inválido nos casos sem validação fiscal. **Atualização de 24/11/2026.** A exceção se encerra quando a HAR-03 (PR #58) disponibilizar o comando na `developer`. A partir daí, testes novos que precisarem de cadastro ou extrato completos usam a fixture de sessão `synthetic_fixtures_dir`. Os testes existentes da DB-01 não precisam migrar e mantêm seus dados sintéticos atuais. Proposta de 25/11/2026, a confirmar pelo responsável da DB-01. A exceção da DB-02/B1 (§6) é separada. Ver [Dados de teste](../SECURITY.md#3-dados-de-teste). |
| DB-01/B4 | Confirmada pelo responsável | Modelagem completada, incluindo CONVITE; F1–F5 confirmados em 23/11/2026, conforme linhas abaixo. |
| DB-01/testes | Decidida pelo responsável | Exigir os seis nomes de teste de `verificacao` da ficha, permitindo testes adicionais. Não alterar critérios sem apresentar proposta. |

Detalhes de DDL confirmados: `gitpages/src/content/docs/modelagem/modelo-fisico.md`, seção “Recorte físico da DB-01”. Escolhas técnicas D1–D3 confirmadas e proposta separada de critérios: `planos/DB-01/plan.md`.

### Confirmações da revisão final — 23/11/2026

| Referência | Decisão confirmada pelo responsável |
|---|---|
| F1 | NOT NULL em membro.usuario_id, sessao.membro_id/criada_em/expira_em e atribuicao.membro_id/atribuido_por. |
| F2 | Sem defaults temporais adicionais; manter somente os explícitos na ficha. |
| F3 | FKs diretas membro.escritorio_id e cliente.escritorio_id → escritorio(id); sem duplicar relações garantidas por FKs compostas. |
| F4 | Todas as FKs com ON DELETE/UPDATE NO ACTION e NOT DEFERRABLE, sem cascata. |
| F5 | Seis índices auxiliares listados no modelo físico e convenção D2; sem unicidade global adicional de id. |
| D1 | UUID v4 no banco com gen_random_uuid(). |
| D2 | Base declarativa comum, classes e convenção de nomes descritas no plano; caminhos confirmados em A1. |
| D3 | Migração explícita independente dos modelos vivos. |
| A1 | Modelos em access/models.py e registry/models.py, base em core/models.py e revisão em migrations/versions/ autorizados. |
| A2 | Ficha única; sessões separadas de testes e implementação. |
| A3 | Revogar convite expirado ainda pendente antes de reemitir; 48 h é apenas exemplo. |
| A4 | Cobertura ampliada; preservar seis testes obrigatórios, permitindo adicionais. |
| A5 | Sincronizar CONVITE nos dados e diagramas interativos, preservando o restante da modelagem. |

Confirmações não aprovam o plano inteiro. Em 23/11/2026, após autorização explícita do responsável, os complementos propostos de c1/c2/c5/c6 foram aplicados à ficha (R1), preservando c3/c4, os seis comandos de teste, estado e evidência. R2 atualizou o verificador para 28 entidades e presença explícita de CONVITE, preservando as demais checagens. As verificações estruturais e de interações passaram; nenhum teste DB-01 ou código de produto foi escrito.

**Aprovação posterior — 23/11/2026:** `guin409` aprovou explicitamente o plano e as tasks da DB-01 com as decisões registradas e autorizou o commit do material revisado. A aprovação consta em `planos/DB-01/plan.md`; esta sessão permanece sem escrita de testes ou implementação. O estado e a evidência da ficha não foram alterados.

### Complemento D2/F5 — nomes dos índices de convite — 23/11/2026

O responsável definiu os nomes abaixo e autorizou registrar este complemento no plano e na documentação, ajustar os testes e reexecutar as verificações para revisão antes do commit:

- Auxiliar: `ix_convite_escritorio_id_membro_id`, não único, em `(escritorio_id, membro_id)`, sem predicado.
- Único parcial: `uq_convite_escritorio_id_membro_id_pendente`, `UNIQUE` em `(escritorio_id, membro_id)` com `WHERE usado_em IS NULL AND revogado_em IS NULL`.

Somente os nomes distinguem os dois índices; suas colunas, unicidade e predicados permanecem como aprovados. A decisão não autoriza implementação, migrações ou commit nesta etapa e não altera critérios, estado ou evidência da ficha.

## 6. Decisões da DB-02 — 23/11/2026

Raissa aprovou o plano e as tarefas da DB-02 nesta data, incluindo as escolhas D1–D3 e os pontos abaixo:

| Referência | Decisão e alcance |
|---|---|
| DB-02/B1 | Enquanto HAR-03 não gerar fixtures, os testes de esquema da DB-02 podem criar apenas registros sintéticos transitórios no banco descartável, com nomes fictícios e CNPJ de verificador inválido. Nenhum dado real ou fixture persistida. **Atualização de 24/11/2026 (decisão da responsável).** A exceção se encerra quando a HAR-03 (PR #58) disponibilizar `hx fixtures build` na `developer`. A partir daí, testes novos da DB-02 que precisarem de dados de fixture usam o comando. Cada teste existente da DB-02 pode manter os registros sintéticos transitórios até a próxima alteração de seus dados, quando migra para `hx fixtures build`. |
| DB-02/B2 | Preservar os nomes físicos em português e os quatro nomes de teste definidos pela ficha; classes e auxiliares Python seguem a convenção em inglês. |
| DB-02/B3 | A DB-02 entrega as restrições do esquema. As políticas RLS seguem na NUC-03, cuja conclusão é obrigatória antes de dados de piloto. |

## 7. Decisões da ACE-01 — 24/11/2026

Respostas às perguntas 1 e 2 do plano da ACE-01, dadas por caio-nascime (dono da ACE-02) na revisão do PR #57. Valem para o MVP.

| Referência | Decisão e alcance |
|---|---|
| ACE-01/E1 | **Prazo da sessão:** a sessão cai depois de 2 h sem uso e nunca passa de 12 h desde a entrada. Cada pedido aceito renova `sessao.expira_em` (agora + 2 h, limitado a `criada_em` + 12 h); o token não muda. Detalhe em `planos/ACE-01/plan.md`, D9. |
| ACE-01/E2 | **Um escritório por usuário:** entrar exige um único vínculo ativo, em escritório ativo. Quem trabalha em dois escritórios usa um usuário em cada. Se houver dois vínculos, a entrada responde 409 "Este usuário está em mais de um escritório. Peça ao chefe um usuário para cada escritório.", só depois da senha certa (com a senha errada, continua a 401 de sempre). Escolher o escritório na entrada foi descartado: muda a lógica do convite (ACE-02) e não cabe no prazo. Detalhe em `planos/ACE-01/plan.md`, D10. |

## 8. Decisões da DB-03 — 25/11/2026

Respostas de camposs04 (responsável da DB-03) às perguntas 1 e 2 de `planos/DB-03/plan.md`. A responsável aceitou a sugestão de padrão do plano nas duas. camposs04 aprovou o plano e as tarefas da DB-03 nesta data, incluindo as escolhas D1–D6.

| Referência | Decisão e alcance |
|---|---|
| DB-03/B1 | Os testes de esquema da DB-03 podem criar escritório, usuário, membro e cliente transitórios no próprio teste, no banco descartável, nos moldes da DB-02/B1: nomes fictícios `*_TESTE_DB03`, CNPJ com dígito verificador inválido, hashes inventados (`"a"*64`), UUIDs gerados pelo banco e nenhum arquivo em `fixtures/`. Motivo: o `cadastro.json` de `synthetic_fixtures_dir` (HAR-03) não traz CNPJ, que é obrigatório em `cliente`. Nenhum dado real. A exceção vale só para os testes da DB-03. Aval dado por camposs04 em 25/11/2026, como responsável pelo `SECURITY.md`. Ver [Dados de teste](../SECURITY.md#3-dados-de-teste). |
| DB-03/B2 | Estende a exceção de nomes da DB-01 às tabelas da DB-03 no módulo `access`. Os nomes físicos de tabelas e colunas ficam em português, exatamente como na ficha (`competencia`, `link_cliente`, `hash_token`...), assim como os quatro nomes de teste. As classes Python seguem em inglês (`Period` e `ClientLink`, D1 do plano). |

## 9. Anonimização de telefone, e-mail e chave Pix — 26/11/2026

Decisão de camposs04 (líder) sobre a issue #69, aberta na revisão do PR #67 (IA-02, item 3 de "Para o humano decidir"). Amplia o escopo do RF-SEG-03, que hoje cobre só CPF, CNPJ, agência e conta.

| Referência | Decisão e alcance |
|---|---|
| RF-SEG-03/A1 | **Aprovada.** A anonimização passa a cobrir também telefone, e-mail e chave Pix, com os marcadores `[TELEFONE]`, `[EMAIL]` e `[CHAVE_PIX]`, além dos atuais `[CPF]`, `[CNPJ]`, `[AGENCIA]` e `[CONTA]`. Motivo: dado pessoal não pode ir para o LLM nem para logs (regra 1 do AGENTS.md e promessa de LGPD aos pilotos). Exemplos fictícios: `TED TEL (00) 00000-0000` → `TED TEL [TELEFONE]`; `PIX exemplo@exemplo.com` → `PIX [EMAIL]`. |
| RF-SEG-03/A2 | **Pendente.** Uma chave Pix pode ser CPF, CNPJ, e-mail, telefone ou chave aleatória (EVP). A implementação precisa definir a precedência entre `[CHAVE_PIX]` e os marcadores de CPF, CNPJ, e-mail e telefone (por exemplo, se um CNPJ usado como chave Pix vira `[CNPJ]` ou `[CHAVE_PIX]`). Fica em aberto; decidir no plano da implementação. |

Consequência: `src/lastro/ai/anonymization.py` passa a precisar dessas regras, a implementar em PR separado (a #69 segue aberta para isso). Pela regra 9 do AGENTS.md, antes do código o RF-SEG-03 (`gitpages/src/data/fonte/requisitos-v0.2.md` e o JSON gerado), o `docs/SECURITY.md` §5 e a ficha da feature precisam ser atualizados.

## 10. Decisões da NUC-03 — 26/11/2026

Plano em `planos/NUC-03/plan.md`. D1 a D5 confirmadas por jvsauma; P4 revista, P5 e P6 respondidas por caio-nascime na revisão do PR #76, com a concordância de jvsauma. Valem para toda ficha que lê ou grava tabela com escritório.

| Referência | Decisão e alcance |
|---|---|
| NUC-03/R1 | **RLS forçada** em todas as tabelas com escritório (12 hoje). O escritório vai ao banco por `set_config('app.firm_id', …, true)`, reaplicado a cada transação por `use_firm` (`core/db.py`). Sem escritório, a aplicação não vê nem grava nada, sem erro. Tabela nova com `escritorio_id` precisa de `ENABLE` e `FORCE`, da política da aplicação e da política do dono na própria migração. Sem `BYPASSRLS` e sem política aberta para `lastro_app`. Plano D1 a D3. |
| NUC-03/R2 | **Buscas antes de se saber o escritório** só por funções `SECURITY DEFINER` (dona `lastro_owner`, `search_path` fixo, `EXECUTE` só para `lastro_app`, retorno mínimo): `buscar_sessao_por_hash`, `buscar_vinculos_do_usuario`, `buscar_convite_por_hash`, `buscar_usuario_por_login` (`0005`) e `buscar_link_por_hash` (`0006`). Nome e retorno são contrato v0 (regra 11). A aplicação não lê `usuario.credencial_hash` direto. Plano D2, D4 e D6. |
| NUC-03/R3 | **Link do cliente:** `buscar_link_por_hash` filtra o link invalidado e devolve escritório, link, cliente, competência e `expira_em`. O vencido é recusado pelo **app**, com o próprio relógio e a mesma recusa do inexistente (P5 = A), para a ACE-05 poder testar o segundo exato. A RLS isola por escritório, não por cliente: quem abre o link só vê o cliente e a competência que a função devolveu (ACE-05, c8). |
| NUC-03/R4 | **Nunca ler `usuario` inteiro pelo ORM.** Vale para toda ficha que lê `usuario` (nome ou login de uma pessoa, responsável de um cliente, lista de contadores). O app não tem leitura de `credencial_hash` (R2), e o modelo `User` mapeia essa coluna: `db.get(User, …)`, `select(User)` ou um relacionamento que carregue `User` montam um `SELECT` com ela, e o banco recusa a consulta inteira (`permission denied for table usuario`). Ler só as colunas necessárias (`select(User.id, User.identificador_login, User.nome)`, como `access/repository.py` já faz). Gravar a senha continua permitido, com `update(User).where(User.id == …).values(credencial_hash=…)`, sem carregar o objeto e sem `RETURNING` da coluna. Recomendado: marcar a coluna em `access/models.py` com `deferred=True, deferred_raiseload=True`, para o ORM nunca carregá-la sozinho e o erro, se houver, sair no Python apontando o campo. Aprovada por caio-nascime em 26/11/2026, a partir da ACE-02/F2. |

### Pendências para a ACE-05 (decididas em 01/12/2026)

Q1 e Q2 foram respondidas por camposs04 (responsável da ACE-05 e líder) em 01/12/2026, no plano `planos/ACE-05/plan.md`. A decisão está na tabela seguinte. A N1 continua valendo e virou a D3 do plano.

| Referência | Pergunta | Sugestão (não é decisão) |
|---|---|---|
| ACE-05/Q1 | **Quem cria a competência?** O link exige `competencia_id`, a DB-03 só cria a tabela e nenhuma ficha grava a linha. Opções: (a) gerar o link cria a competência se ela não existir; (b) outra ficha cria; (c) só semente de teste, o que deixa o fluxo real sem caminho. **Decidida: (a)**, ver abaixo. | (a): é o único caminho que não pede ficha nova. |
| ACE-05/Q2 | **Onde se configura a validade do link?** A D-06 diz "configurável" e o RF-SEG-01 diz "[definir]"; o c2(2) da ACE-05 pede "validade configurada para 1 dia". Opções: variável de ambiente, configuração por escritório ou parâmetro da rota. **Decidida: variável de ambiente**, ver abaixo. | Variável de ambiente com padrão de 7 dias: é a mais simples, e a D-06 é provisória. |
| ACE-05/N1 | **Nota para o plano (não é pergunta):** `link_cliente.criado_em` tem `now()` do banco como padrão e a `0004` exige `expira_em > criado_em`. Se o app calcular `expira_em` com o próprio relógio, um teste que atrase esse relógio na geração quebra a restrição, e "exatamente 7 dias após a geração" deixa de ser exato. O app deve gravar também `criado_em` e fazer `expira_em = criado_em + validade`, os dois do mesmo relógio. | — |

### Decisões para a ACE-05

Decididas por camposs04 (responsável da ACE-05 e líder) em 01/12/2026, em resposta às perguntas 1, 2, 7 e 8 e às decisões D8 a D11 de `planos/ACE-05/plan.md`.

| Referência | Decisão e alcance |
|---|---|
| ACE-05/Q1 | **Gerar o link cria a competência do mês se ela ainda não existir.** Se o índice único `uq_competencia_escritorio_id_cliente_id_mes` (cliente + mês) já tiver a linha, usa-se a competência existente e o seu `id`, sem erro. Nenhuma ficha nova. A competência entra e sai como `"MM/AAAA"`; inválida → 422 (P-13) "Informe a competência no formato MM/AAAA.". Critérios c1, c2, c6 e c8 da ACE-05. |
| ACE-05/Q2 | **A validade do link vem da variável de ambiente `LASTRO_LINK_DIAS`**, lida em `core/config.py`, com padrão 7 (D-06) e inteiro ≥ 1, no mesmo molde de `LASTRO_CONVITE_HORAS`. Valor inválido impede a API de subir. Documentada no `.env.example`. Critério c2 da ACE-05. |
| ACE-05/R1 | **Abrir o link exige cliente ativo e responsável ativo.** A abertura recusa, com o mesmo `InvalidClientLinkError` e o mesmo corpo do link inválido (c3), quando o cliente está com `cliente.ativo = false`, não tem atribuição aberta ou tem como responsável um membro com `membro.ativo = false` ou `usuario.ativo = false` (como no login). Lê `cliente.ativo` por `registry.service.client_name` (devolve `None` nesses casos) e o responsável por `access.repository.has_active_responsible`. Critério c10 (plano D10 e pergunta 7). |
| ACE-05/R2 | **O código do link não vai para o log de acesso.** Um `logging.Filter` no logger `uvicorn.access`, instalado uma vez por `create_app`, troca o segmento depois de `/api/v1/publico/` por `***`; o resto do caminho e a query ficam. Proxy reverso tem o próprio log, fora do alcance (hospedagem `[definir]`). Critério c9 (plano D8). |
| ACE-05/R3 | **Limite nas rotas do link público.** O padrão de 20 recusas por IP em janela fixa de 15 minutos desde a primeira recusa é configurável por `LASTRO_LINK_TENTATIVAS`. O bloqueio responde 429 RFC 9457 com `Retry-After` antes de consultar o link, e o acesso válido não soma recusa. No ambiente local, a contagem continua em memória por processo com a varredura e o teto da ACE-05/D12. Na homologação da #198, o PostgreSQL compartilha a contagem entre réplicas e guarda apenas uma chave HMAC derivada do IP. O serviço retorna 503 se a contagem estiver indisponível. O `Fly-Client-IP` só é aceito de pares explicitamente autorizados após validação do ingresso, sem confiar em `X-Forwarded-For`. [Publicação e evidências](hosting-api-runbook.md). |
| ACE-05/R4 | **Testes dos riscos na ficha.** c9, c10 e c11 entram em `criterios` e `verificacao` da ACE-05 pelo [PR #101](https://github.com/LastroLabs/lastro-lancamentos/pull/101), contra a `developer`. Mudar só `verificacao` quebraria a validação das fichas (cada verificação precisa de um critério existente) e, com ela, o `hx` e a CI de todos. O custo do c1 (1000 gerações) fica como está e é medido no `progress` (plano D9). Pergunta 8. |
| ACE-05/R5 | **A competência do link não tem faixa de datas, de propósito, por enquanto.** Gerar o link aceita qualquer `MM/AAAA` com mês de 01 a 12 e ano de 0001 a 9999; nenhum RF nem a D-06 definem uma faixa. O formato inválido continua 422 "Informe a competência no formato MM/AAAA.". Não acrescentar faixa sem a resposta da ACE-05/Q3: só até o mês corrente quebraria o c8, que gera o link de `11/2026` com o relógio em 01/10/2026. Decidido por camposs04 em 02/12/2026, na revisão do PR #104 (comentário 2). |

### Pergunta aberta ao produto (ACE-05)

| Referência | Pergunta | Situação |
|---|---|---|
| ACE-05/Q3 | **Qual faixa de competência o contador pode escolher ao gerar o link?** Hoje vale de 01/0001 a 12/9999 (ACE-05/R5), e cada geração grava a linha em `competencia`, que nada apaga. Opções: (a) livre, como hoje; (b) a partir de um ano mínimo e até N meses à frente; (c) só até o mês corrente, o que muda o teste do c8. Se houver faixa, falta também o texto da recusa. | `[definir]`: produto. Aberta em 02/12/2026 na revisão do PR #104 (comentário 2). |

### Decisões para a ACE-02

Aprovadas por caio-nascime (responsável da ACE-02) em 26/11/2026, para alinhar a ACE-02 à NUC-03. F1: a NUC-03/R2 tirou do app a leitura de `usuario.credencial_hash`, mas a ACE-02 precisa saber quem já criou a senha (situação na lista em c1, c2 e c5; recusa "Este contador já criou a senha." em c5 (5)). O convite não resolve: o chefe da ADM-01 e os contadores da semente têm senha sem nunca ter tido convite.

| Referência | Decisão e alcance |
|---|---|
| ACE-02/F1 | **Função `usuarios_com_senha(uuid[])`**, no padrão da NUC-03/R2 (`SECURITY DEFINER`, dona `lastro_owner`, `search_path` fixo, `EXECUTE` só para `lastro_app`). Recebe ids de usuário e devolve só `usuario_id` e `tem_senha` (booleano), nunca o hash. Responde só por quem é membro do escritório definido na transação (`app.firm_id`); sem escritório, 0 linhas. Criada em migração própria da ACE-02, a seguinte à `0006`. Critério c10 da ACE-02. Nome e retorno são contrato v0 (regra 11), registrado em `ARCHITECTURE.md` (seção 6) e em `docs/modulos/access.md`; sem issue separada, por decisão do responsável em 26/11/2026. Alternativas descartadas: coluna legível nova em `usuario` (muda o modelo da DB-01) e usar `buscar_usuario_por_login` na lista (traz o hash para um código que não precisa dele). |
| ACE-02/F2 | **Aplica a NUC-03/R4** (nunca ler `usuario` inteiro pelo ORM). Na ACE-02, os pontos que leem `usuario` são a lista de contadores (c1), a conferência do login no aceite (c2 e c3 (e)) e a checagem de usuário repetido (c4); todos leem só colunas. A senha do aceite é gravada por `update(User)` direto, sem carregar o usuário (c2). |
| ACE-02/F3 | **O convite vencido é decidido pelo relógio do banco.** `buscar_convite_por_hash` filtra com `expira_em > now()` (`0005`), então o aceite segue o relógio do banco. A situação `convite_vencido` da lista usa a mesma regra (`expira_em <= now()` na consulta), para nunca discordar do aceite. Nos testes, o convite vencido é criado no banco com `expira_em` no passado; adiantar o relógio do app não tem efeito. **Diferença intencional** em relação ao link do cliente, que é decidido pelo relógio do app (NUC-03/R3): cada uma segue o que a sua função já faz; não "uniformizar" sem mudar a função, os testes e as fichas. Critérios c3 (b) e c5 da ACE-02. |
| ACE-02/F4 | **O aceite passa pela função e gasta o convite uma vez só.** O aceite acha o convite por `buscar_convite_por_hash`, nunca por consulta direta a `convite` (com a RLS, ela devolve 0 linhas), e define o escritório da transação com o que a função devolveu (`use_firm`). Como a função só lê, sem travar a linha, dois aceites simultâneos podem passar por ela. Por isso, na mesma transação e nesta ordem: (1) `UPDATE convite SET usado_em = now() WHERE id = … AND usado_em IS NULL AND revogado_em IS NULL AND expira_em > now()`; (2) se mudou 0 linhas, desfazer e responder com a recusa de c3; (3) só então gravar a senha (F2). O segundo aceite espera a trava da linha, reavalia o `WHERE` depois do commit do primeiro e muda 0 linhas. Critérios c2 e c11 da ACE-02. |
| ACE-02/F5 | **Nomes e respostas da API, decididos pelo responsável em 26/11/2026.** Rotas e campos em inglês (`/accountants`, `/accountants/{id}/invitation`, `/invitations/accept`, `/clients/{id}/assignment`; campos `id`, `name`, `username`, `role`, `status`, `invitation_code`, `invitation_path`, `expires_at`). O `id` de uma pessoa é o id do membro. Dado inválido é 422 (P-13). `DELETE` de convite sem convite pendente é 204; 404 só se a pessoa não existe. `GET` da atribuição sem responsável é 200 com `responsible: null`. O `access` não lê `cliente`: a existência do cliente vem de `registry.service.client_exists`, passada pela `api/`. O aceite recusa quem já tem senha. Os contratos novos do `access` e o `client_exists` são versão 0, registrados em `ARCHITECTURE.md` e `docs/modulos/access.md`. |

### Avisos para a ACE-03 e a ACE-04

Para ler ao rodar `/planejar` dessas fichas. Nenhum critério muda; os avisos evitam um erro de permissão que os testes só mostrariam como erro 500.

| Referência | Aviso |
|---|---|
| ACE-03/A1 | **Aplica a NUC-03/R4.** A lista do chefe traz o responsável de cada cliente com id, nome e usuário (c6 e c8). Ler esses campos com `select(User.id, User.nome, User.identificador_login)` junto de `atribuicao` e `membro`, nunca com `select(User)`, `db.get(User, …)` ou relacionamento que carregue o objeto `User`. |
| ACE-04/A1 | **Aplica a NUC-03/R4.** A consulta do responsável depois da troca (c2, c6 e c7) e a lista do chefe com o novo responsável (c7) leem nome e usuário de uma pessoa: só colunas, como na ACE-03/A1. A reatribuição grava em `atribuicao` e não precisa ler `usuario`. |

## 11. Plano de contas em TXT — 26/11/2026

A contadora confirmou que o plano chega do Domínio como **texto de largura fixa** (`.txt`), não como planilha. O leitor `.xlsx` da CAD-02 nunca entrou na `developer`. Esta seção troca o formato, mantém a substituição da P-11 e autoriza, por escrito, a mudança de testes de fichas já `passing` (exceção à regra 3 do `AGENTS.md`). Formato, regra de leitura e contrato: `docs/modulos/registry.md`. Roteiro de cada ficha: `docs/refatoracoes/<ID>.md`. Fluxo simulado de ponta a ponta numa cópia do repositório em 26/11 (NUC-03, CAD-02, HAR-05 e DB-04 em `passing`; `check-clean` sem achados).

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| T1 | 2026-11-26 | aprovada | O plano de contas entra só como TXT de 78 colunas: reduzido `[0:7]`, classificação `[7:27]`, nome `[27:67]`, tipo S/A `[67]`. Planilha `.xlsx` deixa de ser aceita; o `openpyxl` sai. **Substitui a P-10.** | É o formato que o programa contábil exporta; a contadora confirmou. Um formato só é menos código e menos teste. | CAD-02, CAD-05, HAR-05 |
| T2 | 2026-11-26 | aprovada | A hierarquia vem do maior prefixo próprio da classificação presente no arquivo, sem depender da máscara nem da ordem das linhas. | Os dois planos de teste têm máscaras diferentes (`1.1.2.3.3` e `1.1.1.2.5`) e a mesma regra serve aos dois. | CAD-02 |
| T3 | 2026-11-26 | aprovada | Erro numa analítica sem contas abaixo dela (reduzido inválido ou `0000000`, nome vazio) é tolerado: a linha fica de fora e aparece com o número. Qualquer outro erro (grupo, tipo, classificação, hierarquia, repetição, linha incompleta ou longa) recusa o arquivo inteiro com **uma** mensagem: a primeira causa e quantas outras há. | Um erro num grupo derruba até 41% do plano em cascata (medido nos planos de teste); aceitar o resto entregaria plano mutilado sem aviso. | CAD-02, CAD-05 |
| T4 | 2026-11-26 | aprovada | Reduzido ou classificação repetidos recusam o arquivo, em qualquer ordem das linhas, citando as duas linhas. | O programa contábil não repete reduzido; repetição indica arquivo corrompido ou misturado. A regra não pode depender da ordem. | CAD-02 |
| T5 | 2026-11-26 | aprovada | Contrato `ChartOfAccountsResult(accounts, errors, warnings, refusal)` em `lastro.registry.contracts`; `read_chart_of_accounts(bytes \| Path)` em `lastro.registry.service`. `refusal` preenchido → 422 (P-13). | A `api/` decide o status sem deduzir pela lista vazia. | CAD-02, CAD-05 |
| T6 | 2026-11-26 | aprovada | `conta_contabil.codigo` continua com esse nome e guarda a classificação em dígitos. Entram `codigo_reduzido text NULL` (único por plano) e `tipo text NOT NULL DEFAULT 'A'` (S ou A), na migração `0008`, seguinte à `0007` da ACE-02 (a NUC-03 ocupa a `0005` e a `0006`). | Renomear `codigo` quebraria testes `passing` da DB-02 e da DB-03 sem ganho. O reduzido é o código da exportação (D-05). | DB-04, CAD-05 |
| T7 | 2026-11-26 | aprovada | A P-11 continua: nova carga **substitui** o plano atual (versão nova; a anterior fica `substituido`). A transitória e as contas de sócio passam à conta do plano novo com a mesma classificação, ou ficam vazias se ela não existir, no mesmo `UPDATE` que troca o plano. Arquivo recusado não muda nada. | O banco exige (FK das contas de configuração com o plano atual). Recarregar o mesmo plano não pode apagar a transitória. | CAD-05, CAD-06 |
| T8 | 2026-11-26 | aprovada | A fixture sintética passa a gerar `planos/<cliente>.txt` no lugar da `.xlsx`, com grupos (S) e analíticas (A); `cadastro.json` troca `plano_planilha` por `plano_txt` e cada conta ganha `classificacao`, `reduzido` e `tipo` (contrato c6 da HAR-03, versão 1). O gerador refaz o reduzido quando a linha vira CPF ou CNPJ válido; o `check-clean` não é afrouxado. | Os testes da CAD-05 precisam do mesmo formato que chega do contador. | HAR-05, HAR-03, CAD-05, IA-02 |
| T9 | 2026-11-26 | aprovada | A IA continua recebendo o plano inteiro (grupos inclusos) até a ficha de IA nova, que filtra `tipo = 'A'` e pseudonimiza os nomes. Hoje nenhum código monta as candidatas a partir do banco. | Não mexer na IA-02 agora; o filtro fica registrado para não se perder. | IA-02, ficha de IA futura |
| T10 | 2026-11-26 | aprovada | A pasta oficial de documentação de módulo é `docs/modulos/`. O conteúdo de `docs/modules/` (`registry.md` da DB-02 e `harness.md`) vai para lá e a pasta sai; as referências em `AGENTS.md`, `ARCHITECTURE.md`, `docs/rubrica-revisao.md` e `gitpages/.../visao-geral.mdx` passam a `docs/modulos/`. | Já é a pasta usada por access, ai, ci, registry e web; duas pastas confundem quem procura. | todas |
| T11 | 2026-11-26 | aprovada | Fichas: **CAD-02** refeita na própria branch (ainda não mergeada); **HAR-05** e **DB-04** novas; **CAD-05** e **CAD-06** editadas antes de iniciar. Roteiro de cada uma em `docs/refatoracoes/<ID>.md`. | Menos PRs: só duas fichas novas, e só onde há código `passing` a mudar. | CAD-02, HAR-05, DB-04, CAD-05, CAD-06 |
| T12 | 2026-11-26 | aprovada por caio-nascime (líder) | **Exceção escrita à regra 3.** Só os testes da tabela abaixo podem mudar, só no commit de testes da ficha indicada e só como descrito. Qualquer outro teste que falhar é sinal de erro na implementação, não autorização. Revisão do PR: dono da ficha original e, em `tools/`, o dono do harness (CODEOWNERS). No template do PR, marcar `git diff <hash> -- tests/` como "mudou" com o link desta linha. | Mudar o formato exige mudar o que os testes antigos fixavam; a lista fechada impede enfraquecer outros testes. | HAR-03, DB-02, DB-03 |
| T13 | 2026-11-27 | aprovada por caio-nascime (líder) | **O registro aqui substitui a issue `contrato:` (regra 11) para o contrato do plano da CAD-02.** Ele passa de v0 (`ChartAccountEntry(code, name)`, `ChartSpreadsheetResult(accounts, errors)`, `read_chart_of_accounts_spreadsheet`) para v1 (`ChartAccountEntry(line_number, reduced_code, classification, name, kind, parent_classification)`, `ChartOfAccountsResult(accounts, errors, warnings, refusal)`, `read_chart_of_accounts(bytes \| Path)`), como em T5 e em `docs/modulos/registry.md`. Arquivo inexistente ou ilegível passado como `Path` levanta `OSError`: "nunca levanta" vale para conteúdo ruim. | O contrato v0 nunca chegou à `developer` e não tem consumidor; a CAD-05, única consumidora futura, já foi escrita para o v1. Uma issue só repetiria esta seção. | CAD-02, CAD-05 |

### T12 — testes autorizados a mudar

| Arquivo | Teste | Ficha dona | Muda na branch de | Mudança permitida |
|---|---|---|---|---|
| `tests/registry/test_planilha_plano.py` | os 5 | CAD-02 | CAD-02 | apagar o arquivo (o leitor `.xlsx` sai; a ficha é reescrita) |
| `tests/harness/test_fixtures.py` | `test_build_gera_planilha_do_plano_por_cliente` | HAR-03 | HAR-05 | apagar e tirar da `verificacao` da HAR-03; o `test_build_gera_plano_txt_por_cliente` da HAR-05 o substitui |
| `tests/harness/test_fixtures.py` | `test_mesma_semente_gera_saida_identica` | HAR-03 | HAR-05 | trocar o bloco das planilhas `.xlsx` por "há planos `.txt`"; o resto fica |
| `tests/harness/test_fixtures.py` | `test_formato_do_cadastro_e_do_gabarito` | HAR-03 | HAR-05 | `plano_planilha` → `plano_txt`; acrescentar as asserções de `classificacao`, `reduzido` e `tipo`; nenhuma asserção sai |
| `tests/harness/test_fixtures.py` | `test_planilha_sem_compressao_e_data_fixa` | HAR-03 | HAR-05 | apagar (só vale para ZIP; não está na `verificacao`) |
| `tests/harness/test_fixtures.py` | auxiliares `ler_planilha` e o ramo `.xlsx` de `textos_gerados`, imports `zipfile` e `ElementTree` | HAR-03 | HAR-05 | apagar (código morto) |
| `features/HAR-03.json` | c1, c6 e `verificacao` | HAR-03 | HAR-05 | c1 e c6: "planilha .xlsx" → "TXT"; `verificacao` perde a linha do teste apagado. `estado` e `evidencia`, só pelo `hx` |
| `tests/registry/test_registry_schema.py` | `test_migracao_db02_cria_tabelas_de_cadastro_com_colunas_e_chaves` (c1) | DB-02 | DB-04 | fixture local que sobe até a `0003` no lugar de `migrated_database`; o corpo não muda |
| `tests/access/test_period_link_schema.py` | `test_db03_migracao_reversivel` (c4) | DB-03 | DB-04 | subir até a `0004` no lugar de `head` (constante `DB03_REVISION`); o corpo não muda |

Não mudam e servem de termômetro (o `pytest` completo tem de passar sem tocá-los): os outros testes da DB-02, DB-03, DB-01, CAD-03, IA-02 (`tests/ai/test_gateway_vazamento.py`, que passa a ver os grupos sem quebrar), NUC-03 (`tests/core/test_isolamento_banco.py`), `tests/conftest.py`, `tests/harness/test_session_fixture.py` e `test_build_aborta_se_linha_tiver_documento_valido` (este obriga o gerador a ter limite de tentativas).

## 12. Tempo do `hx verify` — 27/11/2026

A suíte completa leva ~22 min no Docker Desktop do Windows (medição de base da T1, 22 min 02 s; uma medição anterior deu ~18 min) e ~10 min na CI (limite de 15 min no `pr.yml`). O plano `planos/perf-93/plan.md` (issue #93) reduz o tempo sem tirar teste e sem mudar o que cada teste prova: bytecode pré-compilado, `node_modules` do front num volume, um PostgreSQL só, banco-modelo por revisão e paralelo com `pytest-xdist`. Esta seção autoriza, por escrito, a mudança de **fixtures** em `tests/` (exceção à regra 3 do `AGENTS.md`).

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| V1 | 2026-11-27 | aguardando aprovação de camposs04 (revisão do PR #95; antes: caio-nascime, autor) | **Exceção escrita à regra 3, só para fixtures.** Só os itens da tabela abaixo podem mudar, só na branch `perf/93-hx-verify-rapido`. Nenhum `def test_` muda, nenhuma asserção sai, e cada fixture de banco continua entregando a mesma revisão de antes. Qualquer outro teste que falhar é erro na implementação, não autorização. No PR, marcar `git diff developer -- tests/` como "mudou", com o link desta linha. Revisão: camposs04 (CODEOWNERS de `/tools/`). | Preparar o banco migrado custa ~5 s por teste em ~80 testes; o comportamento provado não depende de como o banco foi preparado. | NUC-01, DB-01, DB-02, DB-03, NUC-03, ACE-01, ACE-02, ADM-01, CAD-03, WEB-01 |
| V2 | 2026-11-27 | aprovada | Paralelo pela configuração do pytest (`addopts` no `pyproject.toml` e gancho no `tests/conftest.py`), sem mudar o `hx`: a suíte roda em até 4 processos; um comando que aponta um arquivo (`.py`) ou um teste (`::`), como no `hx feature verify`, roda em série. Biblioteca: `pytest-xdist` (comparação no plano, D5). | O `tests/harness/test_fase_c.py` fixa o passo `pytest -q`; o paralelo vale para qualquer forma de chamar o pytest. | todas |
| V3 | 2026-11-27 | aprovada | Teste novo segue as regras de "Testes em paralelo" do `CODING_STANDARDS.md` (seção 2). | Teste que divide arquivo, nome, ordem ou estado global falha "às vezes" em paralelo. | todas |

### V1 — fixtures autorizadas a mudar

| Arquivo | Item | Mudança permitida |
|---|---|---|
| `tests/conftest.py` | novo: `postgres_server`, fábrica de bancos-modelo por revisão, gancho `pytest_xdist_auto_num_workers`, grupo `xdist_group` dos itens de `tests/web/` | acrescentar; o que já existe não muda |
| `tests/core/conftest.py` | `postgres_server` | sai daqui (passa ao `tests/conftest.py`, mesmo corpo) |
| `tests/core/conftest.py` | `migrated_database` | clona o modelo em `head` no lugar de `alembic upgrade head` |
| `tests/access/conftest.py` | `migrated_database` | clona o modelo em `0002` no lugar de `alembic upgrade 0002` |
| `tests/access/conftest.py`, `tests/registry/conftest.py` | reatribuição de `postgres_server` | apagar a linha (a fixture vem do `tests/conftest.py`) |
| `tests/access/test_login.py` | fixture `head_database` | clona o modelo em `head` |
| `tests/access/test_period_link_schema.py` | fixture `head_database` | clona o modelo em `head` |
| `tests/harness/test_xdist_conftest.py` | novo | teste do gancho `pytest_xdist_auto_num_workers` e do grupo `xdist_group`, pedido na revisão do PR #95 |

Não mudam e servem de termômetro: `fresh_database`, `run_alembic_upgrade`, os testes que sobem e descem migrações no próprio corpo (`test_identity_schema.py`, `test_period_link_schema.py` c4, `test_registry_schema.py` c4, `tests/core/test_migracoes.py`) e as fixtures `database_at_db02` e `database_at_db04` da DB-04 (PR #92), que continuam rodando o alembic.

## 13. Código de saída do `hx fixtures build` quando `fixtures` é arquivo (#59) — 30/11/2026

Mudança no contrato v0 do harness (`docs/modulos/harness.md`, "Códigos de saída e erros"), feita pelo PR #79. Antes, com `fixtures` existindo na raiz como arquivo, o `hx fixtures build` quebrava com `FileExistsError` (traceback, processo sai com 1), e o `hx fixtures build --check` saía com 1 dizendo que a pasta não estava em dia, com a correção de rodar `hx fixtures build`, justamente o comando que quebra. Comportamento conferido sobre a `developer` em `e5b7585`.

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| H1 | 2026-11-30 | assumida | Com `fixtures` como arquivo, `hx fixtures build` e `hx fixtures build --check` saem com **2** e o bloco ERRO/MOTIVO/CORREÇÃO ("renomeie ou remova o arquivo fixtures"), antes de gerar qualquer arquivo e sem alterar o arquivo `fixtures`. Os outros casos do `--check` (arquivo alterado, ausente ou a mais) continuam com 1. | É erro de ambiente (`HarnessErro`), que a tabela do contrato já reserva ao código 2; o 1 do `--check` dava o diagnóstico e a correção errados. | HAR-03 |
| H2 | 2026-11-30 | assumida | **O registro aqui substitui a issue `contrato:` (regra 11) para esta mudança.** A #59 é a issue de referência. | Alternativa aceita na revisão do PR #79. Nenhum workflow em `.github/` nem script do repositório chama `fixtures build` (busca por "fixtures build" em `.github/`, `tools/hx`, `tools/hx.ps1` e nos `*.yml`, `*.yaml` e `*.sh` do repositório em 30/11/2026: só aparece em documentação, planos e progress). | HAR-03 |

## 14. Código de saída do `hx fixtures build` e do `hx feature start` quando uma pasta usada por eles é arquivo (#80, #81) — 01/12/2026

Mudança no contrato v0 do harness (`docs/modulos/harness.md`, "Códigos de saída e erros"), continuação da §13. Antes, com uma subpasta de `fixtures/` (`ofx`, `planos` ou `gabaritos`) existindo como arquivo, o `hx fixtures build` quebrava com `FileExistsError` (traceback, processo sai com 1) depois de já ter gravado parte da pasta, e o `hx fixtures build --check` saía com 1 listando os arquivos como ausentes e a subpasta como "a mais", com a correção de rodar `hx fixtures build`, justamente o comando que quebra. Com `progress` existindo como arquivo, o `hx feature start` quebrava com `FileExistsError` (traceback, sai com 1), no fluxo com branch depois do `git switch -c`. Comportamento conferido pelos testes novos sobre a `developer` em `424bb38`.

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| H3 | 2026-12-01 | assumida | Com uma subpasta de `fixtures/` do mapa gerado (`ofx`, `planos` ou `gabaritos`) existindo como arquivo, `hx fixtures build` e `hx fixtures build --check` saem com **2** e o bloco ERRO/MOTIVO/CORREÇÃO ("renomeie ou remova o arquivo fixtures/<subpasta>"), antes de conferir ou gravar qualquer arquivo e sem alterar o arquivo. Os outros casos do `--check` continuam com 1. Referência: #80. | Mesmo motivo da H1: é erro de ambiente (`HarnessErro`), que o contrato reserva ao código 2; o build deixava a pasta pela metade e o `--check` dava o diagnóstico errado. | HAR-03 |
| H4 | 2026-12-01 | assumida | Com `progress` existindo como arquivo, `hx feature start` (com ou sem `--sem-branch`) sai com **2** e o bloco ERRO/MOTIVO/CORREÇÃO ("renomeie ou remova o arquivo progress"). A checagem roda junto com as validações sem rede, antes do `git fetch`, do `git switch` e de qualquer escrita; a ficha continua no estado em que estava. Referência: #81. | Erro de ambiente, código 2. Checar antes da rede evita deixar o dev numa branch nova, sem commit e sem orientação. | harness (`hx feature start`, sem ficha própria) |
| H5 | 2026-12-01 | assumida | **O registro aqui substitui a issue `contrato:` (regra 11) para estas duas mudanças**, como na H2. As issues #80 e #81 são as referências. | Mesmo critério da H2. Nenhum workflow em `.github/` nem script do repositório chama `fixtures build` ou `feature start` (busca por "fixtures build" e "feature start" em `.github/`, `tools/hx`, `tools/hx.ps1` e nos `*.yml`, `*.yaml` e `*.sh` versionados em 01/12/2026: nenhum resultado). | HAR-03, harness |

## 16. Demo de 03/12/2026 — 02/12/2026

A seção 15 está reservada ao PR #102 (H6 a H8, `hx feature start` no modo intenso); se ele não entrar, o número fica vago, sem renumerar. Decisões do plano da demo (v0.3 e revisão de 02/12, caio-nascime). Valem para as fichas DB-05, LEI-01, HAR-06, IA-05, ENV-01, CLA-01, WEB-02, INT-01, REV-01, WEB-04 e WEB-05, e para quem consome os contratos delas. O contexto de cada ficha está em `docs/contexto/<ID>.md`. As marcadas "proposta" são confirmadas pelo líder no PR que traz as fichas; as exceções de arquitetura (D7, D8 e F1) valem **só até a demo**.

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| D-A | 2026-12-01 | aprovada | A IA da demo é gratuita e real, pela porta `LLMClient`, com adaptador para API no formato da OpenAI (Gemini pelo Google AI Studio ou Groq). O modelo sai da medição de quarta, 12h (D1). | Sem custo e sem SDK de provedor; troca de provedor só por variável. | IA-05, INT-01 |
| D-B | 2026-12-01 | aprovada | O cliente envia o extrato pelo link, sem login. É obrigatório na demo. | É a promessa do produto ao cliente final. | ENV-01, WEB-04 |
| D-C | 2026-12-01 | aprovada | Ampliar a lista de preservação com palavras contábeis (antes IA-06, agora na LEI-01). | No nível `estrito`, 13 das 17 linhas que vão à IA chegavam sem sentido. | LEI-01, CLA-01 |
| D-E | 2026-12-01 | aprovada | As contas das regras automáticas ficam na tabela definitiva `conta_regra_cliente`, gravadas por serviço e comando (antes CAD-08, agora na CLA-01). A rota vem depois (CAD-09), sem migrar dados. | O serviço é o definitivo; a tela é que fica para depois. | CLA-01, INT-01 |
| D-G | 2026-12-01 | aprovada | **Sem conferência de saldo na demo.** O saldo final do arquivo é só informação; nada é recusado por saldo. A conferência volta como VAL-01 (P2), com saldo de abertura e encadeamento mês a mês. | Sem saldo inicial confiável, a conferência daria falso "confere". A limitação fica escrita num teste (ENV-01 c2). | ENV-01, REV-01, WEB-05 |
| D1 | 2026-12-02 | aprovada | **Provedor e modelo da IA: `gemini-3.5-flash-lite` (Google AI Studio), com o prompt v2** (caio-nascime). Medição com `tools/medir_ia.py`, só dado sintético, nível `estrito`, 3 rodadas em 4 gabaritos, com o texto do prompt do commit `cb28339`: no `EMP-1-01`, 13/13 acertos e 4/4 "não sei" na transitória nas 3 rodadas; "não sei" certo em 12/12 rodadas; acertos completos em 11/12 (uma com 11/13); nenhuma falha nem resposta inválida; 1,1 a 2,8 s. Com o v1, o mesmo modelo fez só 1/4 "não sei" no `EMP-1-01`. Alternativa medida: `gemini-3.8-flash` (só v1, uma rodada: 13/13, 4/4, 7,6 s; cota de 20 pedidos por dia), sem troca automática. Groq não foi medido. A chave fica só no `.env` da máquina da demo; só dado sintético. A regra do v2 "recebimento de cliente vai para clientes a receber" é contábil e falta confirmar com o contador dos pilotos. | A regra de escolha pedia ao menos 11 de 13 acertos e 4/4 "não sei" (plan IA-05, D11). Amostra pequena: os gabaritos repetem os mesmos modelos de descrição. Plano gratuito pode usar o conteúdo para treino. | IA-05, INT-01 |
| D3 | 2026-12-02 | proposta | Nas tabelas novas, o código da conta é a classificação só com dígitos, em texto, validada no código contra as analíticas do plano atual, sem chave estrangeira para `conta_contabil`. | Vale a P-11/T7: nova carga não exige remapear sugestão, regra nem revisão. | DB-05, CLA-01, REV-01 |
| D4 | 2026-12-02 | proposta | Confiança fixa por origem, só na demo: regra e histórico alta; IA média; sem conta baixa. A D-08 continua aberta. | A REV-01 precisa mostrar a confiança. | CLA-01, REV-01 |
| D5 | 2026-12-02 | proposta | Precedência da classificação: palavra-chave → histórico → parecidas (fora da demo) → IA. | Regra 5 do `AGENTS.md`. | CLA-01 |
| D6 | 2026-12-02 | proposta | "Mesma descrição" para o histórico: maiúsculas, sem acento, sem dígitos, sem pontuação, espaços simples. Pendente não ensina. | `PIX RECEBIDO CONTRAPARTE 90` e `... 77` viram o mesmo padrão; ensinar o pendente espalharia o "não sei". | CLA-01, REV-01 |
| D7 | 2026-12-02 | proposta | Classificar logo depois do envio gravado, em segundo plano no mesmo processo (`BackgroundTasks`), com sessão própria. **Exceção à I-9 só até a demo.** "Classificar de novo" cobre a falha. | Sem worker até quinta; o cliente não espera a IA. | INT-01, ENV-01 |
| D8 | 2026-12-02 | proposta | O arquivo enviado fica no banco (`envio.conteudo bytea`, até 20 MiB), lido e gravado só por `uploads/`. **Exceção ao S3 da arquitetura só até a hospedagem ser decidida.** | Sem armazenamento de arquivos no ambiente da demo. | DB-05, ENV-01 |
| D9 | 2026-12-02 | proposta | Arquivo grande demais é 413 (Content Too Large), em RFC 9457. | A P-13 trata dado inválido; tamanho não é dado. | ENV-01 |
| D10 | 2026-12-02 | proposta | Um extrato por conta e mês: um segundo arquivo diferente é recusado com 409. Trocar extrato recebido fica para depois. | Evita duplicação parcial e revisão confusa. | DB-05, ENV-01 |
| D11 | 2026-12-02 | proposta | Tentativa recusada não é registrada na demo: toda recusa acontece antes de gravar. | Volta com a VAL-01. | ENV-01 |
| D14 | 2026-12-02 | proposta | A migração `0009` é a única até quinta e é da DB-05. | Duas cabeças no Alembic travam todo mundo. | DB-05 e todas |
| F1 | 2026-12-02 | proposta | **Fichas grandes de propósito.** As 11 fichas da demo juntam fichas antes separadas (DB-05+NUC-04, LEI-01+IA-06, ENV-01+ENV-02, CLA-01+CAD-08, WEB-02+WEB-03, INT-01+HAR-07) e podem passar de 4 critérios e mexer em mais de um módulo, nas pastas listadas no contexto de cada uma. Exceção ao §6 do `docs/templates/feature_template.md` e ao "a ficha só cria código na pasta do seu módulo" do `ARCHITECTURE.md` §8. O `/planejar` não registra isso como achado de tamanho. | Menos PRs e menos espera de revisão para caber no prazo. | as 11 fichas |
| F2 | 2026-12-02 | proposta | **`depende_de` só com o que precisa estar `passing` para começar.** O código que precisa estar mergeado **antes do merge** fica na coluna "Empilhada sobre" do `docs/contexto/README.md`; quem empilha faz `git merge` da branch da dependência e o rebase depois do merge dela. | O `hx feature start` recusa dependência que não está `passing`, e várias fichas começam antes de a dependência entrar. | as 11 fichas |
| F3 | 2026-12-02 | proposta | HAR-07 (completar o setup com plano e contas das regras) sai da HAR-06 e entra na INT-01. | Pelo `hx`, a HAR-07 só abriria de madrugada (depende da CAD-05 e da CLA-01), fora da janela da dona da HAR-06; o smoke da noite precisa dela. | HAR-06, INT-01 |
| F4 | 2026-12-02 | aprovada | **Modelos carregam os modelos das tabelas a que se ligam, só até a demo.** `registry/models.py` importa `lastro.access.models`; `uploads/`, `classification/` e `review/models.py` importam `lastro.access.models` e `lastro.registry.models`. O import só registra as tabelas no `Base.metadata` para o ORM resolver as chaves estrangeiras; nenhum código usa classe de outro módulo. Exceção à regra 2 do `ARCHITECTURE.md` §4 e ao §3 (`models.py` só o próprio módulo). Depois da demo: trocar por um ponto único que carregue todos os modelos. Aval dado por camposs04 em 02/12/2026. **Ampliada em 03/12/2026 (aval de caio-nascime):** `classification/models.py` e `review/models.py` importam também `lastro.uploads.models`, porque `sugestao` e `revisao` apontam para `movimentacao` (PRs #137 e #138). | Sem o import, o c8 da DB-05 rodado sozinho falha com `NoReferencedTableError`. Sem a ampliação, `pytest tests/classification tests/access/test_identity_schema.py` falhava conforme a ordem dos testes (revisão da CLA-01). | DB-05, CLA-01, costura INT-01/REV-01 e as fichas que usam os modelos novos |
| D15 | 2026-12-06 | aprovada | **Parecidas (CLA-02):** semelhança por trigramas no estilo `pg_trgm`, calculada em Python (palavra com dois espaços antes e um depois; índice de Jaccard), com limite **0,6** e um único melhor; origem `parecidas`, confiança média. Padrão que começa por prefixo de `TRANSFER_PREFIXES` (da linha ou da regra) não é comparado. Sem extensão no banco e sem migração (D-O). Registrada aqui porque estava só no `demo-plan-v0.4.md` (caio-nascime). | Plano da demo (D15) e plano da onda final, 9.13. | CLA-02 |
| CLA-02/R1 | 2026-12-06 | aprovada | A CLA-02 acrescenta uma função de leitura **no fim** de `classification/repository.py` (todas as regras de histórico ativas do cliente), fora da lista de arquivos do plano 8.3 (caio-nascime). | A camada precisa de todas as regras, e só o `repository.py` lê tabelas (ARCHITECTURE §3, I-7). | CLA-02 |
| CLA-02/P1 | 2026-12-06 | pendente | O limite 0,6 não foi calibrado com dado real (a regra 1 proíbe). Fica 0,6 e a calibração é medida nos pilotos, com a contadora. Mudar o limite muda os exemplos da ficha (caio-nascime). | Constante `THRESHOLD` em `classification/similarity.py`; subir para 0,7 perderia `CONTA ENERGIA ELETRICA` (0,64). | CLA-02 |

## 17. Tempo do `hx verify`, segunda rodada — 05/12/2026

O `pytest` tinha voltado a 6 min 10 s (800 testes, Docker Desktop do Windows). Depois destas mudanças, o `hx verify` inteiro levou 4 min 19 s (803 testes). Autorização do dev dada na sessão de 05/12/2026 para mudar `tests/` (exceção à regra 3 do `AGENTS.md`) e o critério c1 da ACE-05; falta a revisão no PR.

| # | Data | Status | Decisão | Por quê | Afeta |
|---|---|---|---|---|---|
| W1 | 2026-12-05 | aguardando revisão no PR | O PostgreSQL de teste entra na rede do container `dev` e roda com `fsync`, `synchronous_commit` e `full_page_writes` desligados. Fora de um container, vale a rota antiga. | Pela rota `host.docker.internal`, cada consulta levava 2,70 ms; direto, 0,28 ms. O banco é descartado no fim da sessão. | todas |
| W2 | 2026-12-05 | aguardando revisão no PR | Os testes do front dividem um `pnpm install` e uma execução do Vitest (`tests/web/conftest.py`). Um teste ou arquivo isolado roda só o arquivo do Vitest de que precisa. Nenhum teste muda de nome; o `test_web05_*` deixa de usar `--testNamePattern` e filtra o relatório. | Cada teste repetia a instalação e o Vitest. | WEB-01 a WEB-05 |
| W3 | 2026-12-05 | aguardando revisão no PR | O `tests/conftest.py` copia para o identificador do teste o sufixo de grupo que o `pytest-xdist` 3.8 escreve e o `pytest` 9.2 ignora. Alternativa não adotada: voltar o `pytest` para antes da 9.2 (mudaria o `uv.lock`). Usa API interna do `pytest` (`_pytest.nodeid`); `tests/web/test_web_grupo.py` avisa se quebrar. Tirar quando o `pytest-xdist` corrigir. | O `--dist loadgroup` não agrupava nada: os testes do front rodavam em vários processos sobre o mesmo `node_modules`. | WEB-01 a WEB-05 |
| W4 | 2026-12-05 | aguardando revisão no PR | O c1 da ACE-05 gera 100 links, não 1000 (substitui o descarte da opção C na D9 do plan). | Um gerador previsível já aparece com 100 amostras; o teste era o mais lento da suíte (101 s). | ACE-05 |

## 17. Onda final (entrega 07/12/2026) — 05/12/2026

Responsável: caio-nascime. Origem: `lastro_onda_final/` (plano v1.4). As propostas em aberto do plano foram aceitas em 05/12.

**Nota de 05/12:** o PR #150 foi mergeado na `developer` (`345f6fb`) depois de o plano ser escrito. O que a D-U e o plano dizem sobre ele ficar para depois da entrega está superado; vale o código.

**Aplicado em 05/12:** as observações nos requisitos (`requisitos-v0.2.md`), as setas no `ARCHITECTURE.md` §6 e a nota no `SECURITY.md`, listadas no fim desta seção. O JSON de requisitos não foi regerado: `gerar-requisitos.mjs` já falhava na `developer`.

### Onda final · 2.1 Já decididas (Caio, 04 e 05/12; incorporam a auditoria)

| # | Decisão |
|---|---|
| D-H | **PDF lido por código** (`pdfplumber`), sem OCR e sem IA. Só o Inter (modelo com "Saldo do dia") e o Santander "Extrato Consolidado Inteligente" PJ (`Extrato_PJ_A4_Inteligente`). **Atualiza o RF-LEI-03** ("Inter e BB" → "Inter e Santander"; BB fora), registrado na D-04 antes do código |
| D-I | **Sem conferência de saldo** (continua a D-G). Cada leitor verifica a integridade do próprio arquivo e recusa se falhar. Não é a VAL-01 |
| D-J | **Perguntas ao cliente:** opções fixas filtradas pelo sinal, **sem texto livre** (restringe o RF-PER-02, que prevê "outro" com texto; motivo: texto livre não vira conta); **uma pergunta por grupo** de linhas da mesma competência, com o mesmo padrão normalizado e o mesmo sinal (RF-PER-01); ao reabrir o link, **só as que faltam** (RF-PER-06); **resposta única** (o cliente não troca; o contador decide na revisão); o tipo vira conta pela configuração do cliente; sem conta ou com "não sei", a linha fica **pendente** com a nota da resposta (RF-PER-04, seção 4.3) |
| D-K | **Exportação em duas camadas:** EXP-01 gera a planilha no formato público do Domínio, com o layout em `layouts/dominio.yaml` (I-11) e o hash do arquivo (I-10); EXP-02 ajusta ao layout que a contadora confirmar |
| D-L | **Transitória pela conta configurada.** A IA nunca a recebe; a linha sem conta é exportada nela com a marca `PENDENTE - ` (RF-EXP-02) |
| D-M | **Arquivos reais nunca** no repositório, nos testes, nos prompts, na IA nem na banca. Validação manual com `LASTRO_LLM_API_KEY` vazio |
| D-N | **O histórico não muda.** Contrapartes novas: regra por tipo de operação (CLA-04) e perguntas |
| D-O | **Uma migração na onda: a `0010`** (NUC-05). Coluna a mais passa pelo integrador numa `0011` |
| D-P | Agência e conta do extrato **não** são conferidas contra o cadastro (só o banco) |
| D-Q | **Fora da onda:** home alinhada, recuperar ou trocar senha, botão de copiar mensagem, quantidade de clientes por pessoa, limite de tentativas no convite, histórico de versões do plano, ações extras do plano de contas |
| D-R | **Transferência própria por texto**, não por par de movimentações de mesmo valor e data (simplifica o RF-CLA-02b; o par fica para depois) |
| D-S | **RF-ENV-03 "parcial"** = extrato aceito com aviso de cobertura incompleta (ENV-05) |
| D-T | **Prioridades no formato do `hx`:** essencial → `must`, alta → `should`, corte → `could`; `essencial: false` em todas (o `hx` só aceita `false`) |
| D-U | **Pré-requisitos antes das fichas:** registrar D-H a D-U e as restrições de requisito. **PR #150 fica para depois da entrega.** Sem ele: testes de front novos seguem o padrão atual (WEB-01/WEB-05), `hx verify` de ~7–8 min local (medido em 05/12; o CI é mais rápido), e a instabilidade da WEB-05 fica na FIX-01 |
| D20 | **Entrega ampliada: segunda 07/12 até 23h59**; a banca é terça 08/12 (Caio, 05/12). Congelamento total às 21h; de 23h a 23h59, só correção crítica com PR revisado por duas pessoas. O tempo a mais é folga de integração, **não** capacidade nova para as `must` |

### Onda final · 2.2 Para confirmar (com recomendação)

| # | Pergunta | Recomendação | Se não decidir |
|---|---|---|---|
| D21 | Opções das perguntas | As da seção 4.3 | Ficam as da seção 4.3 |
| D22 | Quando criar perguntas e quantas | **Automática**, um grupo por (competência, padrão normalizado, sinal) entre as linhas `nenhuma`; **teto de 30 grupos por competência**, os de maior valor absoluto somado primeiro; o contador pode cancelar (teto na PER-01; cancelar na REV-02) | Fica a recomendação |
| D23 | Código de conta na planilha | **Reduzido quando o plano tiver** (`reduced_code` ✔), senão a classificação; definido no `dominio.yaml` | Fica a recomendação |
| D24 | Linha "a revisar" bloqueia a exportação? | **Sim** (exporta com tudo aceito, trocado ou pendente) | Fica a recomendação |
| D25 | O chefe cadastra sócios e contas de cliente que não é dele? | **Não nesta onda** (P-09) | CAD-10 só tela |
| D26 | Teto de linhas por chamada à IA (IA-08) | 25 `[medir]` | IA-08 é `could` |
| D27 | Quem faz a IA-07? (decidido em 05/12) | **Guilherme**, domingo à noite ou segunda de manhã, a menos que o Arthur responda "sim" até sábado 18h; nesse caso volta para o Arthur. O Caio não pega | Guilherme |
| D28 | Quais regras de resposta o `hx demo setup` configura? (decidido em 05/12) Opções: (a) o default; (b) só `despesa` (as perguntas de crédito aparecem e, respondidas, caem em Pendentes com a nota, mostrando o RF-PER-04; a regra por operação não aparece); (c) nenhuma das duas | No `hx demo setup`, configurar para o EMP-1 as regras **`despesa` e `receita`**. Motivo: a demo precisa mostrar "Confirmadas pelo cliente"; as perguntas de débito (`despesa`) cobrem isso com ou sem a CLA-04; `receita` faz a regra por operação (CLA-04) aparecer. Se a CLA-04 for cortada, as perguntas de crédito aparecem e, respondidas, viram "Confirmadas pelo cliente". O placar do gabarito do OFX de 10/2026 deixa de ser a referência da demo (a HAR-07 usa gabarito próprio dos PDFs de 11/2026, passo 2) | HAR-07 segue a recomendação |
| D29 | O convite do contador também usa `VITE_PUBLIC_APP_URL`? | **Sim** (mesmo motivo do link do cliente) | WEB-06 inclui |

### Onda final · F3 · Fichas densas da onda 4

Como a F1 da onda anterior: as 20 fichas da onda 4 juntam partes que eram fichas separadas (WEB-06 + ACE-07; REV-02 + WEB-07 + cancelar; CAD-09 + reaplicar; CAD-10 + CAD-11; PER-01 + teto). Podem passar de 4 critérios e tocar mais de um módulo; o `/planejar` não registra isso como achado de tamanho. EXP-02 e IA-08 ficam de reserva.

### Onda final · Exceções de fundação

- **NUC-05, NUC-06 e NUC-07:** fichas de fundação que tocam mais de um módulo (como DB-01/A1 e DB-05).
- **Exceção F4 do `ARCHITECTURE.md` (`:180`)** estendida a `questions/models.py` e `export/models.py` (FKs para `uploads.models`, `registry.models` e `access.models`: `cancelada_por` e `gerada_por` apontam para `membro`, `link_id` para `link_cliente`), só até depois da entrega.

### Onda final · Observação nos requisitos (`docs/requisitos/requisitos_lastro.json`)

- **RF-LEI-03:** "Inter e BB" passa a "Inter e Santander (Extrato Consolidado Inteligente PJ)"; BB fora nesta onda (D-H).
- **RF-PER-02:** sem a opção "outro" com texto livre (D-J).
- **RF-CLA-02b:** transferência própria por texto, não por par de movimentações (D-R).
- **RF-ENV-03:** "parcial" = extrato aceito com aviso de cobertura incompleta (D-S).

### Onda final · `ARCHITECTURE.md` §6 (setas novas)

`parsing → uploads`; `registry → api, classification`; `review → questions` (leitura); `questions → classification` (service); `questions → registry` (service); `questions → uploads` (service); `export → uploads` (service); `api → questions`; `api → classification`; `api → export`; `export → review` (via `get_board`); `export → registry`; `export → access` (nome do membro); nunca `questions → review` (R17).

### Onda final · `SECURITY.md`

A planilha exportada leva as descrições com nomes, CPF/CNPJ, agência e conta de contraparte (a confirmar com a contadora, 8ª pergunta).

## 18. ADR de hospedagem da homologação sintética (#196) - 07/12/2026

**Status.** Aprovado pela coordenação em 07/12/2026 para homologação sintética, conforme confirmação do responsável pela #196. O aceite inclui PostgreSQL 17.12 como exceção ao padrão oficial 18, contas pessoais provisórias no Supabase e na Fly.io, teto de R$ 0 e endereços dos provedores. A [prova técnica](hosting-proof.md) e o [comentário com as evidências](https://github.com/LastroLabs/lastro-lancamentos/issues/196#issuecomment-7483407138) registram os resultados.

| Item | Decisão ou encaminhamento | Evidência ou pendência |
|---|---|---|
| Versão oficial e CI | PostgreSQL 18 é a versão oficial do projeto, do Compose e da CI. | No Docker, PostgreSQL 18.7 passou nos 916 testes no SHA `4dba7a6`. |
| Banco de homologação | Supabase Free com PostgreSQL 17.12 em São Paulo (`sa-east-1`), como exceção para homologação sintética. | Instalação limpa e upgrade de `0009` até `0010`, TLS com `verify-full`, RLS e rollback passaram no projeto de prova. No Docker com 17.12, 914 testes passaram e dois falharam em asserções que exigem a versão 18. Uma delas interrompeu as checagens restantes de esquema da DB-01 nessa versão. |
| Host da API | Fly.io em São Paulo (`gru`) para a homologação, condicionada ao teto. Conexão ao Supabase pelo Session Pooler. | A máquina de prova estabeleceu TLS 1.3 com certificado e hostname verificados. A #197 valida a conexão com os papéis autenticados do ambiente. |
| SPA e domínio | Vercel como candidata para a SPA. Usar os endereços dos provedores na homologação, sem contratar domínio próprio nesta etapa. | A #199 define a topologia e valida sessão e upload por HTTPS. Domínio institucional para o piloto [definir]. |
| Titularidade | As contas de teste do Supabase e da Fly.io são pessoais, sob titularidade e administração provisória do responsável pela #196. | Exceção aprovada para homologação sintética. Organização titular e acesso administrativo institucional antes do piloto [definir]. Titularidade da SPA [definir]. |
| Orçamento | Teto de R$ 0 aprovado para a homologação. Qualquer contratação exige novo aceite. | A máquina de prova usou crédito inicial da Fly.io. A continuidade dentro do teto ainda precisa ser confirmada. |
| Recorte | Homologação com dados exclusivamente sintéticos. A conferência de saldo pertence à VAL-01, conforme D-G e D-I. | Se houver necessidade de aplicar D7/D8 à homologação, registrar o aceite específico antes do uso. O piloto com dados reais depende dos controles e do aceite da #204. |

A prova descartável usou papéis temporários sem login e rollback. A #197 cobre as
credenciais separadas para migração, API e worker, a consulta autenticada e o
isolamento entre carteiras. Na #197, a Data API do Supabase deve ficar desativada na homologação sintética. O backend usa conexão PostgreSQL de servidor, com credenciais separadas para migração, API e worker. Os papéis da Data API ficam sem privilégios sobre os objetos do Lastro abrangidos pelo bootstrap. O [procedimento da #197](hosting-postgres-runbook.md) descreve as conferências no painel e no banco.

A implantação sintética segue #197 → #198 → #199. A
preparação do piloto segue #200 → #201 → #202/#203 → #204, incluindo VAL-01.

Referências de plano e região. [Supabase Free](https://supabase.com/pricing),
[Fly.io Free](https://docs.fly.io/about/free-plan),
[regiões Fly.io](https://docs.fly.io/reference/regions)
e [Vercel Pro](https://vercel.com/docs/plans/pro-plan).

## 19. Formato final da exportação para o Domínio (EXP-02) — 07/12/2026

Fonte: leiaute de importação 214 "Excel (3.1)" enviado pela contadora (conjunto "Lançamentos Contábeis (Partida Simples/Múltiplas)") e as respostas dela em 07/12/2026. **Substitui a D-05 (layout provisório) e revisa a D23 do plano da onda final.**

| ID | Decisão | Motivo |
|---|---|---|
| E1 | O arquivo padrão é **texto delimitado (CSV)**: `;` entre campos, vírgula decimal, sem separador de milhar, sem aspas, CRLF. O gerador `.xlsx` continua no código, escolhido por `file_type` no `layouts/dominio.yaml`. | É o que o leiaute 214 lê (`tipo_arquivo T`, `separador_campos ;`, `separador_decimal ,`) e o que a contadora usa. |
| E2 | **Sem linha de título.** | A contadora: "não aceita cabeçalho, dá erro". |
| E3 | Seis colunas, nesta ordem: Data, Cód. Conta Débito, Cód. Conta Crédito, Valor, Cód. Histórico, Complemento. Sai a coluna "Inicia Lote"; filial e centro de custo não entram. | Posições 1 a 6 do leiaute 214; com débito e crédito preenchidos o Domínio usa a definição "Um para Um" e não precisa do indicador de lote. |
| E4 | **Cód. Histórico vazio.** | A contadora: vazio é aceito; o código depende do cadastro de cada empresa no Domínio. Histórico por cliente fica para depois do MVP. |
| E5 | Complemento em **maiúsculo**, sem o corte de 200 caracteres; `;` e quebras de linha viram espaço. | Pedido da contadora; o leiaute não tem delimitador de texto. |
| E6 | **Conta só pelo código reduzido** (`account_code_rule: reduced_only`). Conta usada no mês sem reduzido vira falta na prontidão ("A conta X não tem código reduzido. O Domínio importa só pelo reduzido. Carregue de novo o plano de contas com o código reduzido dessa conta."; o reduzido só entra pelo TXT do plano). **Revisa a D23**, que caía para a classificação. | O campo do leiaute é "Código Reduzido da Conta"; uma classificação nesse campo poderia coincidir com o reduzido de outra conta e lançar no lugar errado. |
| E7 | O reduzido vai **como gravado, com 7 dígitos** (`0000045`). | O campo é numérico no Domínio; manter evita conversão. **A confirmar** no teste de importação. |
| E8 | Codificação **cp1252** (ANSI); caractere fora dela vira `?`. Download `text/csv; charset=windows-1252`. | Excel em português e Domínio (Windows) usam ANSI. **Palpite, a confirmar** no teste de importação; troca de uma linha no YAML. |
| E9 | Sem migração: `exportacao.formato` continua `planilha_dominio`; o nome do arquivo passa a `lancamentos_AAAA-MM.csv`. | O CHECK só aceita `planilha_dominio` e `txt_dominio`; o CSV é a planilha do Domínio aberta no Excel. Evita migração na véspera da banca. |
| E10 | **Exceção de procedimento, só para a EXP-02:** a ficha `features/EXP-02.json` e o `progress/EXP-02.md` são criados à mão na própria branch da feature (ficha já `in_progress`), sem `hx feature start`, e a feature é implementada nessa branch. O `tools/harness.py` não muda; `estado` `passing` e `evidencia` seguem só pelo `hx feature verify`. | O `hx feature start` exige a ficha já na `developer`, o que pede PR aprovado antes de começar; a entrega é 07/12 às 23h59 e a banca é 08/12. Autorizada por Caio em 07/12, que também é o autor do PR: **vale só com o aval escrito de outra pessoa do time no PR #211** (pedido na revisão de 07/12). Não vira regra geral. |

Testes de outra ficha alterados (R16), no commit de testes da EXP-02:

| Arquivo | Teste | Ficha dona | Mudança |
|---|---|---|---|
| `tests/export/test_export_spreadsheet.py` | `test_exp01_c1_mes_pronto_gera_planilha` | EXP-01 | lê o CSV; sem título; 6 colunas; valor `44,17`; complemento em maiúsculo |
| idem | `test_exp01_c2_entrada_inverte` | EXP-01 | lê o CSV |
| idem | `test_exp01_c3_codigo_reduzido` | EXP-01 | mantém `0000045`; a parte "sem reduzido usa a classificação" sai e vira o c3 da EXP-02 |
| idem | `test_exp01_c6_valor_sem_float` | EXP-01 | confere o texto `486,26` no CSV em vez do XML da planilha |
| idem | `test_exp01_c7_layout_fora_codigo` | EXP-01 | confere a ordem trocada no CSV (não há título) |
| idem | `test_exp01_c8_baixar` | EXP-01 | nome `.csv` e `content-type` `text/csv; charset=windows-1252` |
