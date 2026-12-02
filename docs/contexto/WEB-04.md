# WEB-04 · TELA DO CLIENTE: contexto para implementação

**Dono:** RaissaOliveira19 · **Janela:** Qui 07h–11h · **Módulo da ficha:** `web` (toca também `tests/web/` e `docs/design/microcopy.md`) · **Regras comuns:** `docs/contexto/README.md`.

## 0. Resumo

A página que o cliente abre no celular, sem login, pelo link que o contador mandou (`/enviar/$token`). Ela mostra de quem é o pedido e até quando vale. O cliente escolhe a conta, envia o OFX e vê a resposta do servidor: "Recebemos..." ou a frase da recusa, com a chance de tentar de novo. É uma tela fina: os componentes vêm prontos da WEB-02, e as rotas e as mensagens vêm da ENV-01.

## 1. Onde entra na demo

É o momento em que a banca vê o cliente: celular (modo dispositivo do DevTools ou um aparelho pelo hotspot), primeiro o PDF recusado e depois o OFX recebido.

## 2. Dependências

- **`depende_de` (`passing`):** ENV-01 (rotas públicas no `schema.d.ts`).
- **WIP:** a HAR-06 (sua) precisa estar mergeada. A CAD-06 fica para depois desta: a demo vem primeiro.
- **Empilhada sobre:** WEB-02 (`UploadForm`, `UploadResult`, `formatDate`, `problem.ts` e os textos comuns). Se a WEB-02 não estiver mergeada às 07h, faça `git merge origin/feat/WEB-02-...` e siga.
- **Desbloqueia:** o ensaio de quinta.

## 3. O que já existe

| Onde | O que importa |
|---|---|
| `web/src/pages/client/ClientUpload.tsx` | Hoje só mostra o título `copy.client.title` ("Envio do extrato") |
| `web/tests/routes.test.tsx` (WEB-01, `passing`) | **Não pode quebrar:** `/enviar/abc123` sem API precisa mostrar "Envio do extrato". O título aparece antes de qualquer resposta; em falha de rede, mostre a mensagem de rede |
| `web/src/router.tsx` | `route("/enviar/$token", ClientUpload)`. Passe o `apiClient` como a `Home` recebe, e leia o `$token` com o `useParams` do TanStack Router |
| ACE-05 | `GET /api/v1/publico/{code}` → `{client_name, period: "MM/AAAA", expires_at}`; 404 `{title: "Link inválido", detail: "Este link não vale mais. Peça um novo ao seu contador."}` |
| ENV-01 | `GET /api/v1/publico/{code}/bank-accounts` → `[{bank_account_id, nickname, bank_code, bank_name}]`; `POST /api/v1/publico/{code}/statements` multipart (`bank_account_id`, `file`) → 201 `{result, message, transaction_count}`, ou 413/409/422 problem+json com o `detail` pronto para o cliente |
| WEB-02 | `UploadForm`, `UploadResult`, `formatDate`, `problemMessage` e os textos comuns em `copy/general.json` |
| `tests/web/test_web_foundation.py::_run_component_tests` | Copie para o seu arquivo pytest |

## 4. O que criar

- **`ClientUpload.tsx`:**
  1. título;
  2. `GET /publico/{token}` → "CLIENTE SINTETICO 1 · Extrato de 10/2026" e "Este link vale até 10/12/2026";
  3. `GET .../bank-accounts` → `UploadForm` com as opções "Conta movimento · Banco do Brasil S.A.";
  4. ao enviar: `FormData` com `bank_account_id` e `file` → `POST .../statements`;
  5. 201 → `UploadResult` "received" com o `message`;
  6. 4xx → `UploadResult` "refused" com o `detail` e o formulário de novo, guardando a conta escolhida;
  7. "Enviar outro extrato" → formulário limpo.
- **`openapi-fetch` com multipart:** passe `body: formData` e `bodySerializer: (b) => b`, para ele não serializar como JSON. Confira o tipo gerado: o schema pode pedir os campos no formato do OpenAPI. O `fetch` falso do teste recebe uma `Request` com `multipart/form-data`.
- **404 no GET do link:** mostra o `detail` e **nenhum** formulário.
- **Layout de celular:** coluna única, botões largos, `accept=".ofx"`, sem tabela. Sem biblioteca de CSS nova.
- **Textos:** os da página em `web/src/copy/client.json` e em `docs/design/microcopy.md` (seção Cliente). Reuse os comuns da WEB-02.
- **Sem sessão:** a página nunca chama `/session` nem rota fora de `/api/v1/publico/{token}` (c5).

## 5. Critérios → testes

Vitest: `web/tests/web04_cliente.test.tsx`, com `describe` "c1 ..." a "c5 ...". Pytest: `tests/web/test_web04_tela_do_cliente.py`, um teste por critério, rodando o arquivo do Vitest e conferindo os testes daquele critério. O `fetch` falso grava `new URL(request.url).pathname` e o método; para o multipart, `await request.formData()`.

## 6. Passo a passo

1. `hx feature start WEB-04`; empilhe a WEB-02 se preciso; `/planejar WEB-04`.
2. **T1:** testes (commit só de testes).
3. **T2:** abrir o link e listar contas (c1, c2).
4. **T3:** envio e resultado (c3, c4).
5. **T4:** conferência de rotas e sessão (c5), `microcopy.md`, `pnpm run lint test build` no contêiner (`--user`), `hx verify`, `hx feature verify WEB-04`, PR.
6. Teste à mão com a API no ar: `hx demo setup`, link gerado pela WEB-02, a página aberta no modo celular do Chrome.

## 7. Armadilhas

- **Texto literal em JSX** reprova o teste de microcopy da WEB-01.
- **Data de validade** no fuso de São Paulo (`formatDate` da WEB-02): `2026-12-10T17:05:00Z` → 10/12/2026.
- **Celular de verdade pela rede:** a página não usa cookie, então funciona por IP (`pnpm run dev --host`). Mas o proxy `/api` precisa apontar para a API; teste antes do ensaio.

## 8. Fora do escopo

Vários arquivos num envio, PDF, perguntas ao cliente (RF-PER), mostrar classificação ao cliente.

## 9. Pronto quando

- [ ] 5 critérios verdes; testes da WEB-01 intactos; `hx verify` verde.
- [ ] Ensaio à mão no modo celular registrado no `progress/WEB-04.md`.
