# Microcopy do Lastro

Todos os textos de tela. A fonte no código é `web/src/copy/*.json` (`manager`, `accountant`, `client`, `general` e `chart`); este arquivo lista os mesmos
textos, exatamente iguais, para a leitura da equipe (RF-AVI-02: o que aconteceu + o que fazer,
em português simples).

## Chefe

| Chave | Texto |
|---|---|
| `title` | Área do chefe |
| `portfolio` | Clientes do escritório |
| `portfolioDescription` | Cadastre os clientes e escolha o responsável por cada um. |
| `emptyPortfolio` | Nenhum cliente cadastrado ainda. Cadastre um cliente para começar. |
| `emptyOffice` | Nenhum cliente cadastrado ainda. |
| `tabsLabel` | Áreas do escritório |
| `officeTab` | Clientes do escritório |
| `ownTab` | Seus clientes |
| `ownEmpty` | Nenhum cliente atribuído a você ainda. Os clientes que você atribuir a si mesmo aparecem aqui. |
| `loadingClients` | Carregando os clientes… |
| `columnClient` | Cliente |
| `columnCnpj` | CNPJ |
| `columnResponsible` | Responsável |
| `columnAction` | Ação |
| `noResponsible` | Sem responsável |
| `you` | (você) |
| `newClient` | Cadastrar cliente |
| `clientName` | Nome do cliente |
| `cnpjHint` | Com ou sem pontuação. |
| `saveClient` | Salvar cliente |
| `createdNotice` | Cliente cadastrado. Ele ainda não tem responsável. |
| `assignNow` | Atribuir agora |
| `assign` | Atribuir |
| `changeResponsible` | Trocar responsável |
| `assignTitle` | Atribuir responsável |
| `assignHint` | O responsável é quem abre o cliente e gera o link do mês. |
| `currentResponsible` | Responsável atual |
| `newResponsible` | Novo responsável |
| `choosePerson` | Escolha uma pessoa |
| `loadingPeople` | Carregando as pessoas do escritório… |
| `noOtherPerson` | Não há outra pessoa para escolher. Cadastre um contador antes de trocar o responsável. |
| `invitePending` | convite pendente |
| `inviteExpired` | convite vencido |
| `noInvite` | sem convite |
| `continueChange` | Continuar |
| `confirmIntro` | Confira antes de confirmar. |
| `losesAccess` | perde o acesso a este cliente na hora, mesmo que já esteja no sistema. |
| `youLoseAccess` | Você deixa de abrir este cliente na hora. Ele continua na lista do escritório. |
| `gainsAccess` | passa a ter acesso a este cliente na hora. |
| `youGainAccess` | Você passa a ter acesso a este cliente na hora. |
| `dataUnchanged` | O nome e o CNPJ do cliente não mudam. |
| `confirmChange` | Confirmar a troca |
| `backStep` | Voltar |
| `assignedNotice` | Responsável atribuído. |
| `changedNotice` | Responsável trocado. |
| `teamTab` | Equipe |
| `teamDescription` | Convide os contadores e veja quem já criou a senha. |
| `team` | Equipe do escritório |
| `loadingTeam` | Carregando a equipe… |
| `noAccountants` | Nenhum contador ainda. Cadastre um contador para dividir os clientes. |
| `columnName` | Nome |
| `columnUsername` | Usuário |
| `columnRole` | Papel |
| `columnStatus` | Situação |
| `roleManager` | Chefe |
| `roleAccountant` | Contador |
| `statusActive` | Ativo |
| `statusPending` | Convite pendente |
| `statusExpired` | Convite vencido |
| `statusNoInvite` | Sem convite |
| `newAccountant` | Cadastrar contador |
| `accountantName` | Nome do contador |
| `accountantUsername` | Usuário de entrada |
| `accountantUsernameHint` | É com ele que a pessoa entra. Fica em letras minúsculas. |
| `saveAccountant` | Salvar e gerar convite |
| `renewInvite` | Gerar novo convite |
| `cancelInvite` | Cancelar convite |
| `inviteFor` | Convite de |
| `inviteOnce` | Copie o link agora. Ele não aparece de novo. |
| `inviteSend` | Mande para a pessoa o link e o usuário de entrada. |
| `inviteReplaced` | Um link anterior desta pessoa não vale mais. |
| `inviteLink` | Link do convite |
| `atTime` | às |
| `hideInvite` | Ocultar link |
| `cancelInviteEffect` | O link enviado para esta pessoa deixa de valer. |
| `cancelInviteNext` | Para convidar de novo, gere um novo convite. |
| `keepInvite` | Manter convite |
| `confirmCancelInvite` | Sim, cancelar o convite |
| `inviteCancelled` | Convite cancelado. O link não vale mais. |

