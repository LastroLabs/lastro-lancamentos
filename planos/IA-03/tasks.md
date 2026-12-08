# Tasks — IA-03 · Anonimizar também telefone, e-mail e chave Pix antes de enviar descrições à IA

**Plan:** planos/IA-03/plan.md · **Ficha:** features/IA-03.json
**Ordem:** aprovação humana do plan (incl. RF-SEG-03/A2) → T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios e casos de borda
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6
- **Regra de negócio (em linguagem simples):** antes de enviar descrições bancárias ao serviço de IA, telefones (com forma de telefone), e-mails e chaves Pix (aleatórias ou de documento/contato) precisam ser trocados por marcadores, sem alterar valores, datas, horas nem códigos de transação, e sem vazar no corpo enviado ao provedor.
- **Critérios de aceite:**
  - [ ] Existe um teste com cada nome exato de `verificacao` em `features/IA-03.json`: `test_telefone_vira_marcador`, `test_email_vira_marcador_sem_pseudonimo`, `test_chave_pix_aleatoria_vira_marcador`, `test_chave_pix_documento_ou_contato_nunca_sai_em_claro`, `test_valores_datas_e_codigos_preservados` e `test_requisicao_a_ia_sem_contato_nem_chave`
  - [ ] O teste do c4 valida a precedência exata confirmada para `RF-SEG-03/A2` (pergunta 1 do plan)
  - [ ] Inclui os testes extras de D5 (níveis `pessoas_protegidas` e `desligado`, `+55` compacto E.164, colisões de UUID/e-mail com CPF/telefone, 11 dígitos soltos continuando `[CPF]`, e nome de conta no gateway sem telefone/e-mail/EVP)
  - [ ] Todos os testes de comportamento novo (c1, c2, c3, c4, c6 e extras novos) falham antes da implementação pelo motivo certo (comportamento ausente); c5 serve como guarda de regressão
  - [ ] Só dados sintéticos (`uuid.uuid4()` gerado em execução, CPF/CNPJ gerados na hora, telefones fictícios `90000-0000`/`3000-0000`, e-mails em `@exemplo.com`)
- **Exemplos:**
  - `'PIX ENVIADO (11) 90000-0000'` → `'PIX ENVIADO [TELEFONE]'`
  - `'PIX RECEBIDO Fulano_Teste+loja@exemplo.com.br'` → `'PIX RECEBIDO [EMAIL]'` (sem `PESSOA_`/`EMPRESA_`)
  - `'PIX ENVIADO CHAVE <uuid4>'` (minúscula e maiúscula) → `'PIX ENVIADO CHAVE [CHAVE_PIX]'`
  - `'PIX CHAVE <CPF>'`, `'PIX CHAVE <CNPJ>'`, `'PIX CHAVE (11) 90000-0000'`, `'PIX CHAVE exemplo@exemplo.com'` → `'PIX CHAVE <marcador conforme RF-SEG-03/A2>'`
  - `'DOC 900000000'`, `'IOF 15/10/2026 14:30'`, `'COMPRA CARTAO R$ 1.234,56'` → idênticas ao original
  - `suggest_accounts` com provedor falso gravando o `LLMRequest` serializado → nenhum telefone, e-mail ou UUID original no corpo; contém `[TELEFONE]`, `[EMAIL]` e `[CHAVE_PIX]`
- **Arquivos:** `tests/ai/test_anonimizar_contato.py`
- **Reaproveitar:** `lastro.ai.service.anonymize`, `lastro.ai.service.suggest_accounts`, `lastro.ai.contracts.ClientDescription`, `CandidateAccount`, `NameProtectionLevel` · **Não criar:** chamadas de rede, fixtures manuais em `fixtures/`, edições em `tests/ai/test_anonimizar.py` ou `test_gateway_vazamento.py`
- **Fora do escopo:** código de produção em `src/`
- **Decisões relacionadas:** Pergunta 1 (RF-SEG-03/A2), D3, D4, D5
- **Pronto quando:** `docker compose run --rm dev pytest tests/ai/test_anonimizar_contato.py -q` falha apenas pelos comportamentos ausentes e `ruff check tests/ai/test_anonimizar_contato.py` está limpo

