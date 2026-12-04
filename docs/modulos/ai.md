# Módulo `ai`: anonimização antes da IA (IA-01, IA-03)

`src/lastro/ai/` é o único lugar que chama um LLM (ARQ-06). Antes de qualquer envio, o texto
passa por `anonymize()`. Os documentos antigos chamam essa função de `anonimizar()`; no código o
nome é em inglês (CODING_STANDARDS §1). Decisões em `planos/IA-01/plan.md` e
`planos/IA-03/plan.md`.

## Uso

```python
from lastro.ai.service import anonymize

anonymize(descricoes_do_cliente, partners=nomes_dos_socios)
```

- Recebe as descrições **de um cliente** e devolve na mesma ordem.
- O pseudônimo (`PESSOA_nnn`, `EMPRESA_nnn`) é estável **dentro da chamada**. Duas chamadas
  podem dar números diferentes para o mesmo nome: mande o lote do cliente de uma vez (IA-02, c3).
- `partners`: nomes dos sócios cadastrados. Nome truncado no extrato (um é prefixo do outro, com
  6+ caracteres) recebe o pseudônimo do sócio.

## O que sai e o que fica

| Entrada | Saída | Níveis |
|---|---|---|
| CPF (com, sem ou com máscara parcial `***.123.456-**`) | `[CPF]` | todos |
| CNPJ numérico ou alfanumérico, DV certo ou errado | `[CNPJ]` | todos |
| `AG 1234`, `AGENCIA:0001` | `[AGENCIA]` | todos |
| `C/C 56789-0`, `CC:1122-3`, `CONTA 98765-4` | `[CONTA]` | todos |
| Telefone com forma de telefone: `+55` (`+55 11 90000-0000`, `+5511900000000`), DDD entre parênteses (`(11) 90000-0000`, `(011) 3000-0000`) ou 8/9 dígitos com hífen antes dos 4 últimos (`90000-0000`, `3000-0000`) | `[TELEFONE]` | todos |
| E-mail (`exemplo.teste@exemplo.com`, `Fulano_Teste+loja@exemplo.com.br`) | `[EMAIL]` | todos |
| Chave Pix aleatória (EVP, UUID `8-4-4-4-12` hex, maiúscula ou minúscula) | `[CHAVE_PIX]` | todos |
| Contraparte (pessoa ou empresa) | `PESSOA_nnn` ou `EMPRESA_nnn` | `estrito`, `pessoas_protegidas` |
| Palavra de atividade (`POSTO`, `FARMACIA`) | em claro | só `pessoas_protegidas` |
| Palavra de operação, número, data, valor | em claro | todos |

- **Precedência de chave Pix (`RF-SEG-03/A2`):** quando a chave Pix é CPF, CNPJ, telefone ou
  e-mail (ex.: `PIX CHAVE (11) 90000-0000`, `PIX CHAVE exemplo@exemplo.com`), entra o marcador
  específico (`[CPF]`, `[CNPJ]`, `[TELEFONE]` ou `[EMAIL]`). `[CHAVE_PIX]` fica só para chave
  aleatória (EVP/UUID).
- **Fronteira de telefone:** códigos sem forma de telefone (ex.: `DOC 900000000`, `BOLETO
  12345-678`, `DOC 12-90000-0000`, `DOC 90000-0000-1`) permanecem inalterados; 11 dígitos soltos
  seguem como `[CPF]`.

## Configuração

| Variável | Valores | Padrão |
|---|---|---|
| `NAME_PROTECTION_LEVEL` | `estrito`, `pessoas_protegidas`, `desligado` | `estrito` (D-03) |

Valor desconhecido faz o `create_app()` falhar com "Nível de proteção de nomes inválido: ...".
A API não sobe sem proteção de nomes.

## Listas (`src/lastro/ai/preservation_lists.yaml`)

- `operacao`: ficam em claro. Fonte é documento público (BCB, Planalto, gov.br) onde a palavra
  aparece inteira, com data de acesso.
- `atividade`: em claro só no nível intermediário. Fonte é a subclasse CNAE 2.3 que tem a palavra
  (singular ou plural) na descrição ou nas observações, conferida na API do IBGE.
- `conflito`: palavra de atividade que também é prenome no Censo 2010 (API de nomes do IBGE).
  Nunca fica em claro.
- `revisado`: handle de quem conferiu a fonte, ou `pendente`.

Para incluir palavra: confira a fonte, escreva-a em maiúsculas sem acento, procure-a na API de
nomes do IBGE (se aparecer, vai para `conflito`) e rode
`pytest tests/ai/test_anonimizar.py -q`.

## Armadilhas