## Contador

| Chave | Texto |
|---|---|
| `title` | Área do contador |
| `portfolio` | Sua carteira |
| `portfolioDescription` | Abra um cliente para ver as contas e preparar o link do mês. |
| `emptyPortfolio` | Nenhum cliente na sua carteira. Peça ao chefe do escritório para atribuir um cliente a você. |
| `clientDetails` | Cliente |
| `backToPortfolio` | Voltar à carteira |
| `bankAccounts` | Contas bancárias |
| `emptyBankAccounts` | Este cliente ainda não tem contas bancárias cadastradas. |
| `linkPanel` | Link do mês |
| `period` | Competência do link |
| `periodPlaceholder` | MM/AAAA |
| `generateLink` | Gerar link do mês |
| `invalidPeriod` | Escolha um mês válido. |
| `expiresAt` | Vale até |
| `copyLink` | Copiar |
| `linkCopied` | Link copiado. |
| `invalidateLink` | Invalidar |
| `linkInvalidated` | Link invalidado. Gere outro quando precisar. |
| `reviewBoard` | Revisão do mês |
| `ready` | Prontas |
| `clientConfirmed` | Confirmadas pelo cliente |
| `pending` | Pendentes |
| `reviewed` | Revisadas |
| `of` | de |
| `acceptSelected` | Aceitar selecionadas |
| `selectTransaction` | Selecionar movimentação |
| `changeAccount` | Trocar conta |
| `leavePending` | Deixar pendente |
| `ledgerAccount` | Conta contábil |
| `chooseLedgerAccount` | Escolha uma conta analítica |
| `sourceRule` | Regra |
| `sourceHistory` | Histórico |
| `sourceSimilar` | Parecida |
| `sourceClient` | Cliente |
| `sourceAi` | IA |
| `sourceNone` | Sem sugestão |
| `confidenceHigh` | alta |
| `confidenceMedium` | média |
| `confidenceLow` | baixa |
| `stateToReview` | A revisar |
| `stateAccepted` | Aceita |
| `stateChanged` | Trocada |
| `statePending` | Pendente |
| `clientSaid` | O cliente disse: |
| `questionSentToClient` | Pergunta enviada ao cliente |
| `cancelQuestion` | Cancelar pergunta |
| `reviewMonth` | Revisar o mês |
| `backToClient` | Voltar ao cliente |
| `loadingReview` | Abrindo a revisão do mês… |
| `noStatements` | Ainda não há extrato para este mês. |
| `transactions` | movimentações |
| `bankClosingBalance` | saldo final segundo o banco |
| `notReported` | não informado |
| `aiEnabled` | IA ligada |
| `aiDisabled` | IA desligada |
| `aiNotReported` | IA não informada |
| `classificationWaiting` | Classificação em andamento |
| `classificationComplete` | Classificação concluída |
| `classificationFailed` | Classificação não concluída |
| `classifyAgain` | Classificar de novo |
| `classificationDone` | Classificação refeita: {ia} pela IA, {none} sem sugestão. |
| `filterBySource` | Filtrar por origem |
| `allSources` | Todas as origens |
| `selectVisible` | Selecionar visíveis |
| `clearSelection` | Limpar seleção |
| `acceptOne` | Aceitar |
| `confirmChange` | Confirmar troca |
| `cancel` | Cancelar |
| `clientsCount` | clientes |
| `searchClient` | Buscar cliente |
| `searchPlaceholder` | Nome ou parte do nome |
| `noSearchResult` | Nenhum cliente com esse nome. |
| `linkAddress` | Link de envio |
| `invalidateHint` | Quem abrir um link invalidado não vê nenhum dado. |
| `colDate` | Data |
| `colDescription` | Descrição |
| `colValue` | Valor (R$) |
| `colAccount` | Conta |
| `columnClient` | Cliente |
| `columnSituation` | Situação de {period} |
| `situationUnavailable` | — |

