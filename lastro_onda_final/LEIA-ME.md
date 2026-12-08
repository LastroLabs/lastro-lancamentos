# Pacote da onda final (onda 4), plano v1.4

| Pasta ou arquivo | O que é | Para onde vai |
|---|---|---|
| `features/` (vazia) | As 20 fichas foram movidas para `features/` do repositório em 05/12 | Vão no PR das fichas |
| `docs/contexto/` | Um contexto denso por ficha, o `README.md`, o plano v1.4 e `leitores_pdf.md` | Ficam aqui: o `/planejar` lê desta pasta nas fichas da onda 4. Vão no mesmo PR |
| `docs/decisoes/` | O que colar em `DECISIONS.md`, nos requisitos, no `ARCHITECTURE.md` e no `SECURITY.md` | Antes do PR das fichas (D-U) |
| `reserva/` | IA-08 (ficha e contexto). A EXP-02 saiu da reserva: a contadora respondeu, e a ficha e o contexto (`docs/contexto/EXP-02.md`) entraram no PR da EXP-02 | Só num PR curto, se sobrar tempo |
| `plano/` | O plano v1.4 completo | Referência |

Fora desta pasta, ao lado dela (não vão para o repositório): `mensagem_contadora.md` (o que mandar à contadora) e `CORRECOES_V1_4.md` (o que mudou e o que falta decidir).

**Calendário:** parametrizado por **`H_PR`**, a hora de sábado em que o PR das fichas é mergeado (default 15h; plano, seção 10). Entrega: segunda 07/12 até 23h59.

Antes de commitar:
1. Incluir no PR `features/`, `lastro_onda_final/` e `.claude/commands/planejar.md`. Os `[DECIDIR]` foram aceitos em 05/12.
2. Rodar `hx state` com as fichas no PR (o `hx` recusa ficha com critério sem comando, nome de teste repetido ou campo inválido) e `hx check-clean`.
3. Ler `lastro_onda_final/docs/contexto/leitores_pdf.md` inteiro: os números do extrato real foram trocados por inventados, mas confira que não sobrou nenhum dado real.
4. `requisitos` vazio na FIX-01: o `hx state` aceita assim.
