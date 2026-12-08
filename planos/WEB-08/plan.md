# WEB-08 · Plano da tela de exportação

## Objetivo e base

Ligar a revisão mensal à exportação do mesmo cliente e mês. A tela mostra o que falta,
permite escolher a conta contábil de cada banco, gera a planilha quando o mês está pronto,
mostra os totais e permite baixar uma exportação atual ou anterior.

- Base: `origin/developer` em `e3d9553`, com NUC-07 `passing`.
- A EXP-01 implementa as rotas já declaradas em `api/export_routes.py`; até seu merge,
  elas respondem 501. A WEB-08 usa os tipos gerados do OpenAPI e prova o fluxo com API falsa.
- O período da rota é `AAAA-MM`; nas consultas e no POST vai `MM/AAAA`, como na WEB-05.
- Sem mudança de contrato do backend e sem dependência nova.

## Decisões de implementação

1. O cabeçalho de `ReviewPage` ganha o link "Exportar o mês" para a rota já criada pela NUC-07.
   A tela de exportação oferece voltar à revisão do mesmo mês.
2. Ao abrir, buscar `GET .../exports/readiness` e `GET .../exports?period=...`.
   Buscar `GET .../chart-of-accounts` para listar somente contas analíticas quando houver
   conta bancária a configurar. As opções vêm do plano atual, nunca são inventadas pelo front.
3. Mostrar cada mensagem de `missing` sem reinterpretar a regra. Oferecer atalhos para a
   revisão e a ficha do cliente. "Gerar planilha do mês" fica desabilitado enquanto
   `ready` for falso ou houver uma ação em curso.
4. Para cada banco de `bank_accounts`, mostrar apelido e código atual. Salvar uma escolha
   chama `PUT .../bank-accounts/{account_id}/ledger-account` com `{account_code}` e
   recarrega a prontidão. Só o servidor decide se a conta e o mês podem ser usados.
5. `POST .../exports` com `{period}` devolve o resumo imutável. Mostrar linhas, linhas na
   transitória, entradas e saídas com `formatMoney` (centavos inteiros). Recarregar o
   histórico e oferecer "Baixar". O download usa a rota autenticada
   `GET .../exports/{export_id}/file`, guarda o conteúdo da resposta em um Blob e usa
   o `filename` do resumo, sem URL pública persistente.
6. Em 409, mostrar o `detail` da API e recarregar `readiness` para exibir as faltas novas.
   Erros de rede usam `copy.general.networkError`; 401 vai para a entrada, 403/404 usam
   `problemMessage`. Enquanto carrega, não mostrar resumo antigo como atual.
7. Textos novos ficam em `web/src/copy/export.json` e espelhados em
   `docs/design/microcopy.md`. Usar os componentes e estilos já existentes.

## Prova

- Criar `web/tests/web08_export.test.tsx` com API falsa e dados sintéticos para c1–c4:
  faltas e botão desabilitado; PUT da conta analítica; geração, totais, histórico e
  download do arquivo; 409 e falha de rede.
- Criar `tests/web/test_web_export.py` com os quatro nomes da ficha, cada um executando
  o cenário Vitest correspondente. Rodar os testes antes do código e gravá-los em commit
  separado; não editar `tests/` ao implementar.
- Rodar lint, teste e build do front; depois `hx verify`, `hx feature verify WEB-08` e
  `hx check-clean`. Registrar os resultados reais em `progress/WEB-08.md`.

## Limites e dependência

- A WEB-08 não implementa a planilha nem as regras de prontidão: isso é da EXP-01.
- A tela só fica funcional com backend real depois do merge da EXP-01. Antes do PR final,
  atualizar a branch pela `developer` e conferir o contrato integrado.
- O plano geral da onda final (§9.17 e §8.3) já reserva `ExportPage.tsx` e o link em
  `ReviewPage.tsx` para esta ficha.

## Aprovação

- [ ] Plano e tarefas aprovados por uma pessoa antes da escrita dos testes.
