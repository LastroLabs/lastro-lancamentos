# Plano — WEB-02 · Telas do contador

**Branch:** `feat/WEB-02-telas-do-contador` · **Responsável:** RaissaOliveira19 · **Data:** 02/12/2026

## Escopo e fontes

A ficha `features/WEB-02.json` define c1–c9. O contrato da API vem do OpenAPI gerado na `developer`; o fluxo detalhado vem de `docs/contexto/WEB-02.md`. O `Pacote_Design.zip` fornecido pela responsável orienta a identidade visual. Seu HTML é protótipo: dados, login por e-mail, cadastro próprio, `localStorage` e telas fora da WEB-02 não viram comportamento da aplicação. O pedido da responsável nesta conversa autoriza a implementação da WEB-02 com essa base visual.

## Decisões de implementação

1. **Identidade visual.** Criar tokens CSS reutilizáveis em `web/src/styles/`, com paleta claro/noturno, bordas, espaçamento, tipografia e foco do pacote. Extrair as cinco fontes WOFF2 embutidas no HTML para `web/public/fonts/`; sem requisição externa. Adotar o logotipo geométrico do manual como SVG local. Aplicar a aparência às telas e componentes da WEB-02; não copiar o protótipo integral nem ampliar o fluxo de produto.
2. **Autenticação e carteira.** O formulário usa `username` e `password`, como a API. Após `POST /session`, navegar por `role`; `GET /clients` fornece a carteira, sem inventar situações que a API não envia. `DELETE /session` encerra a sessão. Erro 401 de sessão vencida mostra o `detail` na entrada; falha de rede mantém a tela e mostra uma mensagem clara. `manager` e `accountant` preservam seus títulos da WEB-01.
3. **Cliente e link.** `GET /clients/{id}` e `GET /bank-accounts` mostram somente dados autorizados. Para o link, a competência inicia no mês anterior, é validada no front, e `POST /links` usa o tipo gerado. O código só aparece após a criação e não é persistido no navegador. A URL usa a origem atual. `DELETE /links/{link_id}` invalida e remove a URL da tela. 403/422 e falha de rede passam por um único tradutor de problemas.
4. **Componentes compartilhados.** `UploadForm`, `UploadResult`, `ReviewBoard`, `AccountPicker` e `SourceBadge` recebem props e não chamam rede. Os tipos públicos seguem `docs/contexto/WEB-02.md` e o quadro descrito em `docs/contexto/REV-01.md`, para WEB-04/WEB-05. Formatação de dinheiro usa somente centavos inteiros; datas de validade usam `America/Sao_Paulo`.
5. **Textos e acessibilidade.** Texto visível e nomes acessíveis vêm de `web/src/copy/*.json` e são espelhados em `docs/design/microcopy.md`. Campos com rótulos, foco visível, mensagens com `role=alert/status`, botões de pelo menos 40 px e layout que empilha abaixo de 760 px. O tema não armazena dados de clientes.

## Prova antes do código

Escrever os nove testes Python com os nomes da ficha e testes de componentes em `web/tests/` antes de alterar `web/src/`. Commit separado só de testes. Os testes usam API falsa e dados sintéticos; cobrem requisições, navegação, estados de erro, recusa de competência sem POST, clipboard, componentes sem rede e formatação. Conferir que falham contra a implementação atual. Depois, implementar sem editar `tests/`.

## Verificação

Rodar os nove comandos da ficha, testes WEB-01, `pnpm run lint`, `pnpm run test`, `pnpm run build`, `hx verify`, `hx feature verify WEB-02`, `hx check-clean` e `git diff --check`. Inspecionar visualmente entrada, carteira, cliente/link e componentes em desktop e 390 px, em claro e noturno. Registrar resultados reais em `progress/WEB-02.md` antes do PR.

**Ajustes após a prova inicial.** A responsável pediu que a implementação fosse concluída e mostrada antes do PR. Dois testes c2 escritos antes do código consultavam o DOM antes de o RouterProvider montar a rota; passaram a aguardar o campo. O verificador legado de microcopy da WEB-01 confundia sintaxe TypeScript com texto da tela: a leitura por regex foi substituída pela AST de TSX, com um caso positivo de autocontrole. Esses ajustes de prova ficam explícitos no diff e na descrição do PR; não mudam os resultados esperados dos critérios.

## Limites

WEB-04 liga o envio à API; WEB-05 liga a revisão à API. A WEB-02 entrega os componentes visuais dessas telas com dados de exemplo, conforme c5. Não introduzir biblioteca nova nem alterar contrato do backend.

## Adendos (acrescentados na revisão do PR; nada acima foi alterado)

1. **Motivo de sessão vencida fora da URL.** O 401 leva à entrada com o texto no estado do histórico do roteador (`navigate({ to: "/entrar", state: { motivo } })`), não em `?motivo=`. Assim, um link externo `/entrar?motivo=...` não exibe mensagem forjada. O tipo do estado fica em `web/src/router-state.d.ts`. O comportamento visível do c3 não muda.
2. **Dependência `@types/node` (regra 12).** Adicionada em `web/package.json` (devDependency) para tipar `node:fs`/`node:path` nos scripts e testes de `web/`. Licença MIT; só tipos, não entra no bundle. Alternativa descartada: declarar tipos à mão (mais frágil). Motivo da escolha: já é o padrão do ecossistema TypeScript. A frase "Não introduzir biblioteca nova" em Limites vale para código de runtime.
3. **Fontes em `web/public/fonts/`.** Archivo (700/800) e Public Sans (500/600/700) vieram do `Pacote_Design`. Licença esperada: SIL Open Font License 1.1, **a confirmar pela responsável** antes do MVP; a licença não está registrada no pacote.
4. **Revisão do PR, 03/12 (pedido na revisão; testes em `web/tests/web02_manager_clients.test.tsx`, escritos e vistos falhar antes do código).**
   - **Voltar à carteira:** volta à lista de onde o cliente foi aberto (estado `voltar` do histórico, aceito só `/chefe` ou `/contador`). Aberto pelo endereço, segue o papel de `GET /session`: chefe → `/chefe`, contador → `/contador`.
   - **Seus clientes do chefe:** abas "Clientes do escritório" (`/chefe`) e "Seus clientes" (`/contador`). Em `/contador`, se a sessão é de chefe, a lista mostra só os clientes cujo responsável é ele (`responsible.username` = usuário da sessão), porque a API dá ao chefe todos os clientes. O contador não vê as abas e continua com a lista da API. Sem mudança no back-end. **Amplia a ficha**: nenhum critério c1–c9 cobre as abas.
   - **Linha do quadro de revisão:** data `AAAA-MM-DD` reescrita como `DD/MM/AAAA` por texto, sem `Date`, para o fuso não mudar o dia; situação (`state`) com ponto e texto (A revisar, Aceita, Trocada, Pendente), conforme `docs/contexto/WEB-02.md`.
   - A página inicial não foi alterada.

## Aprovação (só um humano marca)

- [x] Plano aprovado por: João em 02/12
