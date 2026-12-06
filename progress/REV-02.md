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
Aguardar aprovação humana de `planos/REV-02/plan.md` e `tasks.md`; depois integrar PER-01 e WEB-06 corrigidas e escrever os testes antes do código.

## Bloqueios e perguntas
- PR #186 (PER-01) com ajustes pedidos na validação do link e no formato do erro 422.
- PR #184 (WEB-06) ainda aberto; altera a página do cliente usada pela REV-02.
- Confirmar ou ajustar a proposta de consulta a cada 3 segundos enquanto classifica.

## Feito
- 06/12 · S1 · `hx feature start REV-02` preparou ficha e progress; branch criada no worktree da feature.
- 06/12 · S1 · Plano e tarefas escritos a partir dos 12 critérios e dos contratos existentes, sem testes nem código de produção.

## Rodei
- 06/12 · S1 · `gh pr view 184` e `gh issue view 183` → WEB-06 altera a página pública; issue #183 cobre contratos da PER-01, não os novos campos da revisão.

## Falhou
- 06/12 · S1 · Primeira tentativa de `hx feature start REV-02`: identidade local `daisha19` não é handle da equipe; repetido com `HX_USUARIO=RaissaOliveira19`.

## Decisões
- 06/12 · S1 · Não editar a página do cliente antes de integrar WEB-06 nem consumir a rota de resposta antes da correção da PER-01, para evitar conflito e testar o contrato correto.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
