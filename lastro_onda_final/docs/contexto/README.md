# Contexto das fichas da onda final (onda 4)

Gerado em 05/12/2026 e atualizado para o `plano_onda_final_v1_4.md` (o que mudou: seção 0.0b do plano; base `origin/developer` em `85e3101`), depois de duas auditorias do Claude Code. **20 fichas densas** (decisão F1 da onda anterior: fichas grandes de propósito, para economizar processo). A ficha (`features/<ID>.json`) diz **o quê** e **como provar**. O contexto (`docs/contexto/<ID>.md`) diz **onde, como e em que ordem**: resumo, papel na demo, dependências, o que já existe no código, contratos e rotas, arquivos e conflitos, a ficha do plano, testes de outras fichas a atualizar (R16), critérios → testes, armadilhas, ponto de corte e ordem de trabalho.

**Como usar:** `git pull` na `developer`, `$env:HX_USUARIO='<seu-usuario-do-github>'; hx feature start <ID>`, e `/planejar <ID>` numa sessão nova. O comando lê `docs/contexto/<ID>.md`, este README, o plano (`docs/contexto/plano_onda_final_v1_4.md`) e, nos leitores de PDF, `docs/contexto/leitores_pdf.md`. O contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

**Reserva** (fora deste PR): IA-08 (só se sobrar tempo), com a ficha pronta na pasta `reserva/` do pacote. A EXP-02 saiu da reserva em 07/12: a contadora respondeu, e a ficha e o `EXP-02.md` entraram no PR da própria feature.

**Nos critérios**, o `exemplo` separa a entrada da saída pela última seta do plano; quando um critério tem vários casos, os primeiros ficam na entrada com o resultado de cada um. O texto do plano, no contexto da ficha, é o que vale.

## 1. Regras transversais


Valem as R1 a R10 da demo. Acrescentam-se:

- **R11 · Um arquivo, um dono por dia.** As fundações criam os arquivos onde cada ficha trabalha (camadas da classificação, seções da página do cliente, roteadores, copy e seções do `microcopy.md`). Duas fichas do mesmo dia não editam o mesmo arquivo de código; a seção 8.3 lista os arquivos. Gerados (`openapi.json`, `schema.d.ts`) são sempre regerados.
- **R12 · Contrato antes do código.** NUC-06 publica dataclasses e assinaturas; NUC-07 publica as rotas com o formato final, respondendo **501** "Ainda não disponível." em RFC 9457 até a ficha dona implementar. A tela testa com API falsa.
- **R13 · Leitura simples é real desde a fundação.** `questions.answers_for`, `questions.count_open`, `export.last_export`, `registry.classification_context`, `registry.set_partner_account` são implementadas de verdade pela NUC-06.
- **R14 · Arquivos reais** nunca em teste nem em commit; `hx check-clean` no PR de cada leitor.
- **R15 · Dependências novas só na NUC-05** (`pdfplumber`, `openpyxl`).
- **R16 · Teste de outra ficha só muda no commit de testes da ficha que muda o comportamento**, listado no `plan.md` com o motivo e revisado pelo dono da ficha original (ou pelo integrador). Lista conhecida: seção 3.
- **R17 · Sem ciclo de import.** `questions` **não importa `review`**: recebe por parâmetro `reviewed_ids` e `is_reviewed`, e a `api/` as passa (padrão já usado: `access` recebe `registry.client_exists`). `questions` **pode** importar `classification.service` (que reexporta `normalize_pattern` e publica `TRANSFER_PREFIXES` e `set_client_suggestion`) e `registry.service`, porque nenhum dos dois importa `questions` nem `review` (provado). Setas: `review → questions` (leitura), `questions → classification`, `questions → registry`, `questions → uploads`, `api → questions`, `api → classification`, `export → review`, `export → registry`, `export → uploads`, `export → access` (nome do membro), `api → export`.
- **R18 · Escopo do link.** Toda consulta pública filtra por `escritorio_id`, `cliente_id` **e** `competencia_id` vindos do link (a RLS só isola o escritório). IDs de outra competência ou de outro cliente recebem o mesmo 404 de "não existe".
- **R19 · Rotas públicas novas** chamam `_live_scope` (limitador e recusa de link); a NUC-07 o expõe como `live_scope` para o roteador novo.
- **R20 · Copy:** cada página nova tem seu JSON em `web/src/copy/` e sua seção no `docs/design/microcopy.md`, criadas pela NUC-07; cada ficha só escreve na sua seção.
- **R21 · Critério e nome de teste.** Cada critério tem ao menos um comando em `verificacao` que o `hx` aceita: `pytest <arquivo>::<função> -q` (só `-q`, `-x` e `-k`), `pytest <pasta> -q` ou `ruff check`. O **nome da função** é único entre todas as fichas, mesmo em arquivos diferentes: `test_<id sem hífen>_c<N>_<resumo>` (ex.: `test_nuc05_c1_migracao_sobe_isola_desce`). Evidência manual (capturas, PDF real, execuções repetidas) vai no `plan.md` ou no PR, nunca como critério. "Sem edição" de testes de outra ficha é conferido na revisão (regra 3), não no comando.

