# Tasks — FIX-01 · Correções herdadas

**Plan:** planos/FIX-01/plan.md · **Ficha:** features/FIX-01.json
**Ordem:** T1 → revisão humana dos testes → commit só-de-testes (anotar o hash) → T2 em diante (sessão nova, sem editar `tests/`)

---

## [ ] T1 · Escrever os testes dos critérios
- **Critérios da ficha:** c1, c2 (o c3 já tem seus testes; ver T4)
- **Regra de negócio (em linguagem simples):** (c1) uma leitura do cadastro que recebe um id que não é texto (vazio ou número) deve responder "nada encontrado" e não derrubar o fluxo. (c2) o que está no `.env` para link, tentativas e tamanho do envio precisa chegar à API dentro do contêiner; se o `.env` não tiver a variável, valem os padrões.
- **Critérios de aceite:**
  - [ ] c1: `git cherry-pick 2a10ae6` aplica sem editar o teste `test_cla01_leituras_ignoram_ids_de_tipo_errado` (arquivo `tests/registry/test_registry_reads_for_modules.py`); autoria preservada
  - [ ] c2: existe `tests/harness/test_compose_env.py::test_fix01_c2_variaveis_chegam_conteiner`
  - [ ] O teste do c2 lê o `docker-compose.yml`, resolve `${VAR:-padrão}` com um mapa de ambiente do próprio teste (nunca o `.env` real), instancia `Settings` com esse resultado e confere os três campos
  - [ ] Com `LASTRO_ENVIO_MB=1` no mapa → `upload_max_mb == 1`; com `LASTRO_LINK_DIAS=3` → `link_days == 3`; com `LASTRO_LINK_TENTATIVAS=5` → `link_attempts == 5`
  - [ ] Com o mapa vazio → `7`, `20` e `20`, iguais aos padrões de `Settings`; nada chega vazio ao `Settings`
  - [ ] Cada chave do `environment` do `api` referencia a variável de mesmo nome (pega erro de digitação)
  - [ ] Os dois falham hoje pelo motivo certo: c1 com `TypeError`; c2 porque as chaves faltam no `api`
  - [ ] Só dados inventados (`DATABASE_URL` de teste com senha falsa, sem `postgres://` literal fora do mapa do teste, para não acionar `hx check-clean`)
