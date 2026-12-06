# Plan — IA-03 · Anonimizar também telefone, e-mail e chave Pix antes de enviar descrições à IA

**Status:** rascunho (aguardando respostas)
**Branch:** feat/IA-03-anonimizar-tambem-telefone-e-mail-e-chav · **Data:** 03/12/2026 · **Responsável:** marrathomaz
**Tasks:** planos/IA-03/tasks.md

## 1. A decidir (humano)
Pergunta 1 bloqueia o início da T1 (define o marcador exato exigido em c4). Perguntas 2 e 3 são de ATENÇÃO e seguem o padrão sugerido se não houver objeção.

| # | Pergunta | Gravidade | Sugestão de padrão | Decide |
|---|---|---|---|---|
| 1 | **RF-SEG-03/A2 (precedência):** quando CPF, CNPJ, telefone ou e-mail aparece após `PIX CHAVE`, entra o marcador específico (`[CPF]`, `[CNPJ]`, `[TELEFONE]`, `[EMAIL]`) ou `[CHAVE_PIX]`? | BLOQUEANTE | **Marcador específico vence**; `[CHAVE_PIX]` fica só para chave aleatória (EVP/UUID). Mantém coerência com IA-01 c1 (`PIX ENVIADO <CPF>` → `[CPF]`) e com o exemplo da RF-SEG-03/A1 (`PIX exemplo@exemplo.com` → `PIX [EMAIL]`), evita regra frágil dependente da palavra `CHAVE` e preserva sinal útil ao LLM (`[CPF]` vs `[CNPJ]`) sem vazar dado pessoal | líder (camposs04) + marrathomaz |
| 2 | Atualizar `docs/decisoes/DECISIONS.md` §9 (fechar RF-SEG-03/A2) e `docs/SECURITY.md` §5 (retirar "ainda não implementado") no PR da IA-03 ou em PR documental separado? (`SECURITY.md` exige CODEOWNERS.) | ATENÇÃO | Atualizar `DECISIONS.md` §9 e `SECURITY.md` §5 em PR documental separado após o merge, ou incluir no PR da IA-03 se o dono de `SECURITY.md` já for o revisor | líder (camposs04) |
| 3 | O exemplo fictício da `RF-SEG-03/A1` usa `TED TEL (00) 00000-0000 → TED TEL [TELEFONE]`, mas `TEL` não está em `operacao` de `preservation_lists.yaml` (no nível `estrito`, `TEL` vira `PESSOA_nnn`). Os exemplos da ficha não usam `TEL`. Manter a lista intocada na IA-03? | ATENÇÃO | Sim: manter `preservation_lists.yaml` sem alterações nesta ficha; incluir `TEL` apenas se aparecer em extratos reais (com fonte pública e conferência no IBGE) | marrathomaz |

Mudanças sugeridas na ficha (o humano aplica em PR, após responder à pergunta 1): trocar `[definir RF-SEG-03/A2]` em c4 pela referência à precedência decidida no plano.

## 2. Decisões tomadas pelo agente
Cada uma precisa de confirmação humana.

### D1 · Estender `replace_identifiers()` e `MARKERS` em `src/lastro/ai/anonymization.py`
- **Alternativas:** A) incluir `[TELEFONE]`, `[EMAIL]` e `[CHAVE_PIX]` em `MARKERS` e na etapa 1 (`replace_identifiers()`) · B) criar etapa separada em `service.py` · C) substituir durante `replace_names()`
- **Escolhida:** A — **motivo:** remove os novos dados em **todos** os níveis (`estrito`, `pessoas_protegidas` e `desligado`), garante que e-mail nunca passe pela troca de nomes (c2, pois `MARKERS` é classificado como `_KEEP`), protege automaticamente nomes de contas em `gateway.anonymize_accounts()` e faz `suggest_accounts()` cumprir c6 sem alterar `gateway.py` nem `service.py`.
- **Fontes:** conferido no código atual (`src/lastro/ai/anonymization.py`, `src/lastro/ai/gateway.py`).
- **Impacto:** T2, T3, T4 (c1–c6).
- [x] confirmar