## 2. Fichas, grafo e arquivos

### 8.1 Tabela geral

| # | ID | Nome | Prioridade | `modulo` | Horas | `depende_de` (hx) | Dono | Janela |
|---|---|---|---|---|---|---|---|---|
| 1 | NUC-05 | Fundação: leitura de PDF, dependências e migração | must | core | 6–8 | — | Caio | Sáb H_PR → Corte A |
| 2 | NUC-06 | Fundação: camadas da classificação e contratos | must | classification | 7–9 | NUC-05 | Caio | Corte A → dom 12h (merge) |
| 3 | NUC-07 | Fundação: rotas 501, páginas e copy | must | api | 5–6 | — | Raissa | Sáb, quando chegar; merge até H_PR + 8 h |
| 4 | ENV-05 | Aviso de período e avisos ao cliente | must | uploads | 3–4 | — | Júlia | Sáb H_PR → H_PR + 4 h |
| 5 | FIX-01 | Correções herdadas | must | registry | 3–5 | — | João | Sáb (itens 1 e 2 até H_PR + 5 h) |
| 6 | IA-07 | Vocabulário real na anonimização | must | ai | 2–3 | — | Guilherme (Arthur, se disser sim até sáb 18h) | Dom noite → seg 12h |
| 7 | WEB-06 | Página do cliente responsiva e link público | must | web | 4–7 | NUC-07 | João | Sáb noite → dom 14h |
| 8 | LEI-02 | Ler o PDF do Inter | must | parsing | 6–8 | NUC-05 | Thomaz | Corte A → dom 15h |
| 9 | LEI-03 | Ler o PDF do Santander | must | parsing | 10–14 | NUC-05 | Júlia | Corte A → dom 18h |
| 10 | PER-01 | Perguntas ao cliente (back), com o teto | must | questions | 12–15 | NUC-06, NUC-07 | Caio | Dom 12h → 24h |
| 11 | REV-02 | Perguntas nas telas: o cliente responde, o contador vê e cancela | must | review | 10–15 | NUC-06, NUC-07 | Raissa | Dom 08h → seg 08h; merge assim que passar |
| 12 | CLA-02 | Parecidas | must | classification | 5–8 | NUC-06 | Guilherme | Dom 12h → seg 06h |
| 13 | CLA-03 | Transitória de verdade | must | classification | 2–4 | NUC-06 | João | Dom 12h → seg 06h |
| 14 | EXP-01 | Exportação: planilha do Domínio | must | export | 10–14 | NUC-05, NUC-06, NUC-07 | Thomaz | Dom 12h → seg 06h |
| 15 | WEB-08 | Tela de exportação | must | web | 4–6 | NUC-07 | Raissa | Seg 08–14h |
| 16 | HAR-07 | Material da demo final | must | harness | 5–7 | NUC-05 | Thomaz | Seg 08–14h |
| 17 | CLA-04 | Sócio, transferência, maquininha e regra por operação | should | classification | 9–14 | NUC-06 | Júlia | Dom 18h → seg 18h |
| 18 | CAD-09 | Contas das regras e dos sócios, e a resposta reaplicada | should | registry | 6–9 | NUC-06, NUC-07, PER-01, REV-02 | Guilherme | Seg, até 18h |
| 19 | CAD-10 | Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar | should | web | 7–11 | NUC-07 | João | Seg, até 18h |
| 20 | ENV-06 | Situação do mês na carteira | should | api | 6–8 | NUC-06, NUC-07, EXP-01 | Thomaz | Seg 14–18h |
| R1 | EXP-02 | Layout final do Domínio | could* | export | 4–6 | NUC-05 | Caio (seg manhã) ou Júlia (seg tarde) | Seg 08–18h, só com a resposta da contadora |
| R2 | IA-08 | Lotes e `max_tokens` | could | ai | 2–3 | — | sobra | — |
| — | IA-09 | Candidatas da IA nas perguntas | could | ai | 4–8 | NUC-06 | sobra (sem ficha) | — |
| — | ACE-08 | Acesso do contador e do responsável | could | access | 9–15 | — | sobra (sem ficha) | — |
| — | ENV-07 | Arquivo complementar | could | uploads | 3–5 | — | sobra (sem ficha) | — |
| — | WEB-09 | Acabamento e acessibilidade | could | web | 4–8 | — | sobra (sem ficha) | — |

