# WEB-06 · Página do cliente responsiva e link público: contexto para implementação

**Dono:** João · **Janela:** Sáb noite → dom 14h · **Prioridade:** must · **Módulo da ficha:** `web` · **Horas:** 4–7 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

O cliente abre o link no celular, pela internet, envia OFX ou PDF e vê os avisos; o lugar das perguntas já está montado.

Ficha densa (F1): junta a ACE-07. Os critérios das partes juntadas foram renumerados em sequência.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 2 | Gera o link; o link usa o endereço público | Link acessível de fora | WEB-06 |
| 3 | No celular, o cliente abre o link e envia um PDF de outro banco | Recusa com o que fazer | WEB-06, NUC-05 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-07.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** WEB-06 monta a ClientQuestions, que a REV-02 preenche;
- **Sequência do dono (WIP=1):** FIX-01 → WEB-06 → CLA-03 → CAD-10.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- `PhoneShell` só é usado pela `ClientUpload` ✔; `UploadForm.tsx` define o `accept`; `UploadResult.tsx` mostra o resultado ✔.
- `web/tests/web04_cliente.test.tsx:98` fixa `accept=".ofx"` ✔ (R16).
- O link do cliente e o do convite usam `window.location.origin` (`ClientDetails.tsx`, que a NUC-07 divide em `LinkSection.tsx`, e `InvitationPanel.tsx`) ✔.

## 5. Arquivos que esta ficha edita (R11)

`pages/client/ClientUpload.tsx`, `components/UploadForm.tsx` (`accept`), `components/UploadResult.tsx` (avisos), `copy/client.json` (sua parte); `pages/accountant/client/LinkSection.tsx`, `components/.../InvitationPanel.tsx`, `web/.env.example`; **R16:** `web/tests/web04_cliente.test.tsx:98`

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| WEB-06 × REV-02 | `copy/client.json` | Sáb → dom | Seções próprias (R20); WEB-06 → REV-02 |
| NUC-07 × WEB-06 | `ClientUpload.tsx`, `LinkSection.tsx` | Sáb → dom | NUC-07 → WEB-06 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### WEB-06 — Página do cliente responsiva e link público (junta a ACE-07)

- **Módulo:** web. **Requisitos:** RF-ENV-01, RF-ENV-02, RF-AVI-01, RF-AVI-02. **Depende de:** NUC-07. **Esforço:** 4–7 h. **Dono:** jvsauma. **Janela:** sábado à noite → domingo 14h. **Prioridade:** must.
- **Objetivo:** o cliente abre o link no celular, pela internet, envia OFX ou PDF e vê os avisos; o lugar das perguntas já está montado.

**Parte A · Página do cliente.** Tirar o `PhoneShell` da `ClientUpload` (só ela o usa ✔; o componente pode ser removido); layout fluido de 320 a 1280 px, coluna única, área de toque ≥ 44 px, sem rolagem horizontal em 320 px; `UploadForm` com `accept=".ofx,.pdf"` e ajuda "Envie o extrato em OFX ou o PDF do extrato mensal do banco."; `UploadResult` mostra os `warnings`; montar a `ClientQuestions` (vazia; a REV-02 preenche) abaixo do resultado. **R16:** `web04_cliente.test.tsx:98`.

**Parte B · Link e convite com endereço público.** `VITE_PUBLIC_APP_URL` configurada → `${url sem barra final}/enviar/${code}` no link do cliente (`LinkSection.tsx`) e o mesmo prefixo no link do convite (`InvitationPanel.tsx`, D29); sem a variável, `window.location.origin` (como hoje ✔). Documentar o túnel para a apresentação `[definir: cloudflared ou ngrok]`.

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Sem moldura | Nenhum elemento do `PhoneShell` |
| c2 | Aceita OFX e PDF | `accept` com `.ofx` e `.pdf`; ajuda visível |
| c3 | Mostra os avisos | API falsa 201 com um aviso → sucesso e aviso, na ordem |
| c4 | Monta as perguntas | A `ClientQuestions` está na página depois do envio e ao abrir o link |
| c5 | Link sem configuração, nada muda | Sem `VITE_PUBLIC_APP_URL` → link `http://localhost:5173/enviar/abc…` |
| c6 | Link com configuração | `https://exemplo.trycloudflare.com/` → `https://exemplo.trycloudflare.com/enviar/abc…`; o convite usa o mesmo prefixo |
| c7 | Variável documentada | `web/.env.example` com `VITE_PUBLIC_APP_URL=` vazio |

**Prova:** `tests/web/test_web_client_responsive.py` (c1 a c4), `tests/web/test_web_public_link_url.py` (c5 a c7). **Evidência manual no `plan.md` (não é critério, R21):** capturas em 320, 390 e 1280 px no Chrome, sem rolagem horizontal.

## 7. Testes de outras fichas a atualizar (R16)

| Teste | O que fixa | Ficha que atualiza |
|---|---|---|
| `web/tests/web04_cliente.test.tsx:98` | `accept=".ofx"` | WEB-06 |

Atualize-os **no seu commit de testes**, listados no `plan.md` com o motivo.

## 8. Critérios → testes

Comandos de `features/WEB-06.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/web/test_web_client_responsive.py::test_web06_c1_sem_moldura -q`
- **c2:** `pytest tests/web/test_web_client_responsive.py::test_web06_c2_aceita_ofx_pdf -q`
- **c3:** `pytest tests/web/test_web_client_responsive.py::test_web06_c3_mostra_avisos -q`
- **c4:** `pytest tests/web/test_web_client_responsive.py::test_web06_c4_monta_perguntas -q`
- **c5:** `pytest tests/web/test_web_public_link_url.py::test_web06_c5_link_sem_configuracao_nada_muda -q`
- **c6:** `pytest tests/web/test_web_public_link_url.py::test_web06_c6_link_configuracao -q`
- **c7:** `pytest tests/web/test_web_public_link_url.py::test_web06_c7_variavel_documentada -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- A `ClientQuestions` entra vazia; quem a preenche é a REV-02 (Raissa). Combine com ela o nome das props.
- `copy/client.json` é dividido com a REV-02: cada uma na sua seção (R20).
- Use o `UploadResult` para os `warnings` que a ENV-05 devolve na resposta pública.
- Responsivo de 320 a 1280 px é evidência manual no `plan.md` (R21).

## 10. Ponto de corte

Domingo 14h. Se atrasar, a REV-02 monta a `ClientQuestions` contra a branch da WEB-06.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='jvsauma'; hx feature start WEB-06`.
2. `/planejar WEB-06` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
