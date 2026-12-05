# EXP-02 · Layout final do Domínio: contexto para implementação

**Dono:** Caio (seg manhã) ou Júlia (seg tarde) · **Janela:** Seg 08–18h, só com a resposta da contadora · **Prioridade:** could · **Módulo da ficha:** `export` · **Horas:** 4–6 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

Layout final do Domínio.

## 1. Onde entra na demo

| # | Passo | O que prova | Fichas |
|---|---|---|---|
| 8 | Exporta: vê linhas, entradas e saídas; baixa a planilha | Saída utilizável | EXP-01, WEB-08, EXP-02 |

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-05.
- **Dependências que o `hx` não vê (conferidas pelo revisor no PR):** EXP-02 precisa da EXP-01;
- **Sequência do dono (WIP=1):** NUC-05 → NUC-06 → PER-01.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- A EXP-01 gera a planilha a partir de `layouts/dominio.yaml` (I-11).

## 5. Arquivos que esta ficha edita (R11)

Ver a ficha abaixo.

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### EXP-02 — Layout final do Domínio (reserva R1: só com a resposta da contadora)

- **Módulo:** export. **Depende de:** NUC-05 (hx); EXP-01 no merge. **Esforço:** 4–6 h. **Dono:** caio-nascime (segunda de manhã) ou camposs04 (segunda à tarde). **Janela:** segunda 08h–18h (merge até 20h).
- **Entrada:** arquivo de exemplo da contadora e as respostas das 15 perguntas (1 a 8: as 7 de `onda_final_escopo_v3.md` §5, que não está no repositório, mais a dos identificadores no complemento; 9 a 15: acrescentadas na v1.4; o texto está em `reserva/docs/contexto/EXP-02.md`).
- **Escopo:** **só `layouts/dominio.yaml`** (I-11) e, se for o TXT de lote (registro 6000), um `formato` novo e o gerador de texto; se a resposta 10 for "duas linhas por lançamento", muda o gerador da planilha.
- **Critério principal:** o arquivo gerado para o mês sintético tem a mesma estrutura do exemplo (colunas, tipos, ordem), conferida contra um gabarito sintético montado a partir do exemplo, sem dados reais.

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/EXP-02.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/export/test_export_dominio_layout.py::test_exp02_c1_arquivo_gerado_segue_layout_confirmado_pela -q`

## Perguntas à contadora

1. **Conta:** o Domínio importa pelo código **reduzido** ou pela **classificação** (ex.: `4101`)? Se pelo reduzido, ele vem com zeros à esquerda?
2. **Data:** `DD/MM/AAAA` serve, ou outro formato?
3. **Valor:** número com duas casas (`486.26`, célula numérica) ou texto com vírgula (`486,26`)? Sempre positivo, com a natureza dada pelas contas de débito e crédito?
4. **Histórico:** usam um código de histórico padrão? Qual? O complemento tem limite de caracteres?
5. **Lote:** "Inicia Lote" = `1` em todas as linhas (um lançamento por lote) está certo, ou um lote por arquivo?
6. **Pendentes:** lançar na conta transitória do cliente, com o complemento começando por `PENDENTE - `, atende? Ou preferem que as pendentes fiquem fora do arquivo?
7. **Arquivo:** um arquivo por cliente e mês, em planilha (`.xlsx`) ou no TXT de lote (registro 6000)? Pode mandar um arquivo de exemplo que o Domínio aceite?
8. **Dados de terceiros:** o complemento pode levar o nome, o CPF/CNPJ, a agência e a conta da contraparte, como vêm no extrato, ou preferem sem os números?
9. **Transferência entre contas do mesmo cliente:** como é lançada? Débito e crédito entre dois bancos, ou numa conta de transferências?
10. **Uma linha ou duas:** cada lançamento é uma linha com débito e crédito, ou duas linhas (uma de débito e uma de crédito)? (muda o gerador, não só o YAML)
11. **Número do documento e fornecedor:** o RF-EXP-01 pede os dois; existe coluna no layout? O que vai ali quando o extrato não traz?
12. **Conta transitória:** vocês já usam uma por cliente? Qual o costume (ativo ou passivo, nome e código)?
13. **Competência:** a data do lançamento é a do extrato (caixa)? Extrato que atravessa o mês precisa ser dividido?
14. **Opções da pergunta ao cliente:** as contas que usamos para "retirada do sócio", "fornecedor", "funcionário", "imposto" e "venda" estão certas? O que fazem quando o plano do cliente não tem uma delas?
15. **Retorno do erro:** quando o Domínio recusa a importação, que mensagem aparece? (a tela de falha usa o mesmo texto)

**Se ela responder só parte, a prioridade é 7, 10 e 1:** essas mudam código; as demais mudam só o YAML ou texto de tela.


## 9. Armadilhas (achadas no plano e nas auditorias)

- Só entra com o arquivo de exemplo e as respostas da contadora; nenhum dado real no teste.

## 10. Ponto de corte

Reserva: entra num PR curto se a contadora responder.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='<seu-usuario>'; hx feature start EXP-02`.
2. `/planejar EXP-02` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
