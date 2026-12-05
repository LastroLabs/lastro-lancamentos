# Plan — NUC-07 · Fundação: rotas 501, páginas e copy

**Status:** pronto para revisão
**Branch:** `feat/NUC-07-fundacao-rotas-501-paginas-e-copy` · **Data:** 05/12/2026 · **Responsável:** RaissaOliveira19
**Tasks:** `planos/NUC-07/tasks.md`

## 1. A decidir (humano)

| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | Aprova este plano antes da escrita dos testes? | Processo obrigatório | Aprovar as tarefas e os contratos abaixo | Raissa |

Mudanças sugeridas na ficha: nenhuma. Os cinco critérios e comandos já cobrem a fundação.

## 2. Decisões tomadas pelo agente

### D1 · Reusar a autorização existente antes da resposta 501
- **Alternativas:** A) reaproveitar `AuthorizedClient` e `require_signed_in_member` · B) criar autorização nova nos roteadores.
- **Escolhida:** A — mantém as recusas 401/403/404 atuais e o recorte por escritório e carteira.
- **Fontes:** `src/lastro/api/review_routes.py`, `src/lastro/api/routes.py`; plano da onda final §7 (05/12/2026).
- **Impacto:** T1–T2, c1 e c3.
- [ ] confirmar

### D2 · Expor `live_scope` sem alterar o fluxo público atual
- **Alternativas:** A) alias público para `_live_scope` · B) copiar limitador e resolução do link nos roteadores novos.
- **Escolhida:** A — as rotas novas herdam exatamente a recusa de link e o limite de tentativas.
- **Fontes:** `src/lastro/api/public_routes.py`; contexto NUC-07 §9 (05/12/2026).
- **Impacto:** T1–T2, c2.
- [ ] confirmar

### D3 · Extrair as seções atuais de `ClientDetails` mantendo o estado na página
- **Alternativas:** A) seções recebem dados e callbacks por props · B) cada seção refaz chamadas à API.
- **Escolhida:** A — preserva a ordem das chamadas, mensagens, link e acesso existentes.
- **Fontes:** `web/src/pages/accountant/ClientDetails.tsx`, `docs/modulos/web.md`; contexto NUC-07 §6 (05/12/2026).
- **Impacto:** T3, c4 e c5.
- [ ] confirmar

## 3. Resumo e abordagem

Criar os contratos HTTP finais das funcionalidades da onda 4, protegidos pelas mesmas regras atuais, com resposta 501 RFC 9457 até cada ficha dona implementar. Preparar os componentes e caminhos do front para que as próximas fichas trabalhem em arquivos separados.

1. Primeiro escrever e executar os testes de c1–c5; registrar o commit só de testes.
2. Adicionar seis roteadores, registrar em `create_app`, expor `live_scope` e regerar OpenAPI e tipos.
3. Extrair cabeçalho e link da ficha do cliente para seções; abrir as páginas novas com título e copy documentada.
4. Rodar a suíte, `hx check-clean`, `hx verify` e `hx feature verify NUC-07`; atualizar progress e abrir PR para `developer`.

## 4. Contexto encontrado

- **Ficha e progresso:** `features/NUC-07.json` está `in_progress`; `progress/NUC-07.md` criado pelo `hx feature start`. A ficha não tem dependências.
- **Contexto da onda:** lidos `lastro_onda_final/docs/contexto/NUC-07.md`, `README.md`, `lastro_onda_final/plano/plano_onda_final_v1_4.md` (§2, §4–§9, §17) e `lastro_onda_final/docs/decisoes/onda_final_para_colar.md`. As decisões da onda já constam em `docs/decisoes/DECISIONS.md` §17. A nota sobre o PR #150 está superada pelo código: o pacote atual usa Vitest pelo pytest.
- **Código relacionado:** `api/app.py::create_app` registra roteadores; `api/public_routes.py::_live_scope` aplica o limitador; `api/routes.py::require_signed_in_member` e `api/review_routes.py` demonstram autorização; `web/src/router.tsx` registra páginas; `ClientDetails.tsx` concentra estado da ficha.
- **Contratos:** plano §6–§7 define os corpos e formatos finais. O caminho `/portfolio/situation` evita colisão com `/clients/{client_id}`. `docs/api/openapi.json` e `web/src/api/schema.d.ts` são gerados por `pnpm run gerar:api`.
- **Arquivos de front:** `AppShell`, `PhoneShell`, `copy/*.json` e `docs/design/microcopy.md` fornecem a estrutura e os textos. Os novos componentes serão cascas sem fluxo de negócio; seguem os tokens CSS existentes. Base visual completa não é necessária para uma fundação sem tela funcional nova.
- **Requisitos e segurança:** lidos `AGENTS.md`, `ARCHITECTURE.md`, `CODING_STANDARDS.md`, `docs/SECURITY.md`, `docs/modulos/web.md`, `docs/requisitos/requisitos_lastro.json`. Não há dado real nem nova biblioteca.
- **Pesquisa externa:** sem pesquisa externa necessária; os contratos e ferramentas já foram definidos pelo time.

## 5. Decisões já resolvidas

- 05/12 · Decisões D-T e F3 em `DECISIONS.md` autorizam a ficha de fundação cruzar API e web.
- 05/12 · Plano da onda final §7 fixa as rotas, os campos e as recusas; §8.3 distribui os arquivos entre as fichas.

## 6. Avaliação da ficha

| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | O c1 verifica 401/404 e OpenAPI; a resposta 501 requer evidência adicional no PR. | ATENÇÃO | c1 |
| 2 | ENV-05 também toca `public_routes.py`; se entrar antes, rebase preserva os dois trechos. | ATENÇÃO | c2 |
| 3 | A extração de `ClientDetails` pode alterar link, mensagens e chamadas; testes atuais de web precisam continuar verdes. | ATENÇÃO | c4 |

## 7. Riscos

- Rota pública sem limitador ou link válido → usar `live_scope` e testar 21 recusas e link vencido.
- Rota privada responder 501 antes de autorizar → aplicar dependência de sessão e cliente em cada stub.
- OpenAPI e tipos fora de sincronia → regerar com o script, sem editar gerados à mão.
- Conflito em `microcopy.md` → inserir seções separadas por linha estável.

## 8. Aprovação

- [ ] Pergunta de aprovação respondida
- [ ] D1–D3 confirmadas
- [ ] Plan e tasks revisados por Raissa em 05/12/2026
