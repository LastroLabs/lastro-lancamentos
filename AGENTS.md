# Lastro — AGENTS.md (v0.2, 13/11/2026)

Responda e escreva textos de interface em português do Brasil. Este arquivo é um roteador: o detalhe fica em `docs/`. Limite: 100 linhas.

## 1. O que é

Lastro (nome provisório) lê o extrato bancário de clientes pequenos de escritórios contábeis (PDF digital BB/Inter e OFX de qualquer banco), confere o saldo por cálculo, sugere a conta de cada linha com motivo e confiança, pergunta ao cliente só o que não sabe e entrega o Excel no layout do Domínio. Papéis: chefe, contador, cliente final (celular, sem login). MVP em **07/12/2026**.

**Stack decidida** (ARQ e BD aprovadas em 18/11/2026): Python 3.14, FastAPI, PostgreSQL 18, SPA React, Docker. **Em aberto** (não decida; ver `docs/decisoes/DECISIONS.md`): hospedagem, provedor de LLM, layout definitivo do Domínio (D-05) e as D-xx pendentes.

## 2. Comandos

- `hx state`: painel de features e quem está com cada uma (responde "qual o progresso?")
- `hx feature start <ID>`: pega a feature (branch, progress, estado). Quem inicia é `HX_USUARIO` ou `git config user.name`, igual ao `responsavel` da ficha
- `/planejar <ID>`: (comando do Claude Code, em sessão nova) avalia a feature e gera `planos/<ID>/plan.md` e `tasks.md`. Rode depois do `start`; um humano aprova antes dos testes.
- `hx verify`: lint e testes · `hx feature verify <ID>`: prova pela ficha e grava `passing`
- `hx check-clean`: procura dado real e segredo; rode antes de todo PR

Entrega: branch `feat/<ID>-...`, nunca direto na main; PR com o template de `.github/`.
O `hx` está em implementação. Se um comando não existir ainda, diga que não rodou. Nunca afirme que algo passou sem ter rodado.
No Windows, rode o `hx` pelo PowerShell (`. .\tools\hx.ps1`); `verify` e `feature verify` não rodam de dentro do container `dev` (ver `docs/modulos/harness.md`).

**Encerrar a sessão:** quando o dev pedir para encerrar, antes de responder atualize `progress/<ID>.md`. Reescreva Objetivo, Próxima ação e Bloqueios; acrescente, com data e sem apagar, em Feito, Rodei, Falhou e Decisões. Registre só o que realmente rodou e nada de dado real. Rode `hx verify` se puder e mostre o resultado.

## 3. Regras inegociáveis

Cada regra traz `[origem]`. Sem `vale` ou `expira`, ela vale sempre e não expira. Mais críticas no topo e no fim.

