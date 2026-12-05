# ORQ-TELAS: diário

Uma linha por passo do ciclo: quem, o quê, resultado.

- 03/12/2026 · orquestrador · conferiu a branch `feat/orq-telas-do-chefe` (base `b16fbfc`), leu guardrails e documentos, criou os arquivos de controle.
- 03/12/2026 · orquestrador · linha de base no contêiner `dev` antes de qualquer mudança: lint saída 0 (3 avisos de CSS que já existiam), 63 testes em 8 arquivos passando, build ok. Precisou de `--user 1000:1000` (dono do volume `web-node-modules`) e de apagar o `web/dist` criado pelo root.
- 03/12/2026 · planejador · onda 1: `plan.md` (c1 a c6, D1 a D20), `design-brief.md` e `tech-spec.md`. Conferido: o back recusa o CNPJ de exemplo; `hx check-clean` com 0 achados.
- 03/12/2026 · designer (1ª) · onda 1: `design.md` (G1 a G11, classes novas, 390 px e escuro). Leu o MIV em texto e imagem. Sem navegador nem lint nesta passagem.
- 03/12/2026 · desenvolvedor · onda 1: telas em `/chefe` prontas. No contêiner `dev`: lint com 3 avisos antigos, 63 testes passando, build ok; `pytest tests/web` 20 passed. Criou por engano uma pasta `C:/…/Temp/smoke` na raiz (caminho convertido pelo Git Bash) e removeu só ela.
- 03/12/2026 · designer (2ª) · onda 1: nada a mudar. Conferiu no Edge headless com API falsa (28 capturas, claro e escuro, 1280 e 390 px), sem rolagem lateral. Não conferiu Tab, Esc, foco nem leitor de tela. Lint com 3 avisos antigos, 63 testes, build ok.
- 03/12/2026 · revisor · onda 1: APROVADA na primeira volta. 35 testes novos em `web/tests/orq_onda1.test.tsx`; 98 testes passando; `pytest tests/web` 20 passed; `hx check-clean` 0 achados (verificação de nomes pulada). `hx verify` adiado para a onda 4.
- 03/12/2026 · orquestrador · onda 1 fechada no commit `984d030`.
- 03/12/2026 · planejador e designer (1ª) · onda 2: `plan.md` (c1 a c6), `design-brief.md`, `tech-spec.md` e `design.md`, escritos em paralelo com a onda 1. Sem testes nem navegador.
- 03/12/2026 · desenvolvedor · onda 2: `/chefe/equipe`, convite e tela pública `/convite/$token`. Lint com 3 avisos antigos (1ª execução falhou por formato em `Team.tsx`, corrigido), 98 testes passando, build ok.
- 03/12/2026 · designer (2ª) · onda 2: nada a mudar. 49 capturas no Edge headless (claro e escuro, 1280 e 390 px). Não conferiu teclado, contraste nem leitor de tela; não rodou lint nem testes.
- 03/12/2026 · revisor · onda 2: APROVADA na primeira volta. 42 testes novos; 140 testes passando em 10 arquivos; `pytest tests/web` 20 passed; `hx check-clean` 0 achados (nomes pulados). `hx verify` adiado para a onda 4.
- 03/12/2026 · orquestrador · onda 2 fechada em commit.
- 03/12/2026 · planejador e designer (1ª) · onda 3: `plan.md` (c1 a c6), `design-brief.md`, `tech-spec.md` e `design.md`, escritos em paralelo com a onda 2. Sem testes nem navegador.
- 03/12/2026 · desenvolvedor · onda 3: painel "Plano de contas" na página do cliente, com conta transitória. Lint com 3 avisos antigos (1ª execução falhou por formato, corrigido), 140 testes passando, build ok, `hx check-clean` 0 achados.
- 03/12/2026 · designer (2ª) · onda 3: nada a mudar. Edge headless, claro e escuro, 1280 e 390 px, sem rolagem lateral; foco depois de gravar conferido. Tab e leitor de tela não. 140 testes, build ok.
- 03/12/2026 · levantamento · onda 4: teclado no Edge headless (claro, 1280 px) passou em Tab, Esc, foco que volta e Enter; achou 2 defeitos pequenos. Contraste do texto novo passa AA (mínimo 5,65:1).
- 03/12/2026 · revisor · onda 3: DEVOLVIDA (volta 1): 2 falhas de comportamento; 173 testes passando e 2 falhando. Devolvida ao desenvolvedor.
- 03/12/2026 · revisor · onda 3: APROVADA na volta 2. 175 testes passando em 11 arquivos (35 novos), `pytest tests/web` 20 passed, `hx check-clean` 0 achados (nomes pulados).
- 03/12/2026 · desenvolvedor · onda 4: foco depois do erro no convite, anel de foco do diálogo, texto do contador sem clientes e `web.md`. 175 testes passando, build ok.
- 03/12/2026 · orquestrador · merge de `origin/developer` (WEB-05): 1 conflito em `docs/modulos/web.md`, resolvido. Depois: lint com 3 avisos antigos, 184 testes passando, build ok, `hx check-clean` 0 achados. `hx verify` fica para o CI, a pedido do usuário.

## Resumo final

**Entrou:** `/chefe` (cadastrar clientes, atribuir e trocar responsável), `/chefe/equipe` (equipe e
convite de contador), `/convite/$token` (criar senha) e o painel "Plano de contas" em
`/contador/clientes/$clientId` (com a conta transitória).

**Ficou de fora, e por quê:** o que a seção 5 dos guardrails já excluía (edição e exclusão de
cliente, inativar contador, lote, histórico, situação do mês, recuperar senha, mudanças no back) e
o que está em `pendencias.md`, sobretudo o limite de tentativas no aceite do convite (back), a
máscara de CNPJ na página do cliente (conflito com outra branch) e a conferência com leitor de
tela e com a API real.
