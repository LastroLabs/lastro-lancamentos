# Tasks — ENV-01 · Receber o extrato que o cliente envia pelo link: conferir o arquivo, gravar as movimentações e responder em português

**Plan:** planos/ENV-01/plan.md · **Ficha:** features/ENV-01.json
**Ordem:** contratos (commit 1, empurrar) → T1 → revisão humana dos testes → commit só de testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

**Dependências entre tasks:** T2 → T3 (a 6c usa a busca de FITIDs do repositório) → T4; T5 independe de T2 a T4; T6 precisa da T3 (recusas e textos) e da T5 (escopo do link); T7 depois da T6 (OpenAPI das rotas).

---

## [ ] T1 · Contratos e testes dos critérios
- **Critérios da ficha:** c1 a c13
- **Regra de negócio (em linguagem simples):** o cliente manda o extrato do mês pelo link, sem login. O sistema confere tamanho, conta, formato, banco, mês e repetição. Arquivo bom vira dado de uma vez só. Arquivo ruim é recusado com uma frase que diz o que fazer, sem gravar nada. O saldo do arquivo é só informação na demo (D-G).
- **Pré-passo (commit próprio, antes dos testes):** `uploads/contracts.py` com `UploadOrigin`, `UploadScope`, `RefusalKind`, `StatementRefusedError(kind, message)`, `ReceivedStatement`, `StoredTransaction` (descrição fora do `repr`) e `UploadSummary`, como no contexto §4.1. Assinaturas em `uploads/service.py` (`receive_statement`, `list_transactions`, `list_uploads`, `set_classification_state`), `registry/service.py` (`find_client_bank_account`, `list_client_bank_accounts`) e `access` (`ClientLinkScope`, `resolve_client_link(db, code, now, client_name)`, D2), com `raise NotImplementedError`. Empurrar e avisar a INT-01 e a REV-01.
- **Critérios de aceite:**
  - [ ] Um teste para cada nome da `verificacao`: 8 em `tests/uploads/test_uploads_receive.py` (`test_env01_*`) e 5 em `tests/uploads/test_uploads_public_link.py` (`test_env02_*`)
  - [ ] Extras (D7): no `test_env02_contas_do_mes_sem_dado_sensivel`, o PATCH `last_month` `2026-09` na Conta reserva tira a conta do GET; novo `test_env01_fitid_ja_recebido_em_outro_mes_e_ignorado` com os dois casos da resposta 1: (a) repetição parcial → recebe só as novas, com o aviso "N movimentações já tinham sido recebidas e foram ignoradas."; (b) todas as linhas repetidas → `duplicate_file` com "As movimentações deste arquivo já foram recebidas. Nada foi duplicado." e nada gravado
  - [ ] Extra (resposta 2): novo `test_env02_post_incompleto_diz_o_que_fazer` com os quatro casos: sem `bank_account_id` e com ele malformado → 422 "Escolha uma das contas bancárias da lista."; sem arquivo e com multipart quebrado → 422, title "Arquivo não aceito", detail "Escolha o arquivo do extrato e envie de novo."; nos quatro, nenhuma linha em `envio`
  - [ ] c2: o segundo caso na Conta movimento do EMP-2 (D6)
  - [ ] Todos falham hoje por `NotImplementedError` ou 404/405 da rota ausente
  - [ ] Só dados de `demo_world` e `synthetic_fixtures_dir`, ou montados em `tmp_path`; nada gravado no repositório
- **Exemplos:** FITID repetido montado em `tmp_path`: um OFX de 11/2026 na Conta movimento com FITIDs do EMP-1-01 já recebido (todos repetidos, ou só parte deles). Competência e link por `POST /api/v1/clients/{id}/links` `{period: "10/2026"}` como `contador_a`. Serviço chamado direto com sessão do `world.settings`, `use_firm` do ESC-1 e `now = 02/12/2026 17:05 UTC` (14:05 em Brasília). EMP-1-01 → 30 linhas, soma -2021425, saldo -1000033. PDF mínimo `b"%PDF-1.4\n..."`; 21 MiB como `b"0" * (21 * 1024 * 1024)`. Vencido: troca do relógio por `app.dependency_overrides[get_clock]`; invalidado: `DELETE .../links/{id}`.
- **Arquivos:** `src/lastro/uploads/contracts.py`, assinaturas nos `service.py` · `tests/uploads/test_uploads_receive.py`, `tests/uploads/test_uploads_public_link.py`
- **Fora do escopo:** lógica de produção; editar `tests/uploads/conftest.py` ou `tests/conftest.py`
- **Pronto quando:** `docker compose run --rm dev pytest tests/uploads -q` mostra só falhas esperadas