### D2 · Ordem fixa das substituições em `replace_identifiers()` para evitar colisões
- **Alternativas:** A) `EMAIL → PIX_EVP → CNPJ_MASKED → CPF_MASKED → PHONE → CNPJ_DIGITS → CNPJ_ALPHANUMERIC → CPF_DIGITS → BRANCH → ACCOUNT` · B) anexar os três novos padrões ao final dos existentes
- **Escolhida:** A — **motivo:** B quebra em casos reais de colisão: (1) e-mail com 11 dígitos ou UUID antes do `@` seria cortado por CPF/EVP e vazaria o domínio; (2) UUID (EVP) pode conter blocos `4 dígitos-4 dígitos` (colisão com telefone `0000-0000`) ou 11 dígitos + 1 letra no bloco final de 12 caracteres (colisão com `_CPF_DIGITS`); (3) telefone com `+55` e 11 dígitos após espaço (`+55 11900000000`) viraria `+55 [CPF]` se `_CPF_DIGITS` rodasse antes, enquanto 11 dígitos soltos não casam com telefone e seguem virando `[CPF]` (c1).
- **Fontes:** análise direta das regexes de `src/lastro/ai/anonymization.py`.
- **Impacto:** T2, T3 (c1–c5).
- [x] confirmar

### D3 · Formas de telefone aceitas e fronteiras contra falsos positivos
- **Alternativas:** A) regex da biblioteca padrão (`re`) cobrindo exatamente as três formas da c1: (1) prefixo `+55` com DDD de 2 dígitos e 8 ou 9 dígitos, com ou sem espaços/parênteses/hífen (inclui formato E.164 de chave Pix `+5511900000000`); (2) DDD entre parênteses (2 dígitos, ou `0` + 2 dígitos) seguido de 8 ou 9 dígitos com ou sem hífen; (3) sem DDD, 8 ou 9 dígitos com hífen antes dos 4 últimos, bloqueando dígito+hífen antes e hífen+dígito depois · B) casar qualquer 8 a 11 dígitos soltos · C) adicionar biblioteca `phonenumbers` (Apache-2.0)
- **Escolhida:** A — **motivo:** B viola c5 (`DOC 900000000`) e colide com CPF; C adiciona dependência pesada sem dispensar heurística para separar código de transação. Aceitar qualquer 2 dígitos no DDD (incluindo `00`) acompanha o exemplo sintético da RF-SEG-03/A1 e o princípio da IA-01 D3 (errar para o lado seguro). CEP (`12345-678`), datas (`15/10/2026`, `05/11`), horas (`14:30`), valores (`1.234,56`, `19,50`), conta (`56789-0`) e códigos (`123456`, `900000000`) ficam intactos.
- **Fontes:** `features/IA-03.json` (c1, c5) e `docs/decisoes/DECISIONS.md` §9.
- **Impacto:** T1, T2 (c1, c5).
- [x] confirmar

### D4 · Padrões de e-mail e chave Pix aleatória (EVP)
- **Alternativas:** A) regex pragmática de e-mail (`local@dominio.tld`, aceitando `.`, `_`, `%`, `+`, `-` no usuário e subdomínios, sem consumir pontuação final como `.` ou `,`) e UUID canônico `8-4-4-4-12` hexadecimal em maiúsculas ou minúsculas, sem restringir nibble de versão/variante · B) restringir UUID estritamente à versão 4 · C) parser completo RFC 5322
- **Escolhida:** A — **motivo:** cobre `uuid4()` real e UUIDs sintéticos sem risco de falso positivo (IA-01 D3) e cobre os formatos de e-mail da c2 (`Fulano_Teste+loja@exemplo.com.br`) com `re` simples e legível.
- **Fontes:** `features/IA-03.json` (c2, c3).
- **Impacto:** T1, T3 (c2, c3).
- [x] confirmar

### D5 · Testes extras em `tests/ai/test_anonimizar_contato.py` além dos 6 da ficha
- **Alternativas:** A) apenas os 6 testes listados em `verificacao` · B) os 6 da ficha mais testes extras com nomes próprios para: níveis `pessoas_protegidas` e `desligado`, `+55` compacto E.164 e `+55` com 11 dígitos após espaço, colisões de UUID com padrões de CPF/telefone, e-mail com dígitos de CPF, 11 dígitos soltos continuando `[CPF]`, e nome de conta no gateway sem telefone/e-mail/EVP
- **Escolhida:** B — **motivo:** os 6 comandos do `hx feature verify IA-03` provam os critérios exatos e os extras travam regressões de ordem (D2) e de nível (D1), sem editar `test_anonimizar.py` nem `test_gateway_vazamento.py` (regra 3).
- **Fontes:** `AGENTS.md` (regra 3), `planos/IA-02/plan.md` (D6).
- **Impacto:** T1.
- [x] confirmar

