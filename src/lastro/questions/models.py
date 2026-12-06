"""Tables of the questions to the client and of their transactions (NUC-05, migration 0010)."""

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

# The foreign keys name tables of `access`, `registry` and `uploads` (competencia, link_cliente,
# membro, movimentacao): the ORM resolves them only when those models are loaded (decision F4,
# extended to `questions` in the final wave).
import lastro.access.models
import lastro.registry.models
import lastro.uploads.models  # noqa: F401
from lastro.core.models import Base

ANSWERS = "'receita','despesa','socio','transferencia','emprestimo','nao_sei'"


def _fk(name: str, columns: list[str], references: list[str]) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        columns,
        references,
        name=name,
        ondelete="NO ACTION",
        onupdate="NO ACTION",
        deferrable=False,
    )


def _scoped(name: str, column: str, target: str) -> ForeignKeyConstraint:
    """FK carrying the firm and the client, so a row never points to another client."""
    return _fk(
        name,
        ["escritorio_id", "cliente_id", column],
        [f"{target}.escritorio_id", f"{target}.cliente_id", f"{target}.id"],
    )


class Question(Base):
    """One question to the client for a group of transactions (period, pattern, sign)."""

    __tablename__ = "pergunta"
    __table_args__ = (
        _scoped("fk_pergunta_competencia", "competencia_id", "competencia"),
        _scoped("fk_pergunta_link_cliente", "link_id", "link_cliente"),
        _fk(
            "fk_pergunta_cancelada_por_membro",
            ["escritorio_id", "cancelada_por"],
            ["membro.escritorio_id", "membro.id"],
        ),
        CheckConstraint("sinal IN ('entrada','saida')", name="ck_pergunta_sinal"),
        CheckConstraint(
            "situacao IN ('aberta','respondida','cancelada','resolvida')",
            name="ck_pergunta_situacao",
        ),
        CheckConstraint(
            f"resposta IS NULL OR resposta IN ({ANSWERS})", name="ck_pergunta_resposta"
        ),
        CheckConstraint(
            "(situacao = 'respondida')"
            " = (resposta IS NOT NULL AND respondida_em IS NOT NULL)",
            name="ck_pergunta_respondida",
        ),
        CheckConstraint(
            "situacao <> 'cancelada' OR cancelada_por IS NOT NULL",
            name="ck_pergunta_cancelada_por",
        ),
        CheckConstraint(
            "resposta IS NULL OR ((resposta <> 'receita' OR sinal = 'entrada')"
            " AND (resposta <> 'despesa' OR sinal = 'saida'))",
            name="ck_pergunta_resposta_sinal",
        ),
        Index(
            "ix_pergunta_escritorio_id_cliente_id_competencia_id",
            "escritorio_id",
            "cliente_id",
            "competencia_id",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    competencia_id: Mapped[UUID]
    padrao: Mapped[str] = mapped_column(Text)
    sinal: Mapped[str] = mapped_column(Text)
    situacao: Mapped[str] = mapped_column(Text)
    resposta: Mapped[str | None] = mapped_column(Text, nullable=True)
    link_id: Mapped[UUID | None] = mapped_column(nullable=True)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    respondida_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancelada_por: Mapped[UUID | None] = mapped_column(nullable=True)
    cancelada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class QuestionLine(Base):
    """A transaction of a question; `viva` is false once it left the question."""

    __tablename__ = "pergunta_movimentacao"
    __table_args__ = (
        _scoped("fk_pergunta_movimentacao_pergunta", "pergunta_id", "pergunta"),
        _scoped(
            "fk_pergunta_movimentacao_movimentacao", "movimentacao_id", "movimentacao"
        ),
        Index(
            "uq_pergunta_movimentacao_viva_por_movimentacao",
            "escritorio_id",
            "movimentacao_id",
            unique=True,
            postgresql_where=text("viva"),
        ),
        Index(
            "ix_pergunta_movimentacao_escritorio_id_pergunta_id",
            "escritorio_id",
            "pergunta_id",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    pergunta_id: Mapped[UUID]
    movimentacao_id: Mapped[UUID]
    viva: Mapped[bool]
