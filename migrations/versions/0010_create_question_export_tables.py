"""Create the tables of the questions to the client and of the exports (NUC-05, final wave).

Three tables with the pattern of 0009: primary key (escritorio_id, cliente_id, id), foreign keys
scoped by firm and client, money in BIGINT and forced row level security (same loop and policies,
copied: there is no helper). The privileges of `lastro_app` come from the default privileges of
0001: no GRANT here.

- `pergunta`: one question for a group of transactions (period, pattern, sign); four states.
- `pergunta_movimentacao`: the transactions of a question; one live question per transaction.
- `exportacao`: each export with its file, its sha256 and its totals.

It also widens the CHECKs of the rule types (+ maquininha, transferencia, receita, despesa,
emprestimo) and of the suggestion origin (+ cliente), and adds `sugestao.candidatas`.

Downgrade: restores the CHECKs of 0009 and drops the column and the three tables. It fails with
`CheckViolation` when `conta_regra_cliente` or `sugestao` already hold one of the new values:
remove those rows first.

Revision ID: 0010
Revises: 0009
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "lastro_app"
OWNER_ROLE = "lastro_owner"
CURRENT_FIRM = "NULLIF(current_setting('app.firm_id', true), '')::uuid"

# Creation order; the downgrade drops them in the reverse order of dependency.
TABLES = ("pergunta", "pergunta_movimentacao", "exportacao")
DROP_ORDER = ("pergunta_movimentacao", "pergunta", "exportacao")

# Literals, as in 0009: a migration never imports the application.
OLD_RULE_TYPES = "'tarifa_bancaria','imposto','iof','aplicacao'"
NEW_RULE_TYPES = (
    OLD_RULE_TYPES + ",'maquininha','transferencia','receita','despesa','emprestimo'"
)
OLD_ORIGINS = "'regra','historico','parecidas','ia','nenhuma'"
NEW_ORIGINS = OLD_ORIGINS + ",'cliente'"
ANSWERS = "'receita','despesa','socio','transferencia','emprestimo','nao_sei'"


def _uuid(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Uuid(), nullable=nullable)


def _id() -> sa.Column:
    return sa.Column(
        "id", sa.Uuid(), nullable=False, server_default=sa.text("gen_random_uuid()")
    )


def _text(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Text(), nullable=nullable)


def _stamp(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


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


def _member(name: str, column: str) -> sa.ForeignKeyConstraint:
    return _fk(name, ["escritorio_id", column], ["membro.escritorio_id", "membro.id"])


def _replace_check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(name, table, type_="check")
    op.create_check_constraint(name, table, condition)


def _rule_type_checks(rule_types: str, origins: str) -> None:
    _replace_check(
        "conta_regra_cliente", "ck_conta_regra_cliente_tipo", f"tipo IN ({rule_types})"
    )
    _replace_check(
        "sugestao",
        "ck_sugestao_tipo_regra_sem_conta",
        f"tipo_regra_sem_conta IS NULL OR tipo_regra_sem_conta IN ({rule_types})",
    )
    _replace_check("sugestao", "ck_sugestao_origem", f"origem IN ({origins})")


def upgrade() -> None:
    """Create the 3 tables, force row level security on them and widen the CHECKs."""
    op.create_table(
        "pergunta",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("competencia_id"),
        _text("padrao"),
        _text("sinal"),
        _text("situacao"),
        _text("resposta", nullable=True),
        _uuid("link_id", nullable=True),
        _stamp("criada_em"),
        _stamp("respondida_em", nullable=True),
        _uuid("cancelada_por", nullable=True),
        _stamp("cancelada_em", nullable=True),
        _pk("pergunta"),
        _scoped("fk_pergunta_competencia", "competencia_id", "competencia"),
        _scoped("fk_pergunta_link_cliente", "link_id", "link_cliente"),
        _member("fk_pergunta_cancelada_por_membro", "cancelada_por"),
        sa.CheckConstraint("sinal IN ('entrada','saida')", name="ck_pergunta_sinal"),
        sa.CheckConstraint(
            "situacao IN ('aberta','respondida','cancelada','resolvida')",
            name="ck_pergunta_situacao",
        ),
        sa.CheckConstraint(
            f"resposta IS NULL OR resposta IN ({ANSWERS})", name="ck_pergunta_resposta"
        ),
        sa.CheckConstraint(
            "(situacao = 'respondida')"
            " = (resposta IS NOT NULL AND respondida_em IS NOT NULL)",
            name="ck_pergunta_respondida",
        ),
        # `resolvida` (every line solved by the reclassification) has no member.
        sa.CheckConstraint(
            "situacao <> 'cancelada' OR cancelada_por IS NOT NULL",
            name="ck_pergunta_cancelada_por",
        ),
        sa.CheckConstraint(
            "resposta IS NULL OR ((resposta <> 'receita' OR sinal = 'entrada')"
            " AND (resposta <> 'despesa' OR sinal = 'saida'))",
            name="ck_pergunta_resposta_sinal",
        ),
    )
    op.create_index(
        "ix_pergunta_escritorio_id_cliente_id_competencia_id",
        "pergunta",
        ["escritorio_id", "cliente_id", "competencia_id"],
    )

    op.create_table(
        "pergunta_movimentacao",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("pergunta_id"),
        _uuid("movimentacao_id"),
        sa.Column("viva", sa.Boolean(), nullable=False),
        _pk("pergunta_movimentacao"),
        _scoped("fk_pergunta_movimentacao_pergunta", "pergunta_id", "pergunta"),
        _scoped(
            "fk_pergunta_movimentacao_movimentacao", "movimentacao_id", "movimentacao"
        ),
    )
    # One live question per transaction.
    op.create_index(
        "uq_pergunta_movimentacao_viva_por_movimentacao",
        "pergunta_movimentacao",
        ["escritorio_id", "movimentacao_id"],
        unique=True,
        postgresql_where=sa.text("viva"),
    )
    op.create_index(
        "ix_pergunta_movimentacao_escritorio_id_pergunta_id",
        "pergunta_movimentacao",
        ["escritorio_id", "pergunta_id"],
    )

    op.create_table(
        "exportacao",
        _uuid("escritorio_id"),
        _uuid("cliente_id"),
        _id(),
        _uuid("competencia_id"),
        sa.Column("mes", sa.Date(), nullable=False),
        _text("formato"),
        _text("nome_arquivo"),
        sa.Column("conteudo", sa.LargeBinary(), nullable=False),
        _text("sha256"),
        sa.Column("linhas", sa.Integer(), nullable=False),
        sa.Column("linhas_transitoria", sa.Integer(), nullable=False),
        sa.Column("entradas_centavos", sa.BigInteger(), nullable=False),
        sa.Column("saidas_centavos", sa.BigInteger(), nullable=False),
        _uuid("gerada_por"),
        _stamp("gerada_em"),
        _pk("exportacao"),
        _scoped("fk_exportacao_competencia", "competencia_id", "competencia"),
        _member("fk_exportacao_gerada_por_membro", "gerada_por"),
        sa.CheckConstraint(
            "formato IN ('planilha_dominio','txt_dominio')",
            name="ck_exportacao_formato",
        ),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_exportacao_sha256"),
        sa.CheckConstraint("linhas > 0", name="ck_exportacao_linhas"),
        sa.CheckConstraint(
            "linhas_transitoria BETWEEN 0 AND linhas",
            name="ck_exportacao_linhas_transitoria",
        ),
        sa.CheckConstraint(
            "entradas_centavos >= 0", name="ck_exportacao_entradas_centavos"
        ),
        sa.CheckConstraint(
            "saidas_centavos >= 0", name="ck_exportacao_saidas_centavos"
        ),
    )
    op.create_index(
        "ix_exportacao_escritorio_id_cliente_id_mes_gerada_em",
        "exportacao",
        ["escritorio_id", "cliente_id", "mes", "gerada_em"],
    )

    op.add_column(
        "sugestao",
        sa.Column("candidatas", postgresql.ARRAY(sa.Text()), nullable=True),
    )
    _rule_type_checks(NEW_RULE_TYPES, NEW_ORIGINS)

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
    """Restore the CHECKs of 0009 and drop the column and the 3 tables (policies go with them).

    Fails with `CheckViolation` if a row already uses a new rule type or the origin `cliente`.
    """
    _rule_type_checks(OLD_RULE_TYPES, OLD_ORIGINS)
    op.drop_column("sugestao", "candidatas")
    for table in DROP_ORDER:
        op.drop_table(table)
