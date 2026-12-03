# WEB-05 · Plano da tela de revisão

## Objetivo

Ligar o quadro de revisão da WEB-02 às rotas da REV-01 e à classificação da INT-01. O contador abre um mês, filtra a origem das sugestões, revisa linhas, aceita um lote visível e pode classificar um extrato novamente.

## Base e contratos

- Base: `developer` em `00e1e84`, com WEB-01, WEB-02 e REV-01 `passing`.
- A rota `POST .../statements/{statement_id}/classify` e seu tipo OpenAPI vêm do PR #142 (INT-01), integrado nesta branch por merge. Depois do merge do #142 na `developer`, atualizar a base e regenerar o schema a partir da API final.
- Atualização de 03/12: o PR #142 entrou na `developer` em `758fa05`; a branch foi alinhada a essa base. O contrato gerado já havia sido conferido como estável.
- `ReviewBoardResponse` entrega grupos `{count, items}`, extratos, contas analíticas, progresso e avisos. A tela converte somente os nomes de campos para as props existentes do `ReviewBoard`.
- Nenhuma mudança de contrato do backend é necessária.

## Decisões de implementação

1. A rota `/contador/clientes/$clientId/revisao/$period` recebe `AAAA-MM`, converte para `MM/AAAA` no GET e rejeita formato inválido com texto da interface.
2. O período inicial na ficha do cliente usa o campo de competência já presente na tela. Um link “Revisar o mês” abre a rota da revisão.
3. A seleção pertence à página. O `ReviewBoard` calcula os ids selecionados que ainda estão visíveis após o filtro; o POST de lote recebe só esses ids. A seleção é limpa após recarregar o quadro.
4. O seletor usa `AccountPicker` com as contas do quadro. Como a API já devolve só analíticas, a adaptação atribui `kind: "A"` para a prop do componente; nenhuma consulta adicional ao plano é feita.
5. Cada ação faz um POST, mostra o `detail` da API em caso de recusa e, no sucesso, busca novamente o quadro. Falha de rede usa a mensagem comum. Ações ficam desabilitadas enquanto um pedido está em curso.
6. O saldo final é mostrado apenas como “segundo o banco”, com `formatMoney`; não há afirmação de conferência de saldo.

## Prova

- `web/tests/web05_revisao.test.tsx`: API falsa, dados sintéticos e testes c1–c5 da ficha, incluindo filtro visível, lotes, troca, pendência, classificação, erros e caminho da ficha até a revisão.
- `tests/web/test_web05_tela_da_revisao.py`: um comando por critério, conferindo que os testes Vitest correspondentes foram executados.
- Executar os testes antes do código e gravá-los em commit separado; depois implementar sem editar `tests/`.
- Após a revisão do PR #146, o revisor pediu correções pontuais nas provas já publicadas: seleção exata de contas, CNPJ sintético com DV inválido e execução isolada de cada critério. Essas correções foram gravadas em novo commit só de testes antes do ajuste de contagem e seleção na interface; a alteração será explicada no PR.
- Conferir `pnpm run lint`, `pnpm run test`, `pnpm run build`, `hx verify`, `hx feature verify WEB-05` e `hx check-clean`.

## Fora do escopo

Exportação, perguntas ao cliente, desfazer revisão, troca em lote e edição do plano de contas.
