# Plan — CAD-10 · Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar

**Status:** aprovado
**Branch:** `feat/CAD-10-cadastro-do-cliente-na-tela-socios-conta` · **Data:** 06/12/2026 · **Responsável:** jvsauma
**Tasks:** planos/CAD-10/tasks.md

## 1. A decidir (humano)
Nenhum BLOQUEANTE: cada item tem um padrão seguro que o plano já usa. Resolvida → mova para "5".
| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | O chefe que **não é o responsável** pode inativar? A ficha diz "Chefe → 204"; o stub da NUC-07 usa `AuthorizedClient` (P-09: só o responsável acessa). | ATENÇÃO | Manter o stub: chefe precisa ser o responsável (senão 403 "Atribua este cliente a você…"). | jvsauma / caio-nascime |
| 2 | Cliente inativo: só **some da carteira** (ficha) ou também vira 404 no acesso direto por id (ficha, sócios, contas, gerar link)? | ATENÇÃO | Só a carteira + link recusado (o que a ficha pede). Acesso direto fica como pendência anotada no `progress`. | jvsauma |
| 3 | Inativar é **irreversível** pela tela (não há rota de reativar)? | ATENÇÃO | Sim nesta ficha; o diálogo diz o efeito. Reativar é outra ficha (não está no escopo). | jvsauma |
| 4 | c1 "vazio → mensagem da API": é a lista vazia ou o nome vazio no envio? | ATENÇÃO | Os dois: lista vazia mostra o estado vazio da tela; nome vazio mostra o 422 da API como veio ("Informe o nome do sócio."). | jvsauma |
| 5 | c2 "troca de banco → `BANK_CHANGE_MESSAGE`": a edição deixa o banco **editável**? | ATENÇÃO | Sim: o campo Banco aparece na edição só para o servidor recusar e a tela mostrar "O banco de uma conta não pode ser trocado. Cadastre uma nova conta." | jvsauma |
| 6 | O protótipo traz "Remover" (sócio e conta) e "Conta contábil do banco". Entram? | ATENÇÃO | Não. Não há rota de remover (CAD-04: "there is no delete") e a ficha não pede; a conta contábil do banco é da EXP-01. | jvsauma |

Mudanças sugeridas na ficha (o humano aplica em PR): (a) `requisitos` traz RF-EXP-04, mas a parte dele (conta contábil do banco) é da EXP-01; conferir com `hx state`; (b) opcional: reescrever o "vazio" do c1 conforme a resposta 4. Nada obrigatório.

## 2. Decisões tomadas pelo agente
### D1 · Funções novas no fim de `registry/service.py` e `repository.py`
- **Alternativas:** A) no fim dos dois arquivos · B) arquivo novo `registry/client_admin.py`.
- **Escolhida:** A — o contexto (§5, R11) manda; EXP-01 também acrescenta no fim, quem mergear depois faz o rebase. Exceção: o filtro `ativo` é uma linha dentro de `repository.list_clients`.
- **Impacto:** T2, c4, c5. · [x] confirmar
### D2 · O nome segue as regras de `register_client` por um helper comum
- **Alternativas:** A) helper `_clean_client_name` usado por `register_client` e `rename_client` · B) copiar as 5 linhas.
- **Escolhida:** A — mesma mensagem ("Informe o nome do cliente.", 255 caracteres). Os testes de `tests/registry/test_cliente.py` cobrem a refatoração.
- **Impacto:** T2, c4. · [x] confirmar
### D3 · Ordem das recusas e idempotência
- **Escolhida:** 401 → 404 → 403 (P-09) → papel (`ManagerOnlyError`, 403 "Só o chefe do escritório pode fazer isso.") → corpo (422, P-13). Inativar duas vezes devolve 204 de novo. Atribuição não é mexida.
- **Alternativas:** B) 409 se já inativo (mais código, sem pedido na ficha).
- **Impacto:** T2, T3, c4, c5. · [x] confirmar
### D4 · Interface sem tela nova e sem ícone novo
- **Escolhida:** edição em linha (formulário no próprio cartão), diálogo só para confirmar inativar (`components/Dialog.tsx`, como `CancelInvitationDialog`). Botões "Editar" são texto: `pencil` e `user` não existem em `Icon.tsx` e o plano não cria ícone.
- **Alternativas:** B) diálogos para cada formulário · C) rota nova de edição (fere "nenhuma task cria tela que a ficha não pede").
- **Impacto:** T4–T6. · [x] confirmar
### D5 · Seções recebem dados e callbacks por props (como a D3 da NUC-07)
- **Escolhida:** `ClientDetails` segue dono do estado (`client`, `accounts`) e recarrega depois de cada mudança; `PartnersSection` passa a receber `client.partners`. · **Alternativa:** cada seção buscar sozinha (mais chamadas).
- **Impacto:** T4–T6. · [x] confirmar
### D6 · Meses das contas como texto "AAAA-MM"
- **Escolhida:** campo de texto com dica, igual ao formato da API. `<input type="month">` não existe no Firefox de computador. A recusa vem da API. · [x] confirmar
### D7 · Testes extras fora da `verificacao`
- **Escolhida:** os 6 nomes da ficha provam c1–c6; c4 e c5 só provam a API. Acrescento testes do front para "Editar nome" e "Inativar" (como a CAD-07 fez), sem entrar na ficha. · [x] confirmar
### D8 · R16: ajustar `tests/api/test_api_final_stubs.py`
- **Escolhida:** no commit de testes, tirar `PATCH /clients/{id}` e `POST …/deactivate` do laço que exige 501 (continuam nos casos 401 e na checagem do OpenAPI). Revisor: Raissa (dona da NUC-07) ou o integrador. · [x] confirmar

