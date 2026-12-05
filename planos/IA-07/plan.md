# Plan — IA-07 · Vocabulário real na anonimização

- **Status:** aprovado por Guilherme na retomada da implementação em 05/12/2026
- **Branch:** `feat/IA-07-vocabulario-real-na-anonimizacao`
- **Data:** 05/12/2026 · **Responsável:** guin409
- **Tasks:** `planos/IA-07/tasks.md`

## 1. A decidir

- Mudanças sugeridas na ficha: nenhuma.

## 2. Decisões do agente

- [x] **D1 · Preservar `P/` como operação somente se o c1 confirmar a necessidade.** O tokenizador mantém a barra, mas `_classify()` ainda trata o token como parte de um nome quando ele está fora das listas. No caso da ficha, isso pode agrupar `P/` com `VALOR`. A lista de operações é o ajuste previsto pelo plano da onda e evita criar uma exceção em Python. Impacto: T1, T2 e c1.
- [x] **D2 · Usar identificadores inventados nas provas.** Reproduzir a estrutura `Cp :` e o separador seguido de um nome fictício. Verificar que a descrição conserva o contexto e que o nome e o número de teste somem. Impacto: T1 e c3.

## 3. Resumo e abordagem

Preservar as palavras que descrevem operações bancárias para permitir a classificação e continuar pseudonimizando contrapartes. Criar a prova da ficha em um commit próprio, depois cadastrar as palavras ausentes e os conectores no YAML. Rodar a suíte de IA e o harness com os testes existentes preservados.

## 4. Contexto encontrado

- Base remota consultada: `developer` em `12f6c74`. A ficha está `not_started` e tem cinco critérios, sem dependências de início.
- Contexto: `lastro_onda_final/docs/contexto/IA-07.md`, `README.md` da mesma pasta, plano da onda v1.4 e decisões da onda final. Os critérios de c1 a c5 constam em `features/IA-07.json`.
- `src/lastro/ai/anonymization.py` já carrega o YAML via `load_preservation_lists()`. `_classify()` e `_runs_of()` já fazem a distinção entre palavras de operação, conectores e contrapartes. `CONTA` já está em `operacao`.
- A D-03 mantém a proteção de nomes. RF-SEG-03 e RF-CLA-05 delimitam o trabalho à descrição que chega à IA.
- As novas operações devem ter fonte pública e `revisado`. O contrato público do Santander documenta `CONTAMAX` e `CDB`. Confirmar as demais palavras nas fontes públicas e checar conflitos de prenome antes do cadastro.

## 5. Decisões registradas pelo time

- Colocar `"NO"`, `NA` e `EM` em `conector`. O PyYAML lê `NO` sem aspas como booleano.
- Manter `CAIXA`, `VALOR` e `TITULAR` fora da lista de operações. A ficha aceita que sejam pseudonimizados e requer que nomes com esses componentes permaneçam inteiros.

## 6. Avaliação da ficha

| Achado | Gravidade | Critério |
|---|---|---|
| `P/` é um token completo, mas pode ser pseudonimizado junto de `VALOR`. | Atenção | c1 |
| A suíte existente exige que as operações tenham apenas letras ASCII. `P/` fica em `conector` para preservar a abreviação na fronteira da operação e manter o agrupamento quando ela estiver dentro de um nome. | Resolvido | c1 e c4 |
| Usar aspas em `"NO"` para evitar a entrada `FALSE`. | Atenção | c5 |
| A demonstração da ficha inclui um formato de número. A prova repetirá o formato com um número inventado. | Atenção | c3 |

## 7. Riscos

- Cadastrar um sobrenome como palavra preservada pode dividir a contraparte. Os casos de nome inteiro devem cobrir esse comportamento.
- Os testes de proteção existentes e os novos casos sintéticos devem rodar juntos para detectar regressões.

## 8. Aprovação

- [x] Guilherme pediu a execução do fluxo de implementação em 05/12/2026.
