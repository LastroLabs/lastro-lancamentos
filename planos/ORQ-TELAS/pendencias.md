# ORQ-TELAS: pendências

O que ficou de fora e por quê.

| Data | Onda | Pendência | Motivo |
|---|---|---|---|
| 03/12/2026 | 1 | Editar e excluir cliente; contas bancárias e sócios pelo chefe | Fora de todas as ondas |
| 03/12/2026 | 1 | Atribuição em lote, histórico de atribuições, situação do mês | Fora de todas as ondas; a API não devolve histórico nem situação |
| 03/12/2026 | 1 | Cadastrar e convidar contador | Onda 2 (até lá, "Cadastre um contador" no aviso de troca não tem tela) |
| 03/12/2026 | 1 | Responsável cujo vínculo foi inativado: a lista mostra "Sem responsável", mas o `POST` responde 409 "Este cliente já tem um responsável. Use a reatribuição." | Pendência do back. Hoje o app não inativa ninguém; a tela só mostra o `detail` |
| 03/12/2026 | 1 | Duas pessoas com o mesmo nome ficam iguais nas opções e na coluna | "Pessoas por nome" foi decidido; mostrar o login quando houver homônimo fica para depois |
| 03/12/2026 | 1 | Botão "Tentar de novo" na falha da lista ou das pessoas | A mensagem já diz o que fazer; recarregar ou reabrir o diálogo resolve |
| 03/12/2026 | 1 | Contador em `/chefe` ainda vê o título "Área do chefe" e as abas | Comportamento que já existe; não mudar nesta onda |
| 03/12/2026 | 1 | Abrir pela lista um cliente que não é do chefe leva ao 403 "Atribua este cliente a você para fazer isso." | Comportamento que já existe (P-09) |
| 03/12/2026 | 1 | CNPJ sem máscara na página do cliente | Fora do escopo; a WEB-05 também mexe nesse arquivo |
| 03/12/2026 | 1 | Em 390 px, "Atribuir responsável" quebra em duas linhas no rodapé do diálogo; nome muito longo quebra "(você)" na tabela e "Cliente:" no diálogo. | Aparência permitida pelo `design.md`, sem corte de texto. Rever na onda 4 se houver tempo. |
| 03/12/2026 | 1 | O contador que abre `/chefe` com a carteira vazia lê "Cadastre um cliente para começar." sem ter o botão. | Achado do revisor, não bloqueia. Rever na onda 4. |
| 03/12/2026 | 1 | Depois de 404 ou 409, o diálogo de atribuir mantém o cliente como estava ao abrir: repetir o botão repete o pedido recusado até fechar e reabrir. | Cumpre o plano. |
| 03/12/2026 | 1 | Tab, Esc, foco que volta e leitor de tela não foram conferidos no navegador (o jsdom não tem `showModal`). | Conferir na onda 4. |
| 03/12/2026 | 2 | Editar nome ou usuário, excluir ou inativar contador | Fora de todas as ondas; um usuário digitado errado fica na lista (dá para cancelar o convite) |
| 03/12/2026 | 2 | Recuperar ou trocar senha | Fora de todas as ondas |
| 03/12/2026 | 2 | `POST /invitations/accept` não tem limite de tentativas (o `PublicLinkLimiter` só cobre as rotas `publico`) | Pendência do back. O código de 256 bits segura a adivinhação, mas não há 429 nem freio de volume |
| 03/12/2026 | 2 | `DELETE .../invitation` responde 204 mesmo se a pessoa já criou a senha | Pendência do back. A tela diz que o link não vale mais (verdade) e a lista nova mostra "Ativo"; o acesso da pessoa não é retirado |
| 03/12/2026 | 2 | O código vai no caminho da página; o log do servidor que entregar o front pode gravá-lo | Hospedagem `[definir]` |
| 03/12/2026 | 2 | Botão que copia mensagem pronta (link e usuário) para mandar ao contador; envio por e-mail | Não há texto nem envio definidos |
| 03/12/2026 | 2 | Quantidade de clientes por pessoa e "Reativar" ou "Redefinir senha" do protótipo | A API não oferece |
| 03/12/2026 | 2 | Painel não se atualiza quando o convite vence com a tela aberta | Raro; gerar novo convite resolve |
| 03/12/2026 | 2 | Se o código na URL do convite mudar por navegação interna depois de um 404, a tela continua sem formulário. | Hoje não há como chegar lá: digitar o endereço recarrega a página. |
| 03/12/2026 | 2 | Usar "voltar" do navegador com o cadastro ou o novo convite em andamento perde o link. | Gerar outro resolve. |
| 03/12/2026 | 2 | O aviso de "Senha criada" em `/entrar` reaparece ao recarregar a página (visto por leitura, não testado). | Não bloqueia. |
| 03/12/2026 | 2 | Teclado, contraste medido, leitor de tela, área de transferência real e ponta a ponta com a API real não conferidos. | Sem ferramenta ou tempo; teclado volta na onda 4. |
| 03/12/2026 | 3 | Buscar, filtrar, paginar ou recolher a árvore | Não pedido; rever se o plano grande atrapalhar |
| 03/12/2026 | 3 | Histórico de versões do plano, baixar o arquivo, excluir plano, editar conta | A API não oferece |
| 03/12/2026 | 3 | Remover a conta transitória escolhida | A API não oferece |
| 03/12/2026 | 3 | Contas das regras (imposto, sócios) | Sem rota; hoje é pelo terminal (CLA-01) |
| 03/12/2026 | 3 | Contador esperando o chefe abrir o plano de outro responsável | P-09: só o responsável acessa |
| 03/12/2026 | 3 | Barra de progresso no envio | O botão desabilitado basta para o MVP |
| 03/12/2026 | 3 | O GitHub mostra a WEB-05 (PR #146) como mesclada na `developer`; as refs locais ainda não têm esses commits. Nada dela foi trazido. | Ao juntar esta branch, conferir `microcopy.md`, `web.md`, `ClientDetails.tsx` e `router.tsx`. |
| 03/12/2026 | 4 | Trocar de aba e o redirecionamento depois de criar a senha deixam o foco no `body`. | Sem correção nesta sessão. |
| 03/12/2026 | 4 | Teclado em 390 px, teclado no tema escuro e leitor de tela não conferidos. | Sem tempo ou ferramenta. |
| 03/12/2026 | 3 | Ao saltar pelo histórico de um cliente para outro, o título, as contas bancárias e o link gerado do cliente anterior continuam na tela. | Já era assim antes desta sessão. |
| 03/12/2026 | 3 | O nome do arquivo no multipart não se prova pelo corpo do pedido no ambiente de teste; o teste confere os argumentos de `FormData.append`. | Limite do jsdom. |
| 03/12/2026 | 4 | O foco depois do 422 no convite e o anel de foco do diálogo não foram conferidos no navegador depois da correção. | O jsdom não reproduz a perda de foco; sem tempo para outra passada. |
| 03/12/2026 | 4 | Nenhum teste cobre o texto `emptyOffice` do contador. | A onda 4 não passou pelo revisor. |
| 03/12/2026 | 4 | CNPJ sem máscara na página do cliente (item 3 do `onda-4/plan.md` não atendido). | Evitar conflito com a WEB-05. |
