# Tasks — CAD-10 · Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar

**Plan:** planos/CAD-10/plan.md · **Ficha:** features/CAD-10.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)
Todo texto de tela vem de `web/src/copy/accountant.json` e entra igual em `docs/design/microcopy.md` (seção Contador, subseção nova "Cadastro do cliente (CAD-10)", separada das vizinhas por uma linha fixa). Textos abaixo são **proposta**.

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c6
- **Regra de negócio:** o contador cadastra sócios e contas, troca o nome e inativa o cliente; cada regra precisa de um teste que hoje falha pelo motivo certo.
- **Critérios de aceite:**
  - [ ] Existem as 6 funções da `verificacao`, com estes nomes: `test_cad10_c1_socios`, `_c2_contas`, `_c3_erros` (em `tests/web/test_web_partners_bank_accounts.py`), `test_cad10_c4_editar_nome`, `_c5_inativar` (em `tests/registry/test_registry_client_admin.py`), `test_cad10_c6_mascara_cnpj` (em `tests/web/test_web_client_header.py`)
  - [ ] c1–c3 e c6 chamam o Vitest pelo `vitest_run` (padrão de `tests/web/test_web_final_base.py`) em `web/tests/cad10_partners_bank_accounts.test.tsx` e `web/tests/cad10_client_header.test.tsx`, com API falsa
  - [ ] c4 e c5 usam `create_app` + Testcontainers como `tests/registry/test_socios.py` (um `TestClient` por pessoa; CNPJ válido calculado em execução)
  - [ ] Testes extras, fora da `verificacao` (D7): nome e inativar na tela; chefe não responsável → 403; nome em branco ou com 256 caracteres → 422; inativar duas vezes → 204; contador de outra carteira → 404 antes do corpo; sem sessão → 401
  - [ ] R16 (D8): `tests/api/test_api_final_stubs.py` deixa de exigir 501 em `PATCH /clients/{id}` e `POST …/deactivate`, mantendo 401 e a checagem do OpenAPI
  - [ ] Todos falham hoje pelo comportamento ausente; só dados inventados
- **Exemplos (dados inventados):**
  - c1: lista com `SOCIO TESTE A`; adicionar `SOCIO TESTE B` → `POST …/partners {name}`; lista vazia → estado vazio; nome em branco → "Informe o nome do sócio."
  - c2: código `077` + apelido `CONTA TESTE` + `2026-10`/`2026-12` → `POST …/bank-accounts`, lista mostra `077 · Banco Inter S.A.`; `PATCH {nickname:"CONTA NOVA"}`; `PATCH {bank:"001"}` → "O banco de uma conta não pode ser trocado. Cadastre uma nova conta."
  - c3: 409 → "Já existe uma conta com este apelido neste cliente. Use outro apelido."; 403 → "Atribua este cliente a você para fazer isso."
  - c4: `{name:"NOVO NOME"}` → 200 com `name` novo e `partners`; `{name:""}` → 422 "Informe o nome do cliente."
  - c5: chefe responsável → 204; `GET /clients` não lista; link já gerado → 404; contador responsável → 403 e o cliente continua na carteira
  - c6: `11222333000100` → `11.222.333/0001-00` dentro do `ClientHeader`
- **Arquivos:** `tests/web/test_web_partners_bank_accounts.py`, `tests/web/test_web_client_header.py`, `tests/registry/test_registry_client_admin.py`, `web/tests/cad10_*.test.tsx`, `tests/api/test_api_final_stubs.py`
- **Reaproveitar:** `vitest_run` (`tests/web/conftest.py`), helpers de `tests/registry/test_socios.py`, fakes de `web/tests/web02_contador.test.tsx` · **Não criar:** fixture com dado que pareça real
- **Fora do escopo:** código de produção, `features/*.json`
- **Pronto quando:** `docker compose run --rm dev pytest tests/web/test_web_partners_bank_accounts.py tests/web/test_web_client_header.py tests/registry/test_registry_client_admin.py -q` mostra só as falhas esperadas, e `tests/api/test_api_final_stubs.py` segue verde

