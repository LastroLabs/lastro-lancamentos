# WEB-04 · Tela do cliente no celular: abrir o link, escolher a conta, enviar o extrato e ver o resultado

- Responsável: camposs04 · Branch: `feat/WEB-04-tela-do-cliente-no-celular-abrir-o-link` · Início: 03/12/2026
- Ficha: `features/WEB-04.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
O cliente abre `/enviar/$token` no celular, sem login, vê de quem é o pedido e até quando vale, escolhe a conta, envia o OFX e vê a resposta do servidor, podendo tentar de novo ou enviar outro extrato.

## Próxima ação
Nova revisão do PR #144 depois das correções da review de 03/12 (ordem sequencial, testes de c2 e página do módulo web).

## Bloqueios e perguntas
- (nenhum)

## Feito
- 03/12 · S1 · `hx feature start WEB-04` (a ficha estava `not_started`; responsável passou a camposs04).
- 03/12 · S1 · Testes primeiro, commit só de testes `5ad1b3b`: `web/tests/web04_cliente.test.tsx` (17 testes Vitest com API falsa, c1 a c5 e os estados: carregando, sem contas, 404 ao abrir, ao listar e ao enviar, 409, 413, 422 de PDF, de banco errado e com `detail` em lista, falha de rede ao abrir e ao enviar, botão desabilitado durante o envio) e `tests/web/test_web04_tela_do_cliente.py` (um teste por critério, com os nomes da ficha).
- 03/12 · S1 · Implementação `5121ce0`: `ClientUpload.tsx` usa as rotas públicas (`GET /publico/{code}`, `GET .../bank-accounts`, `POST .../statements` em multipart com `bank_account_id` e `file`); `router.tsx` passa `apiClient` e o token; textos em `copy/client.json` e `docs/design/microcopy.md`; `UploadForm` mostra a opção como "apelido · banco" e liga o erro ao campo (`aria-invalid`, `aria-describedby`).
- 03/12 · S1 · Percurso real com Playwright (Chrome headless, viewport 390×844), Vite no host e no contêiner `dev`, contra a API reconstruída e um escritório sintético `ESC-WEB04` criado pelo comando ADM-01 e pelas rotas. Capturas em `/tmp/web04/` (fora do repositório).
- 03/12 · S2 · Review do PR #144 (BLOQUEAR, 8/12): `git merge origin/developer` (traz o #143, ACE-06), sem conflito.
- 03/12 · S2 · Testes primeiro (`89fde55`): dois testes de c2 em `web/tests/web04_cliente.test.tsx`, com o mesmo fake: 404 na abertura com a lista de contas pendente mostra o link inválido e não "Abrindo o link…"; link inválido não chama `GET .../bank-accounts`.
- 03/12 · S2 · Correção (`6d17044`): `ClientUpload.tsx` abre o link e só então busca as contas, em sequência; um link inválido gera uma recusa no limitador, e não duas.
- 03/12 · S2 · `docs/modulos/web.md` (`1ef2612`): fluxo da tela do cliente e o motivo da ordem sequencial. No mesmo PR, `docs/modulos/access.md` (`31816f7`) registra a trava por token da ACE-06, pedida na review do #143.

## Rodei
- 03/12 · S1 · `pnpm exec vitest run tests/web04_cliente.test.tsx` sem a implementação → 17 falharam, todos por texto/campo ausente na tela (sem erro de import nem timeout).
- 03/12 · S1 · No contêiner (`--user`): `pnpm run lint` → OK (3 avisos antigos em `base.css`); `pnpm run test` → 61/61; `pnpm run build` → OK.
- 03/12 · S1 · `docker compose run --rm dev pytest tests/web -q` → 20 passed.
- 03/12 · S1 · Playwright no host (`localhost:5173`) e no contêiner (`localhost:5174`, proxy `api:8000`), mesmo resultado nos dois: contas 200; sem conta e sem arquivo barrados no front sem POST; PDF 422; OFX do banco 077 na conta 001 422; arquivo de 22 MB 413; OFX válido 201 (30 movimentações); reenvio 409; link inexistente 404; cliente sem contas mostra o aviso; API parada (`docker compose stop api`, depois `start`) → 502 do proxy e a mensagem de conexão, ao enviar e ao abrir.
- 03/12 · S1 · `GET /clients/{id}/review?period=10/2026` como chefe sintético → 1 extrato e 30 movimentações em cada cliente usado no percurso.
- 03/12 · S1 · `hx verify` → 1ª execução: 1 falha em `tests/web/test_web_foundation.py::test_web01_front_instala_lint_testes_e_build_no_conteiner`; 2ª e 3ª execuções → RESULTADO: OK (ruff OK, pytest OK).
- 03/12 · S1 · `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` → 0 achados.
- 03/12 · S1 · `hx feature verify WEB-04` → c1 a c5 OK; ficha commitada em `70de6cc`.
- 03/12 · S2 · `pnpm exec vitest run tests/web04_cliente.test.tsx` com os testes novos e sem a correção → 2 falharam (os dois novos), 17 passaram. Com a correção → 19/19. Repetido depois dos commits, revertendo só `ClientUpload.tsx` e restaurando: mesmo resultado.
- 03/12 · S2 · No host: `pnpm run lint` → OK (os mesmos 3 avisos antigos); `pnpm run test` → 63/63; `pnpm run build` → OK.
- 03/12 · S2 · `hx feature verify WEB-04` → c1 a c5 OK. `hx verify` → ruff OK, pytest OK. `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` → 0 achados.
- 03/12 · S2 · `docker compose run --rm --user ... dev pytest tests/access -q` → 160 passed (nada mudou no backend).

## Falhou
- 03/12 · S1 · Rascunho do teste usava `getByRole` no título logo após o `render`; o TanStack Router monta a rota de forma assíncrona. Trocado por `findByRole` antes do commit de testes, com aprovação.
- 03/12 · S1 · `hx verify` falhou uma vez em `test_web01_front_instala_lint_testes_e_build_no_conteiner` logo depois de apagar `web/dist` e `.ruff_cache` do root; não reproduziu nas duas execuções seguintes. Causa não confirmada (o log da 1ª execução não foi guardado).
- 03/12 · S2 · Rodar `pnpm` no host reescreve `web/pnpm-lock.yaml` (acrescenta `@pnpm/exe`); a mudança foi descartada e não entrou em commit.

## Decisões
- 03/12 · S1 · Sem barrar tamanho no front: o limite é configurável no servidor (`LASTRO_ENVIO_MB`, padrão 20) e não está na OpenAPI; a tela mostra o 413 como vem. Tipo: `accept=".ofx"` no campo e a recusa de PDF vem do servidor (422).
- 03/12 · S1 · `UploadForm` mudou o texto da opção para "apelido · banco" (c1) sem prop nova: o grep mostrou que nenhuma tela o usava, só o teste de componentes da WEB-02.
- 03/12 · S1 · 404 em qualquer chamada pública (inclusive no envio) vira o estado "link não vale mais", sem formulário.
- 03/12 · S1 · No jsdom, o `File` do jsdom não entra no `FormData` do Node; os testes criam arquivos com o `File` de `node:buffer` e o c5 confere o multipart pelo corpo bruto (`content-type` e os dois campos). O conteúdo do arquivo foi provado no navegador real.
- 03/12 · S2 · Abrir o link e listar as contas em sequência, e não em paralelo: todo 404 das rotas públicas conta como recusa no limitador por IP (`routes.py`, `public_routes.py`); o backend não mudou. O preço é uma ida e volta a mais para abrir um link válido.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
