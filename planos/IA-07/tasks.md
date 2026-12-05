# Tasks — IA-07 · Vocabulário real na anonimização

**Plan:** `planos/IA-07/plan.md` · **Ficha:** `features/IA-07.json`

## [x] T1 · Criar testes da ficha

- **Critérios:** c1, c2, c3 e c5.
- **Regra de negócio:** descrições precisam conservar a operação e esconder dados da contraparte com um pseudônimo por nome.
- **Aceite:** testar as oito descrições de c1, nomes completos com `NO` e `CAIXA`, proteção do nome e do número em c3 e leitura dos três conectores sem `FALSE`. Usar dados sintéticos. Registrar quais provas já passam na base e quais evidenciam a mudança.
- **Arquivo:** `tests/ai/test_ai_preservation_real_banks.py`. Usa os quatro nomes de teste da ficha e `anonymize_batch()`, que executa as duas etapas chamadas por `anonymize()`.
- **Verificação:** `pytest tests/ai/test_ai_preservation_real_banks.py -q`. Registrar o hash do commit exclusivo de testes antes de T2.

## [x] T2 · Completar o vocabulário bancário

- **Critérios:** c1, c2 e c5.
- **Regra de negócio:** termos de operação ficam legíveis. Conectores pertencem à contraparte quando estão dentro do nome.
- **Aceite:** completar `operacao` com os termos ausentes da onda, cada um com fonte e revisão. Adicionar `P/` se o teste demonstrar a substituição. Cadastrar `"NO"`, `NA` e `EM` em `conector`. Preservar as regras de `CAIXA`, `VALOR` e `TITULAR`.
- **Exemplo:** `TARIFA AVULSA ENVIO PIX` permanece legível. Uma contraparte fictícia com `NO` recebe um pseudônimo.
- **Arquivo:** `src/lastro/ai/preservation_lists.yaml`. Usar o carregador e o tokenizador existentes.
- **Verificação:** `pytest tests/ai/test_ai_preservation_real_banks.py -q`.

## [ ] T3 · Verificar a entrega

- **Critérios:** c1 a c5.
- **Aceite:** executar `pytest tests/ai -q`, conferir que `git diff <hash-dos-testes> -- tests/` está vazio e registrar os resultados no diário da ficha.
- **Verificação:** `hx check-clean`, `hx verify` e `hx feature verify IA-07`.
