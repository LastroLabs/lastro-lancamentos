# Tasks — LEI-01 · Ler o extrato OFX de qualquer banco e preservar as palavras contábeis na anonimização

**Plan:** planos/LEI-01/plan.md · **Ficha:** features/LEI-01.json · **Contexto:** docs/contexto/LEI-01.md
**Ordem:** T0 contrato (push) → T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sem editar `tests/`)

---

## [ ] T0 · Publicar o contrato
- **Critérios de aceite:**
  - [ ] `src/lastro/parsing/contracts.py` com `ParsedTransaction`, `ParsedStatement` e `UnreadableStatementError` (D2)
  - [ ] `src/lastro/parsing/service.py::read_ofx` levanta `NotImplementedError`
  - [ ] Commit e push antes dos testes, para ENV-01 e CLA-01 empilharem
- **Pronto quando:** `python -c "from lastro.parsing.service import read_ofx"` funciona no container

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1 a c10 (c11 são os testes da IA-01 e da IA-02, sem edição)
- **Regra de negócio:** o cliente manda o OFX que o banco exporta; o sistema tira dele as movimentações exatas, em centavos, ou diz em português o que está errado. Antes de mandar o texto à IA, as palavras de contabilidade ficam legíveis e os nomes continuam escondidos.
- **Critérios de aceite:**
  - [ ] `tests/parsing/test_parsing_ofx.py` com os 7 nomes de c1 a c7; `tests/ai/test_ai_preservation_demo.py` com os 3 nomes de c8 a c10
  - [ ] c1 lê `ofx/EMP-1-01.ofx` e compara com `gabaritos/EMP-1-01.json` de `synthetic_fixtures_dir`
  - [ ] c2, c3, c6, c7 montam OFX mínimo em memória; o erro de c2 e de c3 confere a linha da tag
  - [ ] c10 lê a TED do gabarito, sem CPF/CNPJ literal
  - [ ] Falham hoje pelo motivo certo (`NotImplementedError` e palavras fora da lista)
- **Arquivos:** `tests/parsing/test_parsing_ofx.py`, `tests/ai/test_ai_preservation_demo.py`
- **Pronto quando:** `pytest tests/parsing tests/ai/test_ai_preservation_demo.py -q` só com falhas esperadas

## [ ] T2 · Formato e codificação
- **Critérios da ficha:** c4, c5
- **Regra de negócio:** o formato é decidido pelo conteúdo, nunca pela extensão; acento não pode virar lixo.
- **Critérios de aceite:**
  - [ ] `%PDF` (depois de BOM e espaços) → mensagem de PDF; vazio ou sem `OFXHEADER`/`<OFX>` → "não é OFX"
  - [ ] `CHARSET:1252` → cp1252; `ENCODING:UTF-8` → UTF-8; sem os dois → UTF-8 e, se falhar, cp1252
  - [ ] `CCSTMTRS` (cartão) → "não é OFX"
- **Arquivos:** `src/lastro/parsing/ofx.py`, `service.py`
- **Pronto quando:** c4 e c5 passam

## [ ] T3 · Tags, valor, data, descrição, banco e saldo
- **Critérios da ficha:** c1, c2, c3, c6, c7
- **Critérios de aceite:**
  - [ ] Valor `^[+-]?\d+([.,]\d{1,2})?$` → centavos por texto; fora disso, recusa com a linha da tag; nada de `float`
  - [ ] Data pelos 8 primeiros dígitos; inválida → recusa com a linha
  - [ ] Descrição `NAME MEMO` (um só se iguais), espaços colapsados; `FITID` → `external_id`
  - [ ] `BANKID` em 3 dígitos ou `None`; `LEDGERBAL` ausente → `None`
  - [ ] Mais de um `STMTRS` → "mais de uma conta"; nenhum `STMTTRN` → "não tem movimentações"
  - [ ] `\r\n` e `\n` dão o mesmo resultado
- **Pronto quando:** `pytest tests/parsing -q` passa

## [ ] T4 · Lista de preservação
- **Critérios da ficha:** c8, c9, c10, c11
- **Critérios de aceite:**
  - [ ] 11 palavras novas em `operacao`, com as fontes de D3 e `revisado: pendente`
  - [ ] ALUGUEL e ENERGIA movidas de `atividade` para `operacao`, com a fonte CNAE que já têm
  - [ ] SOCIO fora; nenhuma palavra repetida entre listas
  - [ ] `git diff developer -- tests/ai/test_anonimizar.py tests/ai/test_gateway_vazamento.py` vazio
- **Arquivos:** `src/lastro/ai/preservation_lists.yaml`
- **Pronto quando:** `pytest tests/ai -q` passa

## [ ] T5 · Documentação, contrato e verificação
- **Critérios de aceite:**
  - [x] `docs/modulos/parsing.md` (contrato, regras e mensagens) e linha `parsing → uploads` no `ARCHITECTURE.md` §6
  - [x] Issue `contrato:` #121 do `ParsedStatement`, avisando ENV-01 (camposs04) e CLA-01 (guin409)
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio; `hx check-clean`, `hx verify` e `hx feature verify LEI-01` em OK
- **Pronto quando:** os três comandos do `hx` terminam com código 0
