---
title: IA
description: Gateway único, anonimização e o lugar da IA na classificação.
---

:::note[Status]
Gateway único em `src/lastro/ai/` aprovado em 18/11/2026 (ARQ-06). A escolha de provedor e de modelos continua em aberto.

**Na `developer` em 02/12/2026 (`20eb544`):** implementados a anonimização (IA-01) e o gateway que só envia descrições anonimizadas e só aceita contas do plano do cliente (IA-02). **Não implementados:** a chamada a um provedor real (IA-05, não iniciada) e o registro de custo, versão de prompt e chamadas. Ver [Decisão: avaliação com LLM](/lastro-lancamentos/decisoes/avaliacao-llm/).
:::

A IA **sugere classificações e interpreta descrições**. Ela não calcula saldos nem decide a integridade financeira de um extrato: essas verificações são feitas por código determinístico. O contador sempre revisa.

## Gateway único

Toda chamada a LLM passa por um único módulo, `src/lastro/ai/`, que:

- anonimiza com `anonimizar()` antes de qualquer chamada;
- valida a saída por schema;
- aceita como resposta só as contas do plano do cliente;
- registra custo e versão de prompt (**planejado**: não existe no código).

Os provedores ficam atrás de uma interface (`LLMClient`, em `src/lastro/ai/contracts.py`), para trocar de modelo sem mexer no resto. No código, `anonimizar()` se chama `anonymize` (`src/lastro/ai/service.py`).

| Regra | Como é garantida |
|---|---|
| Só `ai/` importa SDK de provedor de LLM | Regra de dependência a conferir pelo `hx verify` com `import-linter` (planejado: hoje o passo "Arquitetura" aparece como PULADO) |
| `validation/` não importa `ai/` | Idem: a conferência de saldo nunca depende de modelo |
| Nada de CPF, CNPJ, agência ou conta na requisição | `anonimizar()` e um teste que falha se algum desses padrões sair (RF-SEG-03) |
| Saída fora do esquema ou conta inexistente | Rejeitada pelo gateway |

## O que é anonimizado

- **Sempre removido:** CPF, CNPJ (numérico e alfanumérico, padrão de julho/2026), números de agência e de conta (RF-SEG-03).
- **Nomes de contrapartes:** pela D-03, aprovada em 18/11, **todo** nome de contraparte, pessoa ou empresa, vira pseudônimo (`PESSOA_nnn` ou `EMPRESA_nnn`). Ligado por padrão e configurável. Fichas IA-01 e IA-02 (em revisão).
- **O que vai ao LLM:** só a descrição anonimizada, o valor e as contas candidatas.

A tabela de equivalências fica restrita. Se houver reversão, não se presume anonimato absoluto.

## Onde a IA entra na classificação

A IA é a **última camada**. Só recebe o que regras, histórico e parecidas não resolveram (RF-CLA-05).

| Camada | Quem resolve | Usa IA? |
|---|---|---|
| 1. Regras | Palavra-chave e tipo, com precedência documentada | Não |
| 2. Histórico | Contraparte normalizada e direção já aceitas pelo contador | Não |
| 3. Parecidas | Similaridade por trigramas (`pg_trgm`) no mesmo cliente | Não |
| 4. IA | Só o que sobrou, anonimizado | Sim |
| 5. Pergunta | Abaixo do limite de confiança (D-08), vira pergunta ao cliente | Não |

**Planejado:** cada chamada fica registrada com provedor, modelo, versão de prompt, latência e resultado sanitizado. Prompt bruto com dado pessoal não vai para os logs.

## Avaliação

- **Leitura, validação, conta sugerida e exportação:** medidas com código e gabarito sintético, em centavos.
- **Juiz LLM:** só para as perguntas ao cliente e a justificativa da conta. O juiz é de empresa diferente da do modelo que gera, e o prompt dele é versionado em `src/lastro/ai/`.
- **Nos testes:** provedor falso (sem custo e sem rede).
- **Conjunto fixo:** 40 a 60 casos, com cerca de 20% reservados como prova final.

## Foto e print

Fora do MVP (Should, D-01). Se entrar, será via modelo multimodal no mesmo gateway de IA, sempre com conferência de saldo.

Fontes: Lastro — Arquitetura do Sistema, seções 5.3, 5.4, 6 e 8; Banco de dados para o Lastro v1.0; Estudo de Avaliação com LLM; Documentação e Arquitetura do Projeto Contábil; Fluxo de desenvolvimento do Lastro.

## Relação com a modelagem

[SUGESTAO](/lastro-lancamentos/modelagem/entidades/#sugestao) registra origem, confiança, evidências e metadados sanitizados. [REGRA_CLASSIFICACAO](/lastro-lancamentos/modelagem/entidades/#regra_classificacao) preserva precedência e aprendizado aprovado do cliente. A [especificação das operações](/lastro-lancamentos/modelagem/modelo-fisico/) aplica a pseudonimização de todos os nomes aprovada em D-03 e mantém a calibração de D-08 pendente.
