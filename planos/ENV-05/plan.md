# Plan — ENV-05 · Aviso de período e avisos ao cliente

**Status:** aprovado (camposs04, 05/12/2026): perguntas 1 a 4 respondidas e D1 a D4 confirmadas
**Branch:** feat/ENV-05-aviso-de-periodo-e-avisos-ao-cliente · **Data:** 05/12/2026 · **Responsável:** camposs04
**Tasks:** planos/ENV-05/tasks.md

## 1. A decidir (humano)
Todas respondidas em 05/12; as regras resultantes estão na seção 5.

| # | Pergunta | Sugestão de padrão | Resposta (05/12) |
|---|---|---|---|
| 1 | Início depois do dia 1 **e** fim antes do último dia no mesmo arquivo: um aviso ou dois? O plano só dá o texto de cada lado. | **Um aviso** com as duas lacunas: "O extrato vai de 05/10/2026 a 20/10/2026. Se houve movimentação de 01/10 a 04/10 e de 21/10 a 31/10, envie também esses períodos." Fica num teste extra da T1, fora da `verificacao`. | **Sugestão aceita** (camposs04) |
| 2 | O arquivo declara só um lado (só `DTSTART` ou só `DTEND`): avisa? A regra 3 só diz "sem período declarado, não avisa". | Confere só o lado declarado. O lado que falta conta como coberto. | **Sugestão aceita** (camposs04) |
| 3 | Período declarado que passa do mês (ex.: `DTSTART` 25/09, sem nenhuma linha fora de 10/2026): avisa? | Não avisa. Conta como mês coberto, e as linhas já passaram pela recusa de mês errado. | **Avisa, ao contrário da sugestão** (camposs04). Não recusa: a recusa de mês errado continua valendo só para as linhas. Texto e combinação com lacuna na seção 5. |
| 4 | O `StatementResponse` ganhar `warnings` precisa de issue `contrato:` (regra 11 e contexto §4)? É uma resposta HTTP, não um contrato entre módulos, e já está registrada no plano v1.4 §6. | Sem issue: o registro do plano §6 vale como aviso, como na T13 do `DECISIONS.md`. Avisar a dona da WEB-06 (`UploadResult.tsx` mostra os avisos). | **Sugestão aceita** (camposs04 / caio-nascime): sem issue; aviso à WEB-06 pelo texto abaixo, enviado por camposs04 (nada postado no GitHub). |

**Texto para a dona da WEB-06** (pronto para enviar):
> Oi! A ENV-05 acrescenta `warnings: list[str]` à resposta de `POST /publico/{code}/statements` (`StatementResponse`). O campo vem sempre, como lista vazia quando não há aviso. Pode trazer o aviso de banco ausente, o de período incompleto ou fora do mês, e o de movimentações já recebidas, nessa ordem. Os textos já vêm prontos do back para mostrar ao cliente. O `UploadResult.tsx` pode listá-los depois da mensagem de sucesso. Os tipos chegam com o `pnpm run gerar:api` depois do merge. Os mocks do `web04_cliente.test.tsx` não quebram, mas vale incluir `warnings` neles na tua R16. Sem issue `contrato:` (registro no plano v1.4 §6).

Mudanças sugeridas na ficha (o humano aplica em PR):
- `features/ENV-05.json` c4: trocar a reticência pelo texto inteiro do plano §9.2 regra 2: "Este extrato tem movimentações de 11/2026, mas o envio é para 10/2026. Exporte de 01/10/2026 a 31/10/2026."
- `features/ENV-01.json` c6 (`exemplo.saida`) ainda traz "…Exporte o mês certo.". O comando não muda (o teste é atualizado por R16), mas o exemplo fica velho: trocar pelo texto novo, no mesmo PR.

## 2. Decisões tomadas pelo agente

