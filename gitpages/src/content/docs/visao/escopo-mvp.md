---
title: Escopo do MVP
description: O que entra, o que fica fora e o que ainda depende de decisão.
---

O MVP são os **56 requisitos Must** da v0.2. Should entra se houver contorno manual e tempo. Could, só se sobrar tempo. Won't fica fora desta versão. A lista completa está em [Requisitos v0.2](/lastro-lancamentos/visao/requisitos/).

:::note[Situação em 02/12/2026]
- **Implementado:** dos 56 Must, 9 têm todas as fichas `passing`, 9 têm parte, 14 só têm fichas não iniciadas e 24 ainda não têm ficha. A lista por requisito está em [Status da implementação](/lastro-lancamentos/status/implementacao/#requisitos-must). Os blocos de Conferência, Perguntas, Aprendizado e Exportação ainda **não têm código** (`src/lastro/validation/`, `questions/` e `export/` só têm o `__init__.py`).
- **Recorte das demos de 03/12 e 07/12** (`docs/decisoes/DECISIONS.md` §16): sem conferência de saldo na demo (D-G, aprovada: o saldo do arquivo é só informação e a conferência volta como VAL-01); o cliente envia pelo link, sem login (D-B); as contas das regras automáticas ficam em `conta_regra_cliente` (D-E). As propostas D7 e D8 trocam o worker por `BackgroundTasks` e o S3 por arquivo no banco, só até a demo.
- Nenhum requisito saiu do MVP: o recorte vale para a demo.
:::

## Modelo de dados do MVP

A [modelagem](/lastro-lancamentos/modelagem/) especifica 27 entidades de domínio e acesso, com [vínculo dos 56 Must](/lastro-lancamentos/modelagem/rastreabilidade/?prioridade=Must). Should e Could mantêm suas prioridades, mesmo quando uma estrutura oferece apoio parcial. Os padrões de 18/11 estão detalhados em [Premissas e decisões](/lastro-lancamentos/modelagem/decisoes/).

## O que entra

| Bloco | O MVP entrega | Requisitos |
|---|---|---|
| Acesso | Login individual, carteira por contador, papel de chefe, reatribuição com revogação imediata, isolamento por escritório | RF-AUT-01 a 04, RF-SEG-01 a 03 |
| Cadastro | Cliente, contas bancárias, plano de contas em TXT de largura fixa (T1, 26/11; antes, planilha), conta transitória, sócios | RF-CAD-01 a 04, RF-CAD-06 |
| Envio | Link por cliente e mês, envio de PDF e OFX pelo celular, status, complemento | RF-ENV-01 a 04 |
| Leitura | Detecção de formato, OFX de qualquer banco, PDF digital de BB e Inter, período, sem duplicar | RF-LEI-01 a 05 |
| Conferência | Saldo por cálculo, linha a linha ou dia a dia, continuidade, cobertura do mês, bloqueio de reprovado | RF-VAL-01 a 05 |
| Avisos | Aviso ao cliente no envio, mensagens em português simples | RF-AVI-01, 02 |
| Classificação | Regras, transferência interna, sócio, histórico, parecidas, IA nas sobras, origem e confiança, limite, precedência | RF-CLA-01, RF-CLA-02a, 02b e 02c, RF-CLA-03 a 07, 09 e 10 |
| Maquininha (mínimo) | Crédito de adquirente como "recebimento de cartão", sem abrir as vendas | RF-MAQ-01 (D-02: regra prevista, mas desativada até a confirmação) |
| Perguntas | Agrupadas por contraparte, resposta com um toque, "não sei", conversão em conta | RF-PER-01 a 05 |
| Aprendizado | Resposta aceita vira regra, correção vira aprendizado, separado por cliente | RF-APR-01 a 03 |
| Revisão | Três grupos, aceitar, trocar ou pendente, resultado da conferência, nada sai sem revisão | RF-REV-01 a 04 |
| Exportação | Planilha no layout do Domínio, pendentes na transitória, conciliação, opções por cliente | RF-EXP-01 a 04 |

## O que fica fora

- **Should:** foto e print (D-01), importação de meses anteriores, carteira em tela única, resposta parcial, ordenação por confiança, edição de regras, arquivos originais, observabilidade, histórico de atribuições, parcelamento, métricas do piloto.
- **Could:** CSV, mensagem de cobrança pronta, alerta de duplicado, aviso interno, parecidas na tela, exportação em CSV.
- **Won't:** relatório e conciliação de maquininha, lembretes automáticos, resumo mensal, outros sistemas contábeis, impostos e parcelamentos, Open Finance, chatbot, cobrança interna, consultoria, informais, tributação.

O estudo de banco de dados resume o mesmo recorte: Must são PDF digital de BB e Inter, OFX, conferência determinística, classificação em camadas, perguntas, revisão e exportação. Foto/OCR é Should, CSV é Could e o terceiro banco fica em D-04.

## O que depende de decisão

Em 18/11/2026 a líder aprovou padrões provisórios e configuráveis para quase todas as D-xx (`docs/decisoes/DECISIONS.md`, seção 2). Elas não travam mais o MVP; valem até o piloto mostrar o contrário.

| Decisão | Padrão em vigor (18/11) | Afeta no MVP |
|---|---|---|
| D-02 | Regra de adquirente prevista e desativada | RF-MAQ-01 |
| D-03 | Todo nome de contraparte pseudonimizado (`PESSOA_nnn` / `EMPRESA_nnn`) | RF-SEG-03 |
| D-04 | BB e Inter; terceiro banco parametrizado | RF-LEI-03 |
| D-05 | Layout do Domínio provisório (`layouts/dominio.yaml` marcado PROVISORIO) | RF-EXP-01 |
| D-06 | Link de 7 dias; arquivo de até 20 MiB | RF-SEG-01, RF-ENV-02 |
| D-07, D-09 | Carteira individual, um responsável ativo; o chefe vê o escritório inteiro | RF-AUT-02 a 04 |
| D-01, D-08 | **Pendentes** | Foto e print (Should); limite de confiança |

Detalhes no [índice de decisões](/lastro-lancamentos/decisoes/).

## Valores a definir

Os requisitos marcam com **[definir]** os valores ainda abertos. Dois deles já têm padrão provisório e configurável:

| Requisito | O que falta definir | Padrão provisório |
|---|---|---|
| RF-SEG-01 | Prazo de validade do link | 7 dias (D-06, 18/11) |
| RF-ENV-02 | Tamanho máximo de arquivo | 20 MiB (D-06, 18/11) |

Os demais continuam sem valor:

| Requisito | O que falta definir |
|---|---|
| RF-CLA-06 | Critérios de cada nível de confiança |
| RF-CLA-07 | Limite inicial de confiança, com dados do piloto |
| RF-CLA-09 | Ordem de precedência das regras |
| RF-LEI-06 (Should) | Taxa mínima de leitura de foto |
| RF-OBS-02 (Should) | Metas das métricas do piloto |
| RF-CLA-08 (Could) | Limite de "valor alto" |

Fontes: Requisitos funcionais v0.2; `docs/decisoes/DECISIONS.md` (18/11/2026); Banco de dados para o Lastro v1.0, p. 2.