\* A EXP-02 depende de resposta externa; sem ela, a EXP-01 é a entrega. **R1 e R2 são reserva:** as fichas existem (pasta `reserva/` do pacote) mas não entram no PR de sábado; entram num PR curto se a contadora responder (EXP-02) ou se sobrar tempo (IA-08). As linhas "—" não têm ficha.

**Dependências que o `hx` não vê** (o `hx` exige `passing` no arquivo local; colocar todas travaria o `start`): HAR-07 precisa de LEI-02, LEI-03, EXP-01, **CLA-02, CLA-03 e PER-01** mergeadas antes do merge dela (não do `start`; as que tiverem sido cortadas ficam de fora); ENV-06 precisa de PER-01 e REV-02 no merge (a EXP-01 está no `depende_de`); EXP-02 precisa da EXP-01; PER-01 e REV-02 só mergeiam depois da NUC-06; REV-02 mergeia **de preferência** depois da PER-01 (não é regra do `hx`); WEB-08 testa com API falsa e só fica útil depois da EXP-01; WEB-06 monta a `ClientQuestions`, que a REV-02 preenche; CAD-09 tem PER-01 e REV-02 no `depende_de` (conferência no código, 05/12). O revisor do PR confere essas dependências (seção 12).

**Total das 20 fichas:** 121 a 174 h, mais 1 a 1,5 h de processo por ficha: cerca de 141 a 204 h (a v1.2, com 25 fichas, dava 151 a 219 h). **Só as 16 `must`:** 93 a 132 h, ou 109 a 156 h com o processo, contra cerca de 133 h de capacidade (seção 11). As 4 `should` (CLA-04, CAD-09, CAD-10, ENV-06) são o colchão.

### 8.2 Grafo

```
ENV-05 (sem dependente no hx; cruza com NUC-05 e NUC-07 só por rebase)

NUC-07 ─────────────┬─ WEB-06 · WEB-08 · CAD-10
                    │
NUC-05 ──┬─ NUC-06 ─┼─ PER-01 ───────────────────────┐
         │          ├─ REV-02 (PER-01 antes, se der)  ┤
         │          ├─ CLA-02 · CLA-03 · CLA-04       │
         │          ├─ CAD-09 (depois PER-01 e REV-02)│
         │          └─ EXP-01 ──┬─────────────────────┤
         ├─ LEI-02 ─────────────┤                     ▼
         ├─ LEI-03 ─────────────┤                ENV-06 (merge)
         └─ HAR-07 (start) ◄────┘ (merge; também CLA-02, CLA-03 e PER-01)
Independentes: ENV-05, FIX-01, IA-07
```

**Nós:** só as fundações. NUC-05 → NUC-06 é uma corrente do Caio (o único trecho sem folga, seção 11); a NUC-07 não espera nenhuma ficha. HAR-07 e ENV-06 esperam várias no merge, mas não travam nenhuma ficha.