## 3. Resumo e abordagem
O contador mantém sócios, contas, nome e inativação do cliente pela tela. As rotas de sócios e contas já existem; faltam o corpo das duas rotas 501 (`PATCH /clients/{id}`, `POST …/deactivate`), o filtro de inativos na carteira e as seções do front.
1. T1: testes (6 nomes da ficha + extras + ajuste R16), revisão humana e commit só de testes.
2. T2: `registry` (renomear, inativar, filtro `ativo`). T3: rotas e `pnpm run gerar:api`.
3. T4–T6: `ClientHeader` (máscara, nome, inativar), `PartnersSection`, `BankAccountsSection`, com copy e microcopy.
4. T7: `docs/modulos/web.md`. T8: `hx verify` e `hx feature verify CAD-10`.

## 4. Contexto encontrado
- **Lidos:** `AGENTS.md`, `docs/SECURITY.md`, ficha, `progress/CAD-10.md` (modelo vazio), templates; `lastro_onda_final/docs/contexto/CAD-10.md` e `README.md`; plano v1.4 (§2, §4–§9 CAD-10, §17); `onda_final_para_colar.md` (já colada em `DECISIONS.md` §17); `docs/modulos/web.md`, `docs/design/microcopy.md`.
- **Plano da dependência:** `planos/NUC-07/plan.md` (status do arquivo "pronto para revisão"; `progress/NUC-07.md` diz aprovado no chat e a ficha está `passing`; tratei D1–D3 como herdadas). Conferência: D1 **confere** (`client_admin_routes.py` usa `AuthorizedClient` e `require_signed_in_member`); D3 **confere** (`BankAccountsSection` recebe `accounts`). Sem dependências de dependência.
- **`DECISIONS.md`:** P-01 (404 igual), P-09 (só o responsável acessa; 403/404 antes do corpo), P-13 (422 para dado inválido), P-02 (só o chefe cadastra cliente; vale também para inativar), ACE-05/R1 (link de cliente inativo recusado: **confere**, `repository.find_active_client_name`), §17 D25 (chefe não cadastra em cliente alheio) e F1/F3 (ficha densa não é achado).
- **Divergências com o código (vale o código):**
  1. O contexto diz que `list_clients` filtra inativos ✔. **Divergente:** `repository.list_clients` (`registry/repository.py:62`) não filtra `ativo`, e `find_client` também não. O filtro entra na T2. ATENÇÃO.
  2. NUC-07 c1 diz "o teste não exige 501", mas `test_nuc07_c1_rotas_existem_respondem_501` exige 501 nas duas rotas daqui: quebra ao implementar (D8).
  3. Contexto §3: "as três seções vêm vazias". Só `PartnersSection` (retorna `null`, e é chamada sem props em `ClientDetails.tsx`); `BankAccountsSection` já lista contas.