### D1 · O cálculo do aviso fica em `uploads/service.py`, em funções privadas, no bloco do período
- **Alternativas:** A) funções privadas (`_` no nome) junto da recusa de mês errado · B) funções públicas `statement_period`/`month_period` · C) módulo novo em `uploads/`
- **Escolhida:** A. **Motivo:** o contexto §5 limita a ficha ao "bloco do período". A NUC-06 cria `statement_period` e `month_period` **no fim** do mesmo arquivo (plano §8.3). Com nomes públicos iguais, a NUC-06 teria conflito de nome e de trecho. Quando ela entrar, pode reaproveitar as privadas.
- **Fontes:** `lastro_onda_final/plano/plano_onda_final_v1_4.md` §8.3 (linhas da NUC-06 e da ENV-05)
- **Impacto:** T2, T3
- [x] confirmada (camposs04, 05/12)

### D2 · O último dia do mês sai de `calendar.monthrange`, da biblioteca padrão
- **Alternativas:** A) `calendar.monthrange` · B) dia 1 do mês seguinte menos um dia, com `datetime` · C) biblioteca externa (`dateutil`)
- **Escolhida:** A. **Motivo:** biblioteca padrão, uma linha, já trata ano bissexto. C traria dependência nova, e a R15 só permite dependência nova na NUC-05.
- **Fontes:** https://docs.python.org/3/library/calendar.html#calendar.monthrange (acesso em 05/12/2026)
- **Impacto:** T3
- [x] confirmada (camposs04, 05/12)

### D3 · `StatementResponse.warnings: list[str]` é obrigatório e sempre vem (lista vazia quando não há aviso)
- **Alternativas:** A) obrigatório, sem default · B) com default `[]` (sai opcional no `schema.d.ts`)
- **Escolhida:** A. **Motivo:** segue o `ChartLoadResponse.warnings` (`api/routes.py:241`), e a tela não precisa tratar campo ausente. Os mocks do Vitest (`web04_cliente.test.tsx:175`, `:210`, `:272`) são `Response.json` sem tipo, então o `tsc` não quebra. O ajuste deles fica com a WEB-06 (R16 `web04:98`).
- **Impacto:** T1 (corpo exato em `test_env02_envio_pelo_link_recebido` ganha `"warnings": []`), T4
- [x] confirmada (camposs04, 05/12)

### D4 · Ordem dos avisos: banco ausente → cobertura → FITIDs já recebidos
- **Alternativas:** A) a ordem em que cada conferência roda hoje · B) cobertura primeiro
- **Escolhida:** A. **Motivo:** não muda a posição dos avisos que já existem. Hoje o banco é conferido antes do mês e o FITID depois.
- **Impacto:** T3, c5
- [x] confirmada (camposs04, 05/12)

## 3. Resumo e abordagem
A ENV-05 aceita o extrato que cobre só parte do mês e avisa o que falta. A recusa de mês errado passa a dizer o período exato a exportar, e o cliente recebe os avisos na resposta do link.

1. T1: testes novos em `tests/uploads/test_uploads_period_warning.py` e atualização R16 de três asserts; commit só de testes.
2. T2: em `receive_statement`, a mensagem do `WRONG_PERIOD` troca "Exporte o mês certo." por "Exporte de 01/MM/AAAA a DD/MM/AAAA." (c4).
3. T3: logo depois da recusa de mês errado, compara `parsed.start_date`/`parsed.end_date` com o dia 1 e o último dia do mês e acrescenta o aviso em `warnings` (c1 a c3).
4. T4: `StatementResponse` ganha `warnings`, a rota repassa `received.warnings` e os gerados são regerados com `pnpm run gerar:api` (c5).
5. T5: `docs/modulos/uploads.md:41` deixa de dizer que não há aviso de período.
6. T6: verificação final.

