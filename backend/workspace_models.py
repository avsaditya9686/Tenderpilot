from sqlalchemy import ForeignKey, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.models import Base
from datetime import datetime


class Run(Base):
    __tablename__ = "analysis_runs"
    org: Mapped[int] = mapped_column(default=1)
    author: Mapped[str | None]
    id: Mapped[int] = mapped_column(primary_key=True)
    tender_id: Mapped[int] = mapped_column(ForeignKey("tenders.id"))
    snapshot: Mapped[dict] = mapped_column(JSON)
    report: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    decision: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    checkpoint: Mapped[dict | None] = mapped_column(JSON)

    @property
    def stage(self):
        return (
            (self.checkpoint or {}).get("next", "extract")
            if self.status in ("queued", "failed")
            else self.status
        )


class NoticeSource(Base):
    __tablename__ = "notice_sources"
    tender_id: Mapped[int] = mapped_column(
        ForeignKey("tenders.id", ondelete="CASCADE"), primary_key=True
    )
    metadata_json: Mapped[dict] = mapped_column(JSON)


class Account(Base):
    __tablename__ = "accounts"
    username: Mapped[str] = mapped_column(primary_key=True)
    org: Mapped[int]
    role: Mapped[str]
    password_hash: Mapped[str | None]
    invitation: Mapped[str | None]
    expires: Mapped[int]
    enabled: Mapped[bool] = mapped_column(default=True)
    failures: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[int] = mapped_column(default=0)


class Login(Base):
    __tablename__ = "logins"
    digest: Mapped[str] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(ForeignKey("accounts.username"))
    expires: Mapped[int]


class Audit(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    org: Mapped[int]
    actor: Mapped[str]
    action: Mapped[str]
    target: Mapped[str]
    created: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class DocumentOwner(Base):
    __tablename__ = "document_owners"
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    org: Mapped[int]


class TenderOwner(Base):
    __tablename__ = "tender_owners"
    tender_id: Mapped[int] = mapped_column(
        ForeignKey("tenders.id", ondelete="CASCADE"), primary_key=True
    )
    org: Mapped[int]
