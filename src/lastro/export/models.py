"""Table of the exports of a client's month (NUC-05, migration 0010)."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

# The foreign keys name tables of `access` and `registry` (competencia, membro): the ORM resolves
# them only when those models are loaded (decision F4, extended to `export` in the final wave).
import lastro.access.models
import lastro.registry.models  # noqa: F401
from lastro.core.models import Base


class ExportRecord(Base):
    """One generated export: the file, its sha256 and its totals in cents."""

    __tablename__ = "exportacao"
    __table_args__ = (
        ForeignKeyConstraint(
            ["escritorio_id", "cliente_id", "competencia_id"],
            [
                "competencia.escritorio_id",
                "competencia.cliente_id",
                "competencia.id",
            ],
            name="fk_exportacao_competencia",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["escritorio_id", "gerada_por"],
            ["membro.escritorio_id", "membro.id"],
            name="fk_exportacao_gerada_por_membro",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint(
            "formato IN ('planilha_dominio','txt_dominio')",
            name="ck_exportacao_formato",
        ),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_exportacao_sha256"),
        CheckConstraint("linhas > 0", name="ck_exportacao_linhas"),
        CheckConstraint(
            "linhas_transitoria BETWEEN 0 AND linhas",
            name="ck_exportacao_linhas_transitoria",
        ),
        CheckConstraint(
            "entradas_centavos >= 0", name="ck_exportacao_entradas_centavos"
        ),
        CheckConstraint("saidas_centavos >= 0", name="ck_exportacao_saidas_centavos"),
        Index(
            "ix_exportacao_escritorio_id_cliente_id_mes_gerada_em",
            "escritorio_id",
            "cliente_id",
            "mes",
            "gerada_em",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    competencia_id: Mapped[UUID]
    mes: Mapped[date] = mapped_column(Date)
    formato: Mapped[str] = mapped_column(Text)
    nome_arquivo: Mapped[str] = mapped_column(Text)
    conteudo: Mapped[bytes] = mapped_column(LargeBinary)
    sha256: Mapped[str] = mapped_column(Text)
    linhas: Mapped[int] = mapped_column(Integer)
    linhas_transitoria: Mapped[int] = mapped_column(Integer)
    entradas_centavos: Mapped[int] = mapped_column(BigInteger)
    saidas_centavos: Mapped[int] = mapped_column(BigInteger)
    gerada_por: Mapped[UUID]
    gerada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
