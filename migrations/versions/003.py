"""Retain TED provenance and restartable assessment stages."""

import sqlalchemy as sa
from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.add_column("analysis_runs", sa.Column("checkpoint", sa.JSON))
    op.create_table(
        "notice_sources",
        sa.Column(
            "tender_id",
            sa.Integer,
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("metadata_json", sa.JSON, nullable=False),
    )


def downgrade():
    op.drop_table("notice_sources")
    op.drop_column("analysis_runs", "checkpoint")