## [ ] T2 · Registry: renomear, inativar e esconder inativos da carteira
- **Critérios da ficha:** c4, c5
- **Regra de negócio:** o responsável troca o nome do cliente (mesmas regras do cadastro). Só o chefe inativa; o cliente inativo some da carteira e continua com o link recusado (ACE-05 c10). Nada é apagado.
- **Critérios de aceite:**
  - [ ] `rename_client(db, membership, client_id, name, find_responsibles)` devolve `ClientDetail`; ordem: acesso (404/403) → nome (422) → grava
  - [ ] `deactivate_client(db, membership, client_id, find_responsibles)`: acesso → `ManagerOnlyError` se não for chefe → `cliente.ativo = false`; repetir não dá erro
  - [ ] `repository.list_clients` ignora `ativo = false` (e a carteira do contador e do chefe também)
  - [ ] Os dois com `commit` e `rollback` em erro, como `register_partner`; entram em `__all__`
- **Exemplos:** `"  NOVO NOME "` → `NOVO NOME`; `""` → `InvalidClientDataError("Informe o nome do cliente.")`; contador responsável inativando → `ManagerOnlyError`
- **Arquivos:** `src/lastro/registry/service.py` (fim; helper `_clean_client_name` também usado por `register_client`), `src/lastro/registry/repository.py` (`update_client_name`, `set_client_inactive` no fim; uma linha no `list_clients`)
- **Reaproveitar:** `_require_client_access`, `_summary`, `EMPTY_NAME_MESSAGE`, `LONG_NAME_MESSAGE` · **Não criar:** coluna ou migração (`cliente.ativo` já existe), reativação
- **Fora do escopo:** 404 no acesso direto de cliente inativo (decisão 2 do plan)
- **Decisões relacionadas:** D1, D2, D3
- **Pronto quando:** `pytest tests/registry/test_registry_client_admin.py tests/registry/test_cliente.py tests/access/test_carteira.py tests/harness/test_demo_world.py -q` passa

## [ ] T3 · API: corpo das duas rotas e arquivos gerados
- **Critérios da ficha:** c4, c5
- **Regra de negócio:** `PATCH /clients/{id}` (responsável, `{name}` → 200 com a ficha do cliente) e `POST /clients/{id}/deactivate` (chefe → 204 sem corpo). Recusas em RFC 9457 pelos handlers que já existem.
- **Critérios de aceite:**
  - [ ] PATCH devolve `ClientDetailResponse`; 422 e 404/403 documentados em `responses`
  - [ ] Deactivate devolve 204 vazio (`Response(status_code=204)`); 403 para contador; 401 sem sessão
  - [ ] Docstrings dos stubs ("Reserve… for CAD-10") e do módulo trocadas; `pnpm run gerar:api` regera `docs/api/openapi.json` e `web/src/api/schema.d.ts` (mudou o contrato: abrir a issue `contrato:` antes, regra 11)
- **Exemplos:** `PATCH {name:"NOVO NOME"}` → 200; `POST …/deactivate` por contador → 403 "Só o chefe do escritório pode fazer isso."
- **Arquivos:** `src/lastro/api/client_admin_routes.py`, `docs/api/openapi.json`, `web/src/api/schema.d.ts` (gerados)
- **Reaproveitar:** `_client_detail_response`, `_membership`, `access.responsible_member_ids` (de `api/routes.py`) · **Não criar:** autorização nova, rota nova
- **Fora do escopo:** editar CNPJ
- **Decisões relacionadas:** D3
- **Pronto quando:** `pytest tests/registry/test_registry_client_admin.py tests/api -q` passa

