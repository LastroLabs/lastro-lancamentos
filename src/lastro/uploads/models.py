"""Tables of the upload and of the statement read from it (DB-05, migration 0009)."""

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
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

# The foreign keys name tables of `access` and `registry` (competencia, link_cliente, membro,
# conta_bancaria): the ORM resolves them only when those models are loaded (DB-05).
import lastro.access.models
import lastro.registry.models  # noqa: F401
from lastro.core.models import Base


def _scoped(name: str, column: str, target: str) -> ForeignKeyConstraint:
    """FK carrying the firm and the client, so a row never points to another client."""
    return ForeignKeyConstraint(
        ["escritorio_id", "cliente_id", column],
        [f"{target}.escritorio_id", f"{target}.cliente_id", f"{target}.id"],
        name=name,
        ondelete="NO ACTION",
        onupdate="NO ACTION",
        deferrable=False,
    )


class Upload(Base):
    """File sent by the client (link) or by the accountant for one account and month."""

    __tablename__ = "envio"
    __table_args__ = (
        _scoped("fk_envio_competencia", "competencia_id", "competencia"),
        _scoped("fk_envio_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        _scoped("fk_envio_link_cliente", "link_id", "link_cliente"),
        ForeignKeyConstraint(
            ["escritorio_id", "enviado_por"],
            ["membro.escritorio_id", "membro.id"],
            name="fk_envio_enviado_por_membro",
            ondelete="NO ACTION",
            onupdate="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_envio_sha256"),
        CheckConstraint("origem IN ('link','contador')", name="ck_envio_origem"),
        CheckConstraint(
            "(origem = 'link') = (link_id IS NOT NULL)", name="ck_envio_origem_link"
        ),
        CheckConstraint(
            "(origem = 'contador') = (enviado_por IS NOT NULL)",
            name="ck_envio_origem_contador",
        ),
        CheckConstraint(
            "tamanho_bytes BETWEEN 1 AND 20971520", name="ck_envio_tamanho_bytes"
        ),
        Index(
            "ix_envio_escritorio_id_conta_bancaria_id_sha256",
            "escritorio_id",
            "conta_bancaria_id",
            "sha256",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    competencia_id: Mapped[UUID]
    conta_bancaria_id: Mapped[UUID]
    origem: Mapped[str] = mapped_column(Text)
    link_id: Mapped[UUID | None] = mapped_column(nullable=True)
    enviado_por: Mapped[UUID | None] = mapped_column(nullable=True)
    nome_arquivo: Mapped[str] = mapped_column(Text)
    tamanho_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(Text)
    conteudo: Mapped[bytes] = mapped_column(LargeBinary)
    recebido_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Statement(Base):
    """Statement read from one upload: one per bank account and month."""

    __tablename__ = "extrato"
    __table_args__ = (
        _scoped("fk_extrato_envio", "envio_id", "envio"),
        _scoped("fk_extrato_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        _scoped("fk_extrato_competencia", "competencia_id", "competencia"),
        UniqueConstraint("escritorio_id", "envio_id", name="uq_extrato_envio"),
        UniqueConstraint(
            "escritorio_id",
            "conta_bancaria_id",
            "mes",
            name="uq_extrato_conta_bancaria_mes",
        ),
        CheckConstraint(
            "mes = date_trunc('month', mes::timestamp)", name="ck_extrato_primeiro_dia"
        ),
        CheckConstraint(
            "classificacao IN ('aguardando','concluida','falhou')",
            name="ck_extrato_classificacao",
        ),
        CheckConstraint(
            "banco IS NULL OR banco ~ '^[0-9]{3}$'", name="ck_extrato_banco"
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    envio_id: Mapped[UUID]
    conta_bancaria_id: Mapped[UUID]
    competencia_id: Mapped[UUID]
    mes: Mapped[date] = mapped_column(Date)
    banco: Mapped[str | None] = mapped_column(Text, nullable=True)
    inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    fim: Mapped[date | None] = mapped_column(Date, nullable=True)
    saldo_final_centavos: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    soma_centavos: Mapped[int] = mapped_column(BigInteger)
    classificacao: Mapped[str] = mapped_column(
        Text, server_default=text("'aguardando'")
    )
    ia_ligada: Mapped[bool | None] = mapped_column(nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BankTransaction(Base):
    """One line of a statement; the amount is in centavos (negative is a debit)."""

    __tablename__ = "movimentacao"
    __table_args__ = (
        _scoped("fk_movimentacao_extrato", "extrato_id", "extrato"),
        _scoped("fk_movimentacao_conta_bancaria", "conta_bancaria_id", "conta_bancaria"),
        UniqueConstraint(
            "escritorio_id",
            "conta_bancaria_id",
            "id_externo",
            name="uq_movimentacao_conta_bancaria_id_externo",
        ),
        Index(
            "ix_movimentacao_escritorio_id_cliente_id_extrato_id_ordem",
            "escritorio_id",
            "cliente_id",
            "extrato_id",
            "ordem",
        ),
    )

    escritorio_id: Mapped[UUID] = mapped_column(primary_key=True)
    cliente_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    extrato_id: Mapped[UUID]
    conta_bancaria_id: Mapped[UUID]
    ordem: Mapped[int] = mapped_column(Integer)
    data: Mapped[date] = mapped_column(Date)
    valor_centavos: Mapped[int] = mapped_column(BigInteger)
    descricao: Mapped[str] = mapped_column(Text)
    id_externo: Mapped[str | None] = mapped_column(Text, nullable=True)