- **Contraparte é o que sobra.** Toda palavra que não está em `operacao` (nem é número, data,
  valor ou marcador) vira parte de um nome. Palavra de extrato que falta na lista (ex.: `DEB`) é
  escondida junto com o nome: piora a classificação, não a privacidade. Corrija na lista.
- **Nome igual a palavra de operação sai em claro** (ex.: o prenome `TED`). Risco aceito no plan.
- **Pessoa ou empresa:** empresa quando há sufixo societário (`LTDA`, `SA`, `S/A`, `EIRELI`,
  `SLU`, `CIA`) ou palavra de atividade. `ME`, `MEI`, `EPP` e `EI` saem do nome e não decidem.
  Se o mesmo nome aparece sozinho em outra descrição do lote, ele é pessoa em todas.
- **Palavra colada** (`POSTOTESTE`) nunca casa com a lista: vira pseudônimo inteiro.
- **Telefone com DDD sem parênteses e sem `+55`** (ex.: `PIX 11 90000-0000`): os 8 ou 9 dígitos
  com hífen viram `[TELEFONE]`, ficando apenas o DDD de 2 dígitos (que sozinho não identifica a
  pessoa), para evitar engolir números de dia ou lote antes de códigos.
- **Palavra colada a marcador** (ex.: `EMAIL:a@b.com` → `EMAIL:[EMAIL]`): o identificador sai na
  etapa 1, mas o token colado é convertido em pseudônimo na etapa 2 (não vaza dado pessoal).
- **Sem log:** este módulo não registra o texto original. Log do que vai à IA só com o texto já
  anonimizado (SECURITY.md §5).

# Gateway ao serviço de IA (IA-02)

`suggest_accounts()` é a única entrada para pedir à IA a conta de uma movimentação. Decisões em
`planos/IA-02/plan.md` (D1 a D8). Contrato `ai → classification`, versão 0 (`ARCHITECTURE.md` §6).

## Uso

```python
from lastro.ai.contracts import CandidateAccount, ClientDescription
from lastro.ai.service import suggest_accounts

sugestoes = suggest_accounts(
    [ClientDescription(firm_id, client_id, descricao, valor_centavos), ...],
    llm_client=adaptador,                      # implementa LLMClient
    accounts_by_client={(firm_id, client_id): (CandidateAccount("4.1.01", "Aluguel"), ...)},
    partners_by_client={(firm_id, client_id): ("NOME DO SOCIO",)},
)
```

- Devolve uma conta (código) ou `None` ("não sei") por item, na ordem da entrada.
- Agrupa por `(firm_id, client_id)`: **cada requisição leva um único cliente**; o mesmo
  `client_id` em dois escritórios gera duas requisições. Cada cliente passa por um `anonymize()`.
- Lista vazia devolve `[]` sem chamar o serviço. Cliente sem contas não é enviado: `None`.
- O nível de proteção de nomes é lido uma vez, antes de qualquer chamada. Nível inválido falha
  sem chamar o serviço.
- `amount_cents` só aceita `int` (centavos, com sinal). `float` e `bool` dão `TypeError`.

## O que vai na requisição (`LLMRequest`)

| Campo | Conteúdo |
|---|---|
| `entries[].description` | descrição já anonimizada (IA-01, IA-03): sem CPF, CNPJ, telefone, e-mail, chave Pix, agência e conta; nomes como `PESSOA_nnn`/`EMPRESA_nnn` |
| `entries[].amount_cents` | valor **exato** em centavos, com sinal (D8) |
| `accounts[].code` | código da conta, sem alteração |
| `accounts[].name` | nome da conta sem documentos, telefone, e-mail, chave Pix, agência, conta e sem nomes de sócios cadastrados (D7, opção B; IA-03) |

**Fica de fora:** id de escritório e de cliente, texto original, qualquer outro campo.

- **Sócio no nome da conta** vira o mesmo pseudônimo que ele tem nas descrições do lote
  (comparação palavra a palavra, sem caixa nem acento). Nome truncado do sócio no nome da conta
  não é reconhecido.
- **O plano de contas não deve levar nome de pessoa.** Nome de pessoa que não é sócio
  cadastrado (ex.: "Empréstimo Fulano") segue em claro no nome da conta: risco aceito em 25/11.
- **Valor exato aguarda confirmação** do líder (e do guardião de dados, quando houver) antes do
  piloto (pergunta 6 do plan). Se não aceitarem, troca-se por valor arredondado ou só o sinal.

## Resposta

- O serviço devolve uma resposta por descrição, na mesma ordem. Tamanho diferente →
  `InvalidLLMResponseError`, e nenhuma sugestão do pedido é usada.
