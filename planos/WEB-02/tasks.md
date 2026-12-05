# Tarefas — WEB-02

## T1 · Preparar

- [x] Iniciar a ficha pelo harness, registrar o pacote visual e os contratos da API no plano.
- [x] Criar branch isolada e registrar o commit inicial.

## T2 · Testes antes do código

- [x] Escrever os nove testes Python da ficha e os testes Vitest correspondentes.
- [x] Rodar contra a implementação atual e registrar as falhas esperadas.
- [x] Commit só de testes (`71e2b37`); os dois ajustes de sincronização e o verificador de microcopy foram feitos depois, após a orientação explícita da responsável para concluir.

## T3 · Base visual e componentes

- [x] Fontes, logo e tokens CSS do pacote, com claro/noturno e layout responsivo.
- [x] `formatMoney`, `formatDate`, `problemMessage`.
- [x] `UploadForm`, `UploadResult`, `ReviewBoard`, `AccountPicker`, `SourceBadge` com props públicas.

## T4 · Telas ligadas à API

- [x] Entrada, carteira por papel, saída e sessão vencida.
- [x] Ficha do cliente com contas bancárias.
- [x] Competência, geração, cópia e invalidação do link.
- [x] Textos em `copy/` e `microcopy.md`.

## T5 · Verificar e entregar

- [x] Critérios c1–c9; regressão WEB-01; lint, testes e build do front.
- [x] Inspeção visual desktop/celular, claro/noturno.
- [x] `hx verify`, `hx feature verify WEB-02`, `hx check-clean`, diff e progress (varredura por nomes pulada por variável local ausente).
- [x] Commit, push e PR #133 para `developer` com critério → teste.