### Plano de contas

Painel da página do cliente (`copy/chart.json`).

| Chave | Texto |
|---|---|
| `title` | Plano de contas |
| `show` | Mostrar plano de contas |
| `hide` | Ocultar plano de contas |
| `loading` | Carregando o plano de contas… |
| `empty` | Este cliente ainda não tem plano de contas. Carregue o arquivo .txt para começar. |
| `fileLabel` | Arquivo do plano de contas (.txt) |
| `fileHint` | Envie o plano de contas exportado do programa contábil. |
| `replaceHint` | Um novo arquivo substitui o plano atual. Confira a conta transitória depois de carregar. |
| `upload` | Carregar plano |
| `loaded` | Plano de contas carregado. |
| `previousCount` | Contas antes: |
| `currentCount` | Contas agora: |
| `skippedLines` | Linhas deixadas de fora |
| `warnings` | Avisos |
| `total` | Contas no plano: |
| `tableName` | Contas do plano |
| `classification` | Classificação |
| `account` | Conta |
| `kind` | Tipo |
| `reducedCode` | Código reduzido |
| `group` | Grupo |
| `analytic` | Analítica |
| `noReducedCode` | Sem código |
| `transitoryTitle` | Conta transitória |
| `transitoryHint` | As movimentações sem conta definida saem nesta conta. |
| `transitoryCurrent` | Conta atual: |
| `transitoryNone` | Nenhuma conta transitória escolhida. |
| `transitorySave` | Salvar conta transitória |
| `transitorySaved` | Conta transitória salva. |

### Cadastro do cliente (CAD-10)

Cabeçalho, sócios e contas da página do cliente (`copy/accountant.json`).

| Chave | Texto |
|---|---|
| `clientName` | Nome do cliente |
| `editName` | Editar nome |
| `saveName` | Salvar nome |
| `nameSaved` | Nome salvo. |
| `deactivate` | Inativar cliente |
| `deactivateAsk` | Inativar este cliente? |
| `deactivateEffect` | Ele sai da carteira e o link do mês deixa de valer. Os dados ficam guardados. |
| `deactivateConfirm` | Inativar |
| `deactivateKeep` | Manter cliente |
| `partners` | Sócios |
| `partnersEmptyTitle` | Nenhum sócio cadastrado |
| `partnersEmpty` | Sem os nomes, os Pix para os sócios viram perguntas ao cliente. Adicione o primeiro sócio. |
| `partnerName` | Nome do sócio |
| `partnerHint` | Nomes cortados no extrato também são reconhecidos. |
| `addPartner` | Adicionar sócio |
| `partnerAdded` | Sócio adicionado. |
| `addAccount` | Adicionar conta |
| `openAddAccount` | Adicionar conta bancária |
| `openAddPartner` | Adicionar sócio |
| `savePartner` | Salvar sócio |
| `accountBank` | Código do banco |
| `accountBankHint` | São 3 números. Ex.: 077. |
| `accountNickname` | Apelido da conta |
| `accountFirstMonth` | Primeiro mês de uso |
| `accountLastMonth` | Último mês de uso |
| `accountMonthHint` | Formato AAAA-MM, por exemplo 2026-09. |
| `editAccount` | Editar |
| `saveAccount` | Salvar conta |
| `accountAdded` | Conta adicionada. |
| `accountSaved` | Conta salva. |