- **Tudo ou nada na chamada:** se a resposta de um cliente vier com tamanho errado, a chamada
  de `suggest_accounts` falha inteira, e as sugestões já obtidas para os outros clientes da mesma
  chamada são descartadas. Para perder menos, chame uma vez por cliente. Isolar a falha por
  cliente (devolver `None` só para o grupo) é decisão do dono do módulo, pois muda o contrato.
- Cada código é conferido **em código** contra as contas daquele cliente; código fora da lista
  vira `None` (regra 5 do `AGENTS.md`).

## Armadilhas

- **Sem log do original:** o gateway não registra descrição, nome nem valor. Log do que vai à IA,
  se um dia existir, só com o texto já anonimizado (SECURITY.md §5, §8).
- **O teste prova o que chega à porta `LLMClient`.** O adaptador do provedor, quando existir,
  precisa de teste próprio de vazamento no nível HTTP.
- **Pseudônimo reinicia por cliente:** `PESSOA_001` de um cliente não tem relação com o de outro.

## Palavras contábeis da demo (LEI-01)

Em 02/12/2026 entraram em `operacao` IMPOSTOS, FOLHA, FORNECEDOR, VENDA, LOTE, CLIENTE, LABORE,
PRO, CONTRAPARTE, CPF e CNPJ, e ALUGUEL e ENERGIA saíram de `atividade` para `operacao`. No nível
`estrito`, `PAGTO ALUGUEL` deixa de chegar à IA como `PAGTO EMPRESA_nnn`, e
`PIX RECEBIDO CLIENTE 50` chega igual. Nomes continuam protegidos: `PAGTO ALUGUEL ALFA COMERCIO
LTDA` vira `PAGTO ALUGUEL EMPRESA_nnn`. Testes em `tests/ai/test_ai_preservation_demo.py`.

- **Fontes:** LC 123/2006 (IMPOSTOS, FOLHA, PRO, LABORE, VENDA), requisitos mínimos de
  experiência do Pix do Banco Central (FORNECEDOR, LOTE, CLIENTE, CPF, CNPJ) e Lei 14.286/2021
  (CONTRAPARTE), abertas em 02/12/2026. Nenhuma das 13 é prenome na API de nomes do Censo 2010.
- **SOCIO fica de fora de propósito:** com SOCIO em `operacao`, `PIX SOCIO TESTE` deixaria
  "SOCIO" em claro e quebraria `test_nenhum_nome_de_pessoa_sai_em_claro`.
- **Armadilha:** palavra em `operacao` fica em claro **em todos os níveis**. Antes de pôr uma,
  confira na API de nomes do IBGE se ela não é prenome; se for, ela vai para `conflito`.

# Adaptador do provedor de IA (IA-05)

`OpenAICompatibleClient` (`src/lastro/ai/provider.py`) é a implementação real da porta
`LLMClient`: chama APIs no formato da OpenAI (Gemini pelo Google AI Studio ou Groq) com `httpx`,
sem SDK de provedor (D-A). Decisões em `planos/IA-05/plan.md` (D1 a D11).

## Configuração

| Variável | O que é | Padrão |
|---|---|---|
| `LASTRO_LLM_BASE_URL` | endereço base da API, sem `/chat/completions` (a `/` final é ignorada) | vazio |
| `LASTRO_LLM_MODEL` | nome do modelo no painel do provedor | vazio |
| `LASTRO_LLM_API_KEY` | chave da API; só no `.env` da máquina da demo, nunca no Git | vazio |
| `LASTRO_LLM_TIMEOUT` | espera de uma chamada, em segundos (1 a 120); fora disso a API não sobe | 15 (30 na demo) |
| `LASTRO_LLM_CACHE_DIR` | pasta do cache de respostas | vazio (sem cache); no compose, `/app/.cache/llm` |

- **Sem chave, desligada.** Sem chave, endereço ou modelo (ou com o valor em branco),
  `build_llm_client(settings)` devolve `None` e registra `ia: desligada, falta configurar ...`,
  com o nome das variáveis vazias (por exemplo `LASTRO_LLM_MODEL`), nunca o valor.
  A API sobe e `app.state.llm_client` fica `None`: quem classifica responde "não sei".
- O compose repassa as 5 variáveis ao serviço `api`. O serviço `dev` não as recebe, para os
  testes nunca verem a chave.

## Prompt v2 (`src/lastro/ai/prompt.py`)