## [ ] T2 · Adicionar novos marcadores e detecção de telefone em `anonymization.py`
- **Critérios da ficha:** c1, c5 (e parte de telefone em c4 e c6)
- **Regra de negócio (em linguagem simples):** números de telefone fixo ou celular com formato reconhecível de telefone (DDD entre parênteses, `+55` na frente, ou 8/9 dígitos com hífen antes dos 4 últimos) saem da descrição como `[TELEFONE]` em qualquer nível de proteção, sem tocar em valores, datas, horas, códigos de transação nem em CPFs de 11 dígitos soltos.
- **Critérios de aceite:**
  - [ ] Constantes `PHONE_MARKER = "[TELEFONE]"`, `EMAIL_MARKER = "[EMAIL]"` e `PIX_KEY_MARKER = "[CHAVE_PIX]"` definidas e incluídas em `MARKERS`
  - [ ] Telefone reconhecido nas três formas de D3 (incluindo `+5511900000000` e `+55 11900000000`), executado antes de `_CPF_DIGITS` (D2)
  - [ ] Valores (`R$ 1.234,56`, `19,50`), datas (`15/10/2026`, `05/11`), horas (`14:30`), códigos (`123456`, `900000000`), CEPs (`12345-678`) e CPFs de 11 dígitos soltos permanecem com o comportamento esperado
  - [ ] Todos os testes existentes da IA-01 continuam passando
- **Exemplos:**
  - `'RECARGA CELULAR +55 11 90000-0000'` → `'RECARGA CELULAR [TELEFONE]'`
  - `'PAGTO +55 (11) 3000-0000'` → `'PAGTO [TELEFONE]'`
  - `'TED (11) 3000-0000'` → `'TED [TELEFONE]'`
  - `'PIX ENVIADO 90000-0000'` e `'PAGTO 3000-0000'` → `'PIX ENVIADO [TELEFONE]'` e `'PAGTO [TELEFONE]'`
  - `'PIX ENVIADO 11900000000'` (11 dígitos soltos) → `'PIX ENVIADO [CPF]'`
  - `'DOC 900000000'` e `'TARIFA 19,50'` → inalteradas
- **Arquivos:** `src/lastro/ai/anonymization.py`
- **Reaproveitar:** `MARKERS`, `replace_identifiers()`, `_classify()` · **Não criar:** biblioteca externa, função duplicada de anonimização
- **Fora do escopo:** detecção de e-mail e chave Pix aleatória (T3), alterações em `preservation_lists.yaml` ou `gateway.py`
- **Decisões relacionadas:** D1, D2, D3
- **Pronto quando:** `docker compose run --rm dev pytest tests/ai/test_anonimizar_contato.py::test_telefone_vira_marcador tests/ai/test_anonimizar_contato.py::test_valores_datas_e_codigos_preservados tests/ai/test_anonimizar.py -q` passa

## [ ] T3 · Adicionar detecção de e-mail, chave Pix aleatória (EVP) e precedência RF-SEG-03/A2
- **Critérios da ficha:** c2, c3, c4, c6
- **Regra de negócio (em linguagem simples):** endereços de e-mail viram `[EMAIL]` antes da troca de nomes (sem gerar `PESSOA_`/`EMPRESA_`), chaves Pix aleatórias em formato UUID (maiúsculas ou minúsculas) viram `[CHAVE_PIX]`, e chaves Pix que sejam CPF, CNPJ, telefone ou e-mail nunca saem em claro e recebem o marcador definido pela precedência aprovada; tudo isso chega anonimizado ao gateway da IA (`suggest_accounts`).
- **Critérios de aceite:**
  - [ ] E-mail substituído por `[EMAIL]` antes de EVP, CPF, CNPJ e telefone (D2), preservando pontuação de borda e sem gerar pseudônimo
  - [ ] Chave Pix aleatória (UUID `8-4-4-4-12` hex, maiúscula ou minúscula) substituída por `[CHAVE_PIX]` antes de telefone, CPF e CNPJ (D2)
  - [ ] Precedência da `RF-SEG-03/A2` (pergunta 1 confirmada) aplicada nos casos de `PIX CHAVE <documento ou contato>` preservando `'PIX CHAVE'`
  - [ ] `suggest_accounts()` não envia telefone, e-mail nem chave Pix ao `LLMClient` (tanto nas descrições quanto nos nomes de contas)
  - [ ] Nenhum texto original é gravado em log (`SECURITY.md` §5)