## [ ] T4 · `ClientHeader`: máscara do CNPJ, editar o nome e inativar
- **Critérios da ficha:** c6 (e tela de c4 e c5)
- **Regra de negócio:** o CNPJ aparece com pontos e barra. O contador edita o nome ali mesmo; o chefe responsável vê "Inativar cliente", confirma num diálogo e volta à carteira.
- **Critérios de aceite:**
  - [ ] `{formatCnpj(client.cnpj)}` no cabeçalho; CNPJ nunca editável
  - [ ] "Editar nome" abre campo com rótulo visível e o nome atual; "Salvar" chama `PATCH`; erro da API aparece como veio (`problemMessage`); sucesso → aviso "Nome salvo." e título atualizado
  - [ ] Botão "Inativar cliente" (`button-danger`) só para `role = manager` (conveniência; o servidor decide); o diálogo diz o efeito; confirmar chama `POST …/deactivate`; 204 → navega a `back`; 403 → texto da API no diálogo
  - [ ] Estados: carregando (cliente nulo mostra o título padrão como hoje), erro (`Banner role="alert"`), ocupado (botões desabilitados, foco devolvido)
- **Referência visual:** `DESIGN.md` §6 (Botões, Campo de texto, Diálogo) e §3 (títulos em frase); MIV §7 (botão de perigo "só para o que corta acesso, como inativar") e §8 (confirmação "pergunta com o efeito"); protótipo C2 (adaptado: sem razão social editável). Tokens por classe/variável (`--er`, `--bds`, `--actt`); nada de valor solto.
- **Textos (proposta):** `editName` "Editar nome" · `saveName` "Salvar nome" · `nameSaved` "Nome salvo." · `deactivate` "Inativar cliente" · `deactivateAsk` "Inativar este cliente?" · `deactivateEffect` "Ele sai da carteira e o link do mês deixa de valer. Os dados ficam guardados." · `deactivateConfirm` "Inativar" · `deactivateKeep` "Manter cliente"
- **Arquivos:** `web/src/pages/accountant/client/ClientHeader.tsx`, `web/src/pages/accountant/ClientDetails.tsx` (props e recarga), `web/src/copy/accountant.json`, `docs/design/microcopy.md`; novo `DeactivateClientDialog.tsx` em `client/` só se o arquivo passar de ~150 linhas
- **Reaproveitar:** `format/formatCnpj.ts`, `components/Dialog.tsx` (modelo: `CancelInvitationDialog.tsx`), `Banner` · **Não criar:** máscara nova, tela, ícone
- **Fora do escopo:** reativar, editar CNPJ, mudar o responsável
- **Decisões relacionadas:** D4, D5
- **Pronto quando:** `pytest tests/web/test_web_client_header.py -q` e `tests/web/test_web_foundation.py -q` passam

## [ ] T5 · `PartnersSection`: sócios do cliente
- **Critérios da ficha:** c1, c3
- **Regra de negócio:** o contador vê os sócios e adiciona um por nome; o sistema usa esses nomes para reconhecer retiradas e aportes do sócio.
- **Critérios de aceite:**
  - [ ] Lista os sócios de `client.partners` e, vazia, mostra `EmptyState` com o próximo passo
  - [ ] Formulário "Nome do sócio" → `POST /clients/{id}/partners`; sucesso: "Sócio adicionado." e lista recarregada; campo limpo
  - [ ] Nome em branco: mostra o 422 da API sem tratar na tela; 403/404: `problemMessage`
  - [ ] Seção chamada com props em `ClientDetails.tsx` (hoje sem props)
- **Referência visual:** protótipo C4 (lista + formulário), `DESIGN.md` §6 (Cartão, Tabela, Estado vazio, Campo de texto); sem "Remover"
- **Textos (proposta):** `partners` "Sócios" · `partnersEmptyTitle` "Nenhum sócio cadastrado" · `partnersEmpty` "Sem os nomes, os Pix para os sócios viram perguntas ao cliente. Adicione o primeiro sócio." · `partnerName` "Nome do sócio" · `partnerHint` "Nomes cortados no extrato também são reconhecidos." · `addPartner` "Adicionar sócio" · `partnerAdded` "Sócio adicionado."
- **Arquivos:** `web/src/pages/accountant/client/PartnersSection.tsx`, `ClientDetails.tsx`, `accountant.json`, `microcopy.md`
- **Reaproveitar:** `GET/POST …/partners` (já no `schema.d.ts`), `EmptyState`, `ListSkeleton` · **Não criar:** rota, remoção de sócio
- **Decisões relacionadas:** D4, D5; decisões 4 e 6 do plan
- **Pronto quando:** `pytest tests/web/test_web_partners_bank_accounts.py::test_cad10_c1_socios -q` passa