- Mensagem de sistema fixa (regras, "responda null quando não tiver segurança", "nunca escolha
  a conta transitória", "responder null é normal e esperado") e uma mensagem com `Contas:`
  (`4101 | Despesas bancárias`) e `Movimentações:` numeradas (`1 | -611,63 | TARIFA ...`). O
  valor sai dos centavos, com vírgula, sem `R$` e sem separador de milhar.
- **v2 (plan D12):** escolhe a conta só quando a descrição indica a que se refere (o que foi
  pago ou recebido, ou o papel da outra parte); se só mostra que o dinheiro saiu ou entrou e com
  quem, responde `null`. Recebimento identificado como de cliente vai para clientes a receber,
  se a conta estiver na lista. PIX e TED não viram `null` por padrão. A regra do recebimento é
  contábil: confirmar com o contador dos pilotos.
- **Regra de versão:** mudou uma palavra do texto enviado, mude `PROMPT_VERSION` (`v2` → `v3`).
  A versão entra na chave do cache, então respostas antigas deixam de valer. Exemplos no prompt
  só se uma nova medição mostrar chute.
- A resposta é lida por `parse_answers`: aceita `{"respostas": [...]}`, lista pura, bloco de
  código e o objeto com texto em volta (lista solta no meio de texto não vale). Cada item vira
  código só de dígitos (`"4.1.03"` → `4103`) ou `None`. Sem lista ou com tamanho errado:
  `InvalidLLMResponseError`, que não é capturada pelo adaptador (a CLA-01 trata).

## Chamada e nova tentativa

- `POST {base}/chat/completions`, `Authorization: Bearer`, corpo só com `model`,
  `temperature: 0` e `messages`. Síncrono: chame de fora do loop de eventos.
- Timeout, erro de rede, 429 ou 5xx: **uma** nova tentativa depois de 2 s (no 429, o
  `Retry-After` em segundos, com teto de 30 s). Outro 4xx (400, 401, 403): sem nova tentativa.
- Falhou de vez: o lote inteiro vira "não sei" e sai um só aviso
  `ia: falha <categoria> em <n> entradas` (`TimeoutException`, `HTTP 401`, nome do erro). O log
  nunca tem descrição, nome de conta, corpo, URL nem chave; `repr()` do cliente e do `Settings`
  não mostra a chave.

## Conta transitória vira "não sei"

O adaptador troca por `None` o código de conta cujo nome contém `TRANSITORI` (sem caixa nem
acento), antes de gravar o cache. A conta continua na lista enviada.
**Limite:** reconhece pelo nome. Conta chamada de outro jeito ("A classificar") não é filtrada;
com a CAD-06, usar a conta transitória indicada pelo contador.

## Cache

- Arquivo `<LASTRO_LLM_CACHE_DIR>/<sha256>.json` com **só** `{"respostas": [...]}`. A chave junta
  modelo, `PROMPT_VERSION`, descrições anonimizadas com valores e contas: outro modelo ou outra
  versão do prompt chama de novo.
- Grava só resposta aceita; falha e resposta malformada não entram. Arquivo ilegível é ignorado.
  Pasta sem permissão: aviso `ia: cache indisponível` e a resposta segue.
- Na API, a pasta é `/app/.cache/llm`, criada no `Dockerfile` com dono `lastro`, no volume
  `llm-cache`: sobrevive a recriar o contêiner. Para limpar, apague o volume.
- **Ensaio da demo pelo sistema:** rode o fluxo completo com o mesmo extrato e o banco no mesmo
  estado da demo, para o cache guardar as respostas. Se a cota ou a rede caírem ao vivo, a
  resposta vem do cache; diga que é a resposta do ensaio. `temperature: 0` não garante a mesma
  resposta; o cache garante.

## Medição (`tools/medir_ia.py`)

Só com gabarito sintético (o plano gratuito pode usar o conteúdo para treino), à mão, no
contêiner `dev`, nunca no `hx verify`:

```
docker compose run --rm dev python tools/medir_ia.py \
  --gabarito fixtures/gabaritos/EMP-1-01.json --cadastro fixtures/cadastro.json
```

- Lê `LASTRO_LLM_*` do `.env` (`--env-file` para outro arquivo). Sem cliente: saída 2; resposta
  malformada: saída 1.
- Tira as linhas que a palavra-chave resolve (`TARIFA`, `TAR`, `DARF`, `GPS`, `FGTS`, `IOF`,
  palavra inteira), manda o resto por `suggest_accounts` e imprime uma linha por família e o
  resumo `Enviadas 17 · Acertos 13/13 · Não sei nas linhas da transitória 4/4 · Tempo 3,2 s`.
- **Não usa o cache** e mostra os avisos `ia: falha`: rodada com falha não vale.
- **Regra de escolha do modelo (D1 do `DECISIONS.md`):** o principal acerta ao menos 11 das 13 e
  responde "não sei" nas 4 da transitória. Registre modelo, acertos, "não sei", respostas
  inválidas, tempo, nível de proteção de nomes e commit.