1. **Nenhum dado real** (extrato, nome de cliente, escritório ou pessoa, CPF/CNPJ, chave) em arquivo, teste, log ou prompt. Só dados sintéticos. [LGPD e promessa aos pilotos]
2. **Nunca edite o `estado` de uma ficha à mão.** Só o script do harness (até ele existir, o dono do harness). [agente declarava vitória cedo]
3. **Testes antes do código; ao implementar, não edite `tests/`.** Se o teste parece errado, pare e avise. [agente corrigindo a própria prova · expira: quando a CI travar o hash dos testes]
4. **Saldo é conferido por código**, nunca por LLM. Extrato que não fecha não segue para classificação nem perguntas. [RF-VAL-01, Q-10 · vale em leitura e conferência]
5. **LLM é o último recurso** (regras → histórico → parecidas → IA) e só responde com conta da lista do cliente ou "não sei". Antes de enviar texto a serviço externo, remova CPF, CNPJ, agência e conta. Nomes de contrapartes: proibido até a D-03. [RF-CLA-01/05, RF-SEG-03 · vale ao chamar LLM · nomes expiram ao fechar a D-03]
6. **Nada é exportado sem revisão do contador.** Pendentes saem na conta transitória, marcados. [RF-REV-04, RF-EXP-02 · vale em exportação]
7. **Isolamento no servidor, em toda requisição:** escritório não vê outro escritório; contador só vê clientes atribuídos; link do cliente é imprevisível e expira. [RF-SEG-01/02, RF-AUT-02 · vale em API e telas]
8. **Dinheiro em centavos, inteiro.** Nunca float. [erro de arredondamento]
9. **Escopo é o de `docs/requisitos/requisitos_lastro.json`** (requisitos v0.2). Não implemente o que é Won't. Mudou o escopo? Primeiro em `docs/` e na ficha, depois no código. [regra do time · expira: ao virar v1.0]
10. **Uma feature por sessão.** Termine (testes verdes, `progress/<ID>.md` atualizado) antes de abrir outra na mesma sessão. O `hx feature start` não bloqueia mais por outra branch ou PR aberto; só exige dependências `passing`, e qualquer dev pode pegar a ficha de outro (quem inicia vira o `responsavel`). [modo intenso, dez/2026 · expira: ao voltar ao fluxo com WIP=1]
11. **Contratos entre módulos estão em versão 0.** Mudou? Abra issue `contrato:` e avise o dono do módulo. [contratos não congelados · expira: após o esqueleto de ponta a ponta]
12. **Algo indefinido? Pare e pergunte.** Não invente requisito, número ou regra (use `[definir]`) e não escolha stack, banco ou provedor por conta própria: registre em `DECISIONS.md`. **Biblioteca nova pode ser escolhida** quando a tarefa exigir: compare 2 a 3 opções (licença, manutenção, Python 3.12), prefira a mais simples e já comum no ecossistema, registre a escolha e o motivo no `plan.md` (ou em `DECISIONS.md`, se afetar mais de uma feature) e adicione a dependência ao arquivo de requisitos. [sessões anteriores inventando detalhes · biblioteca liberada em 17/11/2026]

## 4. Onde achar o resto (leia só quando a tarefa pedir)

- `ARCHITECTURE.md`: mapa das pastas, dependências e invariantes. Leia antes de criar arquivo ou importar outro módulo.
- `CODING_STANDARDS.md`: padrão e boas práticas de codificação, e escrita de documentos e textos gerais. Leia antes de iniciar a escrita de códigos ou textos.
- `features/<ID>.json`: o que entregar e como provar. Leia ao começar uma feature.
- `progress/<ID>.md`: de onde parou. Leia ao retomar; atualize ao terminar.
- `planos/<ID>/plan.md` e `tasks.md`: o que decidir e o que fazer. Leia ao implementar ou escrever testes; as tasks mandam. Só um humano marca o plan como aprovado.
- `docs/requisitos/requisitos_lastro.json`: requisitos RF-xxx (MoSCoW) e decisões D-01 a D-09; gerado, a fonte legível é `gitpages/src/data/fonte/requisitos-v0.2.md`. Leia antes de qualquer feature.
- `gitpages/src/content/docs/visao/` (cenário, solução, escopo do MVP, cronograma): visão, pilotos e plano até 07/12. Leia se faltar contexto de produto.
- Fluxo tela a tela dos 3 papéis e dúvidas Q-xx: ainda não existe no repositório [definir]. Ao mexer em telas ou fluxo, pergunte.
- `gitpages/src/content/docs/arquitetura/ia.md` e `decisoes/avaliacao-llm.md`: como a IA entra no fluxo. Leia antes de mexer em `ai/` ou chamar LLM.
- `docs/decisoes/DECISIONS.md`: decisões D-xx e arquitetura. Leia se algo parecer indefinido.
- `docs/SECURITY.md`: dados, anonimização, LGPD. Leia antes de mexer em fixtures ou chamar LLM.
- `docs/modulos/<module>.md` (a criar): regras do módulo. Leia antes de mexer nele. Regra específica de módulo vai lá, não aqui.
- `docs/design/` (a criar: DESIGN.md, microcopy.md): identidade, tokens e textos. Leia antes de mexer no front. Mensagens ao usuário: o que aconteceu + o que fazer, em português simples (RF-AVI-02).
- `docs/rubrica-revisao.md`: leia ao revisar um PR.