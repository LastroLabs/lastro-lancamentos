# WEB-06 · Página do cliente responsiva e link público

- Responsável: marrathomaz · Branch: `feat/WEB-06-pagina-do-cliente-responsiva-e-link-publ` · Início: 06/12/2026
- Ficha: `features/WEB-06.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Tornar a página pública do cliente (`/enviar/:token`) responsiva em coluna única sem moldura de celular, aceitando OFX e PDF com ajuda visível, exibindo avisos do servidor após a confirmação e mantendo `ClientQuestions` montada; configurar `VITE_PUBLIC_APP_URL` para o link do cliente e o convite de contador.

## Próxima ação
Rodar `hx verify`, rodar `hx check-clean` com `LASTRO_NOMES_PROIBIDOS` definida, concluir a conferência visual responsiva (320, 390 e 1280 px, claro e noturno) se ainda pendente, commitar `progress/WEB-06.md` e abrir o PR para `developer`.

## Bloqueios e perguntas
- (nenhum)

## Feito
- 06/12 · S1 · Feature iniciada (`d4413cc`) e plano + tarefas aprovados (`bf5480e`, `planos/WEB-06/plan.md` e `tasks.md`, decisões D1–D5 e perguntas 1–3).
- 06/12 · S1 · Commit só de testes (`6b359e6`): criados `tests/web/test_web_client_responsive.py` (c1–c4) e `tests/web/test_web_public_link_url.py` (c5–c7).
- 06/12 · S2 · Implementação (`beb93f4`): removido `PhoneShell.tsx` e classes `.phone*`; aplicada coluna única fluida em `ClientUpload.tsx` e `base.css` com `ClientQuestions` montada (`apiClient`, `code`, `refreshKey`); `UploadForm.tsx` com `accept=".ofx,.pdf"`, botão remover ≥ 44 px e `copy.client.fileHint` (espelhada em `docs/design/microcopy.md`); `UploadResult.tsx` exibindo `warnings` após sucesso; criado `web/src/format/publicUrl.ts` (`buildPublicUrl`) aplicado em `ClientDetails.tsx` e `InvitationPanel.tsx`; `VITE_PUBLIC_APP_URL=` documentada em `web/.env.example` e `docs/modulos/web.md`. Adicionados testes Vitest em `web/tests/web06_client_responsive.test.tsx`, `web/tests/web06_public_link_url.test.tsx` e ajuste R16 em `web/tests/web04_cliente.test.tsx:98`.
- 06/12 · S2 · Evidência gravada em `features/WEB-06.json` (`52e59ff`) e `progress/WEB-06.md` atualizado para abertura do PR.

## Rodei
- 06/12 · S2 · `hx feature verify WEB-06` (registrado no commit `52e59ff` sobre `beb93f4`) → c1 a c7 ok em `features/WEB-06.json`
- 06/12 · S2 · `git diff 6b359e6 -- tests/` → saída vazia (código 0)
- 06/12 · S2 · `./tools/hx check-clean` (sem `LASTRO_NOMES_PROIBIDOS` definida) → `0 achado(s)`, `RESULTADO: OK` (verificação de nomes pulada; reexecutar com a variável definida)

## Falhou
- 06/12 · S2 · (nenhuma falha registrada nos comandos executados; os testes Vitest em `web/tests/` entraram no commit `beb93f4` em vez de `6b359e6` — explicar na seção "Testes antes do código" do PR)

## Decisões
- 06/12 · S1 · D1–D5 e perguntas 1–3 aprovadas em `planos/WEB-06/plan.md`: layout fluido sem `PhoneShell` mantendo `Brand`, `ThemeToggle` e rodapé (D1); ajuda OFX/PDF em `copy.client.fileHint` preservando `copy.general.ofxFile`/`chooseOfxFile` (D2); `warnings` como prop opcional de `UploadResult` após o banner de sucesso (D3); `buildPublicUrl` em `web/src/format/publicUrl.ts` usada no link do cliente e no convite conforme D29 (D4); props opcionais `apiClient`, `code` e `refreshKey` em `ClientQuestions` para desacoplar da REV-02 (D5); túnel documentado como `cloudflared`.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações