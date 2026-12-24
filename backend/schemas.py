
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class TenderCreate(BaseModel):
    notice_id: str | None = None
    title: str
    description: str | None = None
    contracting_authority: str | None = None
    country: str = "Germany"
    procurement_type: str | None = None
    estimated_value: Decimal | None = None
    currency: str = "EUR"
    publication_date: date | None = None
    submission_deadline: datetime | None = None
    source_url: str | None = None
    status: str = "discovered"


class TenderResponse(TenderCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
