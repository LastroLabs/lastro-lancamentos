"""Store the shared public link refusal windows used in homologation."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create an environment-wide counter with access limited to the API role."""
    op.create_table(
        "public_link_refusals",
        sa.Column("client_key", sa.LargeBinary(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("refusal_count", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("client_key", name="pk_public_link_refusals"),
        sa.CheckConstraint("length(client_key) = 32", name="ck_public_link_refusals_client_key"),
        sa.CheckConstraint("refusal_count > 0", name="ck_public_link_refusals_refusal_count"),
        schema="public",
    )
    op.create_index(
        "ix_public_link_refusals_expires_at",
        "public_link_refusals",
        ["expires_at"],
        schema="public",
    )
    op.execute("REVOKE ALL ON TABLE public.public_link_refusals FROM PUBLIC, lastro_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.public_link_refusals TO lastro_app"
    )


def downgrade() -> None:
    """Remove only the homologation refusal counters."""
    op.drop_table("public_link_refusals", schema="public")
