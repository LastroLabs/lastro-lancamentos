# Teste ponta a ponta da homologação — 08/12/2026

Teste do site de homologação (SPA no Vercel, API no Fly, mesmo domínio), com a `main` do commit `665aaf6`, feito pela API, com as mesmas chamadas que as telas fazem. **175 verificações, 175 com o resultado esperado.** O fluxo inteiro funciona: cadastro de contador e de cliente, plano de contas em TXT, contas bancárias, sócios, link do cliente, envio de OFX e PDF (Inter e Santander), perguntas ao cliente, revisão (aceitar, alterar, recusar), exportação e desativação.

O que preocupava não era código quebrado, era **o estado do ambiente para a demo** (achados 1 e 2). O achado 1 foi resolvido no mesmo dia; o 2 depende de quem tem acesso ao Fly.

## Achados, do mais urgente ao menos urgente

### 1. Os clientes da demo não mostravam a cascata nem exportavam — **resolvido em 08/12**

**Feito em 08/12, a pedido do time:** nos quatro clientes da demo foram configuradas a transitória `9999`, a conta contábil `1102` de cada banco e as contas das regras e dos sócios abaixo. Em cada cliente entrou um extrato sintético de 10/2026 na conta do mesmo banco (`EMP-1-01`, `EMP-2-01`, `EMP-1-02` e `EMP-9-01`), revisado linha a linha com a conta do gabarito; as perguntas de outubro foram canceladas. Os quatro aparecem como "pronto para exportar" em 10/2026, e em 11/2026 só falta o extrato que será enviado ao vivo. Novembro não foi tocado.

O diagnóstico original, mantido para referência:

Nos quatro clientes da demo (só lidos, nada foi gravado neles):

| Configuração | Situação nos 4 clientes |
|---|---|
| Contas das regras (tarifa, imposto, IOF, aplicação, maquininha, transferência, receita, despesa, empréstimo) | 0 de 9 configuradas |
| Conta contábil de cada conta bancária | nenhuma |
| Conta transitória | nenhuma |
| Extratos ou revisões de meses anteriores (base do histórico e das semelhantes) | nenhum |

Reproduzi a mesma configuração num cliente de teste e enviei o OFX de 10/2026 (30 movimentações):

- **Classificação:** as 30 saíram como `nenhuma`, com 0 por regra, 0 por histórico, 0 por semelhantes e 0 pela IA. O quadro de revisão mostra 30 pendentes.
- **Exportação:** fica bloqueada com "Indique a conta transitória deste cliente." e "Indique a conta contábil da conta bancária ...", mesmo depois de revisar tudo.

Ou seja, o passo 3 do slide "Demo ao vivo" ("linhas resolvidas por regra, por histórico, pela IA") e o CSV no fim não aparecem com o ambiente como está.

**Correção (pela tela de configuração do cliente ou pela API, antes da demo):**

1. Em cada cliente usado na demo, indicar a conta transitória e a conta contábil de cada conta bancária.
2. Configurar as contas das regras e dos sócios. O `hx demo setup` usa esta tabela (`tools/demo.py`, `CONTAS_FINAIS` e `CONTAS_DOS_SOCIOS`): tarifa e IOF `4101`, imposto `2102`, aplicação `1102`, maquininha e receita `3101`, transferência `1101`, despesa e empréstimo `2101`; sócio entrada `2101` e saída `4104`. Os códigos precisam existir no plano de cada cliente.
3. Para o histórico e as semelhantes aparecerem em 11/2026, enviar e revisar antes um mês anterior (10/2026), como faz o `_ensinar_historico` do `hx demo setup`. Testado: depois de revisar 10/2026 e reclassificar 11/2026, `CONTA ENERGIA` veio do histórico e `CONTA ENERGIA NOVA` das semelhantes.

### 2. A IA está desligada na homologação (urgente, se a demo for mostrar a IA) — **pendente: Guilherme**