## [ ] T2 · Contas do cliente no `registry` e repositório do `uploads`
- **Critérios da ficha:** c7 (conta fora da lista), c9 (contas do mês); base de c1 a c8
- **Regra de negócio:** o cliente só pode escolher conta **dele** e **em uso no mês**. Conta sem meses vale para qualquer mês; com meses, o mês tem de estar entre o primeiro e o último.
- **Critérios de aceite:**
  - [ ] `find_client_bank_account(db, firm_id, client_id, account_id)` devolve `BankAccountSummary` ou `None` para id malformado, de outro cliente ou inexistente
  - [ ] `list_client_bank_accounts(db, firm_id, client_id, month)` devolve as contas em uso no mês, na ordem de criação, comparando os meses em `date`
  - [ ] `uploads/repository.py`: buscar envio por `(conta, sha256)`, extrato por `(conta, mês)`, FITIDs já gravados da conta, inserir envio, extrato e movimentações, listar
- **Exemplos:** EMP-1 em 10/2026 → [Conta movimento, Conta reserva]; Conta reserva com último mês 09/2026 → só Conta movimento; conta do EMP-2 pedida no EMP-1 → `None`
- **Arquivos:** `src/lastro/registry/service.py`, `src/lastro/uploads/repository.py`
- **Reaproveitar:** `registry.repository.list_bank_accounts`/`find_bank_account`, `_account_summary` · **Não criar:** consulta nova a `conta_bancaria`, checagem de acesso (é da porta, R1)
- **Fora do escopo:** regra das etapas; rotas
- **Decisões relacionadas:** D7, D8
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry -q` continua verde (as provas de c7 e c9 fecham na T3 e na T6)

## [ ] T3 · Núcleo `receive_statement`: etapas 1 a 7
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6, c7
- **Regra de negócio:** conferir sem gravar e só então gravar tudo numa transação. Um extrato por conta e mês (D10); o mesmo arquivo não duplica nada; o saldo nunca recusa nada (D-G); o horário mostrado é o de Brasília.
- **Critérios de aceite:**
  - [ ] Etapas na ordem da D8, cada recusa com `RefusalKind` e texto exato da ficha
  - [ ] Grava `envio` (origem, `link_id`, `nome_arquivo` até 255 caracteres, tamanho, sha256, `conteudo`, `recebido_em`), `extrato` (mês, banco, início e fim do arquivo ou mín/máx das datas, saldo informativo, soma, `aguardando`) e `movimentacao` (`ordem` 1..N), com um commit; rollback em qualquer erro
  - [ ] Sem banco no arquivo → recebe com o aviso da ficha; "1 movimentação" no singular
  - [ ] `IntegrityError` de `uq_extrato_conta_bancaria_mes` → `already_received`
  - [ ] Etapa 6c (resposta 1), **depois da 6b e antes de gravar**: descarta as linhas cujo FITID a conta já tem ou que se repetem no próprio arquivo (fica a 1ª ocorrência). Com descarte, aviso "N movimentações já tinham sido recebidas e foram ignoradas." em `warnings`, e `new_count` conta só as gravadas. Se não sobrar nenhuma → `duplicate_file` "As movimentações deste arquivo já foram recebidas. Nada foi duplicado.", sem gravar. Linha sem FITID nunca é descartada
  - [ ] `Settings.upload_max_mb` (`LASTRO_ENVIO_MB`, padrão 20, entre 1 e 20) em `core/config.py` e no `.env.example` (D5)
  - [ ] Nenhum log com nome de arquivo, descrição ou valor (R9)
- **Exemplos:** EMP-1-01 na Conta movimento, 10/2026 → `new_count` 30, "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!". De novo → "Este arquivo já foi recebido em 02/12/2026 às 14:05. Nada foi duplicado.". EMP-1-02 (077) na Conta movimento (001) → `wrong_bank`. EMP-1-01 com competência 11/2026 → `wrong_period` "...movimentações de 10/2026, mas o envio é para 11/2026...". 21 MiB → `too_large`. PDF → texto da LEI-01.
- **Arquivos:** `src/lastro/uploads/service.py`, `src/lastro/core/config.py`, `.env.example`
- **Reaproveitar:** `parsing.service.read_ofx`, `registry.service.find_client_bank_account`, `core.db.use_firm`, `zoneinfo` · **Não criar:** campo de saldo inicial, registro de recusa (D11), migração (D14)
- **Fora do escopo:** listagens, rotas, classificação
- **Decisões relacionadas:** D5, D6, D8; resposta 1
- **Pronto quando:** `docker compose run --rm dev pytest tests/uploads/test_uploads_receive.py -q -k "aceito or saldo or duplica or um_extrato or banco or mes_da or ilegivel or fitid"` passa

## [ ] T4 · Listagens e estado da classificação
- **Critérios da ficha:** c8
- **Regra de negócio:** a revisão (REV-01) e a integração (INT-01) leem o que foi recebido, só do próprio escritório (RLS). A INT-01 marca a classificação como concluída ou falha.
- **Critérios de aceite:**
  - [ ] `list_transactions(db, firm_id, client_id, *, statement_id=None, month=None)` na ordem do arquivo; com `month`, junta os extratos do mês, cada um na sua ordem
  - [ ] `list_uploads(db, firm_id, client_id, month)` devolve `UploadSummary` com apelido, origem, contagem, saldo e classificação
  - [ ] `set_classification_state` grava estado e `ia_ligada`; estado fora de `aguardando|concluida|falhou` → `ValueError` (D8)
  - [ ] Sessão do ESC-2 → lista vazia
- **Exemplos:** depois do c1 → 30 `StoredTransaction`; 1 resumo com saldo -1000033 e `aguardando`, que vira `concluida` com `ai_enabled=True`
- **Arquivos:** `src/lastro/uploads/service.py`, `src/lastro/uploads/repository.py`
- **Não criar:** consulta fora do `repository.py` do módulo
- **Fora do escopo:** sugestões e revisão
- **Pronto quando:** `docker compose run --rm dev pytest tests/uploads/test_uploads_receive.py::test_env01_listagens_para_revisao_e_integracao -q` passa

## [ ] T5 · `access.resolve_client_link` e refatoração do `open_client_link`
- **Critérios da ficha:** base de c9 a c12
- **Regra de negócio:** o link diz sozinho o escritório, o cliente e o mês. Link inexistente, vencido, invalidado, de cliente inativo ou sem responsável ativo dá sempre a mesma recusa.
- **Critérios de aceite:**
  - [ ] `ClientLinkScope(firm_id, client_id, period_id, month, link_id)` em `access/contracts.py`
  - [ ] `resolve_client_link(db, code, now, client_name)` com os passos do `open_client_link`, incluindo o c10 da ACE-05; faz `use_firm` (D2)
  - [ ] `open_client_link` usa o mesmo auxiliar; os testes da ACE-05 seguem verdes sem edição
- **Exemplos:** link válido do EMP-1 → escopo com mês 01/10/2026; relógio 1 s depois de `expires_at` → `InvalidClientLinkError`
- **Arquivos:** `src/lastro/access/service.py`, `src/lastro/access/contracts.py`
- **Reaproveitar:** `find_client_link`, `_hash_token`, `has_active_responsible`, `find_period_month`, `registry.client_name` · **Não criar:** outra busca de link ou outro erro
- **Fora do escopo:** rotas
- **Decisões relacionadas:** D2
- **Pronto quando:** `docker compose run --rm dev pytest tests/access/test_link_cliente.py -q` passa

## [ ] T6 · Rotas públicas, recusas em HTTP e gancho da classificação
- **Critérios da ficha:** c9, c10, c11, c12, c13
- **Regra de negócio:** pelo link, o cliente vê só as contas do mês (sem ids de escritório ou cliente, nem CNPJ) e envia o arquivo. Cada recusa volta com status e frase certos, e o cliente pode tentar de novo pelo mesmo link.
- **Critérios de aceite:**
  - [ ] `GET /publico/{code}/bank-accounts` → 200 `[{bank_account_id, nickname, bank_code, bank_name}]`
  - [ ] `POST /publico/{code}/statements`: limitador (D3) → link → multipart lido à mão com limite (D1) → `UploadScope(origin=LINK)` só do link → `receive_statement(now=get_clock())` → `schedule_classification` → 201 `{result: "recebido", message, transaction_count}`, sem ids
  - [ ] `ERROR_HANDLERS`: `StatementRefusedError` → 413 (`too_large`), 409 (`duplicate_file`, `already_received`), 422 (o resto); title "Arquivo não aceito", detail = `.message`, `application/problem+json`. 404 do link pelo tratador global (D4)
  - [ ] Campos ausentes (resposta 2): sem `bank_account_id` ou malformado → `wrong_account` (422, "Escolha uma das contas bancárias da lista."); sem a parte `file` ou multipart quebrado → 422, title "Arquivo não aceito", detail "Escolha o arquivo do extrato e envie de novo." Ambos depois de conferir o link, sem gravar
  - [ ] `api/statement_flow.py` com `schedule_classification(...)` vazio (contexto §4.6)
- **Exemplos:** PDF → 422 "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking."; depois o OFX → 201. Link vencido no GET e no POST → 404 "Link inválido", corpos idênticos nos seis casos. 21 MiB → 413.
- **Arquivos:** `src/lastro/api/public_routes.py`, `src/lastro/api/statement_flow.py`
- **Reaproveitar:** `get_clock`, `get_session`, `problem`, `TOO_MANY_*`, `app.state.link_limiter`, `registry.client_name` · **Não criar:** rota em `routes.py` (R8), outro tratador 404
- **Fora do escopo:** corpo do gancho (INT-01); envio pelo contador (ENV-03)
- **Decisões relacionadas:** D1, D3, D4; resposta 2
- **Pronto quando:** `docker compose run --rm dev pytest tests/uploads/test_uploads_public_link.py -q` passa (inclui `test_env02_post_incompleto_diz_o_que_fazer`)

## [ ] T7 · Documentos, contratos e API gerada
- **Critérios da ficha:** nenhum direto (regra 11 e R7)
- **Critérios de aceite:**
  - [ ] `docs/modulos/uploads.md`: etapas, mensagens, exceção D8 e limitação D-G; `access.md` e `registry.md`: funções novas
  - [ ] `ARCHITECTURE.md` §6: `uploads → api, review` (INT-01/REV-01), `registry → uploads`, `access → api (resolve_client_link)`
  - [ ] `cd web && pnpm run gerar:api` no contêiner; `docs/api/openapi.json` e `web/src/api/schema.d.ts` versionados
  - [ ] Issue `contrato:` citando INT-01, REV-01 e WEB-04
- **Arquivos:** `docs/modulos/{uploads,access,registry}.md`, `ARCHITECTURE.md`, `docs/api/openapi.json`, `web/src/api/schema.d.ts`
- **Fora do escopo:** mudar `features/ENV-01.json` (sugestões estão no plan)
- **Pronto quando:** `docker compose run --rm dev pytest tests/web -q -k gerado_do_openapi` passa

## [ ] T8 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` (com `LASTRO_NOMES_PROIBIDOS`) e `hx verify` em OK
  - [ ] `hx feature verify ENV-01` grava `passing`
  - [ ] Descrição do PR com a nota dos três RFs parciais (plan §5)
  - [ ] `progress/ENV-01.md` atualizado; aviso no canal para Caio (INT-01, REV-01) e Raissa (WEB-04)
- **Pronto quando:** `hx check-clean`, `hx verify` e `hx feature verify ENV-01` terminam com código 0
