# Roteiro da demo final · HAR-07

## Preparação

Use somente o cadastro e os arquivos sintéticos gerados pelo harness. Em uma cópia local da branch `feat/HAR-07-material-da-demo-final`, configure `.env` a partir de `.env.example`, com senhas locais, e inicie a API:

```sh
docker compose up -d --build --wait
tools/hx fixtures build
tools/hx demo pdf
set -a; source .env; set +a
tools/hx demo setup
tools/hx demo setup
```

A segunda execução deve dizer **“O ambiente já está pronto. Nada foi alterado.”** O EMP-1 terá três contas bancárias (BB 001, Inter 077 e Santander 033), plano, regras, contas dos sócios, transitória e contas contábeis dos bancos. O histórico sintético de outubro também estará preparado. Rode `fixtures build` **antes** de `demo pdf`: o build remove arquivos extras de `fixtures/`.

## Apresentação

1. Entre como o contador responsável pelo EMP-1 e mostre as três contas e o plano. A senha vem de `LASTRO_DEMO_SENHA`; não a coloque nos slides nem no terminal compartilhado.
2. Mostre `fixtures/demo/EMP-1-01.pdf` como caso de recusa de PDF, preservado da HAR-06.
3. Gere um link para a competência **11/2026** e envie, como cliente, `fixtures/demo/EMP-1-11-inter.pdf` para a conta Inter e `fixtures/demo/EMP-1-11-santander.pdf` para a Santander. Cada PDF declara o período de **01/11 a 30/11** e fecha o saldo.
4. Aguarde a conclusão da classificação antes de abrir as perguntas. Responda **“despesa”** à pergunta da linha sintética `PAGAMENTO FORNECEDOR NOVO`, de R$ 80,00. Ela passa a mostrar a origem **Cliente** no quadro de revisão.
5. No quadro de novembro, mostre as origens **Regra**, **Histórico**, **Parecidas** e **Cliente**. A origem **IA** depende de um provedor configurado. O teste automatizado `test_har07_c4_cada_camada_presente_aparece` a exercita com uma resposta simulada, sem enviar dados a um serviço externo.
6. Faça a revisão do contador antes de qualquer exportação. As linhas sem classificação permanecem sem chute; a transitória é identificada no placar. A exportação não faz parte desta prova da HAR-07.

## Placar medido no ensaio local

Depois da resposta do cliente, rode:

```sh
tools/hx demo score --gabarito fixtures/gabaritos/EMP-1-11.json --competencia 11/2026
```

Saída observada em **07/12/2026**, com API local e sem provedor de IA:

```text
Regra 4/4 · Histórico 1/1 · Parecidas 1/1 · IA 0/0 · Cliente 1/1 · Transitória sem chute 5/5 · Total 12/26
```

O total usa as 26 linhas do gabarito conjunto de novembro. O 0/0 da IA indica que o provedor estava desligado neste ensaio; não é um resultado de acurácia. Reexecute o comando no ambiente da apresentação e use a saída atual, pois ela depende das respostas e do estado da classificação.

## Conferência antes da apresentação

```sh
tools/hx check-clean
tools/hx verify
tools/hx feature verify HAR-07
```

O `check-clean` precisa da variável privada `LASTRO_NOMES_PROIBIDOS` para também conferir os nomes protegidos dos pilotos. Sem ela, o comando avisa que pulou somente essa parte.
