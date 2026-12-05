# Onda final: o que registrar antes do código (para colar)

Registrar em `docs/decisoes/DECISIONS.md`, seção "Onda final", com data (05/12/2026) e responsável, **antes** do PR das fichas (D-U).

### 2.1 Já decididas (Caio, 04 e 05/12; incorporam a auditoria)

| # | Decisão |
|---|---|
| D-H | **PDF lido por código** (`pdfplumber`), sem OCR e sem IA. Só o Inter (modelo com "Saldo do dia") e o Santander "Extrato Consolidado Inteligente" PJ (`Extrato_PJ_A4_Inteligente`). **Atualiza o RF-LEI-03** ("Inter e BB" → "Inter e Santander"; BB fora), registrado na D-04 antes do código |
| D-I | **Sem conferência de saldo** (continua a D-G). Cada leitor verifica a integridade do próprio arquivo e recusa se falhar. Não é a VAL-01 |
| D-J | **Perguntas ao cliente:** opções fixas filtradas pelo sinal, **sem texto livre** (restringe o RF-PER-02, que prevê "outro" com texto; motivo: texto livre não vira conta); **uma pergunta por grupo** de linhas da mesma competência, com o mesmo padrão normalizado e o mesmo sinal (RF-PER-01); ao reabrir o link, **só as que faltam** (RF-PER-06); **resposta única** (o cliente não troca; o contador decide na revisão); o tipo vira conta pela configuração do cliente; sem conta ou com "não sei", a linha fica **pendente** com a nota da resposta (RF-PER-04, seção 4.3) |
| D-K | **Exportação em duas camadas:** EXP-01 gera a planilha no formato público do Domínio, com o layout em `layouts/dominio.yaml` (I-11) e o hash do arquivo (I-10); EXP-02 ajusta ao layout que a contadora confirmar |
| D-L | **Transitória pela conta configurada.** A IA nunca a recebe; a linha sem conta é exportada nela com a marca `PENDENTE - ` (RF-EXP-02) |
| D-M | **Arquivos reais nunca** no repositório, nos testes, nos prompts, na IA nem na banca. Validação manual com `LASTRO_LLM_API_KEY` vazio |
| D-N | **O histórico não muda.** Contrapartes novas: regra por tipo de operação (CLA-04) e perguntas |
| D-O | **Uma migração na onda: a `0010`** (NUC-05). Coluna a mais passa pelo integrador numa `0011` |
| D-P | Agência e conta do extrato **não** são conferidas contra o cadastro (só o banco) |
| D-Q | **Fora da onda:** home alinhada, recuperar ou trocar senha, botão de copiar mensagem, quantidade de clientes por pessoa, limite de tentativas no convite, histórico de versões do plano, ações extras do plano de contas |
| D-R | **Transferência própria por texto**, não por par de movimentações de mesmo valor e data (simplifica o RF-CLA-02b; o par fica para depois) |
| D-S | **RF-ENV-03 "parcial"** = extrato aceito com aviso de cobertura incompleta (ENV-05) |
| D-T | **Prioridades no formato do `hx`:** essencial → `must`, alta → `should`, corte → `could`; `essencial: false` em todas (o `hx` só aceita `false`) |
| D-U | **Pré-requisitos antes das fichas:** registrar D-H a D-U e as restrições de requisito. **PR #150 fica para depois da entrega.** Sem ele: testes de front novos seguem o padrão atual (WEB-01/WEB-05), `hx verify` de ~7–8 min local (medido em 05/12; o CI é mais rápido), e a instabilidade da WEB-05 fica na FIX-01 |
| D20 | **Entrega ampliada: segunda 07/12 até 23h59**; a banca é terça 08/12 (Caio, 05/12). Congelamento total às 21h; de 23h a 23h59, só correção crítica com PR revisado por duas pessoas. O tempo a mais é folga de integração, **não** capacidade nova para as `must` |

### 2.2 Para confirmar (com recomendação)

