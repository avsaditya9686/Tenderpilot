
import asyncio

from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Tender
from backend.ted_service import search_german_tenders


NOTICE_ID = "894496-2026"


async def main():

    print("Searching TED for notice:", NOTICE_ID)

    result = await search_german_tenders(limit=100)

    notice = next(
        (
            item
            for item in result["notices"]
            if item.get("notice_id") == NOTICE_ID
        ),
        None,
    )

    if notice is None:
        print("Notice not found in the latest TED results.")
        print("We will need to retrieve it using a targeted TED query.")
        return

    db = SessionLocal()

    try:

        existing = db.scalar(
            select(Tender).where(
                Tender.notice_id == NOTICE_ID
            )
        )

        if existing:
            print("Tender already exists. ID:", existing.id)
            return

        from datetime import date

        publication_date = None

        if notice.get("publication_date"):
            try:
                publication_date = date.fromisoformat(
                    notice["publication_date"][:10]
                )
            except ValueError:
                pass

        tender = Tender(
            notice_id=NOTICE_ID,
            title=notice["title"],
            contracting_authority=notice.get(
                "contracting_authority"
            ),
            country="Germany",
            publication_date=publication_date,
            source_url="https://ted.europa.eu/en/notice/894496-2026",
            status="awarded",
        )

        db.add(tender)
        db.commit()
        db.refresh(tender)

        print("\nTender successfully imported!")
        print("Database ID:", tender.id)
        print("Notice ID:", tender.notice_id)
        print("Title:", tender.title)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
