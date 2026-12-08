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
Acompanhar a revisão do [PR #194](https://github.com/LastroLabs/lastro-lancamentos/pull/194) contra `developer`.

## Bloqueios e perguntas
- Nenhum bloqueio conhecido. PER-01 (#186) e WEB-06 (#184) foram integrados ao `developer`.

## Feito
- 06/12 · S1 · `hx feature start REV-02` preparou ficha e progress; branch criada no worktree da feature.
- 06/12 · S1 · Plano e tarefas escritos a partir dos 12 critérios e dos contratos existentes, sem testes nem código de produção.
- 06/12 · S1 · Usuário aprovou o plano e a consulta de 3 segundos no chat.
- 06/12 · S1 · Testes c1–c12 escritos antes do código no commit `d056580`; sem edição de `tests/` depois dele.
- 06/12 · S1 · Issue de contrato #188 aberta; quadro do contador e interface de perguntas implementados parcialmente. WEB-06 PR #184 integrado localmente.
- 06/12 · S2 · Com autorização explícita do usuário, corrigi o relógio do teste c9 e a ordem de imports do teste de cancelamento. A prova original foi registrada no commit `d056580`; as correções estão nos commits `f489258` e `a7aa5aa`.
- 06/12 · S2 · Implementei o cancelamento atômico de perguntas e as telas do cliente e contador; atualizei cópia, contratos, OpenAPI e documentação. Integrei a PER-01 corrigida e o `developer` com WEB-06, CLA-03 e WEB-08.
- 06/12 · S3 · PR #194 aberto com tabela critério → teste, evidências e a limitação da verificação local de nomes.

## Rodei
- 06/12 · S1 · `gh pr view 184` e `gh issue view 183` → WEB-06 altera a página pública; issue #183 cobre contratos da PER-01, não os novos campos da revisão.
- 06/12 · S1 · Testes de backend c1–c5 → 5 passaram; testes de tela c6 e c12 → 2 passaram; c7, c8 e c10 → 3 passaram.
- 06/12 · S1 · `docker compose run --rm dev sh -lc 'cd web && pnpm exec tsc --noEmit'` → passou após gerar os tipos do quadro.
- 06/12 · S2 · Testes direcionados da REV-02 → 12 passaram; `hx feature verify REV-02` → c1 a c12 OK; `ruff check .` e `tsc --noEmit` → passaram; `hx check-clean` → 0 achados (verificação de nomes pulada: variável não definida).
- 06/12 · S3 · No clone normal da branch já integrada ao `developer`, `hx verify` → Ruff e pytest OK. No worktree, `hx feature verify REV-02` → c1 a c12 OK; `hx check-clean` → 0 achados, com a verificação de nomes pulada porque `LASTRO_NOMES_PROIBIDOS` não estava definida.

## Falhou
- 06/12 · S1 · Primeira tentativa de `hx feature start REV-02`: identidade local `daisha19` não é handle da equipe; repetido com `HX_USUARIO=RaissaOliveira19`.
- 06/12 · S1 · Teste c9 falha porque o temporizador real de 3 segundos é criado antes de `vi.useFakeTimers()`; avançar o relógio falso não o dispara. O teste precisa ser corrigido antes de continuar.
- 06/12 · S1 · Teste c11 ainda falha porque a rota de cancelamento é o stub 501 da NUC-06; serviço não implementado.
- 06/12 · S2 · `hx verify` no worktree não concluiu: os testes do front chamam `git ls-files`, mas o `.git` do worktree aponta para um diretório externo ao contêiner. A suíte está sendo repetida em clone normal.
- 06/12 · S3 · Primeira execução no clone normal: 897 passaram e 3 falharam. A rota de cancelamento e o contrato já não eram stubs 501/`NotImplementedError`; atualizei essas expectativas. O lint exigiu formatação em dois testes de tela; corrigi os arquivos. A execução seguinte passou.

## Decisões
- 06/12 · S1 · Não editar a página do cliente antes de integrar WEB-06 nem consumir a rota de resposta antes da correção da PER-01, para evitar conflito e testar o contrato correto.
- 06/12 · S2 · Durante a revisão da PER-01, identifiquei inversão da ordem de bloqueios entre responder e criar perguntas. Solicitei ajuste no PR #186 e integrei a versão final, que trava o cliente antes da pergunta.
- 06/12 · S2 · O contrato de `ReviewItem` com `client_answer` e `open_question_id` está registrado na issue #188; a consulta durante `classificando` ocorre a cada 3 segundos, como aprovado pelo usuário.

## Fim de sessão
- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
