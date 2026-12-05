# ORQ-TELAS, onda 2: revisão

Revisor, 03/12/2026. Base `984d030`, branch `feat/orq-telas-do-chefe`, código ainda sem commit.

**Resultado: APROVADA.** Nenhuma volta ao desenvolvedor nem ao designer. Nenhuma falha, nem de
estilo. As observações da seção 4 não bloqueiam.

## 1. Testes criados

`web/tests/orq_onda2.test.tsx`: 42 testes, um `describe` por critério do `plan.md`. API falsa com
estado (`createApiClient({ baseUrl, fetch })`), rota aberta por `createAppRouter`. Só dados
sintéticos.

| Critério | Testes | O que provam |
|---|---|---|
| c1 | 4 | Aba a partir de `/chefe`, carregando, `aria-current`, cabeçalhos; linhas, situação por extenso e botões de cada pessoa; só o chefe; falha de rede |
| c2 | 8 | Corpo exato do `POST`, painel completo, foco, validade 14:30, código fora de storage, histórico e `console`; "Copiar"; sem área de transferência; painel único e retorno de cópia zerado; "Ocultar link"; sair da aba; abrir diálogo mantém o painel (D4); gravando, um `POST` só e não fecha |
| c3 | 7 | 409, 422 (duas) e 403 no diálogo mantendo os campos; usuário enviado como digitado; falha de rede; Esc, foco que volta e reabertura limpa |
| c4 | 10 | Novo convite sem corpo e sem diálogo; botões desabilitados enquanto gera (D12); recusas 409 e 404 com recarga e foco de volta; textos da confirmação, "Manter convite" e Esc sem `DELETE`; 204, aviso, painel da própria pessoa some e o de outra fica; recusas 404 e 403; um `DELETE` só |
| c5 | 7 | Nenhum pedido ao abrir; senhas diferentes; 422; sucesso com corpo exato, `/entrar`, aviso, código fora do histórico e senha fora de storage; 404 sem formulário; rede; um `POST` só |
| c6 | 6 | Contador com 403; contador sem ações mesmo que a lista venha; 401 na lista, no cadastro, no novo convite e no cancelamento |

Não criei `tests/web/test_orq_onda2.py`.

## 2. Comandos e saídas

### 2.1 Lint, testes e build

```
docker compose run --rm --user 1000:1000 dev sh -c 'cd web && pnpm install --frozen-lockfile && pnpm run lint && pnpm run test && pnpm run build'
```

Saída 0.

- `pnpm install`: "Lockfile is up to date".
- `biome check .`: "Checked 59 files in 563ms. No fixes applied. Found 3 warnings." São os mesmos
  três `noDescendingSpecificity` da onda 1 (`.password-toggle svg`, `.why-list .icon`,
  `.why-list b`), fora do CSS desta onda.
- `vitest run`: **10 arquivos e 140 testes passaram** (98 da onda 1 e anteriores e 42 novos).
- `tsc --noEmit && vite build`: "145 modules transformed", "built in 1.35s" (CSS 24,97 kB, JS
  364,85 kB).

### 2.2 `pytest tests/web`

```
docker compose run --rm --user 1000:1000 dev pytest tests/web -q -p no:cacheprovider
```

`20 passed in 133.72s (0:02:13)`, saída 0. Inclui textos literais em JSX e `copy/` igual ao
`microcopy.md` (WEB-01), WEB-02 e WEB-04.

### 2.3 `hx check-clean`

PowerShell: `. .\tools\hx.ps1; hx check-clean`

```
AVISO: verificação de nomes pulada (variável não definida)
check-clean: 0 achado(s)
RESULTADO: OK
```

Saída 0. A parte de nomes proibidos **não rodou** (variável não definida nesta máquina).

### 2.4 Sonda temporária

Um arquivo `web/tests/orq_zz_probe.test.tsx` foi criado, rodado junto com os testes novos
(`vitest run tests/orq_onda2 tests/orq_zz_probe`, 43 passaram) e apagado. Ele trocou o código do
convite por navegação interna depois de um 404 e imprimiu:

```
PROBE path=/convite/codigo-dois alert=convite morto form=false
```

## 3. Conferências por leitura

| Item | Resultado |
|---|---|
| Texto literal em JSX, `aria-label`, `title`, `placeholder` | Nenhum; só os separadores `": "` e espaço em templates |
| `copy/` igual ao `microcopy.md` e à seção 6 do `plan.md` | Igual, inclusive a troca de `tabsLabel` |
| Cor solta no CSS novo | Nenhuma: só variáveis de `base.css` |
| Tipos da API | Todos de `schema.d.ts`; textos por `Record` de papel e situação |
| 401, 403, 404, 409, 422 e 204 | Tratados como na `tech-spec.md` |
| Código do convite | Só no estado de `Team`; `key` do painel é um contador, não o código; sem storage, log, `data-*` ou estado do histórico |
| Senha | Só no estado de `Invitation`; limpa no 404; some ao sair da tela |
| Envio duplo e corridas | `busy` nos diálogos e no convite; `issuing` bloqueia os botões de convite; `latestLoad` descarta carga antiga |
| Diálogo fechado | O estado do cadastro e do cancelamento morre com o componente |
| Arquivos fora do permitido | Nenhum. `src/`, `migrations/`, `tools/`, `features/`, testes antigos, `Home.tsx`, `package.json` e lockfile sem mudança |
| Dados que pareçam reais | Nenhum no diff nem nos testes |

## 4. Observações (não são falhas)

1. **Estado da tela do convite sobrevive à troca de código na URL por navegação interna** (sonda
   da seção 2.4): depois de um 404, `/convite/outro` continua sem formulário; o que foi digitado
   também ficaria. Hoje o usuário não chega lá: não há link nem `navigate` de um convite para
   outro, e digitar o endereço recarrega a página. Se um dia houver esse caminho, zerar o estado
   quando `code` mudar (sem usar o código como `key`, como pede a `tech-spec.md`).
2. Se o chefe usar o "voltar" do navegador com o cadastro ou o novo convite em andamento, o link
   da resposta se perde (nada é gravado). Basta gerar outro.
3. Com o painel de uma pessoa aberto, se "Gerar novo convite" dela responder 409 "Este contador
   já criou a senha.", o painel continua mostrando o link antigo. É o que a D4 do `plan.md` diz.
4. O aviso de `/entrar` vem do estado do histórico; por leitura, recarregar a página o mostra de
   novo. Não foi testado.

## 5. Não conferido

- `hx verify` completo: não rodado (autorizado só na onda 4).
- Navegador: não repeti. O designer conferiu claro, escuro, 1280 e 390 px no Edge headless, sem
  teclado, contraste medido nem leitor de tela; isso continua sem conferência. Os testes em jsdom
  cobrem só parte do foco e do Esc (não cobrem Tab, foco preso nem `showModal` real).
- Área de transferência real do navegador (só a falsa).
- Ponta a ponta contra a API real: os testes usam API falsa.
- Verificação de nomes proibidos do `check-clean`.
