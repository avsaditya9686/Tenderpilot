"""Named accounts and private data ownership. Legacy private records belong to org 1."""

from alembic import op
import sqlalchemy as sa
from backend.workspace_models import Account, Login, Audit, DocumentOwner, TenderOwner

revision = "004"
down_revision = "003"


def upgrade():
    for model in (Account, Login, Audit, DocumentOwner, TenderOwner):
        model.__table__.create(op.get_bind())
    op.add_column(
        "analysis_runs",
        sa.Column("org", sa.Integer, nullable=False, server_default="1"),
    )
    op.add_column("analysis_runs", sa.Column("author", sa.String))
    op.execute(
        "INSERT INTO document_owners(document_id,org) SELECT id,1 FROM documents"
    )
    op.execute(
        "INSERT INTO tender_owners(tender_id,org) SELECT id,1 FROM tenders WHERE id NOT IN (SELECT tender_id FROM notice_sources)"
    )
