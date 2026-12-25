import hashlib
import os
import re
from pathlib import Path
import pymupdf
from fastapi import HTTPException
from sqlalchemy import select
from backend.models import Document, DocumentChunk
from backend.chunking_service import split_text_into_chunks

ROOT = Path(os.getenv("PILOT_DATA", "storage/private"))
COLLECTION = os.getenv("PILOT_COLLECTION", "pilot_pages_v1")


def ingest(db, tender_id, name, data):
    digest = hashlib.sha256(str(tender_id).encode() + b":" + data).hexdigest()
    existing = db.scalar(select(Document).filter_by(content_hash=digest))
    if existing:
        return existing.id
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if not pdf.is_pdf or pdf.needs_pass or len(pdf) > 100:
                raise ValueError
            pages = []
            for page in pdf:
                text = page.get_text().strip()
                if not text and os.getenv("TESSDATA_PREFIX"):
                    text = page.get_text(
                        textpage=page.get_textpage_ocr(
                            language="deu+eng", full=True, dpi=180
                        )
                    )
                pages.append(text.replace("\x00", "").strip())
    except (RuntimeError, ValueError, pymupdf.FileDataError) as exc:
        raise HTTPException(422, "Unreadable, locked or oversized PDF") from exc
    if not any(pages) or sum(map(len, pages)) > 2_000_000:
        raise HTTPException(422, "No readable text or too much text. Check OCR setup.")
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = ROOT / (digest + ".pdf")
    path.write_bytes(data)
    doc = Document(
        tender_id=tender_id,
        filename=Path(name).name[:500],
        storage_path=str(path),
        file_type="pdf",
        content_hash=digest,
        page_count=len(pages),
        extracted_text="\n".join(pages),
        processing_status="partial" if not all(pages) else "ready",
    )
    db.add(doc)
    db.flush()
    index = 0
    for number, text in enumerate(pages, 1):
        for chunk in split_text_into_chunks(text, 600, 90):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    page_number=number,
                    content=chunk,
                    chunk_index=index,
                )
            )
            index += 1
    db.commit()
    return doc.id


def chunks(db, tid):
    return db.scalars(
        select(DocumentChunk)
        .join(Document)
        .where(Document.tender_id == tid)
        .order_by(DocumentChunk.id)
    ).all()


def cite(c):
    return dict(id=c.id, document=c.document_id, page=c.page_number, text=c.content)


def words(text):
    return set(re.findall(r"\w{3,}", text.casefold()))


def retrieve(db, tid, q, semantic=True):
    rows = chunks(db, tid)
    terms = words(q)
    scores = {c.id: len(terms & words(c.content)) / max(1, len(terms)) for c in rows}
    if rows and semantic and os.getenv("QDRANT_URL"):
        from qdrant_client import QdrantClient, models as m
        from backend.embedding_service import generate_embeddings

        client = QdrantClient(url=os.environ["QDRANT_URL"], check_compatibility=False)
        if not client.collection_exists(COLLECTION):
            client.create_collection(
                COLLECTION,
                vectors_config=m.VectorParams(size=384, distance=m.Distance.COSINE),
            )
        missing = [c for c in rows if c.embedding is None]
        vectors = generate_embeddings([q] + [c.content for c in missing])
        for c, v in zip(missing, vectors[1:]):
            c.embedding = v
        client.upload_points(
            COLLECTION,
            (
                m.PointStruct(id=c.id, vector=list(c.embedding), payload={"tid": tid})
                for c in rows
            ),
            wait=True,
        )
        db.commit()
        hits = client.query_points(
            COLLECTION,
            query=vectors[0],
            query_filter=m.Filter(
                must=[m.FieldCondition(key="tid", match=m.MatchValue(value=tid))]
            ),
            limit=10,
        ).points
        for h in hits:
            if h.id in scores and h.score >= 0.35:
                scores[h.id] += h.score
        client.close()
    return [
        cite(c) for c in sorted(rows, key=lambda c: -scores[c.id]) if scores[c.id] > 0
    ][:5]