| # | Pergunta | Recomendação | Se não decidir |
|---|---|---|---|
| D21 | Opções das perguntas | As da seção 4.3 | Ficam as da seção 4.3 |
| D22 | Quando criar perguntas e quantas | **Automática**, um grupo por (competência, padrão normalizado, sinal) entre as linhas `nenhuma`; **teto de 30 grupos por competência**, os de maior valor absoluto somado primeiro; o contador pode cancelar (teto na PER-01; cancelar na REV-02) | Fica a recomendação |
| D23 | Código de conta na planilha | **Reduzido quando o plano tiver** (`reduced_code` ✔), senão a classificação; definido no `dominio.yaml` | Fica a recomendação |
| D24 | Linha "a revisar" bloqueia a exportação? | **Sim** (exporta com tudo aceito, trocado ou pendente) | Fica a recomendação |
| D25 | O chefe cadastra sócios e contas de cliente que não é dele? | **Não nesta onda** (P-09) | CAD-10 só tela |
| D26 | Teto de linhas por chamada à IA (IA-08) | 25 `[medir]` | IA-08 é `could` |
| D27 | Quem faz a IA-07? (decidido em 05/12) | **Guilherme**, domingo à noite ou segunda de manhã, a menos que o Arthur responda "sim" até sábado 18h; nesse caso volta para o Arthur. O Caio não pega | Guilherme |
| D28 | Quais regras de resposta o `hx demo setup` configura? (decidido em 05/12) Opções: (a) o default; (b) só `despesa` (as perguntas de crédito aparecem e, respondidas, caem em Pendentes com a nota, mostrando o RF-PER-04; a regra por operação não aparece); (c) nenhuma das duas | No `hx demo setup`, configurar para o EMP-1 as regras **`despesa` e `receita`**. Motivo: a demo precisa mostrar "Confirmadas pelo cliente"; as perguntas de débito (`despesa`) cobrem isso com ou sem a CLA-04; `receita` faz a regra por operação (CLA-04) aparecer. Se a CLA-04 for cortada, as perguntas de crédito aparecem e, respondidas, viram "Confirmadas pelo cliente". O placar do gabarito do OFX de 10/2026 deixa de ser a referência da demo (a HAR-07 usa gabarito próprio dos PDFs de 11/2026, passo 2) | HAR-07 segue a recomendação |
| D29 | O convite do contador também usa `VITE_PUBLIC_APP_URL`? | **Sim** (mesmo motivo do link do cliente) | WEB-06 inclui |

### F3 · Fichas densas da onda 4

Como a F1 da onda anterior: as 20 fichas da onda 4 juntam partes que eram fichas separadas (WEB-06 + ACE-07; REV-02 + WEB-07 + cancelar; CAD-09 + reaplicar; CAD-10 + CAD-11; PER-01 + teto). Podem passar de 4 critérios e tocar mais de um módulo; o `/planejar` não registra isso como achado de tamanho. EXP-02 e IA-08 ficam de reserva.

### Exceções de fundação

- **NUC-05, NUC-06 e NUC-07:** fichas de fundação que tocam mais de um módulo (como DB-01/A1 e DB-05).
- **Exceção F4 do `ARCHITECTURE.md` (`:180`)** estendida a `questions/models.py` e `export/models.py` (FKs para `uploads.models`, `registry.models` e `access.models`: `cancelada_por` e `gerada_por` apontam para `membro`, `link_id` para `link_cliente`), só até depois da entrega.

### Observação nos requisitos (`docs/requisitos/requisitos_lastro.json`)

- **RF-LEI-03:** "Inter e BB" passa a "Inter e Santander (Extrato Consolidado Inteligente PJ)"; BB fora nesta onda (D-H).
- **RF-PER-02:** sem a opção "outro" com texto livre (D-J).
- **RF-CLA-02b:** transferência própria por texto, não por par de movimentações (D-R).
- **RF-ENV-03:** "parcial" = extrato aceito com aviso de cobertura incompleta (D-S).

### `ARCHITECTURE.md` §6 (setas novas)

`parsing → uploads`; `registry → api, classification`; `review → questions` (leitura); `questions → classification` (service); `questions → registry` (service); `questions → uploads` (service); `export → uploads` (service); `api → questions`; `api → classification`; `api → export`; `export → review` (via `get_board`); `export → registry`; `export → access` (nome do membro); nunca `questions → review` (R17).

### `SECURITY.md`

A planilha exportada leva as descrições com nomes, CPF/CNPJ, agência e conta de contraparte (a confirmar com a contadora, 8ª pergunta).

