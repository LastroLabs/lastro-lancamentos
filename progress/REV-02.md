# REV-02 · Perguntas nas telas: o cliente responde, o contador vê e cancela

- Responsável: RaissaOliveira19 · Branch: `feat/REV-02-perguntas-nas-telas-o-cliente-responde-o` · Início: 06/12/2026
- Ficha: `features/REV-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Cliente responde às perguntas pelo link do mês; contador vê a resposta no quadro e pode cancelar perguntas abertas.

## Próxima ação
Corrigir o teste c9 por orientação humana: ele ativa o relógio falso depois do agendamento do temporizador. O `AGENTS.md` manda parar e avisar quando o teste parece errado e proíbe editar `tests/` durante a implementação. Depois, concluir cancelamento e integrar a PER-01 corrigida.

## Bloqueios e perguntas
- PR #186 (PER-01) com ajustes pedidos na validação do link e no formato do erro 422.
- PR #184 (WEB-06) ainda aberto, mas integrado localmente à branch REV-02 para a página do cliente.
- Teste c9 com relógio falso incorreto. Não editar `tests/` durante a implementação sem nova orientação do usuário.

## Feito
- 06/12 · S1 · `hx feature start REV-02` preparou ficha e progress; branch criada no worktree da feature.
- 06/12 · S1 · Plano e tarefas escritos a partir dos 12 critérios e dos contratos existentes, sem testes nem código de produção.
- 06/12 · S1 · Usuário aprovou o plano e a consulta de 3 segundos no chat.
- 06/12 · S1 · Testes c1–c12 escritos antes do código no commit `d056580`; sem edição de `tests/` depois dele.
- 06/12 · S1 · Issue de contrato #188 aberta; quadro do contador e interface de perguntas implementados parcialmente. WEB-06 PR #184 integrado localmente.

## Rodei
- 06/12 · S1 · `gh pr view 184` e `gh issue view 183` → WEB-06 altera a página pública; issue #183 cobre contratos da PER-01, não os novos campos da revisão.
- 06/12 · S1 · Testes de backend c1–c5 → 5 passaram; testes de tela c6 e c12 → 2 passaram; c7, c8 e c10 → 3 passaram.
- 06/12 · S1 · `docker compose run --rm dev sh -lc 'cd web && pnpm exec tsc --noEmit'` → passou após gerar os tipos do quadro.

## Falhou
- 06/12 · S1 · Primeira tentativa de `hx feature start REV-02`: identidade local `daisha19` não é handle da equipe; repetido com `HX_USUARIO=RaissaOliveira19`.
- 06/12 · S1 · Teste c9 falha porque o temporizador real de 3 segundos é criado antes de `vi.useFakeTimers()`; avançar o relógio falso não o dispara. O teste precisa ser corrigido antes de continuar.
- 06/12 · S1 · Teste c11 ainda falha porque a rota de cancelamento é o stub 501 da NUC-06; serviço não implementado.

## Decisões
- 06/12 · S1 · Não editar a página do cliente antes de integrar WEB-06 nem consumir a rota de resposta antes da correção da PER-01, para evitar conflito e testar o contrato correto.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
