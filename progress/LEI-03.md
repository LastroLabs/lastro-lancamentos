# LEI-03 · Ler o PDF do Santander (Extrato Consolidado Inteligente PJ)

- Responsável: RaissaOliveira19 · Branch: `feat/LEI-03-ler-o-pdf-do-santander-extrato-consolida` · Início: 06/12/2026
- Ficha: `features/LEI-03.json` (estado e critérios ficam lá; não repita aqui)

<!--
Como preencher (agente, ao encerrar a sessão):
- REESCREVA as seções do topo: Objetivo, Próxima ação, Bloqueios e perguntas.
- ACRESCENTE, sem apagar o que já existe, em Feito, Rodei, Falhou e Decisões.
  Cada linha começa com a data (DD/MM) e a sessão, ex.: "- 14/11 · S2 · ...".
- Registre só o que realmente rodou. Sem dado real, nome de cliente ou segredo.
- Não escreva estado (passing etc.) aqui: ele fica na ficha, gravado pelo script.
-->

## Objetivo
Ler o extrato digital mensal Santander PJ pelo `read_statement`, conferindo movimentações e saldos antes de aceitar o PDF.

## Próxima ação
Rodar `hx verify` e `hx feature verify LEI-03`, conferir dados e segredos, registrar evidências e abrir PR contra `developer`.

## Bloqueios e perguntas
- Nenhum bloqueio de implementação. A validação manual com arquivo real, se disponível e autorizada, permanece fora do Git e dos prompts.

## Feito
- 06/12 · S1 · `hx feature start LEI-03` atualizou a ficha e criou progress. Criei a branch e o worktree próprios a partir de `origin/developer` e os vinculei a este chat.
- 06/12 · S1 · Plano e tarefas preparados para os oito critérios, com leitura restrita ao modelo PJ e dados de teste sintéticos. Nenhum teste novo ou código de produção escrito.
- 06/12 · S2 · Usuário aprovou o plano no chat antes dos testes. Os testes c1–c8 foram escritos e registrados no commit só de testes `a5aee62`; `tests/` não foi editado depois desse commit.
- 06/12 · S2 · Leitor Santander PJ implementado com período, data herdada, complementos, centavos inteiros, cadeia de saldos e totais do resumo; documentação estrutural adicionada sem dados reais.

## Rodei
- 06/12 · S1 · `docker compose run --rm dev pytest tests/parsing -q --tb=short` → 23 passaram, 2 avisos de depreciação.
- 06/12 · S2 · Antes do código, `pytest tests/parsing/test_parsing_santander_pdf.py -q --tb=short` → 8 falhas esperadas, todas por `PDF_UNKNOWN` do stub (c8 recebeu 422 pelo mesmo motivo).
- 06/12 · S2 · Depois do código, testes c1–c8 → 8 passaram; `pytest tests/parsing tests/uploads -q --tb=short` → 58 passaram; Ruff do leitor e dos testes → sem achados.

## Falhou
- 06/12 · S1 · `hx feature start` não criou a branch porque o prompt interativo ficou na resposta padrão `não`; criei a branch sugerida manualmente e commitei ficha e progress.
- 06/12 · S2 · O primeiro Ruff dos testes encontrou duas diretivas `noqa` desnecessárias; removidas antes do commit só de testes.

## Decisões
- 06/12 · S1 · Reutilizar `pdfplumber`, `ParsedStatement` e o gerador de PDF sintético existentes; não acrescentar biblioteca nem mudar contrato. A seção de conta corrente termina no `SALDO EM` final, e as tabelas posteriores não entram nas movimentações.
- 06/12 · S2 · A recusa de integridade compara a cadeia de saldos, os totais de crédito/débito e o saldo final do resumo; nenhum valor de investimento entra no resultado.

## Fim de sessão
- [ ] `hx verify` verde, ou a falha está descrita em "Falhou"
- [ ] Nada quebrado nem pela metade na branch; commit feito
- [ ] "Próxima ação" atualizada
- [ ] Nenhum dado real nem segredo nas anotações