- **Código a reaproveitar:** `registry.service.register_client`/`get_client`/`_require_client_access`/`update_bank_account`/`register_partner`; `registry/bank_accounts.py` (mensagens, `BANK_CHANGE_MESSAGE`); `api/routes.py` (`BankAccountRequest/Patch/Response`, `PartnerRequest/Response`, `ClientDetailResponse`, handlers de erro); `web/src/format/formatCnpj.ts`; `components/{Dialog,Banner,EmptyState,ListSkeleton}.tsx`; `api/problem.ts::problemMessage`; `copy/general.json` (`notAssigned`, `noClientAccess`, `networkError`).
- **Não criar:** rota de listar bancos (não existe; o nome do banco vem na resposta), remover sócio/conta, reativar, seletor de conta contábil do banco (EXP-01), ícone novo, tela nova, dependência nova.
- **Base visual (tem tela):** lidos `DESIGN.md` inteiro; texto das 15 páginas do MIV (figuras não inspecionadas); do `Lastro_site.html` as telas C2 (dados), C3 (contas), C4 (sócios) e os componentes de diálogo, aviso e campo, **não** as 1406 linhas inteiras (ATENÇÃO: leitura parcial); `Lastro_cliente.html` não tem cadastro (não se aplica). Referências: sócios → C4; contas → C3; cabeçalho e nome → C2 (CNPJ só leitura, sem "Salvar" de razão social). Adaptações: sem "Remover", sem conta contábil, edição em linha. Sem divergência entre `DESIGN.md` e protótipo nos pontos usados.
- **Pesquisa externa:** sem pesquisa externa necessária.

## 5. Decisões (já resolvidas)
- 06/12 · Perguntas 1 a 6: seguem as sugestões de padrão da tabela da seção 1 (resposta de jvsauma no chat).
- 06/12 · Decisões do agente D1–D8 confirmadas por jvsauma.

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | c1 "vazio → mensagem da API" e c3 "→ texto" são vagos; o plano fixa exemplos concretos nas tasks (decisão 4). | ATENÇÃO | c1, c3 |
| 2 | c4 e c5 provam só a API; a tela de nome e inativar não tem teste na `verificacao` (D7). | ATENÇÃO | c4, c5 |
| 3 | "Chefe → 204" × P-09 (decisão 1). | ATENÇÃO | c5 |
| 4 | `list_clients` não filtra inativos (divergência 1); "some da carteira" exige código novo. | ATENÇÃO | c5 |
| 5 | Teste de outra ficha quebra (R16, D8). | ATENÇÃO | c4, c5 |
| 6 | Ficha densa (F1): web + registry + api, 6 critérios; não conta como achado. Se a segunda de manhã apertar, `ENV-06` e esta caem primeiro (plano §15.1). | — | — |
| 7 | CNPJ do c6 (`11222333000100`) tem DV inválido: passa no `hx check-clean`. Nos testes de banco, CNPJ válido sai de cálculo em tempo de execução (como `test_socios.py`). | OK | c6 |

## 7. Riscos
- `registry/service.py` e `test_api_final_stubs.py` também são editados por EXP-01/CAD-09 → funções no fim; quem mergear depois faz o rebase; gerados são regerados, nunca resolvidos à mão.
- Filtro `ativo` muda a carteira de todo mundo → rodar `tests/access/test_carteira.py` e `tests/harness/test_demo_world.py` na T2.
- Inativar sem volta (decisão 3) → diálogo com o efeito; botão só para o chefe (esconder é conveniência, o servidor decide).
- Foco do diálogo e do botão desabilitado: o jsdom não reproduz (`docs/modulos/web.md`) → conferir no navegador e anotar no PR.
- Dado real: só nomes inventados (`SOCIO TESTE A`, `CONTA TESTE`) e CNPJ de DV inválido ou calculado em execução.

## 8. Aprovação
- [x] Perguntas 1 a 6 respondidas (ou padrões aceitos)
- [x] Decisões D1–D8 confirmadas
- [x] Plan e tasks revisados por jvsauma em 06/12