## 4. Contexto encontrado
- **Lido (onda 4):** `lastro_onda_final/docs/contexto/ENV-05.md` e `README.md`; `plano_onda_final_v1_4.md` §2, §4 a §7, §8 (8.3), §9.2 e §17; `docs/decisoes/onda_final_para_colar.md`. A cópia do plano em `docs/contexto/` é idêntica à de `plano/` (conferido com `diff`).
- **`DECISIONS.md`:** a seção 17 (Onda final) já tem as decisões coladas (D-S na linha 349, observação do RF-ENV-03 na linha 382). **D-S** define o "parcial" do RF-ENV-03 como aceito com aviso, que é o c2/c3. **F3** cobre a ficha densa. A **nota de 05/12** diz que o #150 já foi mergeado (`345f6fb`), o que supera a D-U.
- **Dependências:** `depende_de` vazio, então não há plan de dependência para herdar.
- **Planos fora de `depende_de` (mesmo código):** `planos/ENV-01/plan.md` (aprovado; criou `receive_statement` e a ordem das conferências, que esta ficha preserva) e `planos/NUC-07/plan.md` (pronto para revisão; expôs `live_scope` em `public_routes.py:107`, sem mexer na rota de envio).
- **Conferência contexto × código (base `c5834d9`):**
  - `WRONG_PERIOD` recusa com "Exporte o mês certo." (`uploads/service.py:88-99`): **confere**.
  - `ReceivedStatement.warnings` existe com banco ausente e FITIDs (`contracts.py:60`, `service.py:79-81`, `:140-143`): **confere**.
  - `StatementResponse` sem `warnings` (`public_routes.py:64-67`): **confere**.
  - Asserts R16 em `test_uploads_public_link.py:193` e `test_uploads_receive.py:192`: **confere**. O corpo exato em `test_uploads_public_link.py:68-72`: **confere**.
  - `ParsedStatement.start_date`/`end_date` vêm de `DTSTART`/`DTEND` (`parsing/contracts.py:56-57`, `parsing/ofx.py:111-112`): **confere**.
  - O OFX sintético `EMP-1-01.ofx` declara 01/10 a 31/10 (`fixtures/ofx/`), então o c1 sai sem aviso novo: **confere**.
  - Conflito "NUC-05 × ENV-05 no mesmo sábado": **divergente**. A NUC-05 está `not_started` e o `service.py` ainda chama `read_ofx`. A ENV-05 deve mergear antes, e a NUC-05 faz o rebase.
- **Reaproveitar:** `_period` (`service.py:37`) para o "MM/AAAA"; a lista `warnings` já montada em `receive_statement`; `MISSING_BANK_WARNING` para o c5; helpers de `tests/uploads/conftest.py` e `env01_support.py` (`send`, `issue_link`, `ofx_bytes`, `scope_for`, `receive`).
- **Não criar:** contrato novo em `uploads/contracts.py` (o `warnings` já existe); `statement_period`/`month_period` públicas (são da NUC-06); texto do aviso no front (a WEB-06 mostra).
- **Base visual:** sem tela. A ficha é `uploads` com rota; não se aplica.
- **Pesquisa externa:** só a D2 (biblioteca padrão). Não há escolha de biblioteca a comparar.

