# ORQ-TELAS, onda 3: revisão

Revisor, 03/12/2026. **Resultado final (volta 2): APROVADA.** A volta 1 devolveu a onda por duas
falhas de comportamento (seção 2), já corrigidas (seção 7). As seções 1 a 6 são o registro da
volta 1. Nada foi commitado pelo revisor.

## 1. Testes criados

`web/tests/orq_onda3.test.tsx`: 35 testes, um `describe` por critério (c1 a c6). 33 passam e 2
falham (as devoluções abaixo). Além das entradas e saídas do `plan.md`, cobrem: ocultar com pedido
em voo, 401 atrasado de painel oculto, troca de cliente durante o GET e o POST, envio duplo (POST
e PUT), falha na releitura depois da carga e 401 em cada chamada.

**Desvio do `plan.md` na prova do multipart.** Neste ambiente o `FormData` é o do jsdom: o corpo
do `Request` sai com `[object File]` quando o arquivo é o `File` de `node:buffer`, e com
`filename="blob"` e conteúdo vazio quando é o do jsdom (visto com dois testes temporários, já
apagados). `filename="plano.txt"` não se prova pelo corpo. O teste confere `content-type`,
`name="file"` no corpo e os argumentos de `FormData.append` (`"file"` e o próprio arquivo
escolhido, de nome `plano.txt`).

## 2. Devoluções

### Falha 1 (c3), comportamento

Teste: `c3 a second clean load never keeps the alert of an older, slower reading`.

    ERRO: ChartOfAccountsBody.tsx: depois de uma segunda carga aceita e sem linhas de fora, sobra o
    alert "Serviço indisponível." da releitura da primeira carga.
    MOTIVO: durante a releitura `busy` é falso e "Carregar plano" fica habilitado. O segundo envio
    limpa as mensagens, mas a releitura antiga ainda é a atual, falha depois disso e grava
    `uploadError`, que o sucesso do segundo POST não limpa. A pessoa vê erro e sucesso juntos, com a
    tabela já atualizada. O c3 pede só o `status`.
    CORREÇÃO: travar o envio enquanto relê, como "Salvar" já faz: `disabled={!file || busy || rereading}`
    e `if (!file || busy || rereading) return;` em `handleUpload`.

Quando acontece: segundo arquivo enviado antes de a primeira releitura responder, e essa releitura
falha. Pela leitura (sem teste), a mesma corrida pode trocar a recusa do segundo arquivo pela
mensagem da releitura; a mesma correção cobre.

### Falha 2 (c6 e D2), comportamento

Teste: `c6 going from a loaded client to a refused one shows no panel`.

    ERRO: ClientDetails.tsx:220: indo de um cliente carregado para outro que responde 403, a região
    "Plano de contas" continua na tela.
    MOTIVO: a condição é `client && ...`, e `client` guarda o cliente anterior quando só o `clientId`
    muda. O D2 pede o painel só quando o cliente (este) carregou; o c6 pede que não haja região.
    CORREÇÃO: `{client?.id === clientId && <ChartOfAccountsPanel ... />}`.

Quando acontece: só ao saltar no histórico do navegador de uma página de cliente para outra (não
há link interno entre elas). Pela leitura (sem teste), enquanto o GET do novo cliente não responde,
o painel já é do novo `clientId` sob o nome do anterior, e daria para enviar o plano ao cliente
errado entre os que a pessoa pode acessar. Nada do plano anterior vaza: o `key` recria o painel.

## 3. Comandos e saídas reais

1. `docker compose run --rm --user 1000:1000 dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint; pnpm run test; pnpm run build; node scripts/check-copy.mjs <3 componentes novos e ClientDetails.tsx>'`
   (usei `;` para o build rodar mesmo com teste falhando)

       Checked 64 files in 892ms. No fixes applied.
       Found 3 warnings.
       LINT_EXIT=0
        Test Files  1 failed | 10 passed (11)
             Tests  2 failed | 173 passed (175)
       TEST_EXIT=1
       ✓ built in 1.25s
       BUILD_EXIT=0
       {}                      (check-copy: nenhum texto literal)

2. `docker compose run --rm --user 1000:1000 dev pytest tests/web -q -p no:cacheprovider`

       FAILED tests/web/test_web_foundation.py::test_web01_front_instala_lint_testes_e_build_no_conteiner
       1 failed, 19 passed in 156.60s (0:02:36)

   A falha é o `pnpm run test` com os 2 testes acima.

3. `. .\tools\hx.ps1; hx check-clean` (PowerShell)

       AVISO: verificação de nomes pulada (variável não definida)
       check-clean: 0 achado(s)
       RESULTADO: OK

4. Comparação por script: `copy/chart.json` (29 chaves) igual à tabela do `plan.md` e à subseção
   "Plano de contas" (dentro de "Contador") do `microcopy.md`.

## 4. Conferido por leitura

- Nenhuma cor solta nem `style` inline no CSS novo e nos componentes (busca sem resultado); só
  `var(--bd)`.
- Tipos da API só de `schema.d.ts`; nenhum escrito à mão.
- 401 leva a `/entrar`; 403 e 404 mostram o `detail` (cobertos por teste).
- `ClientDetails.tsx`: um `import` e uma linha. `router.tsx` e `accountant.json` sem mudança.
- Arquivos mudados dentro do que a seção 1 dos guardrails permite. Dados sintéticos.
- Estado entre clientes: o painel é recriado por `key={clientId}`; respostas antigas são ignoradas.

## 5. Não conferido

- Navegador: não repeti. O designer registrou claro, escuro, 1280 e 390 px e o foco depois de
  gravar. Tab e leitor de tela não foram conferidos.
- O foco depois de gravar não tem teste automático (não é critério do `plan.md`).
- `hx verify` completo: fica para a onda 4.
- Ponta a ponta com a API real e TXT real do back.
- Contraste medido.
- `planos/ORQ-TELAS/onda-4/` é de outro agente e não foi olhado.

## 6. Observação (fora da onda, sem devolução)

Na mesma troca de cliente da falha 2, o título, as contas bancárias e o link gerado do cliente
anterior continuam na tela. Já era assim antes desta onda. Sugestão: registrar em
`pendencias.md`.

## 7. Volta 2

### Correções conferidas

- Falha 1: `ChartOfAccountsBody.tsx`, `handleUpload` sai se `rereading` e o botão "Carregar plano"
  usa `disabled={!file || busy || rereading}`.
- Falha 2: `ClientDetails.tsx` usa `client?.id === clientId && ...`. A mudança no arquivo continua
  sendo um `import` e uma linha.

Os testes `orq_onda3` não foram alterados: os 35 passam como estavam.

### Comandos e saídas reais

1. `docker compose run --rm --user 1000:1000 dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build'`

       EXIT=0
       Checked 64 files in 823ms. No fixes applied.
       Found 3 warnings.
        ✓ tests/orq_onda3.test.tsx (35 tests)
        Test Files  11 passed (11)
             Tests  175 passed (175)
       ✓ built in 1.19s

2. `docker compose run --rm --user 1000:1000 dev pytest tests/web -q -p no:cacheprovider`

       20 passed in 114.67s (0:01:54)

3. `. .\tools\hx.ps1; hx check-clean` (PowerShell)

       AVISO: verificação de nomes pulada (variável não definida)
       check-clean: 0 achado(s)
       RESULTADO: OK

Continua não conferido o que está na seção 5. A observação da seção 6 já está em `pendencias.md`.