**Conflitos esperados e ordem:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| FIX-01 × NUC-06 | `registry/service.py` | Sáb | FIX-01 até H_PR + 5 h; NUC-06 depois |
| NUC-05 × ENV-05 | `uploads/service.py` | Sáb | Quem mergear depois faz rebase (uma linha de import contra o bloco do período) |
| ENV-05 × NUC-07 | `api/public_routes.py` (trechos diferentes) | Sáb | Quem mergear depois faz o rebase (sem `depende_de`) |
| NUC-05 × ENV-05 | `tests/uploads/test_uploads_public_link.py` (`:96` e `:193`) | Sáb | Trechos diferentes; o git junta |
| NUC-06 × PER-01 | `api/statement_flow.py`, `classification/service.py` | Sáb → dom | NUC-06 → PER-01 |
| PER-01 × REV-02 × CAD-09 | `questions/` | Dom → seg | Arquivos separados: PER-01 em `service.py`/`repository.py`, REV-02 em `cancel.py`, CAD-09 em `reapply.py` (stubs da NUC-06) |
| WEB-06 × REV-02 | `copy/client.json` | Sáb → dom | Seções próprias (R20); WEB-06 → REV-02 |
| NUC-06 × HAR-07 | `statement_flow._SOURCES` × `tools/demo._ORIGENS` | Sáb / seg | Arquivos diferentes; a HAR-07 atualiza `_ORIGENS` |
| NUC-07 × WEB-06 | `ClientUpload.tsx`, `LinkSection.tsx` | Sáb → dom | NUC-07 → WEB-06 |
| EXP-01 × CAD-10 | `registry/service.py` | Dom/seg | Funções no fim; EXP-01 → CAD-10 |
| REV-02 × ENV-06 | `review/service.py` | Dom → seg | REV-02 → ENV-06 |
| Todas as telas | `microcopy.md`, copy, gerados | Todos | Seção própria (R20), separada da vizinha por ao menos uma linha fixa (o git acusa conflito em trechos vizinhos); gerados regerados, nunca resolvidos à mão |

## 3. Calendário, pessoas e processo

## 10. Caminho crítico e calendário

**Caminhos críticos:** NUC-05 → LEI-03 → HAR-07 → ensaio; e NUC-05 → NUC-06 → PER-01 → REV-02 → ENV-06. Os dois começam no Caio no sábado; a NUC-06 é a ficha sem folga (seção 11). Qualquer outro atraso só tira a própria ficha.

**Calendário parametrizado.** `H_PR` = hora de sábado (05/12) em que o PR das fichas é mergeado. Valor: **15h** (decidido em 05/12). Com outro `H_PR`, só mudam esta tabela e as válvulas da seção 11 (os horários entre parênteses). Os marcos de domingo e segunda são fixos.

| Quando | Marco | Se não sair |
|---|---|---|
| **Sáb até H_PR** (15h) | **Pré-requisitos (D-U):** DECISIONS e observações dos requisitos registradas; PR com as fichas e o contexto (inclui `leitores_pdf.md` em `docs/contexto/`) mergeado; `git pull` de todos | Ninguém dá `hx feature start` |
| **Sáb H_PR** (15h) | `start` de NUC-05 (Caio), ENV-05 (Júlia), FIX-01 (João); NUC-07 (Raissa) quando ela chegar | — |
| **Sáb H_PR → Corte A** | Thomaz roda `extract_lines` nos PDFs reais do Inter numa pasta fora do repositório, com `pdfplumber` num ambiente à parte; anota só contagens e a forma das linhas. A Júlia faz o mesmo com o Santander depois da ENV-05 | Os leitores começam sem essa medida |
| **Sáb 18h** | Prazo do Arthur para responder "sim" à IA-07 | A IA-07 é de Guilherme |
| **Sáb H_PR + 4 h** (19h) | ENV-05 mergeada. **#150 fora** (fica para depois da entrega) | — |
| **Sáb H_PR + 5 h** (20h) | FIX-01 itens 1 e 2 mergeados | Vão depois da NUC-06 |
| **Sáb H_PR + 7 h, no máximo 23h** (22h) · **Corte A** | NUC-05 `passing` na `developer` (evidência do `hx feature verify`); `git pull`; `start` de NUC-06 (Caio), LEI-02 (Thomaz), LEI-03 (Júlia) | Dividir a NUC-05 (9.1) |
| **Sáb H_PR + 8 h** (23h; teto dom 09h) | NUC-07 `passing`; `pnpm run gerar:api` → `start` de WEB-06 (João) | Telas de domingo começam com os tipos da branch da NUC-07 |
| **Dom 08h** | REV-02 (Raissa) começa pela tela do cliente, contra a API falsa, numa branch de trabalho **sem** o nome `feat/REV-02-*`; o `hx feature start REV-02` só passa depois do merge da NUC-06 (dependência `passing`) | — |
| **Dom 12h · Corte A2** | NUC-06 revisada de manhã (Júlia ou Thomaz) e mergeada → `start` de PER-01 (Caio), CLA-02 (Guilherme), CLA-03 (João), EXP-01 (Thomaz) | Começam quando ela mergear |
| **Dom 14h** | WEB-06 mergeada (página do cliente e link público) | A REV-02 monta a `ClientQuestions` contra a branch |
| **Dom 15h** | LEI-02 mergeada | A EXP-01 não depende dela e segue |
| **Dom 18h · Corte B** | LEI-03 mergeada; validação manual com os PDFs reais (fora do repositório) → `start` de CLA-04 (Júlia) | Santander não fechou: entrega com Inter e OFX e diz isso |
| **Dom 24h** | PER-01 mergeada | Ver válvulas |
| **Seg 06h · Corte C** | WEB-06, CLA-03, CLA-02, EXP-01 e PER-01 mergeadas; **back congelado para fichas novas** (as `should` de segunda já começaram ou caem) | Cai o que não entrou, na ordem da seção 15.1 |
| **Seg 08h** | REV-02 mergeada (antes, se passar; de preferência depois da PER-01); `start` de HAR-07 (Thomaz), WEB-08 (Raissa), CAD-09 (Guilherme), CAD-10 (João); EXP-02, se a contadora respondeu (08h–18h) | — |
| **Seg 12h** | IA-07 mergeada; o Caio passa a integração à Júlia | A IA-07 entra até o teto de merge das 20h |
| **Seg 14h · Corte D** | HAR-07 e WEB-08 mergeadas; **ensaio 1** em banco zerado, com o roteiro gerado pelo `hx demo score` | Demo montada à mão pelo `/docs` |
| **Seg até 18h** | CLA-04 (Júlia), ENV-06 (Thomaz), CAD-09, CAD-10, EXP-02. Depois do merge da CLA-04, o integrador regenera o roteiro | — |
| **Seg 20h** | **Teto de merge** de ENV-06, CAD-09, CAD-10, CLA-04 e EXP-02 | Fica fora da entrega |
| **Seg 21h** | **Congelamento total**; só correção crítica com PR revisado | — |
| **Seg 21h30** | Ensaio 2 e vídeo (plano C) | — |
| **Seg 23h–23h59** | Só correção crítica, com PR revisado por **duas** pessoas | — |
| **Seg 23h59** (D20) | **Entrega** | — |


