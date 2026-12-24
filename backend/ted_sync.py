from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Tender
from backend.ted_service import search_german_tenders


async def sync_german_tenders(limit: int = 5):

    print("Fetching tenders from TED...")

    result = await search_german_tenders(limit=limit)
    notices = result["notices"]

    db = SessionLocal()

    inserted = 0
    skipped = 0

    try:
        notice_ids = [
            notice["notice_id"] for notice in notices if notice.get("notice_id")
        ]

        existing_ids = (
            set(
                db.scalars(
                    select(Tender.notice_id).where(Tender.notice_id.in_(notice_ids))
                ).all()
            )
            if notice_ids
            else set()
        )

        for notice in notices:
            notice_id = notice.get("notice_id")
            title = notice.get("title")

            if not notice_id or not title:
                skipped += 1
                continue

            if notice_id in existing_ids:
                skipped += 1
                continue

            publication_date = notice.get("publication_date")

            parsed_date = None

            if publication_date:
                try:
                    parsed_date = date.fromisoformat(publication_date[:10])
                except ValueError:
                    parsed_date = None

            deadlines = []
            for raw in (notice.get("deadline") or "").split(","):
                try:
                    deadlines.append(
                        datetime.fromisoformat(raw.strip()[:10]).replace(
                            tzinfo=ZoneInfo("Europe/Berlin")
                        )
                    )
                except ValueError:
                    continue
            codes = notice.get("cpv_codes") or []
            if isinstance(codes, str):
                codes = [codes]
            tender = Tender(
                source_url=f"https://ted.europa.eu/en/notice/-/detail/{notice_id}",
                procurement_type=",".join(dict.fromkeys(codes))[:100],
                submission_deadline=min(deadlines, default=None),
                notice_id=notice_id,
                title=title[:500],
                contracting_authority=(notice.get("contracting_authority") or "")[:255],
                country="Germany",
                publication_date=parsed_date,
                status="discovered",
            )

            db.add(tender)
            existing_ids.add(notice_id)
            inserted += 1

        db.commit()

        return {
            "total_from_ted": len(notices),
            "inserted": inserted,
            "skipped": skipped,
            "ted_matching_total": result["total"],
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
