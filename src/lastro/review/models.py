"""Table of the accountant's decisions on each transaction (DB-05, migration 0009)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

# The foreign keys name `membro` (access) and `movimentacao` (uploads): the ORM resolves them
# only when those models are loaded (DB-05, decision F4). Without `uploads`, the first flush of
# a `Review` fails with `NoReferencedTableError` (seam of INT-01 and REV-01).
import lastro.access.models
import lastro.registry.models
import lastro.uploads.models  # noqa: F401
from lastro.core.models import Base


class Review(Base):
    """One decision (accept, change or leave pending) of a member on a transaction."""

    __tablename__ = "revisao"
    __table_args__ = (
        ForeignKeyConstraint(
            ["escritorio_id", "cliente_id", "movimentacao_id"],
            [
                "movimentacao.escritorio_id",
                "movimentacao.cliente_id",
                "movimentacao.id",
            ],
            name="fk_revisao_movimentacao",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["escritorio_id", "membro_id"],
            ["membro.escritorio_id", "membro.id"],
            name="fk_revisao_membro",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint(
            "acao IN ('aceitar','trocar','pendente')", name="ck_revisao_acao"
        ),
        CheckConstraint(
            "acao = 'pendente' OR conta_para IS NOT NULL", name="ck_revisao_conta_para"
        ),
        Index(
            "ix_revisao_escritorio_id_movimentacao_id_revisada_em",
            "escritorio_id",
            "movimentacao_id",
            "revisada_em",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    movimentacao_id: Mapped[UUID]
    acao: Mapped[str] = mapped_column(Text)
    conta_de: Mapped[str | None] = mapped_column(Text, nullable=True)
    conta_para: Mapped[str | None] = mapped_column(Text, nullable=True)
    membro_id: Mapped[UUID]
    revisada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