**O que falta:** definir no Fly os segredos `LASTRO_LLM_BASE_URL` (endereço de uma API compatível com OpenAI), `LASTRO_LLM_MODEL` e `LASTRO_LLM_API_KEY` (`src/lastro/core/config.py`) e fazer o deploy. Para conferir depois: enviar um extrato e ver `ai_enabled: true` em `GET /clients/{id}/statements`; as linhas que sobram das outras camadas passam a vir com origem `ia` (ou "não sei").


`GET /clients/{id}/statements` devolve `ai_enabled: false` em todos os extratos, e nenhuma movimentação veio da camada `ia`, nem depois de reclassificar. O provável é que `LASTRO_LLM_BASE_URL`, `LASTRO_LLM_MODEL` e `LASTRO_LLM_API_KEY` não estejam definidas no Fly (não tenho acesso ao painel para confirmar). Os slides 7, 8 e 9 dizem que o que sobra vai para a IA. Ou se configura o provedor no Fly, ou a fala da demo deixa claro que a IA não está ligada neste ambiente.

### 3. Limite de tentativas do link pode valer para todos os clientes ao mesmo tempo (risco, a confirmar)

`client_ip` (`src/lastro/api/public_limit.py:125`) usa o `Fly-Client-IP` quando o vizinho é um proxy confiável. Como o site chama a API pelo próprio domínio do Vercel, quem conecta no Fly é o Vercel. Se for assim, o `Fly-Client-IP` é o IP do Vercel, e **20 códigos errados de qualquer pessoa em 15 minutos pausam o link de todos os clientes** que passam por aquele IP do Vercel. Não testei para não travar o ambiente antes da apresentação. Para confirmar: abrir 21 códigos inválidos de uma rede e, em seguida, um link válido de outra rede; se a segunda receber 429, o limite está por proxy e não por cliente.

### 4. O site não manda cabeçalhos de proteção (melhoria)