### Contas das regras e dos sócios (CAD-09)

Seção da página do cliente, recolhida, com uma linha por tipo de regra e por direção do sócio (`copy/accountant.json`). `{code}` e `{tipo}` são trocados na tela.

| Chave | Texto |
|---|---|
| `ruleAccountsTitle` | Contas das regras e dos sócios |
| `ruleAccountsShow` | Mostrar contas |
| `ruleAccountsHide` | Ocultar contas |
| `ruleAccountsColType` | Tipo |
| `ruleAccountsColCurrent` | Conta indicada |
| `ruleAccountsColChoose` | Nova conta |
| `ruleAccountsNotSet` | Não indicada |
| `ruleAccountsLeftChart` | Não indicada (a conta {code} saiu do plano) |
| `ruleAccountsSelectLabel` | Conta para {tipo} |
| `ruleAccountsSave` | Salvar |
| `ruleAccountsSaved` | Conta salva. Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão. |
| `ruleAccountsNoChart` | Este cliente ainda não tem plano de contas. Carregue o plano para indicar as contas das regras. |
| `ruleKindBankFee` | Tarifas bancárias |
| `ruleKindTax` | Impostos (DARF, DAS, GPS, FGTS) |
| `ruleKindIof` | IOF |
| `ruleKindInvestment` | Aplicações e resgates |
| `ruleKindCardMachine` | Vendas na maquininha de cartão |
| `ruleKindOwnTransfer` | Transferências entre contas da empresa |
| `ruleKindIncome` | Vendas e recebimentos de clientes |
| `ruleKindExpense` | Despesas gerais (resposta do cliente) |
| `ruleKindLoan` | Empréstimos e financiamentos |
| `ruleKindPartnerInflow` | Entrada de dinheiro do sócio |
| `ruleKindPartnerOutflow` | Retirada do sócio |

## Cliente

| Chave | Texto |
|---|---|
| `title` | Envio do extrato |
| `loading` | Abrindo o link… |
| `statementOf` | Extrato de |
| `linkValidUntil` | Este link vale até |
| `noAccounts` | Ainda não há conta bancária cadastrada para este envio. Peça ao seu contador para cadastrar a conta. |
| `invalidLink` | Este link não vale mais. Peça um novo ao seu contador. |
| `fileHint` | Envie o extrato em OFX ou o PDF do extrato mensal do banco. |
| `welcomeTitle` | Envie o extrato de {month} |
| `welcomeLead` | Seu contador precisa dele para fechar o mês. |
| `stepSend` | Você envia o extrato |
| `stepCheck` | A gente confere |
| `stepAnswer` | Você responde umas perguntas |
| `start` | Começar |
| `privacy` | Só o seu contador vê o arquivo. |
| `statementMonth` | Extrato de {month} de {year} |
| `progress` | Passo {n} de 3 · {name} |
| `progressSend` | Enviar |
| `progressCheck` | Conferir |
| `progressAnswer` | Responder |
| `pickTitle` | Escolha o arquivo do extrato |
| `readyTitle` | Tudo certo para enviar? |
| `fileTypes` | PDF ou OFX. Pode ser mais de um. |
| `fileInputLabel` | Arquivo do extrato (PDF ou OFX) |
| `addAnotherFile` | Escolher mais um arquivo |
| `sendOne` | Enviar 1 arquivo |
| `sendMany` | Enviar {n} arquivos |
| `checkingTitle` | Conferindo o seu extrato… |
| `checkingHint` | Leva só um instante. Pode deixar esta tela aberta. |
| `receivedTitle` | Extrato recebido |
| `receivedText` | Seu contador já recebeu o arquivo. Se precisar de alguma informação, ele pede por aqui mesmo. |
| `answerQuestions` | Responder as perguntas |
| `answerLead` | Faltam algumas perguntas rápidas sobre o extrato. Basta um toque em cada. |
| `finish` | Concluir |
| `doneTitle` | Tudo certo por aqui |
| `doneText` | Você já pode fechar esta página. Obrigado! |

