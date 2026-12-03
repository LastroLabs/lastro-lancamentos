# ORQ-TELAS, onda 1: revisão

Revisor, 03/12/2026. Base `b16fbfc`, branch `feat/orq-telas-do-chefe`, código ainda sem commit.

**Resultado: APROVADA.** Nenhuma volta ao desenvolvedor nem ao designer.

## 1. Testes criados

`web/tests/orq_onda1.test.tsx`: 35 testes, um `describe` por critério do `plan.md`. API falsa com
estado (`createApiClient({ baseUrl, fetch })`), rota aberta por `createAppRouter`. Só dados
sintéticos.

| Critério | Testes | O que provam |
|---|---|---|
| c1 | 3 | Carregando; cabeçalhos, linhas, CNPJ mascarado, "(você)", nomes dos botões, nenhum `GET /accountants`; vazio com um só botão; falha de rede |
| c2 | 4 | `POST` com o corpo como foi escrito, aviso com "Atribuir agora", foco inicial; Esc e foco que volta; "Cancelar", "Fechar" e clique fora, reabrindo vazio; gravando, não fecha nem envia duas vezes |
| c3 | 5 | 422, 409 e 403 no diálogo mantendo os campos; formulário vazio enviado; falha de rede e nova tentativa |
| c4 | 5 | Pessoas só ao abrir, ordem e rótulos, `POST` e foco de volta; "Atribuir agora"; convite vencido e sem convite; resposta que chega depois de fechar é ignorada; lista antiga fica durante o recarregamento |
| c5 | 5 | Dois passos, textos exatos, "Voltar" mantém a escolha, `PUT`; chefe assume; chefe entrega; sem outra pessoa; confirmando, não fecha e envia um `PUT` só |
| c6 | 13 | Contador sem ações; papel desconhecido sem ações; recusas 409, 404 (duas) e 403 no `POST`; 409 no `PUT`; 403 nas pessoas; 401 na lista, no cadastro, nas pessoas, na atribuição e na troca |

Os testes não usam o nome da navegação das abas nem os links das abas (aviso do orquestrador: a
onda 2 vai mudar `tabsLabel` e acrescentar "Equipe").

Não criei `tests/web/test_orq_onda1.py`: o Vitest já roda pelo `pnpm run test`.

## 2. Comandos e saídas

### 2.1 Lint, testes e build

```
docker compose run --rm --user 1000:1000 dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build'
```

Saída 0.

- `pnpm install`: "Lockfile is up to date". Avisos do pnpm: versão nova disponível (12.26.0) e
  pacotes aguardando aprovação (`@tanstack/react-router skills`).
- `biome check .`: "Checked 54 files. No fixes applied. Found 3 warnings." São três
  `noDescendingSpecificity` em `base.css` (`.password-toggle svg`, `.why-list .icon`,
  `.why-list b`), fora do CSS desta onda. A linha de base do diário já tinha 3 avisos.
- `vitest run`: **9 arquivos e 98 testes passaram** (63 que já existiam e 35 novos). O jsdom
  imprime "Not implemented: Window's scrollTo() method" várias vezes; não falha nada.
- `tsc --noEmit && vite build`: "141 modules transformed", "built in 1.39s" (CSS 23,80 kB, JS
  350,22 kB).

### 2.2 `pytest tests/web`

```
docker compose run --rm --user 1000:1000 dev pytest tests/web -q -p no:cacheprovider
```

`20 passed in 128.99s (0:02:08)`, saída 0. Inclui os testes da WEB-01 (textos literais em JSX e
`copy/` igual ao `microcopy.md`), WEB-02 e WEB-04.

### 2.3 `hx check-clean`

PowerShell: `. .\tools\hx.ps1; hx check-clean`

```
AVISO: verificação de nomes pulada (variável não definida)
check-clean: 0 achado(s)
RESULTADO: OK
```

Saída 0. A parte de nomes proibidos **não rodou** (variável não definida nesta máquina). O comando
olha também os arquivos não rastreados.

### 2.4 Não rodado

`hx verify` completo: não rodei. Autorizado pelo usuário para só na onda 4 (`decisoes.md`).

## 3. Conferências por leitura

| Item | Resultado |
|---|---|
| Texto literal em JSX, `aria-label`, `title`, `placeholder` | Nenhum encontrado; o teste da WEB-01 passou |
| `copy/` igual ao `microcopy.md` | Igual no diff e no teste da WEB-01; chaves batem com a seção 7 do `plan.md` |
| Cor solta no CSS novo | Nenhuma: só variáveis de `base.css` e `color-mix` com `transparent` |
| Tipos da API | Todos de `schema.d.ts` (ver observação 1) |
| 401, 403 e 404 | 401 leva a `/entrar` em todas as chamadas; 403 e 404 aparecem com o `detail`; 404 e 409 na atribuição recarregam a lista |
| Corridas, estado que sobrevive, envio duplo | Só a última resposta da lista vale; resposta de pessoas depois de fechar é ignorada; o estado morre com o diálogo; gravando, não há segundo envio. Nenhum defeito achado |
| Dado que pareça real | Só `11222333000100` (dígito verificador inválido) e `00000000000000` (repetido, recusado pelo back) |
| Arquivos fora da permissão | Nenhum: só `web/src/`, `web/tests/orq_onda1.test.tsx`, `docs/design/microcopy.md` e `planos/ORQ-TELAS/`. `Home.tsx`, `package.json`, `src/`, `features/` e testes antigos intocados |

`planos/ORQ-TELAS/onda-2/` não foi lida nem alterada.

## 4. Observações (não bloqueiam, sem devolução)

1. `web/src/format/personName.ts` declara o parâmetro como `{ name: string; username: string }`.
   Não é um tipo de resposta reescrito, mas `Pick<components["schemas"]["ResponsibleResponse"],
   "name" | "username">` ficaria preso ao esquema. Só estilo.
2. O contador que abre `/chefe` com a carteira vazia lê "Cadastre um cliente para começar." sem ter
   o botão. O texto já era mostrado antes; a D15 não trata o caso vazio. Candidato a
   `pendencias.md`.
3. Depois de 404 ou 409, o diálogo continua com o cliente como estava ao abrir: repetir o botão
   repete o pedido recusado até fechar e abrir de novo. Cumpre o `plan.md`.

## 5. O que não foi conferido

- **Navegador:** o designer já conferiu claro, escuro, 1280 e 390 px no Edge headless (diário, 2ª
  passagem). Não repeti. **Ninguém conferiu no navegador Tab, Esc, foco nem leitor de tela.**
- O jsdom não tem `showModal`: o foco preso, o fundo inerte e os eventos `cancel` e `close` nativos
  do `<dialog>` não são provados pelos testes.
- Integração com o back de verdade: só API falsa. Rotas e mensagens não foram exercitadas contra o
  servidor.
- Aparência do CSS: não é coberta por teste.