## 3. Resumo e abordagem
Ampliar a etapa de identificadores de `anonymize()` (`src/lastro/ai/anonymization.py`) para substituir telefone (`[TELEFONE]`), e-mail (`[EMAIL]`) e chave Pix aleatória EVP (`[CHAVE_PIX]`) antes da pseudonimização de nomes e antes do envio ao gateway da IA, sem alterar assinaturas públicas nem quebrar os testes de IA-01, IA-02 e LEI-01.
1. T1: criar `tests/ai/test_anonimizar_contato.py` com os 6 testes da ficha (após resposta da pergunta 1) e os extras de D5; validar falhas esperadas e fazer o commit só-de-testes.
2. T2: incluir os 3 marcadores em `MARKERS` e implementar a detecção de telefone em `replace_identifiers()`, respeitando c1 e c5.
3. T3: implementar e-mail, chave Pix aleatória (EVP) e a precedência aprovada para `RF-SEG-03/A2` na ordem de D2, garantindo c2, c3, c4 e c6 (via `suggest_accounts()`).
4. T4: atualizar `docs/modulos/ai.md` e docstrings do módulo `ai` (e `DECISIONS.md`/`SECURITY.md` conforme resposta à pergunta 2).
5. T5: verificação final (`git diff`, `ruff`, `hx check-clean`, `hx verify`, `hx feature verify IA-03`).