## Geral

| Chave | Texto |
|---|---|
| `brand` | Lastro |
| `signIn` | Entrar |
| `signOut` | Sair |
| `cancel` | Cancelar |
| `close` | Fechar |
| `username` | Usuário |
| `password` | Senha |
| `signInDescription` | Chefe e contadores entram por aqui. O cliente final não precisa de login. |
| `signInPromise` | Do extrato do cliente à conta sugerida, revisada por você. |
| `backToSite` | Voltar ao início |
| `showPassword` | Mostrar senha |
| `hidePassword` | Ocultar senha |
| `accessHelp` | Ainda não tem acesso? Peça um convite ao chefe do escritório. |
| `invitation` | Criar sua senha |
| `notFound` | Página não encontrada. Confira o endereço ou volte ao início. |
| `goToSignIn` | Ir para a entrada |
| `healthUp` | Sistema no ar. |
| `healthDown` | O sistema está fora do ar. Tente de novo em alguns minutos. |
| `healthChecking` | Verificando o sistema… |
| `networkError` | Não foi possível falar com o Lastro. Confira sua conexão e tente de novo. |
| `noClientAccess` | Você não tem acesso a este cliente. |
| `notAssigned` | Atribua este cliente a você para fazer isso. |
| `darkTheme` | Usar tema escuro |
| `lightTheme` | Usar tema claro |
| `bankAccount` | Conta bancária |
| `chooseAccountOption` | Escolha uma conta |
| `ofxFile` | Arquivo OFX |
| `sendStatement` | Enviar extrato |
| `chooseBankAccount` | Escolha a conta bancária. |
| `chooseOfxFile` | Escolha o arquivo OFX do extrato. |
| `sendAnotherStatement` | Enviar outro extrato |
| `copyFailed` | Não foi possível copiar o link. Selecione o endereço e copie manualmente. |
| `navLabel` | Seções da página |
| `navStart` | Início |
| `navHow` | Como funciona |
| `navWhy` | Por que o Lastro |
| `navBegin` | Começar |
| `homeTitle` | Do extrato do cliente à classificação, |
| `homeTitleHighlight` | revisada por você. |
| `homeLead` | O Lastro pede o extrato OFX por link, confere o arquivo e sugere a conta das movimentações. Você revisa. Em breve: perguntas ao cliente, leitura de PDF, conferência de saldo e planilha para o Domínio. |
| `homeCta` | Entrar no Lastro |
| `sheetLabel` | Exemplo ilustrativo: extrato de outubro sendo classificado |
| `sheetTitle` | Extrato · outubro de 2026 |
| `sheetBalance` | Conferência de saldo: em breve |
| `sheetClientAnswered` | Pergunta ao cliente: em breve |
| `sheetFile` | Planilha para o Domínio |
| `sheetFileNote` | Em breve |
| `problemTitle` | O extrato de cada cliente pequeno |
| `problemTitleHighlight` | consome horas todo mês. |
| `problemText` | O tempo vai em cobrar o envio, converter PDF, ajustar o OFX de cada instituição, jogar o que ninguém sabe na conta transitória e reclassificar quando o cliente responde. |
| `stepsTitle` | Quatro passos, do pedido à revisão. |
| `stepsSub` | Do pedido do extrato à conta aceita por você, sem planilha solta no meio do caminho. |
| `step1Title` | Peça o extrato |
| `step1Text` | Um link por cliente e mês, com validade e sem login para o cliente. |
| `step2Title` | O Lastro recebe e confere o arquivo |
| `step2Text` | OFX de qualquer origem. Formato, tamanho, instituição, mês e repetição são conferidos antes de gravar. |
| `step3Title` | O Lastro sugere as contas |
| `step3Text` | Primeiro por regra e pelo histórico do cliente, depois pela IA, só com texto anonimizado. Sem segurança, a linha fica pendente. |
| `step4Title` | Você revisa |
| `step4Text` | Cada linha mostra a conta sugerida, a origem e a confiança. Você aceita, troca ou deixa pendente. |
| `whyTitle` | Por que não um chat de IA? |
| `whySub` | Muitos escritórios já usam IA genérica. Ela ajuda, mas não guarda o histórico de cada cliente nem controla quem vê o quê. |
| `why1Title` | Só contas do plano do cliente |
| `why1Text` | A sugestão é sempre uma conta do plano daquele cliente, ou nenhuma. A IA não inventa conta. |
| `why2Title` | Histórico de cada cliente |
| `why2Text` | Seus aceites e correções viram histórico daquele cliente, mês a mês. |
| `why3Title` | Coleta direto com o cliente |
| `why3Text` | O cliente envia o extrato pelo link, no celular, sem planilha solta no WhatsApp. |
| `why4Title` | Login por contador |
| `why4Text` | Cada pessoa tem a sua carteira. O chefe acompanha e reatribui. |
| `pilotTitle` | Comece pelo seu escritório. |
| `pilotText` | Entre, abra a sua carteira e peça o primeiro extrato pelo link. |
| `footerRights` | © 2026 Lastro |
| `tagSales` | Receita de vendas |
| `tagFees` | Tarifas bancárias |
| `tagCard` | Recebimento de cartão |
| `tagEnergy` | Energia elétrica |
| `tagTaxes` | Impostos e contribuições |
| `routeDone` | Revisão concluída |
| `invitationIntro` | Use o convite que o chefe do escritório mandou para você. |
| `invitationUsernameHint` | Use o usuário que o chefe do escritório passou a você. |
| `passwordHint` | Pelo menos 8 caracteres. |
| `repeatPassword` | Repita a senha |
| `passwordMismatch` | As duas senhas não são iguais. Digite de novo. |
| `createPassword` | Criar senha |
| `invitationRetry` | Se você digitou o usuário errado, abra o link do convite de novo. |
| `roleManager` | Chefe |
| `roleAccountant` | Contador |
| `loading` | Carregando… |
| `madeWith` | Feito com |
| `chooseFile` | Escolher arquivo |
| `removeFile` | Remover arquivo |
| `chooseAnotherFile` | Escolher outro arquivo |
| `fileSize` | {n} KB |