- **Exemplos:**
  - `'PIX ENVIADO exemplo.teste@exemplo.com'` → `'PIX ENVIADO [EMAIL]'`
  - `'PIX RECEBIDO Fulano_Teste+loja@exemplo.com.br'` → `'PIX RECEBIDO [EMAIL]'`
  - `'PIX ENVIADO CHAVE f47ac10b-58cc-4372-a567-0e02b2c3d479'` (e em maiúsculas) → `'PIX ENVIADO CHAVE [CHAVE_PIX]'`
  - `'PIX ENVIADO CHAVE 12345678-1234-4372-1234-a12345678901'` (colisão com telefone e CPF) → `'PIX ENVIADO CHAVE [CHAVE_PIX]'`
  - `'PIX CHAVE <CPF/CNPJ/telefone/e-mail>'` → `'PIX CHAVE <marcador conforme RF-SEG-03/A2>'`
- **Arquivos:** `src/lastro/ai/anonymization.py`
- **Reaproveitar:** `replace_identifiers()`, `anonymize()`, `suggest_accounts()`, `gateway.anonymize_accounts()` · **Não criar:** nova porta de IA, mudanças em `prompt.py` ou `provider.py`
- **Fora do escopo:** edição de testes em `tests/`, novas palavras em `preservation_lists.yaml`
- **Decisões relacionadas:** Pergunta 1 (RF-SEG-03/A2), D1, D2, D4
- **Pronto quando:** `docker compose run --rm dev pytest tests/ai/ -q` passa inteiro

## [ ] T4 · Atualizar documentação do módulo `ai` e docstrings
- **Critérios da ficha:** c1, c2, c3, c4, c5, c6 (alinhamento documental, `ARCHITECTURE.md` §9)
- **Regra de negócio (em linguagem simples):** a documentação técnica do módulo `ai` deve refletir os três novos marcadores, as formas aceitas de telefone, a precedência fechada em `RF-SEG-03/A2` e as limitações conhecidas.
- **Critérios de aceite:**
  - [ ] `docs/modulos/ai.md` atualizado nas tabelas "O que sai e o que fica" (IA-01) e "O que vai na requisição" (IA-02), além de armadilhas (telefone sem parênteses/`+55` e palavra colada a marcador)
  - [ ] Docstrings de `src/lastro/ai/anonymization.py`, `src/lastro/ai/contracts.py` (`NameProtectionLevel.OFF`) e `src/lastro/ai/service.py` (`anonymize`) refletem telefone, e-mail e chave Pix
  - [ ] `docs/decisoes/DECISIONS.md` §9 e `docs/SECURITY.md` §5 atualizados apenas se autorizado na pergunta 2 do plan
  - [ ] Nenhum dado real ou segredo na documentação
- **Exemplos:** tabela de `docs/modulos/ai.md` listando `[TELEFONE]`, `[EMAIL]` e `[CHAVE_PIX]` com níveis "todos" e exemplos sintéticos
- **Arquivos:** `docs/modulos/ai.md`, `src/lastro/ai/anonymization.py`, `src/lastro/ai/contracts.py`, `src/lastro/ai/service.py` (e, se autorizado na pergunta 2, `docs/decisoes/DECISIONS.md` e `docs/SECURITY.md`)
- **Reaproveitar:** estrutura existente de `docs/modulos/ai.md` · **Não criar:** novo documento fora de `docs/modulos/`
- **Fora do escopo:** alterar código de negócio além de docstrings, alterar `tests/` ou `features/IA-03.json`
- **Decisões relacionadas:** Pergunta 2, D1, D3
- **Pronto quando:** `docker compose run --rm dev ruff check src/lastro/ai tests/ai` e `docker compose run --rm dev pytest tests/ai -q` terminam com código 0

## [ ] T5 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio (nenhum teste alterado após T1)
  - [ ] `ruff check .` e `ruff format --check src/lastro/ai tests/ai/test_anonimizar_contato.py` limpos
  - [ ] `hx check-clean` (preferencialmente com `LASTRO_NOMES_PROIBIDOS` definida) em OK
  - [ ] `hx verify` em OK
  - [ ] `hx feature verify IA-03` executa os 6 comandos da ficha e grava `passing`
- **Pronto quando:** os comandos `hx check-clean`, `hx verify` e `hx feature verify IA-03` terminam com código 0
