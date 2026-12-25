"""Fetch the requested window before any writes so a failed page cannot partially sync."""

import asyncio
from datetime import date, datetime

import httpx
from sqlalchemy import select
from backend.database import SessionLocal
from backend.models import Tender
from backend.workspace_models import NoticeSource
from backend.ted_service import search_german_tenders


def parse_day(raw):
    try:
        return date.fromisoformat(str(raw)[:10])
    except ValueError:
        return None


def deadline(source):
    # TED search may flatten several lots. Never zip independent arrays by index.
    dates = source["dates"]
    times = source["times"]
    if len(dates) != 1 or len(times) != 1 or len(source["lots"]) > 1:
        return None
    day = parse_day(dates[0])
    if not day:
        return None
    try:
        stamp = datetime.fromisoformat(f"{day}T{times[0]}")
    except ValueError:
        return None
    return stamp if stamp.tzinfo else None


async def fetch(limit, page, cursor):
    for attempt in range(3):
        try:
            return await search_german_tenders(limit=limit, page=page, cursor=cursor)
        except httpx.HTTPStatusError as exc:
            if attempt == 2 or exc.response.status_code not in (
                429,
                500,
                502,
                503,
                504,
            ):
                raise
        except httpx.TransportError:
            if attempt == 2:
                raise
        await asyncio.sleep(2**attempt)


async def sync_german_tenders(limit: int = 5, pages: int = 1, start_page: int = 1):
    if not (1 <= limit <= 100 and 1 <= pages <= 10 and start_page >= 1):
        raise ValueError("Invalid TED window")
    notices = {}
    seen = 0
    cursor = None
    iterate = start_page == 1 and pages > 1
    for page in range(start_page, start_page + pages):
        result = await fetch(limit, None if iterate else page, cursor)
        cursor = result.get("cursor")
        seen += len(result["notices"])
        for n in result["notices"]:
            if n.get("notice_id") and n.get("title"):
                notices.setdefault(n["notice_id"], n)
        if (
            (iterate and not cursor)
            or len(result["notices"]) < limit
            or (result["total"] is not None and page * limit >= result["total"])
        ):
            break
    inserted = updated = 0
    with SessionLocal.begin() as db:
        existing = {
            t.notice_id: t
            for t in db.scalars(
                select(Tender).where(Tender.notice_id.in_(notices.keys()))
            )
        }
        for key, n in notices.items():
            url = f"https://ted.europa.eu/en/notice/-/detail/{key}"
            t = existing.get(key)
            new = t is None
            if new:
                t = Tender(
                    notice_id=key,
                    source_url=url,
                    country="Germany",
                    title=n["title"][:500],
                )
                db.add(t)
                inserted += 1
            elif t.source_url != url:
                continue
            source = n.get("source", {"dates": [], "times": [], "lots": []})
            codes = n.get("cpv_codes") or []
            if isinstance(codes, str):
                codes = [codes]
            changes = dict(
                title=n["title"][:500],
                publication_date=parse_day(n.get("publication_date")),
                procurement_type=",".join(dict.fromkeys(codes))[:100],
                submission_deadline=deadline(source),
                contracting_authority=(n.get("contracting_authority") or "")[:255],
            )
            changed = False
            for field, value in changes.items():
                previous = getattr(t, field)
                if (
                    field == "submission_deadline"
                    and previous
                    and previous.tzinfo is None
                    and value
                ):
                    # SQLite does not retain offsets.
                    previous = previous.replace(tzinfo=value.tzinfo)
                if previous != value:
                    setattr(t, field, value)
                    changed = True
            db.flush()
            provenance = db.get(NoticeSource, t.id)
            if not provenance:
                db.add(NoticeSource(tender_id=t.id, metadata_json=source))
                changed = True
            elif provenance.metadata_json != source:
                provenance.metadata_json = source
                changed = True
            if changed and not new:
                updated += 1
    return dict(
        total_from_ted=seen,
        inserted=inserted,
        updated=updated,
        skipped=seen - inserted - updated,
        ted_matching_total=result["total"],
        last_page=page,
    )