## Perguntas

| Chave | Texto |
|---|---|
| `title` | Perguntas |
| `loading` | Buscando perguntas… |
| `classifying` | Classificando seu extrato. As perguntas aparecerão aqui em instantes. |
| `answered` | Respondido. Obrigado! |
| `empty` | Nenhuma pergunta por enquanto. Obrigado! |

## Exportação

| Chave | Texto |
|---|---|
| `title` | Exportação |
| `backToReview` | Voltar à revisão |
| `goToExport` | Exportar o mês |
| `openReview` | Abrir revisão |
| `openClient` | Abrir cliente |
| `missingTitle` | O que falta para exportar |
| `bankAccountsTitle` | Contas bancárias no lançamento |
| `currentCode` | Conta contábil atual: |
| `bankLedgerLabel` | Conta contábil de {bank} |
| `save` | Salvar |
| `change` | Alterar conta |
| `bankSaved` | Conta do banco salva. Confira se o mês está pronto para exportar. |
| `generate` | Gerar planilha do mês |
| `generated` | Planilha gerada. Confira o resumo e baixe o arquivo. |
| `latestTitle` | Planilha gerada agora |
| `historyTitle` | Exportações anteriores |
| `noHistory` | Nenhuma exportação anterior para este mês. |
| `lines` | lançamentos |
| `transitoryLines` | na transitória |
| `inflow` | Entradas |
| `outflow` | Saídas |
| `download` | Baixar |
