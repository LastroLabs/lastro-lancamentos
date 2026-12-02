# Tasks — HAR-06 · Preparar o material da demo

**Plan:** planos/HAR-06/plan.md · **Ficha:** features/HAR-06.json · **Contexto:** docs/contexto/HAR-06.md
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 (push do `demo_world`) → T3 em diante (sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c7
- **Regra de negócio:** o time precisa de um cadastro de teste pronto, igual para todos, e a banca precisa ver o sistema montado pelas rotas, a recusa do PDF, o texto que vai à IA e o acerto por origem.
- **Critérios de aceite:**
  - [ ] `tests/harness/test_demo_world.py` (c1, c2) e `tests/harness/test_demo_tools.py` (c3 a c7) com os nomes da ficha
  - [ ] c3 com API real em processo (banco `head` vazio) e `criar_escritorio` pelo comando da ADM-01; c4 com `Api` que falha se for chamada
  - [ ] Só dados inventados; CNPJ só de `cnpjs_dos_clientes`; TED do c6 lida do gabarito
  - [ ] Falham hoje pelo motivo certo (fixture e módulo inexistentes)
- **Pronto quando:** `pytest tests/harness/test_demo_world.py tests/harness/test_demo_tools.py -q` só com falhas esperadas

## [ ] T2 · `demo_world` (push assim que passar)
- **Critérios da ficha:** c1, c2
- **Critérios de aceite:**
  - [ ] Fixture `demo_world` em `tests/conftest.py`, escopo `function`, `DemoWorld` congelada com `database`, `settings`, ids por nome e `client_as`/`app_client`
  - [ ] Plano gravado como a CAD-05: versão 1 `publicado`, pais antes dos filhos, `codigo` sem pontos, `plano_atual_id`
  - [ ] Sem competência, link, envio nem transitória
- **Pronto quando:** c1 e c2 passam; branch empurrada e aviso no canal

## [ ] T3 · `setup` pela API
- **Critérios da ficha:** c3, c4
- **Critérios de aceite:**
  - [ ] Idempotente: segunda vez diz "O ambiente já está pronto. Nada foi alterado." e sai com 0
  - [ ] Para no primeiro status inesperado com "Não consegui <passo> (erro <status>). Nada mais foi feito." e saída 1
  - [ ] Sem `LASTRO_DEMO_SENHA`: "Defina a senha da demo na variável LASTRO_DEMO_SENHA." e saída 2, sem chamar a API; a senha nunca é impressa nem vai em argumento
- **Arquivos:** `tools/demo.py`
- **Pronto quando:** c3 e c4 passam

## [ ] T4 · PDF de recusa
- **Critérios da ficha:** c5
- **Critérios de aceite:** PDF 1.4 de uma página escrito à mão, `xref` com deslocamentos reais, sem data nem ID; igual byte a byte; `varrer` sem achados
- **Pronto quando:** c5 passa

## [ ] T5 · Prévia e placar
- **Critérios da ficha:** c6, c7
- **Critérios de aceite:**
  - [ ] `linhas_da_previa`: `"{n:>2} | {texto}"`, `anonimizar` injetada
  - [ ] `placar`: casa por (data, valor, descrição), código sem pontos, "Regra a/b · Histórico a/b · IA a/b · Transitória sem chute a/b · Total a/b"
- **Pronto quando:** c6 e c7 passam

## [ ] T6 · Subcomandos `hx demo` e documento
- **Critérios de aceite:**
  - [ ] `hx demo setup | pdf | preview | score` em `tools/harness.py`, carregando `tools/demo.py` só dentro do comando
  - [ ] `docs/modulos/harness.md`, seção "Demo" (comandos, `LASTRO_DEMO_SENHA`, `LASTRO_DEMO_API`, `demo_world`)
  - [ ] `hx demo setup` rodado uma vez de verdade (`docker compose up -d --wait`), resultado no progress
- **Pronto quando:** os quatro comandos respondem

## [ ] T7 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio, exceto o `demo_world` em `tests/conftest.py`, que é código da ficha (contexto §4.1)
  - [ ] `hx check-clean`, `hx verify` e `hx feature verify HAR-06` em OK
- **Pronto quando:** os três comandos do `hx` terminam com código 0
