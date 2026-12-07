# Prova de hospedagem da homologação

**Status.** Prova técnica executada para a [issue #196](https://github.com/LastroLabs/lastro-lancamentos/issues/196). O [ADR](DECISIONS.md) registra o aval para o PostgreSQL 17.12 na homologação sintética, a versão oficial 18 e as condições aprovadas para a homologação. A base ensaiada foi `developer` em `4dba7a64d1e0ab84363fe435e0ba4344b621aa93`, com Alembic em `0010` e revisão anterior `0009`.

## Recorte

A banca segue no ambiente local com túnel. A homologação hospedada usa dados sintéticos, com API e SPA do Lastro. D-G e D-I distinguem as verificações de integridade dos leitores da conferência de saldo da VAL-01. A extensão temporária de D7/D8 à homologação exige registro de aceite. O piloto é tratado na [issue #204](https://github.com/LastroLabs/lastro-lancamentos/issues/204).

## Evidência já obtida

| Checagem | Resultado |
|---|---|
| `python -m alembic heads` | Uma ponta, `0010`. |
| `python -m alembic upgrade base:head --sql` | SQL estático gerado com 801 linhas. |
| `python -m alembic upgrade 0009:0010 --sql` | SQL estático gerado com 119 linhas. Registra a passagem de `0009` para `0010`. |
| Migrações no PostgreSQL 18.7 e 17.12 | Aprovadas nos dois bancos descartáveis, com Alembic no serviço Linux `dev` e SHA `4dba7a6`. Instalação limpa e upgrade de `0009` chegaram a `0010`. A reaplicação concluiu sem nova migração e o registro sintético permaneceu. Os dois servidores registraram `plpgsql 1.0`. |
| Suíte completa no PostgreSQL 18.7 | 916 passaram, zero falhas e zero erros (6 min 49 s). |
| Suíte completa no PostgreSQL 17.12 | 914 passaram, duas falhas e zero erros (6 min 11 s). As duas falhas ocorreram em asserções que exigem PostgreSQL 18. O teste da DB-01 encerrou nessa asserção antes de executar as demais checagens de esquema. |
| Versão do Supabase na região escolhida | `SHOW server_version;` retornou `17.12` no projeto descartável `lastro-prova-pg`, no plano Free. O painel confirmou São Paulo (`sa-east-1`). Resultado observado em 07/12/2026 no projeto de prova. |
| Checagem inicial de papéis no Supabase | O SQL Editor executou como `postgres`, sem superusuário, com permissão de criar papéis e objetos em `public`. O esquema público estava vazio. Uma transação criou os papéis temporários sem login, habilitou RLS em uma tabela vazia, executou leitura como `lastro_app` e reverteu tudo. A consulta posterior confirmou a remoção da tabela e dos dois papéis. |
| Migrações e isolamento no Supabase 17.12 | Aprovados no SHA `4dba7a6`. A conexão pelo Session pooler em São Paulo usou `sslmode=verify-full` com a CA oficial do Supabase. A instalação limpa e o upgrade `0009 → 0010` executaram o SQL gerado pelo Alembic no servidor. O registro sintético foi preservado no upgrade. A prova verificou privilégios e RLS entre dois escritórios sintéticos como `lastro_app`. O rollback de cada cenário foi seguido por nova checagem de esquema e papéis vazios. |
| Rede Fly.io → Supabase | Em 07/12/2026, a máquina descartável em São Paulo (`gru`) estabeleceu TLS 1.3 com o Session Pooler do Supabase. O log exibiu `Verification: OK`, `TLS_OK` e saída com código 0. A prova verificou alcance de rede e identidade do servidor. |

O Alembic foi executado com Python 3.14.3 e Alembic 1.18.5, em modo offline, com URLs sintéticas para localhost. A geração de SQL não executa as instruções em um servidor.

O [Compose](../../docker-compose.yml#L58) e o [Testcontainers](../../tests/core/conftest.py#L28) fixam PostgreSQL 18 independentemente. Neste SHA, as migrações não incluem `CREATE EXTENSION` e a [CLA-02](../../src/lastro/classification/similarity.py) calcula trigramas em Python. Os logs `pg18-migrations.txt`, `pg17-migrations.txt` e `sha.txt` da execução `aa53d376` registram a prova local.

Os relatórios JUnit `pg18-pytest.xml` e `pg17-pytest.xml` da execução `1a850b63` confirmam os totais no mesmo SHA. Em PostgreSQL 17.12, as falhas foram `test_migracao_db01_cria_tabelas_de_identidade_com_colunas_e_chaves` ([asserção](../../tests/access/test_identity_schema.py#L375)) e `test_ambiente_de_verificacao_tem_python_e_banco_decididos` ([asserção](../../tests/core/test_ambiente.py#L264)). A cobertura restante daquele teste de esquema no 17 não foi executada.

A execução gerenciada de 07/12/2026 foi feita do PowerShell local com `tools/hosting-supabase-proof.py` e a CA baixada de **Database Settings → SSL Configuration**. O script usou a sessão administrativa para assumir papéis temporários sem login. Na Fly.io, `openssl s_client -starttls postgres` verificou o certificado pela CA oficial e validou o hostname. A consulta autenticada a partir do host da API e a separação de credenciais ficam na #197.

## Como executar a comparação

Em um PowerShell com acesso ao Docker, execute `& .\tools\hosting-postgres-proof.ps1` a partir desta cópia do projeto. O script usa o serviço `dev` do Docker Compose, com as versões de Python, Node, pnpm e dependências usadas pelo projeto. Ele cria uma rede própria e conecta cada banco descartável pelo nome do contêiner, sem publicar portas. Os logs de migrações, pytest e JUnit ficam na pasta indicada no terminal. O código de saída bruto da suíte em 17 pode refletir as duas asserções de versão registradas acima.

Para verificar apenas a instalação limpa e o upgrade nos dois bancos, acrescente `-MigrationsOnly`. Essa execução não roda o pytest. A construção inicial da imagem `dev` pode demorar.

Com as migrações já verificadas no mesmo SHA, use `-TestsOnly` para rodar apenas a suíte. O pytest usa a configuração de paralelismo do repositório.

Usar o mesmo SHA, Python 3.14 e as dependências do `uv.lock`. Manter bancos e volumes descartáveis separados. Para cada versão, registrar a saída de `SHOW server_version`, o digest da imagem e as extensões instaladas (`SELECT extname, extversion FROM pg_extension ORDER BY extname`).

1. Em cada instância, aplicar o [bootstrap de papéis](../../migrations/bootstrap/create_roles.sql) com o papel administrativo. Rodar `python -m alembic upgrade head` como `lastro_owner` em banco vazio e confirmar `0010` com `python -m alembic current`.
2. Em outro banco limpo da mesma instância, rodar `python -m alembic upgrade 0009`, preparar a evidência sintética da revisão anterior e rodar `python -m alembic upgrade head`. Confirmar `0010` e conferir a preservação dos registros sintéticos, as permissões de `lastro_app` e as políticas de RLS. Repetir `upgrade head` para conferir a reaplicação.
3. Rodar a suíte de controle no PostgreSQL 18 com `hx verify`. Para o ensaio com 17, em uma cópia descartável do mesmo SHA, usar um plugin temporário de pytest fora de `tests/` que altere apenas a imagem da fixture em memória. Rodar inicialmente a suíte inteira e registrar o resultado bruto. Usar o mesmo modo de execução serializado para a comparação diagnóstica se necessário.
4. Separar as falhas por imposição da versão vigente das regressões funcionais. Há duas asserções de major 18 conhecidas: `test_ambiente_de_verificacao_tem_python_e_banco_decididos` e `test_migracao_db01_cria_tabelas_de_identidade_com_colunas_e_chaves`. A segunda também cobre o DDL da DB-01. Se parar na checagem de versão, registrar a cobertura restante como pendente e reproduzir seus oráculos no ensaio sintético. O teste que exige a imagem 18 no Compose continua válido com o Compose original.
5. Só depois de uma decisão aprovada sobre a versão alterar BD-01 a BD-08, a CI ou os testes que codificam a versão oficial.

O plugin temporário pode usar o carregamento da fixture existente. Salvar como `lastro_pg17_probe.py` em diretório temporário e tornar esse diretório e `src/` importáveis com `PYTHONPATH`. Executar `python -m pytest -p lastro_pg17_probe -n 0` após ativar o ambiente fixado pelo lockfile.

```python
import sys


def pytest_sessionstart(session):
    sys.modules["_lastro_core_fixtures"].POSTGRES_IMAGE = "postgres:17"
```

## Opções para decisão

### Prova no Supabase gerenciado

1. Confirmar no painel que o projeto descartável está na região São Paulo (`sa-east-1`). No SQL Editor, executar `SHOW server_version;` e registrar a saída com a região. Usar só dados sintéticos.
2. No mesmo SHA da prova local, aplicar Alembic como papel de migração e verificar o acesso com o papel de runtime. Confirmar a revisão `0010`, permissões e isolamento por RLS. Registrar o endpoint usado, sem credenciais.
3. A partir do host candidato para a API, verificar acesso ao PostgreSQL com `sslmode=verify-full`. Anotar se foi usada conexão direta ou pool em modo sessão e registrar o resultado.
4. Consolidar a evidência e submeter o ADR à coordenação com custos, teto mensal, titularidade, domínio e recorte da homologação. Manter a versão oficial até haver uma decisão registrada.

Referência para a consulta de versão: [documentação do Supabase](https://supabase.com/docs/guides/database/postgres/which-version-of-postgres).

Para a prova do banco descartável, `tools/hosting-supabase-proof.py` recebe o host do pooler em modo sessão e a referência do projeto. A senha entra pelo terminal sem eco. O script exige TLS com validação do certificado e do host, aplica o SQL gerado pelo Alembic em transações e reverte os objetos de prova. As checagens incluem revisão, preservação de registro sintético no upgrade, permissões de runtime e RLS entre dois escritórios sintéticos. A conexão em produção com os papéis autenticados permanece uma prova separada.

| Frente | Candidato a validar | Evidência pendente |
|---|---|---|
| SPA e DNS | Vercel como candidata, com o endereço do provedor na homologação | Confirmar titularidade, resolução, certificado e envio de sessão no navegador na #199. |
| Banco e Storage | Supabase Free em São Paulo (`sa-east-1`) para o banco de homologação | Validar os papéis autenticados de migração e runtime na #197. O Storage privado fica na #200. |
| API e worker | Fly.io em São Paulo (`gru`), com processos separados | Confirmar orçamento e conexão autenticada. Comparar ECS/Fargate em São Paulo se o Fly.io não atender aos critérios. |

Para a prova de rede, conferir DNS, alcance IPv4/IPv6, validação de certificado com `sslmode=verify-full` e o modo de conexão por processo. Testar conexão direta para Alembic e worker quando a rede permitir. Avaliar pool em modo sessão quando necessário. Registrar separadamente o suporte a notificações da fila antes de qualquer escolha de pool em modo transação.

A coordenação deu aval para o PostgreSQL 17.12 no Supabase na homologação sintética. O PostgreSQL 18 foi validado no Docker e segue como versão oficial. Antes de ampliar o uso do 17.12, registrar a cobertura de esquema da DB-01 ainda pendente nessa versão e obter novo aceite.

### Referência de custo para operação contínua

Para a homologação sintética, o teto aprovado é R$ 0, com os endereços dos provedores. As contas pessoais de Supabase e Fly.io são provisórias. O crédito inicial da Fly.io cobriu a prova curta e a viabilidade contínua nesse teto ainda está pendente.

- **Prova técnica descartável:** realizada no Supabase Free, de US$ 0/mês, com dados sintéticos, em `sa-east-1`. A conexão TLS, as migrações e a RLS passaram nesse plano. O orçamento abaixo trata de ambientes hospedados para uso contínuo.

- **Homologação:** Vercel Pro a partir de US$ 20/mês com um assento pago e Supabase Pro de US$ 25/mês com uma instância Micro coberta pelo crédito de compute. Subtotal de **US$ 45/mês** antes do host da API, domínio, tributos e excedentes.
- **Homologação e piloto:** com dois projetos Micro na mesma organização Pro e a mesma equipe Vercel, a segunda instância soma cerca de US$ 10/mês ao subtotal, que passa a **US$ 55/mês**. Confirmar a cobrança efetiva e se o isolamento operacional exige outra organização.
- **A cotar:** máquinas da API e worker, horas ligadas, DNS/domínio, tráfego, Storage e cópias dos objetos, monitoramento, assentos adicionais e IA se aprovada. Titularidade, operador, acesso administrativo e teto mensal ficam `[definir]` até a coordenação aprovar.

Fontes dos fornecedores: [Vercel Pro](https://vercel.com/docs/plans/pro-plan), [preços Supabase](https://supabase.com/pricing), [regiões Supabase](https://supabase.com/docs/guides/platform/regions), [conexões Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres), [regiões Fly.io](https://docs.fly.io/reference/regions) e [preços Fly.io](https://docs.fly.io/about/pricing).
