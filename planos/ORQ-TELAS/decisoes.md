# ORQ-TELAS: decisões tomadas sem humano

| Data | Onda | Decisão | Motivo |
|---|---|---|---|
| 03/12/2026 | sessão | A linha `Co-Authored-By` dos commits cita `Claude Sonnet 5.5`, e não o `Claude Opus 5.5` escrito na seção 6 dos guardrails. | A sessão roda no Sonnet 5.5; a atribuição precisa dizer o modelo que de fato escreveu. O resto do formato do commit é o dos guardrails. |
| 03/12/2026 | 1 | D1: O cadastro não tem campo de responsável; um cliente por vez | Divergência já decidida; `POST /clients` só recebe nome e CNPJ |
| 03/12/2026 | 1 | D2: Sem coluna "Situação do mês", sem lote e sem toast; sucesso em aviso na página | Divergência já decidida; a API não dá a situação do mês |
| 03/12/2026 | 1 | D3: Rótulo "Nome do cliente" (o protótipo diz "Razão social") | Casa com a mensagem da API "Informe o nome do cliente." |
| 03/12/2026 | 1 | D4: Nenhuma validação no front: o pedido vai como foi escrito e o erro da API aparece no diálogo | Divergência já decidida; as regras de CNPJ ficam num lugar só |
| 03/12/2026 | 1 | D5: O campo CNPJ não usa teclado numérico, máscara nem limite de tamanho | O CNPJ alfanumérico (CAD-01) tem letras |
| 03/12/2026 | 1 | D6: Máscara só na exibição da coluna; fora do padrão de 14 caracteres, mostra como veio | Divergência já decidida |
| 03/12/2026 | 1 | D7: "(você)" compara `username` de `GET /session` com o da pessoa e o do responsável | `GET /session` não devolve o id do membro; o login é único e vem da mesma coluna |
| 03/12/2026 | 1 | D8: "(você)" aparece na opção do diálogo e na coluna "Responsável" | Mesma pessoa, mesmo rótulo nos dois lugares |
| 03/12/2026 | 1 | D9: Pessoas por nome, na ordem da API (chefe primeiro, depois por nome); situação do convite depois do nome ("· convite pendente"); `ativo` sem sufixo | Não reordenar é o mais simples; a API deixa atribuir a quem ainda não criou a senha |
| 03/12/2026 | 1 | D10: Na troca, o responsável atual sai das opções (comparação de ids de membro) | Repetir o atual não muda nada; os dois ids são de membro |
| 03/12/2026 | 1 | D11: O botão principal do diálogo de atribuição fica desabilitado até escolher alguém | Sem isso a API responderia "Responsável não encontrado no seu escritório.", que confunde; não é mensagem de validação |
| 03/12/2026 | 1 | D12: A troca tem dois passos no mesmo diálogo: escolher ("Continuar") e confirmar ("Confirmar a troca"); a primeira atribuição não pede confirmação | Segue o protótipo; só a troca tira acesso de alguém |
| 03/12/2026 | 1 | D13: A confirmação diz: o anterior perde o acesso, o novo passa a ter, nome e CNPJ não mudam; com o chefe como anterior, "deixa de abrir" e continua na lista | É o que a ACE-04 prova (c1, c2, c4, c6, c7). Nada sobre histórico, regras ou revisões, que ela não prova |
| 03/12/2026 | 1 | D14: Ações só aparecem quando `GET /session` diz `manager`; carregando ou falha: sem ações | Conveniência de tela; o servidor continua recusando |
| 03/12/2026 | 1 | D15: Contador que abre `/chefe` não é redirecionado; vê a tabela sem ações | Menor mudança; a API já filtra a carteira |
| 03/12/2026 | 1 | D16: Depois de gravar, e depois de 404 ou 409 na atribuição, a tela pede a lista de novo e mantém a antiga enquanto espera | Uma regra só; a lista não pisca nem fica velha |
| 03/12/2026 | 1 | D17: Diálogo com `<dialog>` nativo e plano B sem `showModal`; fecha com Esc, "Fechar", "Cancelar" e clique fora; fica aberto enquanto grava | DESIGN.md "Diálogo"; sem biblioteca nova |
| 03/12/2026 | 1 | D18: Um só botão "Cadastrar cliente", no topo do cartão da lista, também no estado vazio | Uma ação principal por região; evita dois botões iguais |
| 03/12/2026 | 1 | D19: `portfolioDescription` do chefe passa a "Cadastre os clientes e escolha o responsável por cada um." | O texto antigo manda abrir o cliente, o que dá 403 ao chefe que não é o responsável |
| 03/12/2026 | 1 | D20: Nenhuma biblioteca nova | Tudo se faz com o que já existe |
| 03/12/2026 | 1 | G1: A ação do aviso fica abaixo do texto, no computador e no celular. **Diverge do brief**, que pede lado a lado no computador | DESIGN.md ("ação opcional abaixo") e o MIV dizem abaixo, e o DESIGN.md é a regra. Também é o mais simples |
| 03/12/2026 | 1 | G2: Avisos sem ícone | O `.alert` de hoje não tem ícone e não há conjunto de ícones no front; o texto já diz a situação. Mudar o padrão em todas as telas fica fora da onda |
| 03/12/2026 | 1 | G3: Sem skeleton no carregamento | O brief o dá como opcional; o texto já informa, e skeleton é mais marcação para testar |
| 03/12/2026 | 1 | G4: Estado vazio com ilustração e a frase, sem título nem segundo botão | Um título repetiria a frase e exigiria texto novo; o botão único é a D18 do plano |
| 03/12/2026 | 1 | G5: Foco preso só pelo `showModal` nativo | Sem biblioteca; armadilha manual é código a mais para um caso que o navegador já resolve |
| 03/12/2026 | 1 | G6: Sombra e fundo do diálogo com `color-mix` sobre `--navy` | O DESIGN.md dá a sombra em `rgba`; `color-mix` mantém "só variáveis" com resultado quase igual |
| 03/12/2026 | 1 | G7: No passo 2 mantém "Cliente: {nome}" acima do bloco de atenção | Confirmar uma troca sem ver de qual cliente é um risco; não é texto novo |
| 03/12/2026 | 1 | G8: No passo 2 o foco vai ao bloco de confirmação, não ao botão | Evita confirmar com um Enter repetido e faz o bloco ser lido |
| 03/12/2026 | 1 | G9: Cartões do celular com borda e "Campo: valor" na mesma linha | DESIGN.md "Tabela" e o protótipo |
| 03/12/2026 | 1 | G10: Corte em `max-width: 760px` | É o que `base.css` já usa; um segundo corte quase igual só confundiria |
| 03/12/2026 | 1 | G11: Sem animação de abertura do diálogo | Não é exigida e não ajuda a decidir |
| 03/12/2026 | 1 e 2 | A pedido do usuário, o planejamento da onda N+1 roda em paralelo com o revisor da onda N, antes do commit da anterior (a seção 5 dos guardrails pedia o commit primeiro). Em paralelo, só documentos em `planos/ORQ-TELAS/onda-N+1/`; o código da onda seguinte continua esperando o commit. | O verify demora e o tempo é curto. Só documentos não afetam o que o revisor testa nem o commit da onda. |
| 03/12/2026 | 1 a 4 | Autorizado pelo usuário: nas ondas 1 a 3, a verificação é lint, testes do front, build, `pytest tests/web` e `hx check-clean`. O `hx verify` completo roda só no fechamento (onda 4). Muda a seção 6 dos guardrails. | O `hx verify` demora e o tempo é curto; o back não muda nestas ondas. Risco: uma falha que só o `hx verify` pega aparece mais tarde. |
| 03/12/2026 | 1 | "(você)" vale para qualquer pessoa conectada, não só para o chefe (o contador que abre `/chefe` vê "Contador Teste A (você)"). | É o que o `tech-spec.md` seção 4 pede; a regra de comparar o `username` é a mesma para os dois papéis. |
| 03/12/2026 | 2 | O planejador da onda 2 começa já na passagem de estilo da onda 1, um passo antes do combinado com o usuário. | Só escreve documentos; poupa tempo, que foi o motivo do pedido. |
| 03/12/2026 | 2 | D1: A aba é a rota `/chefe/equipe`, com o mesmo `h1` "Área do chefe" | É o exemplo dos guardrails; as três abas ficam na mesma área |
| 03/12/2026 | 2 | D2: `tabsLabel` passa a "Áreas do escritório" | "Listas de clientes" deixa de descrever a navegação |
| 03/12/2026 | 2 | D3: O link do convite aparece num painel da página, não num diálogo | Diálogo fecha com Esc ou clique fora, e o link se perderia |
| 03/12/2026 | 2 | D4: O painel fica até "Ocultar link", outro convite, o cancelamento do dele ou a saída da aba; abrir um diálogo não o apaga | Evita perder o link sem querer |
| 03/12/2026 | 2 | D5: O código só vive no estado do componente; nada em storage, log ou estado do histórico | É segredo |
| 03/12/2026 | 2 | D6: O painel mostra o usuário de entrada | O aceite exige o usuário igual; errar dá a mesma recusa do convite morto |
| 03/12/2026 | 2 | D7: Validade com data e hora de Brasília | O convite vale 48 h por padrão; só a data engana |
| 03/12/2026 | 2 | D8: "Copiar" usa `navigator.clipboard` dentro de `try`; sem ele, mostra `copyFailed` e o campo fica selecionável | Mesmo padrão do link do mês; vale para jsdom e http fora de `localhost` |
| 03/12/2026 | 2 | D9: "Gerar novo convite" não pede confirmação; o painel avisa que o link anterior morreu | Os guardrails só pedem confirmação no cancelamento; o link novo aparece na hora |
| 03/12/2026 | 2 | D10: "Gerar novo convite" para toda pessoa não ativa; "Cancelar convite" só para convite pendente | Convite vencido já não vale; cancelar não muda nada de útil |
| 03/12/2026 | 2 | D11: Os botões da confirmação são "Manter convite" e "Sim, cancelar o convite" | "Cancelar" ao lado de "Cancelar convite" confunde |
| 03/12/2026 | 2 | D12: Enquanto um convite é gerado, os botões de convite e "Cadastrar contador" ficam desabilitados | Dois pedidos juntos poderiam mostrar um link já revogado |
| 03/12/2026 | 2 | D13: Nenhuma validação no front no cadastro; a tela não passa o usuário para minúsculas | O back faz as duas coisas; mesma regra da onda 1 |
| 03/12/2026 | 2 | D14: A tela do convite pede "Repita a senha" e compara no front | Está no protótipo; não há recuperação de senha nem novo convite para quem já criou a senha, então um erro de digitação trancaria a pessoa |
| 03/12/2026 | 2 | D15: O tamanho mínimo da senha só é conferido pelo back | Regra num lugar só |
| 03/12/2026 | 2 | D16: Sem botão de mostrar senha na tela do convite | "Repita a senha" já cobre o erro de digitação |
| 03/12/2026 | 2 | D17: O 404 esconde o formulário e acrescenta a dica de abrir o link de novo, mais "Ir para a entrada" | O 404 também sai com usuário errado, sem gastar o convite; sem a dica a pessoa pediria outro à toa |
| 03/12/2026 | 2 | D18: Sucesso do aceite: ir a `/entrar` com `replace`, mensagem da API no estado `aviso`, mostrada como `status` verde | Mostra e leva, num passo; o `motivo` de hoje é vermelho (erro); o código sai do histórico |
| 03/12/2026 | 2 | D19: Botão "Cadastrar contador" só com `GET /session` dizendo `manager`; contador na rota vê o 403 da API, sem redirecionar | Mesma regra da onda 1 (D14 e D15) |
| 03/12/2026 | 2 | D20: O aviso "Cadastre um contador antes de trocar o responsável." não muda | A aba "Equipe" é o caminho; mexer no diálogo da onda 1 não é preciso |
| 03/12/2026 | 2 | D21: Nenhuma biblioteca nova | Tudo se faz com o que já existe |
| 03/12/2026 | 2 | G1: O painel é um cartão com borda `--bds`, sem borda azul, faixa lateral ou sombra | DESIGN.md: azul é ação ou seleção; sem faixa; sombra só no que flutua. O foco e o aviso já chamam atenção |
| 03/12/2026 | 2 | G2: "Copie o link agora" usa atenção (`.warn`, `--peb` e `--pe`) | É urgente sem ser erro; o azul-petróleo de informação passaria batido |
| 03/12/2026 | 2 | G3: Campo com fundo `--surf2`, "Copiar" ao lado (abaixo até 760 px) e seleção de tudo ao focar ou tocar | Mostra que é só leitura e facilita a cópia manual |
| 03/12/2026 | 2 | G4: Ações da linha empilham até 980 px | Dois botões lado a lado esmagariam as colunas que quebram |
| 03/12/2026 | 2 | G5: "Cancelar convite" e a confirmação em `.button-danger`; "Manter convite" discreto | DESIGN.md: perigo para invalidar |
| 03/12/2026 | 2 | G6: "Só o chefe": a frase abaixo da tabela, sem ilustração nem segundo botão | Há uma linha na tabela, então não é tela vazia; o botão do cartão é o próximo passo |
| 03/12/2026 | 2 | G7: Destino do foco da seção 9, inclusive nos casos que o `plan.md` não cita | Evita o foco cair no `body` |
| 03/12/2026 | 2 | G8: Tela do convite sem "Voltar ao início" | O brief não pede; quem chega tem uma tarefa só |
| 03/12/2026 | 2 | G9: "Ir para a entrada" é um link com aparência de botão secundário | Alvo de 40 px no celular sem classe nova; continua link |
| 03/12/2026 | 2 | G10: Entre as abas, 16 px até 760 px | Com 24 px a terceira aba quebra mais cedo |
| 03/12/2026 | 2 | G11: Sem ícone, skeleton ou toast | Mesmo padrão da onda 1 (G2 e G3) |