## 4. Contexto encontrado
- **Código relacionado:** `src/lastro/ai/anonymization.py` (`MARKERS`, `replace_identifiers`, `_classify`, `anonymize_batch`), `src/lastro/ai/gateway.py` (`anonymize_accounts` já chama `replace_identifiers`), `src/lastro/ai/service.py` (`anonymize`, `suggest_accounts`), `src/lastro/ai/preservation_lists.yaml` (já contém todas as palavras de operação dos exemplos da IA-03: `PIX`, `ENVIADO`, `RECEBIDO`, `RECARGA`, `CELULAR`, `PAGTO`, `TED`, `CHAVE`, `COMPRA`, `CARTAO`, `IOF`, `DOC`, `BOLETO`, `TARIFA`). `prompt.py` e `provider.py` (IA-05) tratam marcadores entre colchetes de forma genérica e não precisam de mudança.
- **Dependências:** `IA-01` (`passing`) expõe `anonymize()` e `replace_identifiers()`; `IA-02` (`passing`) expõe `suggest_accounts()` e a porta `LLMClient`.
- **Planos lidos e conferência:**
  - `planos/IA-01/plan.md` (**rascunho**, "pronto para revisão", código integrado em #55) + `progress/IA-01.md`: `anonymize`, `replace_identifiers`, `MARKERS` e listas em YAML — **confere** (decisões do plan não foram formalmente aprovadas, vale o código).
  - `planos/IA-02/plan.md` (**aprovado**, caio-nascime, 25/11) + `progress/IA-02.md`: `suggest_accounts`, `LLMClient`, `LLMRequest`, `anonymize_accounts` usando `replace_identifiers` — **confere**.
  - Fora de `depende_de`: nenhum plano lido.
- **Entradas lidas em `docs/decisoes/DECISIONS.md`:** `ARQ-06` (aprovada: LLM só via `ai/` após anonimizar); `D-03`/`P-06` (aprovada: proteção de nomes configurável, identificadores sempre removidos); `RF-SEG-03/A1` (aprovada: marcadores `[TELEFONE]`, `[EMAIL]`, `[CHAVE_PIX]`); `RF-SEG-03/A2` (**pendente**: precedência de chave Pix — pergunta 1); entradas da `HAR-03` (`H1`–`H5`, `BD-07`) sem impacto na IA-03.
- **Reaproveitar:** `replace_identifiers`, `MARKERS`, `anonymize`, `suggest_accounts`, `ClientDescription`, `CandidateAccount`, `LLMClient`, `NameProtectionLevel`.
- **Não criar:** outro anonimizador, nova dependência externa, alteração na assinatura de `anonymize()` ou `suggest_accounts()`, alteração em `prompt.py`/`provider.py`.
- **Pesquisa externa:** sem pesquisa externa necessária (sem biblioteca nova; formatos definidos na ficha e em `DECISIONS.md`).

## 5. Decisões (já resolvidas)
- 26/11 · `RF-SEG-03/A1`: anonimização cobre telefone, e-mail e chave Pix com `[TELEFONE]`, `[EMAIL]` e `[CHAVE_PIX]` (`DECISIONS.md` §9, por camposs04).
- 18/11 · `D-03` e `ARQ-06`: gateway único em `src/lastro/ai/`, identificadores removidos em todos os níveis (`DECISIONS.md`).
- 03/12 . `[CHAVE_PIX]` fica só para chave aleatória (EVP/UUID). Mantém coerência com IA-01 c1 (`PIX ENVIADO <CPF>` → `[CPF]`) e com o exemplo da RF-SEG-03/A1 (`PIX exemplo@exemplo.com` → `PIX [EMAIL]`), evita regra frágil dependente da palavra `CHAVE` e preserva sinal útil ao LLM (`[CPF]` vs `[CNPJ]`) sem vazar dado pessoal (pergunta 1, Júlia e Thomaz).
- 03/12 . Atualizar `DECISIONS.md` §9 e `SECURITY.md` §5 em PR documental separado após o merge, ou incluir no PR da IA-03 se o dono de `SECURITY.md` já for o revisor (pergunta 2, Júlia).
- 03/12 . Sim: manter `preservation_lists.yaml` sem alterações nesta ficha; incluir `TEL` apenas se aparecer em extratos reais (com fonte pública e conferência no IBGE) (pergunta 3, Thomaz).


## 6. Avaliação da ficha
| # | Achado | Gravidade | Critério |
|---|---|---|---|
| 1 | Decisão aberta `[definir RF-SEG-03/A2]` sobre precedência entre `[CHAVE_PIX]` e `[CPF]`/`[CNPJ]`/`[TELEFONE]`/`[EMAIL]` (pergunta 1) | BLOQUEANTE | c4 |
| 2 | 6 critérios (> 4), fora da exceção F1; escopo concentrado em um arquivo puro (`anonymization.py`), não justifica dividir | ATENÇÃO | todos |
| 3 | Arquivo e funções de teste nomeados em português na ficha (`test_anonimizar_contato.py`); seguir a ficha por regra do `CODING_STANDARDS.md` §9 | ATENÇÃO | verificacao |
| 4 | `docs/SECURITY.md` §5 e `DECISIONS.md` §9 ficam desatualizados após entrega (pergunta 2) | ATENÇÃO | c1–c6 |
| 5 | Exemplo `TED TEL ...` na `RF-SEG-03/A1` usa `TEL`, ausente de `operacao` (pergunta 3; não afeta exemplos da ficha) | ATENÇÃO | c1 |
| 6 | Dependências `IA-01` e `IA-02` em `passing`; comandos `pytest` permitidos; exemplos sintéticos sem dado real | — | c1–c6 |

## 7. Riscos
- **Colisão entre regexes** (UUID com bloco `0000-0000` ou 11 dígitos + letra; e-mail com 11 dígitos; `+55` com 11 dígitos) → mitigado pela ordem fixa em D2 e travado pelos testes extras de D5.
- **Telefone com DDD sem parênteses e sem `+55`** (ex.: `PIX 11 90000-0000`) → os 9 dígitos com hífen ainda viram `[TELEFONE]`, ficando apenas o DDD de 2 dígitos (que sozinho não identifica a pessoa), evitando engolir números de dia/lote antes de códigos; documentar em `docs/modulos/ai.md`.
- **Quebra de regressão em `IA-01`, `IA-02` ou `LEI-01`** → rodar toda a pasta `tests/ai/` a cada task (T2–T4) e `hx verify` em T5.
- **Palavra colada ao identificador** (ex.: `EMAIL:a@b.com` → `EMAIL:[EMAIL]`) → passo 2 converte o token colado em pseudônimo (não vaza dado pessoal; documentar como limitação conhecida em `docs/modulos/ai.md`).

## 8. Aprovação
- [x] Perguntas BLOQUEANTES respondidas (pergunta 1 — RF-SEG-03/A2)
- [x] Decisões do agente confirmadas (D1 a D5)
- [x] Plan e tasks revisados por Thomaz em 03/12