## 5. Decisões (já resolvidas)
- 05/12 · D-S: "parcial" = aceito com aviso de cobertura incompleta (`DECISIONS.md` §17, caio-nascime)
- 05/12 · Não ignorar linhas de fora do mês; continua recusando (plano §9.2 regra 2)
- 05/12 · Sem período declarado, não avisa (plano §9.2 regra 3)
- 05/12 · **Lacuna dupla** (início depois do dia 1 e fim antes do último dia): um aviso só, com as duas lacunas: "O extrato vai de 05/10/2026 a 20/10/2026. Se houve movimentação de 01/10 a 04/10 e de 21/10 a 31/10, envie também esses períodos." (resposta 1, camposs04)
- 05/12 · **Lado só declarado:** confere só o lado declarado; o que falta conta como coberto e, no texto, aparece como o limite do mês (ex.: só `DTSTART` 05/10 → "vai de 05/10/2026 a 31/10/2026") (resposta 2, camposs04)
- 05/12 · **Período que passa do mês** (`DTSTART` antes do dia 1 ou `DTEND` depois do último dia): avisa, não recusa (resposta 3, camposs04, contra a sugestão). Texto proposto: "O extrato vai de 25/09/2026 a 31/10/2026, mas o envio é para 10/2026. Confira se exportou o período certo: de 01/10/2026 a 31/10/2026."
- 05/12 · **Passa do mês + lacuna do outro lado** (ex.: `DTSTART` 25/09, `DTEND` 20/10): um aviso só, que junta a primeira frase do caso anterior com a frase da lacuna: "O extrato vai de 25/09/2026 a 20/10/2026, mas o envio é para 10/2026. Se houve movimentação de 21/10 a 31/10, envie também esse período." Quando há lacuna, a frase "Confira se exportou…" sai, porque a lacuna já diz o que fazer. Regra geral: **no máximo um aviso de período por arquivo**, sempre na posição de cobertura da D4 (depois de banco ausente, antes de FITIDs).
- 06/12 · **Fora de escopo da ENV-05 (follow-up):** período declarado **totalmente fora do mês** do envio, com as linhas dentro do mês. Ex. da revisão do PR #178: `DTSTART` 05/11/2026 num envio de 10/2026 → o aviso sai confuso ("O extrato vai de 05/11/2026 a 30/11/2026, mas o envio é para 10/2026. Se houve movimentação de 01/10 a 31/10, …"). Estas regras e os testes não cobrem o caso; o código e os testes da ENV-05 não mudam por causa dele. Fica para uma ficha nova, que decide o texto (ou se recusa).

## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | O c4 usa reticência; o texto inteiro está só no plano §9.2. O teste usa o texto inteiro. | ATENÇÃO | c4 |
| 2 | Casos de borda sem regra: as duas lacunas juntas, um lado só declarado, período que passa do mês (perguntas 1 a 3) | ATENÇÃO | c2, c3 |
| 3 | O c5 junta dois casos (aviso de cobertura e banco ausente) num teste só. Dá para provar, mas uma falha não diz qual dos dois caiu. | ATENÇÃO | c5 |
| 4 | A ficha da ENV-01 (c6) e `docs/contexto/ENV-01.md:95` ficam com o texto velho | ATENÇÃO | c4 |
| 5 | `docs/modulos/uploads.md:41` diz "Não há … alerta de período faltando" e não está nos arquivos do contexto §5 | ATENÇÃO | c2, c3 |
| 6 | Mexe em `uploads` e `api`, com 5 critérios: coberto pela F3, não é achado de tamanho | — | — |
| 7 | Dados: só o OFX sintético, alterado em memória (`DTSTART`, `DTEND`, `DTPOSTED`, `BANKID`) | sem risco | todos |

## 7. Riscos
- R16 muda testes da ENV-01 → os três asserts mudam só no commit de testes, listados na T1. O revisor é o dono da ENV-01 (a própria camposs04) ou o integrador.
- Esquecer de regerar `openapi.json` e `schema.d.ts` → `test_api_demo_base.py` só compara `paths`, então não pega campo novo. A T4 exige `pnpm run gerar:api` e um diff dos gerados.
- Rebase com a NUC-05 (troca para `read_statement`) e a NUC-06 (funções no fim do arquivo) → D1 mantém o trecho no bloco do período, sem nomes públicos.
- O c2 com o OFX sintético: linhas entre 01/10 e 04/10 continuam no arquivo com `DTSTART` 05/10 → o aviso usa só o período declarado (regra 1). O teste não depende das datas das linhas.

## 8. Aprovação
- [x] Perguntas 1 a 4 respondidas (05/12)
- [x] Decisões do agente D1 a D4 confirmadas
- [x] Plan e tasks revisados por camposs04 em 05/12
