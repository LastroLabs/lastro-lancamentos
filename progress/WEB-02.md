# WEB-02 · Telas do contador: entrar, carteira, cliente com contas, gerar e invalidar o link do mês, e os componentes do envio e da revisão

- Responsável: RaissaOliveira19 · Branch: `feat/WEB-02-telas-do-contador` · Início: 02/12/2026
- Ficha: `features/WEB-02.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Entregar a entrada, carteira, cliente com contas e link do mês, além dos componentes de envio e revisão, com a identidade visual fornecida no Pacote_Design.zip.

## Próxima ação
Escrever os testes c1–c9 da ficha antes de alterar `web/src/`.

## Bloqueios e perguntas
- Nenhum bloqueio conhecido. O HTML do pacote é protótipo visual; os contratos da API e a ficha governam o comportamento.

## Feito
- 02/12 · S1 · Ficha iniciada pelo harness; responsável atualizado para RaissaOliveira19; branch isolada criada.
- 02/12 · S1 · Pacote visual inspecionado (DESIGN.md, MIV e HTML); plano e tarefas escritos.

## Rodei
- 02/12 · S1 · `python tools/harness.py feature start WEB-02` → ficha in_progress e progress criado; a confirmação interativa recusou a branch sugerida.
- 02/12 · S1 · `git switch -c feat/WEB-02-telas-do-contador` → branch criada.

## Falhou
- 02/12 · S1 · O primeiro `feature start` não criou a branch porque a confirmação interativa recebeu a resposta padrão não; a branch foi criada em seguida, antes dos testes.

## Decisões
- 02/12 · S1 · O pacote define aparência; os dados e o fluxo antigo do protótipo não substituem a ficha nem a API atual.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
