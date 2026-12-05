"""Tables of the suggested account and of what the firm learned (DB-05, migrations 0009 and 0010)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

# The foreign keys name tables of `access` and `registry` (competencia, link_cliente, membro,
# conta_bancaria, cliente): the ORM resolves them only when those models are loaded (DB-05).
import lastro.access.models
import lastro.registry.models

# `sugestao` points to `movimentacao`: without the uploads models, the first flush (or any
# sort of the metadata) fails with `NoReferencedTableError` (review of CLA-01, decision F4).
import lastro.uploads.models  # noqa: F401
from lastro.core.models import Base

ACCOUNT_CODE = "^[0-9]{1,20}$"
# Widened by the 0010 (NUC-05): the rule types of the final wave and the origin `cliente`.
RULE_TYPES = (
    "'tarifa_bancaria','imposto','iof','aplicacao',"
    "'maquininha','transferencia','receita','despesa','emprestimo'"
)
ORIGINS = "'regra','historico','parecidas','ia','nenhuma','cliente'"


class SuggestionRow(Base):
    """Suggestion of an account for one transaction; only one per transaction is current."""

    __tablename__ = "sugestao"
    __table_args__ = (
        ForeignKeyConstraint(
            ["escritorio_id", "cliente_id", "movimentacao_id"],
            [
                "movimentacao.escritorio_id",
                "movimentacao.cliente_id",
                "movimentacao.id",
            ],
            name="fk_sugestao_movimentacao",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint(f"origem IN ({ORIGINS})", name="ck_sugestao_origem"),
        CheckConstraint(
            "confianca IN ('alta','media','baixa')", name="ck_sugestao_confianca"
        ),
        CheckConstraint(
            "(origem = 'nenhuma') = (conta_codigo IS NULL)",
            name="ck_sugestao_origem_conta",
        ),
        CheckConstraint(
            f"conta_codigo IS NULL OR conta_codigo ~ '{ACCOUNT_CODE}'",
            name="ck_sugestao_conta_codigo",
        ),
        CheckConstraint(
            f"tipo_regra_sem_conta IS NULL OR tipo_regra_sem_conta IN ({RULE_TYPES})",
            name="ck_sugestao_tipo_regra_sem_conta",
        ),
        Index(
            "uq_sugestao_atual_por_movimentacao",
            "escritorio_id",
            "movimentacao_id",
            unique=True,
            postgresql_where=text("atual"),
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    movimentacao_id: Mapped[UUID]
    conta_codigo: Mapped[str | None] = mapped_column(Text, nullable=True)
    origem: Mapped[str] = mapped_column(Text)
    confianca: Mapped[str] = mapped_column(Text)
    tipo_regra_sem_conta: Mapped[str | None] = mapped_column(Text, nullable=True)
    atual: Mapped[bool]
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Codes the AI hesitated between (IA-09, could); NULL when there is nothing to show.
    candidates: Mapped[list[str] | None] = mapped_column(
        "candidatas", ARRAY(Text), nullable=True
    )


class HistoryRule(Base):
    """Pattern of a description learned from an accepted or corrected suggestion."""

    __tablename__ = "regra_historico"
    __table_args__ = (
        ForeignKeyConstraint(
            ["escritorio_id", "cliente_id"],
            ["cliente.escritorio_id", "cliente.id"],
            name="fk_regra_historico_cliente",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["escritorio_id", "membro_id"],
            ["membro.escritorio_id", "membro.id"],
            name="fk_regra_historico_membro",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint("padrao <> ''", name="ck_regra_historico_padrao"),
        CheckConstraint(
            f"conta_codigo ~ '{ACCOUNT_CODE}'", name="ck_regra_historico_conta_codigo"
        ),
        CheckConstraint(
            "origem IN ('aceite','correcao')", name="ck_regra_historico_origem"
        ),
        Index(
            "uq_regra_historico_ativa_por_padrao",
            "escritorio_id",
            "cliente_id",
            "padrao",
            unique=True,
            postgresql_where=text("ativa"),
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    padrao: Mapped[str] = mapped_column(Text)
    conta_codigo: Mapped[str] = mapped_column(Text)
    origem: Mapped[str] = mapped_column(Text)
    membro_id: Mapped[UUID]
    ativa: Mapped[bool]
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