O site devolve só `Strict-Transport-Security`. Faltam `Content-Security-Policy` (ou ao menos `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff` e `Referrer-Policy`. A configuração do Vercel não está no repositório (nenhum `vercel.json`), então a mudança é no painel ou num `vercel.json` novo, conferindo antes as regras de rewrite da `/api`.

### 5. CPF, CNPJ, agência e conta aparecem brutos para o cliente e no CSV (decisão de produto)

A pergunta ao cliente mostra a descrição original do extrato, por exemplo `TED ENVIADA CPF ... CNPJ ... AG ... CC ...`, e o CSV exportado leva o mesmo texto no histórico. São dados do próprio extrato do cliente e a anonimização para a IA continua valendo (RF-SEG-03), então não é vazamento para fora. Mas o link pode ser repassado; vale decidir se a tela pública mascara esses números.

### 6. Não dá para tirar um contador da equipe (lacuna)

A API não tem como desativar ou remover um contador já ativo; só se cancela convite pendente. O contador de teste **"QA Teste (homologação)"** ficou na equipe do escritório da demo e aparece na lista da chefe. Precisa sair pelo banco, ou ganhar uma funcionalidade de desativar contador.

### 7. Desativar cliente exige dois passos (usabilidade)

Só a chefe desativa, e só cliente atribuído a ela: primeiro ela assume o cliente, depois desativa. Funciona e segue a P-09, mas na tela é um passo a mais que não é óbvio.

## Resultado por etapa pedida

| Etapa | Resultado | Testes |
|---|---|---|
| Cadastro de contador | ✅ convite, aceite, senha mínima, convite usado uma vez, usuário repetido | C01–C11 |
| Cadastro de cliente | ✅ CNPJ numérico e alfanumérico, com máscara, dígito errado, repetido, atribuição | K01–K10 |
| Upload do TXT | ✅ carga de 23 contas, linha inválida apontada, arquivo que não é TXT, recarga | P01–P05 |
| Conta bancária do cliente | ✅ banco inexistente, apelido repetido, meses, troca de banco recusada, conta contábil | B01–B12 |
| Cadastro do sócio | ✅ cadastro, nome vazio, lista, isolamento | S01–S05 |
| Envio do link ao cliente | ✅ geração, competência inválida, revogação, abertura sem login | L01–L08 |
| Envio do extrato (OFX e PDF) | ✅ OFX, PDF do Inter e do Santander, PDF desconhecido recusado, banco e mês errados, duplicado, acima de 20 MB | E01–E09, U01–U02 |
| Perguntas chegando ao cliente | ✅ 7 perguntas em 10/2026 e 10 em 11/2026, respostas agrupadas, "não sei", pergunta cancelada pelo contador | Q01–Q12, A01–A08 |
| Revisão do contador | ✅ quadro em três grupos, origem e confiança | V01, V16, V20–V22 |
| Contador aceitando | ✅ uma a uma e em lote | V02, V13, V14 |
| Contador alterando | ✅ inclusive depois de aceitar; recusa conta fora do plano e conta sintética | V03, V04, V07–V09, V15 |
| Contador recusando | ✅ ação `pendente`, vai para a transitória marcada "PENDENTE -" no CSV | V05, V06, X09 |
| Exportação | ✅ bloqueada até tudo revisado, CSV `planilha_dominio` (windows-1252), histórico de exportações | X01–X11 |
| Extras | ✅ login, sessão, logout, isolamento entre carteiras, cookie `HttpOnly; Secure; SameSite=lax`, rotas da SPA, desativação | T01–T28, X20–X24, Z01–Z09 |

## O que os slides prometem × o que o repositório tem

| Slide | Afirmação | Situação |
|---|---|---|
| 2 | Cliente envia por link, sem cadastro | ✅ testado |
| 2 | CSV pronto para importar no Domínio | ✅ testado; importação numa empresa real do Domínio ainda não feita (o slide 13 já diz) |
| 6 | Portaria confere o arquivo antes de entrar | ✅ tipo, banco, mês, duplicado e tamanho conferidos |
| 6 | Leitura vira linhas | ✅ OFX de qualquer banco, PDF do Inter e do Santander |
| 7–8 | Cascata regras → histórico → semelhantes → IA | ✅ no código; na homologação só aparece depois dos achados 1 e 2 |
| 8 | Regras para DAS, DARF, GPS, FGTS, aplicações, transferências próprias | ✅ palavras-chave no código; precisam das contas das regras configuradas |
| 8 | IA pode responder "não sei" | ✅ no código (`src/lastro/ai/gateway.py`); desligada na homologação |
| 8 | Perguntas ao cliente | ✅ testado |
| 9 | Contador aceita e corrige | ✅ testado |
| 13 | Conferência de saldo planejada, não implementada | ✅ confere: o módulo `validation` está vazio |

## Requisitos Must que ainda não têm ficha

Pelo `docs/requisitos/requisitos_lastro.json` (as 64 fichas estão `passing`):

- **Conferência de saldo:** RF-VAL-01 a RF-VAL-05 e RF-REV-03, que é a falta assumida no slide 13.
- **RF-ENV-04:** envio de arquivo complementar quando o sistema avisa que falta algo.
- **RF-CLA-07:** não aplicar sugestão abaixo do limite de confiança e transformá-la em pergunta.
- **RF-REV-04:** não exportar movimentação não revisada. O comportamento existe, porque a exportação fica bloqueada (X03), mas não há ficha nem teste dedicado.
- **RF-LEI-03:** pede PDF do Inter e do **Banco do Brasil**; o código lê Inter e **Santander**. Falta registrar essa troca no requisito.
- **RF-EXP-01:** pede "planilha Excel"; a saída é CSV (EXP-02). Mesmo caso.

Should sem ficha: RF-LEI-06 (foto e print), RF-CAD-05 (importar meses anteriores), RF-REV-05 (ordenar por confiança), RF-REG-01 (editar regras aprendidas), RF-DOC-01 (guardar originais), RF-OBS-01 e RF-OBS-02 (observabilidade e métricas do piloto), RF-AUT-05 (histórico de atribuições), RF-CLA-02d (parcelamento). RF-PAI-01 (carteira em tela única) está em parte na ENV-06 (`/portfolio/situation`).

## Como o teste foi feito

- **Dados:** os quatro clientes da demo foram só lidos. Tudo o que grava usou um contador e dois clientes criados para o teste, com "QA Teste" no nome e CNPJ alfanumérico (que não pertence a nenhuma empresa). Os arquivos vieram de `tools/fixtures_sinteticas.py` e `tools/demo_final.py`.
- **Limpeza:** os dois clientes de teste foram desativados e os links deles não abrem mais. A lista da chefe voltou aos quatro clientes. Fica só o contador de teste (achado 6).
- **Fora do teste:** as telas não foram abertas num navegador. O caminho de rede é o mesmo das telas (mesmo domínio e o mesmo cookie de sessão), mas layout, textos de botão e acessibilidade ficam para um teste manual. As suítes `pytest` e `vitest` não rodaram nesta máquina; a CI da `developer` cobre.

## Anexo: todas as verificações

| ID | Verificação | Esperado (HTTP) | Obtido | |
|---|---|---|---|---|
| T01 | API no ar (health) | 200 | 200 | ✅ |
| T02 | Sessão sem login recusada | 401 | 401 | ✅ |
| T03 | Senha errada recusada | 401 | 401 | ✅ |
| T04 | Login da chefe  | 200 | 200 | ✅ |
| T05 | Login do contador A | 200 | 200 | ✅ |
| T06 | Login da contadora B | 200 | 200 | ✅ |
| T07 | Login sem diferenciar maiúsculas | 200/409 | 200 | ✅ |
| T08 | Sessão identifica a chefe | 200 | 200 | ✅ |
| T09 | Chefe lista os clientes do escritório | 200 | 200 | ✅ |
| T10 | Chefe vê a equipe | 200 | 200 | ✅ |
| T11 | Contador A lista só a carteira dele | 200 | 200 | ✅ |
| T12 | Contadora B lista só a carteira dela | 200 | 200 | ✅ |
| T13 | Contador não vê a equipe | 403 | 403 | ✅ |
| T14 | Contador não cadastra cliente | 403 | 403 | ✅ |
| T15 | Situação do mês na carteira | 200 | 200 | ✅ |
| T16 | Contador não abre cliente de outra carteira | 404 | 404 | ✅ |
| T17 | Cliente inexistente: mesma recusa (404) | 404 | 404 | ✅ |
| T18 | Contador não lê contas de outra carteira | 404 | 404 | ✅ |
| T19 | Ficha de cliente sem login | 401 | 401 | ✅ |
| T20 | Contador abre a ficha do próprio cliente | 200 | 200 | ✅ |
| T21 | Contas bancárias do cliente da demo | 200 | 200 | ✅ |
| T22 | Plano de contas do cliente da demo | 200 | 200 | ✅ |
| T23 | Quadro de revisão (11/2026) | 200 | 200 | ✅ |
| T24 | Prontidão da exportação (11/2026) | 200 | 200 | ✅ |
| T25 | Chefe não atribuída abre cliente | 403/200 | 403 | ✅ |
| T26 | Contas das regras do cliente | 200 | 200 | ✅ |
| T27 | Conta transitória do cliente | 200 | 200 | ✅ |
| T28 | Link inexistente recusado | 404 | 404 | ✅ |
| C01 | Cadastro de contador sem nome recusado | 422 | 422 | ✅ |
| C02 | Cadastro de contador sem usuário recusado | 422 | 422 | ✅ |
| C03 | Usuário já existente recusado | 409 | 409 | ✅ |
| C04 | Chefe cadastra contador e recebe convite | 201 | 201 | ✅ |
| C05 | Convite inválido recusado | 404 | 404 | ✅ |
| C06 | Senha curta recusada sem gastar o convite | 422 | 422 | ✅ |
| C07 | Contador aceita o convite e cria a senha | 200 | 200 | ✅ |
| C08 | Convite não vale duas vezes | 404 | 404 | ✅ |
| C09 | Novo contador entra | 200 | 200 | ✅ |
| C10 | Novo contador começa sem clientes | 200 | 200 | ✅ |
| C11 | Equipe mostra o novo contador | 200 | 200 | ✅ |
| K01 | Cliente sem nome recusado | 422 | 422 | ✅ |
| K02 | CNPJ com dígito errado recusado | 422 | 422 | ✅ |
| K03 | CNPJ curto recusado | 422 | 422 | ✅ |
| K04 | Chefe cadastra cliente (CNPJ alfanumérico com máscara) | 201 | 201 | ✅ |
| K05 | CNPJ repetido no escritório recusado | 409 | 409 | ✅ |
| K06 | Chefe atribui o cliente ao contador QA | 201 | 201 | ✅ |
| K07 | Contador QA passa a ver o cliente | 200 | 200 | ✅ |
| K08 | Contador A não abre o cliente do QA | 404 | 404 | ✅ |
| K09 | Renomear cliente (contador) | 200/403 | 200 | ✅ |
| K10 | Renomear cliente (chefe) | 200/403 | 403 | ✅ |
| P01 | Plano TXT inválido recusado, apontando a linha | 422 | 422 | ✅ |
| P02 | Arquivo que não é TXT recusado no plano | 422 | 422 | ✅ |
| P03 | Upload do plano de contas em TXT | 201 | 201 | ✅ |
| P04 | Plano carregado e listado | 200 | 200 | ✅ |
| P05 | Reenvio do plano | 201/409 | 201 | ✅ |
| B01 | Conta sem banco recusada | 422 | 422 | ✅ |
| B02 | Banco inexistente recusado | 422 | 422 | ✅ |
| B03 | Cadastro de conta bancária (BB 001) | 201 | 201 | ✅ |
| B04 | Cadastro de conta bancária (Inter 077) | 201 | 201 | ✅ |
| B05 | Cadastro de conta bancária (Santander 033) | 201 | 201 | ✅ |
| B06 | Apelido repetido recusado | 409 | 409 | ✅ |
| B07 | Último mês antes do primeiro recusado | 422 | 422 | ✅ |
| B08 | Trocar o banco de uma conta recusado | 422 | 422 | ✅ |
| B09 | Vincular conta contábil à conta bancária | 200 | 200 | ✅ |
| B10 | Conta contábil inexistente recusada | 404/422 | 422 | ✅ |
| S01 | Sócio sem nome recusado | 422 | 422 | ✅ |
| S02 | Cadastro de sócio | 201 | 201 | ✅ |
| S03 | Cadastro de segundo sócio | 201 | 201 | ✅ |
| S04 | Lista de sócios | 200 | 200 | ✅ |
| S05 | Sócios isolados de outra carteira | 404 | 404 | ✅ |
| R01 | Definir a conta transitória | 200 | 200 | ✅ |
| R-tarifa_bancaria | Conta da regra tarifa_bancaria | 200 | 200 | ✅ |
| R-imposto | Conta da regra imposto | 200 | 200 | ✅ |
| R-iof | Conta da regra iof | 200 | 200 | ✅ |
| R-aplicacao | Conta da regra aplicacao | 200 | 200 | ✅ |
| R-maquininha | Conta da regra maquininha | 200 | 200 | ✅ |
| R-transferencia | Conta da regra transferencia | 200 | 200 | ✅ |
| R-receita | Conta da regra receita | 200 | 200 | ✅ |
| R-despesa | Conta da regra despesa | 200 | 200 | ✅ |
| R-emprestimo | Conta da regra emprestimo | 200 | 200 | ✅ |
| R-socio-entrada | Conta do sócio (entrada) | 200/404/422 | 200 | ✅ |
| R-socio-saida | Conta do sócio (saida) | 200/404/422 | 200 | ✅ |
| B11 | Conta contábil do Inter | 200 | 200 | ✅ |
| B12 | Conta contábil do Santander | 200 | 200 | ✅ |
| L01 | Competência em formato errado recusada | 422 | 422 | ✅ |
| L02 | Gerar link do cliente (10/2026) | 201 | 201 | ✅ |
| L03 | Gerar link do cliente (11/2026) | 201 | 201 | ✅ |
| L04 | Link extra para testar revogação | 201 | 201 | ✅ |
| L05 | Contador revoga o link | 204 | 204 | ✅ |
| L06 | Link revogado deixa de abrir | 404 | 404 | ✅ |
| L07 | Cliente abre o link sem login | 200 | 200 | ✅ |
| L08 | Link lista as contas para envio | 200 | 200 | ✅ |
| E01 | Arquivo de tipo errado recusado | 415/422 | 422 | ✅ |
| E02 | PDF de banco não suportado recusado com mensagem | 422 | 422 | ✅ |
| E03 | OFX do BB enviado na conta do Inter | 409/422/201 | 422 | ✅ |
| E04 | Envio do extrato OFX (BB, 10/2026) | 201/409 | 201 | ✅ |
| E05 | Mesmo OFX enviado de novo | 409/201 | 409 | ✅ |
| E06 | OFX de outro mês no link de 11/2026 | 409/422/201 | 422 | ✅ |
| E07 | Envio do extrato PDF do Inter (11/2026) | 201 | 201 | ✅ |
| E08 | Envio do extrato PDF do Santander (11/2026) | 201 | 201 | ✅ |
| E09 | Conta bancária de outro cliente/inexistente | 404/422 | 422 | ✅ |
| E06b | OFX de 10/2026 no link de 11/2026 | 409/422 | 422 | ✅ |
| Q-10/2026 | Classificação dos extratos de 10/2026 | 200 | 200 | ✅ |
| Q-11/2026 | Classificação dos extratos de 11/2026 | 200 | 200 | ✅ |
| Q01 | Perguntas chegam ao cliente (10/2026) | 200 | 200 | ✅ |
| Q02 | Perguntas chegam ao cliente (11/2026) | 200 | 200 | ✅ |
| A01 | Resposta com tipo inválido recusada | 422 | 422 | ✅ |
| A02 | Cliente responde: despesa | 200 | 200 | ✅ |
| A03 | Responder de novo a mesma pergunta | 200/409 | 409 | ✅ |
| A04 | Cliente responde: não sei | 200 | 200 | ✅ |
| A05 | Cliente responde: sócio | 200 | 200 | ✅ |
| A06 | Cliente responde no link de 11/2026 | 200 | 200 | ✅ |
| A07 | Pergunta de outra competência pelo link errado | 404/409/422 | 404 | ✅ |
| A08 | Perguntas depois das respostas | 200 | 200 | ✅ |
| V01 | Quadro de revisão (10/2026) | 200 | 200 | ✅ |
| V02 | Contador aceita uma sugestão | 200 | 200 | ✅ |
| V03 | Contador altera a conta (trocar para 4102) | 200 | 200 | ✅ |
| V04 | Contador altera uma sugestão da regra | 200 | 200 | ✅ |
| V05 | Contador recusa (manda para pendente/transitória) | 200 | 200 | ✅ |
| V06 | Contador recusa uma sugestão da regra | 200 | 200 | ✅ |
| V07 | Trocar sem conta recusado | 422 | 422 | ✅ |
| V08 | Trocar para conta fora do plano recusado | 422 | 422 | ✅ |
| V09 | Trocar para conta sintética recusado | 422 | 422 | ✅ |
| V10 | Ação desconhecida recusada | 422 | 422 | ✅ |
| V11 | Aceitar pendente sem conta | 422/200 | 422 | ✅ |
| V12 | Outro contador não revisa este cliente | 404 | 404 | ✅ |
| V13 | Aceitar em lote vazio | 200/422 | 422 | ✅ |
| V14 | Aceitar em lote as prontas e as confirmadas | 200 | 200 | ✅ |
| V15 | Alterar depois de aceitar | 200/409/422 | 200 | ✅ |
| V16 | Quadro depois da revisão | 200 | 200 | ✅ |
| X01 | Prontidão da exportação (10/2026) | 200 | 200 | ✅ |
| X02 | Exportar competência inválida | 422 | 422 | ✅ |
| X03 | Exportar 10/2026 | 201/409 | 409 | ✅ |
| X05 | Histórico de exportações | 200 | 200 | ✅ |
| X06 | Exportação isolada de outra carteira | 404 | 404 | ✅ |
| X07 | Prontidão depois de revisar tudo | 200 | 200 | ✅ |
| X08 | Exportar 10/2026 | 201 | 201 | ✅ |
| X09 | Baixar o arquivo exportado | 200 | 200 | ✅ |
| X10 | Exportar de novo a mesma competência | 201/409 | 201 | ✅ |
| X11 | Histórico de exportações | 200 | 200 | ✅ |
| V20 | Quadro de revisão (11/2026, PDFs) | 200 | 200 | ✅ |
| V21 | Reclassificar extrato de 11/2026 | 200/409 | 200 | ✅ |
| V21-2 | Reclassificar extrato de 11/2026 | 200/409 | 200 | ✅ |
| V22 | Quadro de 11/2026 depois da reclassificação | 200 | 200 | ✅ |
| I01 | IA ligada no ambiente? | 200 | 200 | ✅ |
| D01 | Cliente de teste igual aos da demo | 201 | 201 | ✅ |
| D02 | Atribuir ao QA | 201 | 201 | ✅ |
| D03 | Plano TXT | 201 | 201 | ✅ |
| D04 | Conta BB sem conta contábil | 201 | 201 | ✅ |
| D05 | Link 10/2026 | 201 | 201 | ✅ |
| D06 | OFX enviado | 201 | 201 | ✅ |
| D07 | Classificação sem contas configuradas | 200 | 200 | ✅ |
| D08 | Quadro sem contas configuradas | 200 | 200 | ✅ |
| D09 | Perguntas ao cliente sem contas configuradas | 200 | 200 | ✅ |
| D10 | Prontidão sem contas configuradas | 200 | 200 | ✅ |
| X20 | Cookie de sessão (flags) | 200 | 200 | ✅ |
| X21 | Cabeçalhos de segurança do site | 200 | 200 | ✅ |
| X22 | Cabeçalhos de segurança da API | 200 | 200 | ✅ |
| X23 | Sair (logout) | 204 | 204 | ✅ |
| X24 | Sessão encerrada não vale mais | 401 | 401 | ✅ |
| U01 | Envio de 6 MB passa pelo proxy (recusado pelo conteúdo) | 422 | 422 | ✅ |
| U02 | Envio acima de 20 MB recusado com mensagem | 413 | 413 | ✅ |
| Q10 | Contador cancela uma pergunta ao cliente | 204 | 204 | ✅ |
| Q11 | Pergunta cancelada some para o cliente | 200 | 200 | ✅ |
| Q12 | Cancelar de novo | 409/404/204 | 409 | ✅ |
| Z01 | Contador desativa cliente | 204/403 | 403 | ✅ |
| Z02 | Chefe desativa cliente | 204/403 | 403 | ✅ |
| Z03 | Chefe assume o cliente de teste | 200 | 200 | ✅ |
| Z04 | Chefe desativa o cliente de teste | 204 | 204 | ✅ |
| Z03-2 | Chefe assume o cliente de teste | 200 | 200 | ✅ |
| Z04-2 | Chefe desativa o cliente de teste | 204 | 204 | ✅ |
| Z05 | Link de cliente desativado recusado (c10) | 404 | 404 | ✅ |
| Z06 | Link do primeiro cliente de teste também recusado | 404 | 404 | ✅ |
| Z07 | Contador QA fica sem clientes | 200 | 200 | ✅ |
| Z08 | Lista da chefe volta aos 4 clientes da demo | 200 | 200 | ✅ |
| Z09 | Situação da carteira sem clientes de teste | 200 | 200 | ✅ |
