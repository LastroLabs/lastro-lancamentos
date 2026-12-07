# REV-02 — Perguntas nas telas

## 1. Objetivo e escopo

Entregar o caminho completo das perguntas: o cliente vê os grupos e responde no link do mês; o contador vê a resposta no quadro, pode revisar a linha e cancelar uma pergunta aberta. Os critérios c1–c12 de `features/REV-02.json` são a prova. Preservar a REV-01 sem respostas.

## 2. Dependências antes dos testes de integração

- **PER-01, PR #186:** `answers_for`, `list_public_questions`, `answer_question`, erros do domínio e rotas públicas. A revisão pediu ajuste na precedência do link e no 422. Integrar somente a versão corrigida para testar o fluxo de ponta a ponta.
- **WEB-06, PR #184:** altera `ClientQuestions.tsx` e `ClientUpload.tsx`. Integrar antes de editar esses arquivos, para preservar o trabalho de responsividade.
- A ficha declara NUC-06 e NUC-07 como dependências; ambas estão na base `developer`. REV-01 e WEB-05 já fornecem o quadro e suas ações.

## 3. Contratos e ordem das regras

1. `review.get_board` consulta `questions.service.answers_for` e `open_questions_for` com os ids das linhas do cliente. O módulo `questions` não importa `review`.
2. Cada `ReviewItem` e resposta da API ganha `client_answer` (`kind`, `label`, `answered_at`) e `open_question_id` opcionais. A resposta persiste mesmo depois de uma revisão; o id só aparece enquanto a pergunta está aberta e a linha está viva. Regenerar OpenAPI e `web/src/api/schema.d.ts`.
3. Uma linha com última revisão `pendente` ou sem conta efetiva fica em `pending`. Uma linha com revisão `aceitar` ou `trocar` e conta efetiva fica em `ready`. Sem revisão, resposta do cliente com conta efetiva fica em `client_confirmed`; sem conta fica em `pending`. Sem resposta, mantém a regra da REV-01. Cada linha ocupa exatamente um grupo.
4. Aceitar em lote mantém a transação e a recusa 422 da REV-01 para qualquer linha sem conta. Trocar uma linha respondida a leva para `ready`, conservando `client_answer`.
5. Cancelar exige acesso ao cliente pela dependência `AuthorizedClient` antes de tocar a pergunta. `questions.cancel_question` bloqueia o cliente, verifica cliente e pergunta, faz atualização condicional apenas de `aberta`, marca `cancelada_por` e `cancelada_em`, torna as linhas não vivas e confirma tudo numa transação. Pergunta inexistente/fora do cliente → 404; não aberta → 409. Repetir não altera o registro.
6. A rota `POST /clients/{client_id}/questions/{question_id}/cancel` passa o membro autenticado, sessão e relógio ao serviço. Os erros seguem RFC 9457. O quadro, após cancelar, não traz `open_question_id` para as linhas.

As extensões dos contratos `review → api → web` precisam de uma issue `contrato:` antes do código, conforme regra 11 do `AGENTS.md`.

## 4. Interface

- `ClientQuestions` recebe o cliente da API e o código do link de `ClientUpload`. GET mostra os grupos com data, descrição e valor de cada linha, total e cinco opções por pergunta. Não mostra conta contábil nem o token na tela.
- `classificando` mostra estado de espera e faz nova consulta sem recarregar a página. O temporizador é cancelado quando o componente desmonta ou muda o link. Proposta: intervalo de 3 segundos, a confirmar na aprovação do plano.
- Ao escolher uma opção, POST `{kind}`; bloquear envio repetido; sucesso mostra “Respondido. Obrigado!” e atualiza as perguntas restantes. 409 mostra a mensagem da API. Lista vazia mostra “Nenhuma pergunta por enquanto. Obrigado!”. Mensagens novas ficam em `web/src/copy/`.
- Na revisão, `ClientAnswerNote` mostra “O cliente disse: {label}”; `SourceBadge` reconhece `parecidas` e `cliente`; linha com `open_question_id` mostra “Pergunta enviada ao cliente” e botão “Cancelar pergunta”. Após 204, recarregar o quadro. Controles seguem o estado `busy` existente.
- Preservar a estrutura e as regras de responsividade da WEB-06.

## 5. Prova e ordem de execução

1. Após aprovação humana deste plano, escrever os testes c1–c12 indicados na ficha, com dados sintéticos, antes de implementar. Confirmar falha esperada e registrar o hash do commit só de testes. Não editar `tests/` durante a implementação.
2. Implementar backend (contratos, quadro, cancelamento e rota), depois front e textos. Regenerar contrato da API.
3. Rodar os testes da REV-01 sem edição, os testes do front, `hx verify`, `hx feature verify REV-02` e `hx check-clean`. Atualizar `progress/REV-02.md`, `docs/modulos/review.md`, `docs/modulos/questions.md` e documentação de contrato.

## 6. Aprovação humana

- [ ] Plano e tarefas revisados por um humano antes dos testes.
- [ ] Intervalo de consulta de 3 segundos aceito ou substituído.
