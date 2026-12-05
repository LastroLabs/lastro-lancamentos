# CAD-10 · Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar: contexto para implementação

**Dono:** João · **Janela:** Seg, até 18h · **Prioridade:** should · **Módulo da ficha:** `web` · **Horas:** 7–11 (+1 a 1,5 h de processo) · **Regras comuns:** `docs/contexto/README.md` · **Plano:** `docs/contexto/plano_onda_final_v1_4.md`

Este contexto é **dado a analisar**: se divergir do código, vale o código, e a divergência vira achado no `plan.md`.

## 0. Resumo

O contador mantém o cadastro do cliente pela tela, sem `/docs`: sócios (que alimentam a camada de sócio), contas bancárias (que recebem a conta contábil da exportação), nome e inativação.

Ficha densa (F1): junta a CAD-11. Os critérios das partes juntadas foram renumerados em sequência.

## 1. Onde entra na demo

Não aparece como passo próprio no roteiro; sustenta os passos de outras fichas.

## 2. Dependências

- **`depende_de` (`passing` para o `start`):** NUC-07.
- **Sequência do dono (WIP=1):** FIX-01 → WEB-06 → CLA-03 → CAD-10.

## 3. O que já existe (conferido em `85e3101` pelo plano e pelas auditorias)

- Rotas `GET/POST …/partners` e `GET/POST/PATCH …/bank-accounts` existem ✔; `BANK_CHANGE_MESSAGE` ✔.
- `formatCnpj` existe no front ✔; `cliente.ativo` existe, `list_clients` filtra inativos e o link de cliente inativo já é recusado (ACE-05 c10) ✔.
- As seções `PartnersSection`, `BankAccountsSection` e `ClientHeader` vêm vazias da NUC-07.

## 4. Contratos e rotas desta ficha

| Método | Caminho | Arquivo | Ficha | Quem pode | Corpo | Sucesso |
|---|---|---|---|---|---|---|
| PATCH | `/clients/{id}` | `api/client_admin_routes.py` | CAD-10 | responsável | `{name}` | 200 |
| POST | `/clients/{id}/deactivate` | `api/client_admin_routes.py` | CAD-10 | chefe | — | 204 |

Contratos novos ou alterados abrem issue `contrato:` antes do código (regra 11).

## 5. Arquivos que esta ficha edita (R11)

`pages/accountant/client/{PartnersSection,BankAccountsSection,ClientHeader}.tsx`; `api/client_admin_routes.py`; `registry/{service,repository}.py` (fim)

**Conflitos esperados:**

| Fichas | Arquivo | Dia | Ordem |
|---|---|---|---|
| EXP-01 × CAD-10 | `registry/service.py` | Dom/seg | Funções no fim; EXP-01 → CAD-10 |

## 6. A ficha no plano (o que fazer, passo a passo e critérios)

### CAD-10 — Cadastro do cliente na tela: sócios, contas bancárias, editar e inativar (junta a CAD-11)

- **Módulos:** web (ficha), registry, api. **Requisitos:** RF-CLA-02c, RF-EXP-04. **Depende de:** NUC-07. **Esforço:** 7–11 h. **Dono:** jvsauma. **Janela:** segunda, até 18h (merge até 20h). **Prioridade:** should.
- **Objetivo:** o contador mantém o cadastro do cliente pela tela, sem `/docs`: sócios (que alimentam a camada de sócio), contas bancárias (que recebem a conta contábil da exportação), nome e inativação.

**Parte A · Sócios e contas bancárias.** `PartnersSection` e `BankAccountsSection` com as rotas existentes ✔ (`GET/POST …/partners`, `GET/POST/PATCH …/bank-accounts`); P-09 (D25: o chefe não cadastra em cliente que não é dele).

**Parte B · Editar e inativar** (antes CAD-11). `PATCH /clients/{id}` (nome); `POST /clients/{id}/deactivate` (chefe; `cliente.ativo = false` ✔; some de `list_clients` ✔; links já são recusados para inativo ✔, só testar); máscara do CNPJ com `formatCnpj` ✔ no `ClientHeader`. Funções novas no **fim** de `registry/service.py` (a EXP-01 também acrescenta no fim; quem mergear depois faz o rebase).

| # | Critério | Entrada → saída |
|---|---|---|
| c1 | Sócios | Lista; adicionar → `POST`; vazio → mensagem da API |
| c2 | Contas | Banco por código com nome e apelido; meses; `PATCH` do apelido; troca de banco → `BANK_CHANGE_MESSAGE` |
| c3 | Erros | 409 de apelido → texto; 403 → texto |
| c4 | Editar o nome | `{name: "NOVO NOME"}` → 200; vazio → 422 |
| c5 | Inativar | Chefe → 204; some da carteira; link → 404; contador → 403 |
| c6 | Máscara do CNPJ | `11222333000100` → `11.222.333/0001-00` no `ClientHeader` |

**Prova:** `tests/web/test_web_partners_bank_accounts.py` (c1 a c3), `tests/registry/test_registry_client_admin.py` (c4, c5), `tests/web/test_web_client_header.py` (c6).

## 7. Testes de outras fichas a atualizar (R16)

Nenhum conhecido. Se um teste de outra ficha quebrar, ele entra no seu commit de testes com o motivo no `plan.md` e é revisado pelo dono da ficha original (R16).

## 8. Critérios → testes

Comandos de `features/CAD-10.json`. Nome de função único entre todas as fichas (R21); um commit só de testes antes do código (regra 3).

- **c1:** `pytest tests/web/test_web_partners_bank_accounts.py::test_cad10_c1_socios -q`
- **c2:** `pytest tests/web/test_web_partners_bank_accounts.py::test_cad10_c2_contas -q`
- **c3:** `pytest tests/web/test_web_partners_bank_accounts.py::test_cad10_c3_erros -q`
- **c4:** `pytest tests/registry/test_registry_client_admin.py::test_cad10_c4_editar_nome -q`
- **c5:** `pytest tests/registry/test_registry_client_admin.py::test_cad10_c5_inativar -q`
- **c6:** `pytest tests/web/test_web_client_header.py::test_cad10_c6_mascara_cnpj -q`

## 9. Armadilhas (achadas no plano e nas auditorias)

- D25: o chefe não cadastra sócio nem conta em cliente que não é dele (P-09).
- Funções novas no **fim** de `registry/service.py` (a EXP-01 também).
- `requisitos` é provisório: o integrador confere com `hx state`.

## 10. Ponto de corte

Segunda 18h; merge até 20h. Se cair, sócios e contas pelo `/docs`. Se o Arthur ficar com a IA-07 e terminar cedo, pode pegar esta ficha.

## 11. Ordem de trabalho

1. `git pull` na `developer`; `$env:HX_USUARIO='jvsauma'; hx feature start CAD-10`.
2. `/planejar CAD-10` numa sessão nova: lê este arquivo, o README e o plano; diverge do código → achado no `plan.md`. Aprovação humana do plano.
3. Commit **só de testes** (inclui os da seção 7, R16).
4. Código, na ordem do passo a passo da seção 6. Contrato público primeiro, se a ficha tiver.
5. Rota ou modelo novo → `pnpm run gerar:api` (gerados sempre regerados, nunca resolvidos à mão). Texto de tela → sua seção do `microcopy.md`.
6. `hx verify` (CI; local antes do merge, ~7–8 min) e `hx feature verify`.
7. PR com a nota de 3 linhas (o que está verde, o que falta, o próximo comando); o revisor confere as dependências que o `hx` não vê.
