# HAR-07 · Material da demo final

- Responsável: marrathomaz · Branch: `feat/HAR-07-material-da-demo-final` · Início: 06/12/2026
- Ficha: `features/HAR-07.json`

## Objetivo

Entregar o cadastro completo da demo e os PDFs sintéticos de novembro, com gabarito, placar por origem e roteiro de apresentação.

## Próxima ação

Revisar o PR da HAR-07 e executar o roteiro em `docs/demo/roteiro_final.md` no ambiente da apresentação.

## Bloqueios e perguntas

- A conferência privada de nomes do `check-clean` depende de `LASTRO_NOMES_PROIBIDOS`, ausente neste ambiente. A CI deve executá-la com o segredo configurado.
- A origem IA foi provada no teste com resposta simulada. Para ensaio com provedor real, ele precisa estar configurado no ambiente da apresentação.

## Feito

- 07/12 · S2 · Retomada a branch de Thomaz em worktree isolado; incorporado `origin/developer` com LEI-02, LEI-03, EXP-01, CLA-02, CLA-03 e PER-01.
- 07/12 · S2 · Criados primeiro os testes de c1 a c5 e commit exclusivo de testes `1dbd62d`.
- 07/12 · S2 · `hx demo setup` configura a terceira conta, regras, contas de sócio, transitória, bancos e histórico; segunda execução não altera o cadastro.
- 07/12 · S2 · `hx demo pdf` gera dois PDFs sintéticos de novembro e o gabarito, preservando o PDF de recusa da HAR-06.
- 07/12 · S2 · Placar estendido para Parecidas e Cliente; roteiro final registrado com números medidos.
- 07/12 · S2 · Contrato do harness documentado e issue #209 aberta para ciência de Thomaz.

## Rodei

- 07/12 · S2 · `docker compose --profile dev run --rm dev pytest tests/harness/test_demo_final.py -q` → 5 testes passaram.
- 07/12 · S2 · `docker compose --profile dev run --rm dev pytest tests/harness/test_demo_final.py tests/harness/test_demo_tools.py tests/harness/test_demo_smoke.py -q` → 12 testes passaram.
- 07/12 · S2 · `docker compose up -d --build --wait` → API e banco saudáveis.
- 07/12 · S2 · `tools/hx fixtures build` e `tools/hx demo pdf` → arquivos sintéticos gerados.
- 07/12 · S2 · `tools/hx demo setup` duas vezes → cadastro criado; segunda saída “O ambiente já está pronto. Nada foi alterado.”
- 07/12 · S2 · Envio dos dois PDFs sintéticos e resposta de despesa pelo link → aceitos; uma linha atualizada.
- 07/12 · S2 · `tools/hx demo score --gabarito fixtures/gabaritos/EMP-1-11.json --competencia 11/2026` → Regra 4/4 · Histórico 1/1 · Parecidas 1/1 · IA 0/0 · Cliente 1/1 · Transitória sem chute 5/5 · Total 12/26.
- 07/12 · S2 · `tools/hx check-clean` → 0 achados; nomes privados pulados por ausência da variável.
- 07/12 · S2 · `COMPOSE_FILE=docker-compose.yml:/tmp/har07-git-compose.yml tools/hx verify` → Ruff e pytest OK.
- 07/12 · S2 · `COMPOSE_FILE=docker-compose.yml:/tmp/har07-git-compose.yml tools/hx feature verify HAR-07` → c1 a c5 OK; ficha atualizada pelo harness.

## Falhou

- 07/12 · S2 · Primeira execução do `hx verify`: 2 testes do front falharam porque o container não via os metadados Git do worktree; os demais 942 passaram. Montagem local de Git resolveu, sem mudar testes.
- 07/12 · S2 · Primeira tentativa de responder a pergunta logo após os uploads não encontrou a linha: a classificação ainda estava em curso. Após esperar, a pergunta apareceu e foi respondida.
- 07/12 · S2 · Primeira tentativa de `hx feature verify HAR-07` recusou árvore com alterações não commitadas; após commit, a verificação passou.

## Decisões

- 07/12 · S2 · Reutilizar a branch do Thomaz e manter `fixtures_sinteticas.py` intacto; acrescentar a conta Santander somente no setup.
- 07/12 · S2 · Usar gerador de PDF já existente, sem nova biblioteca.
- 07/12 · S2 · Registrar no roteiro apenas placar medido; IA local desligada fica 0/0, e teste com IA simulada prova a camada sem serviço externo.

## Fim de sessão

- [x] `hx verify` verde, ou a falha está descrita em "Falhou"
- [x] Nada quebrado nem pela metade na branch; commit feito
- [x] "Próxima ação" atualizada
- [x] Nenhum dado real nem segredo nas anotações