- **Exemplos:** mapa `{"LASTRO_ENVIO_MB": "1"}` → `Settings().upload_max_mb == 1`; mapa `{}` → `link_days == 7`, `link_attempts == 20`, `upload_max_mb == 20`; `list_ledger_accounts(None, None, "00000000-0000-4000-8000-000000000001")` → `[]`
- **Arquivos:** `tests/registry/test_registry_reads_for_modules.py` (cherry-pick), `tests/harness/test_compose_env.py` (novo)
- **Reaproveitar:** padrão de `tests/core/test_ambiente.py` (`yaml.safe_load`, leitura do `environment` como mapa ou lista) · **Não criar:** chamada ao CLI `docker`; leitura do `.env` real
- **Fora do escopo:** código de produção; o teste do c3 (ver T4)
- **Decisões relacionadas:** D1, D2, D4 (plan.md)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_registry_reads_for_modules.py tests/harness/test_compose_env.py -q` mostra só as duas falhas esperadas; commit só de testes feito e hash anotado em `progress/FIX-01.md`

## [ ] T2 · Trazer a correção das leituras do `registry` (c1)
- **Critérios da ficha:** c1
- **Regra de negócio (em linguagem simples):** `list_ledger_accounts`, `partner_names`, `lock_client` e `get_rule_accounts` convertem os ids para UUID. Hoje só tratam `ValueError`; id vazio dá `TypeError` e id numérico dá `AttributeError`. Passam a devolver o valor neutro (lista vazia, dicionário vazio, nada travado), como já faz `current_suggestions`.
- **Critérios de aceite:**
  - [ ] `git cherry-pick c16e44c` aplica limpo; só `src/lastro/registry/service.py` muda (4 linhas, `except TypeError, ValueError, AttributeError:`)
  - [ ] Nenhum outro trecho do arquivo é tocado (a NUC-06 edita o mesmo arquivo depois)
  - [ ] `ruff check` limpo no arquivo
- **Exemplos:** id de escritório `None` → `[]`; id de cliente `123` → `{}` em `get_rule_accounts`; `lock_client` com id inválido → `None`, sem tocar no banco; UUID válido → comportamento de antes
- **Arquivos:** `src/lastro/registry/service.py`
- **Reaproveitar:** o mesmo padrão de `classification/service.py:184` · **Não criar:** função auxiliar nova de conversão
- **Fora do escopo:** mudar a assinatura das leituras; tratar outras funções do módulo
- **Decisões relacionadas:** D4 (plan.md)
- **Pronto quando:** `docker compose run --rm dev pytest tests/registry/test_registry_reads_for_modules.py -q` passa

## [ ] T3 · Passar as três variáveis ao serviço `api` (c2)
- **Critérios da ficha:** c2
- **Regra de negócio (em linguagem simples):** o serviço `api` só enxerga as variáveis listadas em `environment`. As três (validade do link, tentativas por IP, tamanho máximo do envio) existem no `.env.example` e em `Settings`, mas o compose não as repassa; mudar o `.env` não tem efeito no contêiner.
- **Critérios de aceite:**
  - [ ] `environment` do `api` ganha `LASTRO_LINK_DIAS: ${LASTRO_LINK_DIAS:-7}`, `LASTRO_LINK_TENTATIVAS: ${LASTRO_LINK_TENTATIVAS:-20}` e `LASTRO_ENVIO_MB: ${LASTRO_ENVIO_MB:-20}`, cada uma com comentário curto no estilo do arquivo (ACE-05, ENV-01), em inglês como os vizinhos
  - [ ] Nenhuma outra linha do compose muda; o `.env.example` não muda
  - [ ] `test_ambiente.py` continua verde (não aceita senha ou URL literal)
  - [ ] Evidência manual para a nota do PR (não é critério): `.env` com `LASTRO_ENVIO_MB=1`, `docker compose config` mostra `LASTRO_ENVIO_MB: "1"` no `api` e, com a pilha no ar, `docker compose exec api python -c "from lastro.core.config import Settings; print(Settings().upload_max_mb)"` imprime `1`. Não colar o `.env`
- **Exemplos:** `.env` com `LASTRO_ENVIO_MB=1` → `1`; `.env` sem a variável → `20`; `LASTRO_ENVIO_MB=25` → `Settings` recusa (`le=20`), igual a hoje
- **Arquivos:** `docker-compose.yml`
- **Reaproveitar:** o padrão de `LASTRO_CONVITE_HORAS` · **Não criar:** novo `.env` de exemplo
- **Fora do escopo:** repassar outras variáveis; mexer no serviço `dev`
- **Decisões relacionadas:** D1, D2 (plan.md)
- **Pronto quando:** `docker compose run --rm dev pytest tests/harness/test_compose_env.py::test_fix01_c2_variaveis_chegam_conteiner -q` passa

## [ ] T4 · Medir e, se preciso, corrigir a instabilidade da WEB-05 (c3)
- **Critérios da ficha:** c3
- **Regra de negócio (em linguagem simples):** `test_web05_classificar_de_novo` e `test_web05_erros_em_portugues` falhavam às vezes dentro do `hx verify` e passavam sozinhos. O #150 já corrigiu uma causa provável (testes do front em vários processos, agora no mesmo grupo do xdist). Resta provar que ficou estável e, se ainda falhar, achar a causa e corrigir pequeno, sem copiar o #150.
- **Critérios de aceite:**
  - [ ] Passo 1, medir: 20 execuções seguidas de `docker compose run --rm dev pytest tests/web -q`, e 3 `hx verify` completos (carga real). Anotar em `progress/FIX-01.md` quantas passaram e a duração de cada; só contagens, sem dado real
  - [ ] Passo 2, só se alguma falhar: guardar a mensagem do Vitest da falha e dizer em uma frase a causa (candidatas, a confirmar: `findBy*` com prazo padrão de 1 s sob carga em quadro de 30 linhas; consultas por papel lentas no jsdom; 2 execuções de Vitest ao mesmo tempo). Não mudar nada antes de reproduzir
  - [ ] Passo 3, só se reproduzir: correção mínima, preferindo fora de `tests/` (ex.: prazo de espera em `web/vite.config.ts`). Se a causa estiver em `tests/web/conftest.py` ou `web/tests/web05_revisao.test.tsx`, **parar e pedir aprovação** (decisão 2 do plan, seção 5): vira commit só de testes novo, revisado por Caio
  - [ ] Passo 4: repetir as 20 execuções após a correção; zero falhas
  - [ ] Se nada falhar nas 20 + 3, nenhuma mudança de código; a prova vai na nota do PR (decisão 1 do plan, seção 5)
- **Exemplos:** 20 de 20 verdes → c3 fecha com evidência; 19 de 20 → reproduziu, ir ao passo 2
- **Arquivos:** `progress/FIX-01.md`; só se necessário: `web/vite.config.ts` (ou outro, após aprovação)
- **Reaproveitar:** `tests/web/conftest.py::vitest_run` (um `pnpm install` e um Vitest por sessão) · **Não criar:** segundo runner de Vitest; cópia do #150
- **Fora do escopo:** acelerar o `hx verify`; novos testes do front; outros testes instáveis
- **Decisões relacionadas:** D3 (plan.md); `DECISIONS.md` §17 W2 e W3
- **Pronto quando:** `docker compose run --rm dev pytest tests/web -q` passa 20 vezes seguidas

## [ ] T5 · Verificação final
- **Critérios de aceite:**
  - [ ] `git diff <hash-dos-testes> -- tests/` vazio (exceto commit extra aprovado na T4)
  - [ ] `ruff check .` limpo
  - [ ] `hx check-clean` e `hx verify` em OK
  - [ ] `hx feature verify FIX-01` grava `passing`
  - [ ] Nota do PR com 3 linhas (o que está verde, o que falta, próximo comando), a evidência manual do c2 e as 20 execuções da WEB-05; template de `.github/`
- **Pronto quando:** os três comandos do `hx` terminam com código 0