## 11. Quem faz o quê

WIP = 1 por pessoa. Quem para deixa no PR uma nota de 3 linhas (o que está verde, o que falta, o próximo comando). Ninguém aprova o próprio PR.

**Capacidade estimada** (horas de trabalho efetivo, a partir da enquete): Caio ~26 (sáb 14, dom 14, seg 4, menos ~6 de integração); Júlia ~27 (sáb 12, dom 9, seg 6); Raissa ~22; Thomaz ~29; João ~12; Guilherme ~14 efetivas; Arthur ~3.

| Pessoa | Sequência | Horas de ficha | Com o processo | Folga |
|---|---|---|---|---|
| **caio-nascime** (integrador até seg 12h) | NUC-05 → NUC-06 → PER-01 | 25–32 | 28–36 | **Acima** (~26). A NUC-06 não tem folga; o Caio sai da revisão de sábado de dia |
| **camposs04 (Júlia)** (integradora seg à tarde) | ENV-05 → LEI-03 → CLA-04 → (EXP-02) | 22–32 | 25–36 | Acima no pior caso; CLA-04 é `should` |
| **RaissaOliveira19** | NUC-07 → REV-02 → WEB-08 | 19–27 | 22–31 | Justa (~22); a REV-02 ocupa o domingo inteiro |
| **marrathomaz (Thomaz)** | LEI-02 → EXP-01 → HAR-07 → ENV-06 | 27–37 | 31–43 | **Acima** (~29); a ENV-06 é a primeira dele a cair |
| **jvsauma (João)** | FIX-01 → WEB-06 → CLA-03 → CAD-10 | 16–27 | 20–33 | **Acima** (~12); a CAD-10 é `should` e cai se ele não chegar à segunda com folga (ou passa ao Arthur) |
| **guin409 (Guilherme)** | CLA-02 → IA-07 → CAD-09 | 13–20 | 16–24 | **Acima** (~14 efetivas) com a IA-07; a CAD-09 (`should`) é a primeira a cair para Guilherme |
| **arthurlleite** | IA-07 (só se disser sim até sáb 18h); depois, se sobrar, a CAD-10 | 0–3 | 0–4 | — |

