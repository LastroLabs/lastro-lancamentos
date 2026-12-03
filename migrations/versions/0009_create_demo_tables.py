"""Create the DB-05 tables of the demo: upload, statement, transactions, suggestions, review.

Seven tables, all with the primary key (escritorio_id, cliente_id, id), foreign keys scoped by firm
and client, money in BIGINT and forced row level security (same loop and policies as 0005). The
privileges of `lastro_app` come from the default privileges of 0001: no GRANT here.

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "lastro_app"
OWNER_ROLE = "lastro_owner"
CURRENT_FIRM = "NULLIF(current_setting('app.firm_id', true), '')::uuid"

# Creation order; the downgrade drops them in the reverse order of dependency.
TABLES = (
    "envio",
    "extrato",
    "movimentacao",
    "sugestao",
    "regra_historico",
    "conta_regra_cliente",
    "revisao",
)
DROP_ORDER = (
    "revisao",
    "sugestao",
    "regra_historico",
    "conta_regra_cliente",
    "movimentacao",
    "extrato",
    "envio",
)

ACCOUNT_CODE = "^[0-9]{1,20}$"
RULE_TYPES = "'tarifa_bancaria','imposto','iof','aplicacao'"


def _uuid(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Uuid(), nullable=nullable)


def _id() -> sa.Column:
    return sa.Column(
        "id", sa.Uuid(), nullable=False, server_default=sa.text("gen_random_uuid()")
    )


def _text(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Text(), nullable=nullable)


def _stamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False)


def _fk(
    name: str, columns: list[str], references: list[str]
) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        columns,
        references,
        name=name,
        ondelete="NO ACTION",
        onupdate="NO ACTION",
        deferrable=False,
    )


def _pk(table: str) -> sa.PrimaryKeyConstraint:
    return sa.PrimaryKeyConstraint(
        "escritorio_id", "cliente_id", "id", name=f"pk_{table}"
    )


def _scoped(name: str, column: str, target: str) -> sa.ForeignKeyConstraint:
    """FK to `target` carrying the firm and the client, so a row never crosses clients."""
    return _fk(
        name,
        ["escritorio_id", "cliente_id", column],
        [f"{target}.escritorio_id", f"{target}.cliente_id", f"{target}.id"],
    )


def _client(table: str) -> sa.ForeignKeyConstraint:
    return _fk(
        f"fk_{table}_cliente",
        ["escritorio_id", "cliente_id"],
        ["cliente.escritorio_id", "cliente.id"],
    )


def _member(name: str, column: str) -> sa.ForeignKeyConstraint:
    return _fk(
        name, ["escritorio_id", column], ["membro.escritorio_id", "membro.id"]
    )


def upgrade() -> None:
    """Create the 7 tables and force row level security on them."""
    op.create_table(
        "envio",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("competencia_id"),
        _uuid("conta_bancaria_id"),
        _text("origem"),
        _uuid("link_id", nullable=True),
        _uuid("enviado_por", nullable=True),
        _text("nome_arquivo"),
        sa.Column("tamanho_bytes", sa.Integer(), nullable=False),
        _text("sha256"),
        sa.Column("conteudo", sa.LargeBinary(), nullable=False),
        _stamp("recebido_em"),
        _pk("envio"),
        _scoped("fk_envio_competencia", "competencia_id", "competencia"),
        _scoped("fk_envio_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        _scoped("fk_envio_link_cliente", "link_id", "link_cliente"),
        _member("fk_envio_enviado_por_membro", "enviado_por"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_envio_sha256"),
        sa.CheckConstraint("origem IN ('link','contador')", name="ck_envio_origem"),
        sa.CheckConstraint(
            "(origem = 'link') = (link_id IS NOT NULL)", name="ck_envio_origem_link"
        ),
        sa.CheckConstraint(
            "(origem = 'contador') = (enviado_por IS NOT NULL)",
            name="ck_envio_origem_contador",
        ),
        sa.CheckConstraint(
            "tamanho_bytes BETWEEN 1 AND 20971520", name="ck_envio_tamanho_bytes"
        ),
    )
    op.create_index(
        "ix_envio_escritorio_id_conta_bancaria_id_sha256",
        "envio",
        ["escritorio_id", "conta_bancaria_id", "sha256"],
    )

    op.create_table(
        "extrato",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("envio_id"),
        _uuid("conta_bancaria_id"),
        _uuid("competencia_id"),
        sa.Column("mes", sa.Date(), nullable=False),
        _text("banco", nullable=True),
        sa.Column("inicio", sa.Date(), nullable=True),
        sa.Column("fim", sa.Date(), nullable=True),
        sa.Column("saldo_final_centavos", sa.BigInteger(), nullable=True),
        sa.Column("soma_centavos", sa.BigInteger(), nullable=False),
        sa.Column(
            "classificacao",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'aguardando'"),
        ),
        sa.Column("ia_ligada", sa.Boolean(), nullable=True),
        _stamp("criado_em"),
        _pk("extrato"),
        _scoped("fk_extrato_envio", "envio_id", "envio"),
        _scoped("fk_extrato_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        _scoped("fk_extrato_competencia", "competencia_id", "competencia"),
        sa.UniqueConstraint("escritorio_id", "envio_id", name="uq_extrato_envio"),
        sa.UniqueConstraint(
            "escritorio_id",
            "conta_bancaria_id",
            "mes",
            name="uq_extrato_conta_bancaria_mes",
        ),
        sa.CheckConstraint(
            "mes = date_trunc('month', mes::timestamp)", name="ck_extrato_primeiro_dia"
        ),
        sa.CheckConstraint(
            "classificacao IN ('aguardando','concluida','falhou')",
            name="ck_extrato_classificacao",
        ),
        sa.CheckConstraint(
            "banco IS NULL OR banco ~ '^[0-9]{3}$'", name="ck_extrato_banco"
        ),
    )

    op.create_table(
        "movimentacao",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("extrato_id"),
        _uuid("conta_bancaria_id"),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("valor_centavos", sa.BigInteger(), nullable=False),
        _text("descricao"),
        _text("id_externo", nullable=True),
        _pk("movimentacao"),
        _scoped("fk_movimentacao_extrato", "extrato_id", "extrato"),
        _scoped("fk_movimentacao_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        # NULL id_externo never collides: PostgreSQL treats NULLs as distinct.
        sa.UniqueConstraint(
            "escritorio_id",
            "conta_bancaria_id",
            "id_externo",
            name="uq_movimentacao_conta_bancaria_id_externo",
        ),
    )
    op.create_index(
        "ix_movimentacao_escritorio_id_cliente_id_extrato_id_ordem",
        "movimentacao",
        ["escritorio_id", "cliente_id", "extrato_id", "ordem"],
    )

    op.create_table(
        "sugestao",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("movimentacao_id"),
        _text("conta_codigo", nullable=True),
        _text("origem"),
        _text("confianca"),
        _text("tipo_regra_sem_conta", nullable=True),
        sa.Column("atual", sa.Boolean(), nullable=False),
        _stamp("criada_em"),
        _pk("sugestao"),
        _scoped("fk_sugestao_movimentacao", "movimentacao_id", "movimentacao"),
        sa.CheckConstraint(
            "origem IN ('regra','historico','parecidas','ia','nenhuma')",
            name="ck_sugestao_origem",
        ),
        sa.CheckConstraint(
            "confianca IN ('alta','media','baixa')", name="ck_sugestao_confianca"
        ),
        sa.CheckConstraint(
            "(origem = 'nenhuma') = (conta_codigo IS NULL)",
            name="ck_sugestao_origem_conta",
        ),
        sa.CheckConstraint(
            f"conta_codigo IS NULL OR conta_codigo ~ '{ACCOUNT_CODE}'",
            name="ck_sugestao_conta_codigo",
        ),
        sa.CheckConstraint(
            "tipo_regra_sem_conta IS NULL OR"
            f" tipo_regra_sem_conta IN ({RULE_TYPES})",
            name="ck_sugestao_tipo_regra_sem_conta",
        ),
    )
    op.create_index(
        "uq_sugestao_atual_por_movimentacao",
        "sugestao",
        ["escritorio_id", "movimentacao_id"],
        unique=True,
        postgresql_where=sa.text("atual"),
    )

    op.create_table(
        "regra_historico",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _text("padrao"),
        _text("conta_codigo"),
        _text("origem"),
        _uuid("membro_id"),
        sa.Column("ativa", sa.Boolean(), nullable=False),
        _stamp("criada_em"),
        _pk("regra_historico"),
        _client("regra_historico"),
        _member("fk_regra_historico_membro", "membro_id"),
        sa.CheckConstraint("padrao <> ''", name="ck_regra_historico_padrao"),
        sa.CheckConstraint(
            f"conta_codigo ~ '{ACCOUNT_CODE}'", name="ck_regra_historico_conta_codigo"
        ),
        sa.CheckConstraint(
            "origem IN ('aceite','correcao')", name="ck_regra_historico_origem"
        ),
    )
    op.create_index(
        "uq_regra_historico_ativa_por_padrao",
        "regra_historico",
        ["escritorio_id", "cliente_id", "padrao"],
        unique=True,
        postgresql_where=sa.text("ativa"),
    )

    op.create_table(
        "conta_regra_cliente",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _text("tipo"),
        _text("conta_codigo"),
        _uuid("atualizada_por", nullable=True),
        _stamp("atualizada_em"),
        _pk("conta_regra_cliente"),
        _client("conta_regra_cliente"),
        _member("fk_conta_regra_cliente_membro", "atualizada_por"),
        sa.UniqueConstraint(
            "escritorio_id", "cliente_id", "tipo", name="uq_conta_regra_cliente_tipo"
        ),
        sa.CheckConstraint(
            f"tipo IN ({RULE_TYPES})", name="ck_conta_regra_cliente_tipo"
        ),
        sa.CheckConstraint(
            f"conta_codigo ~ '{ACCOUNT_CODE}'", name="ck_conta_regra_cliente_conta_codigo"
        ),
    )

    op.create_table(
        "revisao",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("movimentacao_id"),
        _text("acao"),
        _text("conta_de", nullable=True),
        _text("conta_para", nullable=True),
        _uuid("membro_id"),
        _stamp("revisada_em"),
        _pk("revisao"),
        _scoped("fk_revisao_movimentacao", "movimentacao_id", "movimentacao"),
        _member("fk_revisao_membro", "membro_id"),
        sa.CheckConstraint(
            "acao IN ('aceitar','trocar','pendente')", name="ck_revisao_acao"
        ),
        sa.CheckConstraint(
            "acao = 'pendente' OR conta_para IS NOT NULL", name="ck_revisao_conta_para"
        ),
    )
    op.create_index(
        "ix_revisao_escritorio_id_movimentacao_id_revisada_em",
        "revisao",
        ["escritorio_id", "movimentacao_id", "revisada_em"],
    )

    rule = f"escritorio_id = {CURRENT_FIRM}"
    for table in TABLES:
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE public.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY isolamento_escritorio ON public.{table}"
            f" FOR ALL TO {APP_ROLE} USING ({rule}) WITH CHECK ({rule})"
        )
        op.execute(
            f"CREATE POLICY acesso_do_dono ON public.{table}"
            f" FOR ALL TO {OWNER_ROLE} USING (true) WITH CHECK (true)"
        )


def downgrade() -> None:
    """Drop the 7 tables (their policies go with them), in reverse order of dependency."""
    for table in DROP_ORDER:
        op.drop_table(table)