## [ ] T6 · `BankAccountsSection`: adicionar e editar contas
- **Critérios da ficha:** c2, c3
- **Regra de negócio:** cada conta tem banco (por código de 3 números; o nome vem do servidor), apelido e meses de uso. Apelido e meses podem mudar; o banco não (quem tenta recebe a mensagem do servidor).
- **Critérios de aceite:**
  - [ ] Lista `apelido · código nome do banco` e os meses, quando houver
  - [ ] Formulário de nova conta (banco, apelido, primeiro e último mês, opcionais) → `POST …/bank-accounts`; sucesso: "Conta adicionada." e lista recarregada
  - [ ] "Editar" por linha abre o formulário com banco, apelido e meses → `PATCH …/bank-accounts/{id}`, enviando só os campos mudados; trocar o banco mostra "O banco de uma conta não pode ser trocado. Cadastre uma nova conta."
  - [ ] 409 mostra "Já existe uma conta com este apelido neste cliente. Use outro apelido."; 403 mostra "Atribua este cliente a você para fazer isso."; 404 `noClientAccess`
  - [ ] Estados: carregando (`accounts` nulo → `ListSkeleton`), vazio (texto atual `emptyBankAccounts` + formulário), erro (`role="alert"`)
- **Referência visual:** protótipo C3 (lista + formulário lado a lado, adaptado: sem "Conta contábil do banco" e sem "Remover"); `DESIGN.md` §6 (Campo, Tabela, Botão pequeno de 32 px dentro da linha, Estado vazio); `<980px` empilha, `<760px` vira cartões (`data-l`)
- **Textos (proposta):** `addAccount` "Adicionar conta" · `accountBank` "Código do banco" · `accountBankHint` "São 3 números. Ex.: 077." · `accountNickname` "Apelido da conta" · `accountFirstMonth` "Primeiro mês de uso" · `accountLastMonth` "Último mês de uso" · `accountMonthHint` "Formato AAAA-MM, por exemplo 2026-10." · `editAccount` "Editar" · `saveAccount` "Salvar conta" · `accountAdded` "Conta adicionada." · `accountSaved` "Conta salva."
- **Arquivos:** `web/src/pages/accountant/client/BankAccountsSection.tsx`, `ClientDetails.tsx` (callback de recarga), `accountant.json`, `microcopy.md`
- **Reaproveitar:** rotas e tipos `BankAccountResponse`; mensagens vêm da API, não duplicar em `copy/` · **Não criar:** lista de bancos no front, rota de bancos, seletor de conta contábil (EXP-01)
- **Fora do escopo:** remover conta
- **Decisões relacionadas:** D4, D5, D6; decisões 5 e 6 do plan
- **Pronto quando:** `pytest tests/web/test_web_partners_bank_accounts.py -q` passa (c1, c2 e c3)

## [ ] T7 · Documentação do módulo
- **Critérios da ficha:** apoio (RF-AVI-02)
- **Regra de negócio:** quem abrir o repositório depois acha como a ficha do cliente é mantida.
- **Critérios de aceite:**
  - [ ] `docs/modulos/web.md` descreve a página do cliente: sócios, contas, nome, inativar (só chefe responsável) e o que ficou fora (remover, reativar)
  - [ ] `microcopy.md` e `accountant.json` iguais (o teste de `test_web_foundation.py` segue verde)
  - [ ] Pendência da decisão 2 (acesso direto a inativo) anotada em `progress/CAD-10.md`
- **Arquivos:** `docs/modulos/web.md`, `docs/design/microcopy.md`, `progress/CAD-10.md`
- **Fora do escopo:** `features/*.json`, `AGENTS.md`
- **Pronto quando:** `pytest tests/web/test_web_foundation.py -q` passa

## [ ] T8 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo e `pnpm run lint` sem erro novo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify CAD-10` grava `passing`
  - [ ] Conferido no navegador, claro e noturno, 390 px: foco do diálogo e do botão desabilitado (o jsdom não cobre)
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify CAD-10` terminam com código 0