**Revisores por turno:** sáb dia **Júlia e Thomaz** (o Caio só se ninguém puder: ele escreve o caminho crítico); sáb noite Caio; dom manhã Thomaz e Raissa (inclui a NUC-06, até 12h); dom tarde e noite Júlia e Caio; seg manhã Caio e Thomaz; seg tarde Júlia e Thomaz.

**Válvulas:**
- NUC-05 não está `passing` no Corte A (H_PR + 7 h, no máximo sábado 23h) → dividir (9.1); os leitores começam em branch criada à mão.
- NUC-07 não está `passing` em H_PR + 8 h (23h) → as telas geram os tipos da branch dela; teto domingo 09h.
- NUC-06 não está `passing` domingo 12h → PER-01, CLA-02, CLA-03 e EXP-01 começam quando ela mergear; a REV-02 segue na branch de trabalho e só roda o `start` depois. (Começar PER-01, CLA-02 e CLA-03 ao meio-dia de domingo já é o caso normal.)
- PER-01 passou de domingo 24h → a REV-02 não espera: é `passing` sem a PER-01 (Parte A e C com dados semeados, Parte B contra a API falsa) e mergeia assim que passar; a PER-01 tem até o Corte C (segunda 06h). O fluxo completo (cliente responde → contador vê) é provado no ensaio e no cenário integrado, não no critério da ficha.
- LEI-03 passou de domingo 18h → a CLA-04 vai para quem estiver livre na segunda (Guilherme depois da CAD-09) ou cai.
- EXP-01 passou de segunda 06h → a HAR-07 monta a demo sem exportação e a WEB-08 espera; a exportação é mostrada pelo `/docs`. (A gravação da conta contábil do banco é da EXP-01: sem ela o `hx demo setup` pula esse passo e o c1 da HAR-07 não passa.)
- IA-07: o Arthur respondeu "sim" até sábado 18h → é dele; senão é de Guilherme (domingo à noite ou segunda de manhã). O Caio não pega.
- Segunda sem folga → caem, nesta ordem, ENV-06, CAD-10, CAD-09 (fica o comando) e CLA-04 (seção 15.1).
- `should` ou EXP-02 não mergeada até segunda 20h → fica fora da entrega.


## 12. Processo para caber no prazo

1. **Pré-requisitos (D-U)** antes de qualquer `start`.
2. **Integrador:** caio-nascime até seg 12h; camposs04 depois. Mantém a `developer` verde, roda `pnpm run gerar:api` depois de cada merge com rota e decide os cortes.
3. **Portão do `hx`:** o `start` exige as dependências `passing` no arquivo **local**. Depois de cada merge de fundação, todos fazem `git pull` na `developer` antes do próximo `start`.
4. **Dependências que o `hx` não vê** (8.1): o revisor confere no PR, antes de aprovar, que as fichas exigidas "no merge" já estão na `developer`.
5. **Plano curto:** `/planejar <ID>` lê `docs/contexto/<ID>.md`, este plano e, nos leitores, o `leitores_pdf.md`. Divergência com o código vira achado.
6. **Testes antes, sempre** (regra 3); **R16** para testes de outra ficha.
7. **Gerados em conflito:** regerar, nunca resolver à mão. `microcopy.md`: cada ficha só na sua seção (R20).
8. **`hx verify`:** ~7–8 min local sem o PR #150 (medido em 05/12: 801 testes em 6 min 41 s, sem o `ruff`); cada ficha de front acrescenta uma execução do Vitest. Prefira o CI e rode local antes do merge. No Windows, num clone. Os testes de front novos seguem o padrão atual (Vitest chamado por pytest, como a WEB-01).
9. **Status em cada corte** no grupo: "verde", "atrasa X h" ou "bloqueado por Y".
10. **Branches antigas:** `git fetch --prune` e `git branch -D` nas já mergeadas, antes de cada `start`.
11. **Critérios (R21):** quem transcreve as fichas confere que cada critério tem comando aceito e que nenhum nome de função se repete (o `hx` recusa a ficha).

---

## 4. Ordem de corte

### 15.1 Ordem de corte (primeiro a cair → último)

Reserva e sobra (não estão no PR de sábado): IA-08, EXP-02 sem resposta, ACE-08, ENV-07, WEB-09, IA-09. Das 20 fichas: ENV-06 → CAD-10 → CAD-09 (fica o comando) → CLA-04. As 16 `must` não caem; se uma atrasar, cai o que depende dela. Cortar a CLA-04 não quebra a HAR-07 (o c4 lê as camadas presentes).

