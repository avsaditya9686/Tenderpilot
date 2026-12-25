"""Adopt existing core tables or bootstrap an empty private database."""

from alembic import op
from backend.models import Company, Tender, Document, DocumentChunk

revision = "001"
down_revision = None


def upgrade():
    for model in (Company, Tender, Document, DocumentChunk):
        model.__table__.create(op.get_bind(), checkfirst=True)
