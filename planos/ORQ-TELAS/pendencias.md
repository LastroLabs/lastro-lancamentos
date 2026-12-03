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
