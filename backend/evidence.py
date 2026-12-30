import hashlib
from backend.antivirus import scan_pdf
import os
import re
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from threading import BoundedSemaphore
from backend.workspace_models import DocumentOwner
from backend.identity import log

PARSERS = BoundedSemaphore(2)
from fastapi import HTTPException
from sqlalchemy import select
from backend.models import Document, DocumentChunk
from backend.chunking_service import split_text_into_chunks

ROOT = Path(os.getenv("PILOT_DATA", "storage/private"))
COLLECTION = os.getenv("PILOT_COLLECTION", "pilot_pages_v1")


def ingest(db, tender_id, name, data):
    user = db.info.get("identity")
    org = user.org if user else 1
    prefix = str(tender_id) if org == 1 else f"{org}:{tender_id}"
    digest = hashlib.sha256(prefix.encode() + b":" + data).hexdigest()
    existing = db.scalar(select(Document).filter_by(content_hash=digest))
    if existing:
        return existing.id
    scan_pdf(data)
    env = {
        k: os.environ[k] for k in ("TESSDATA_PREFIX", "LANG", "PATH") if k in os.environ
    }
    try:
        with PARSERS, tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(Path(__file__).with_name("pdf_reader.py").resolve()),
                ],
                cwd=tmp,
                env=env,
                input=data,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=60,
                check=True,
            )
            pages = json.loads(proc.stdout)
    except (subprocess.SubprocessError, ValueError) as exc:
        raise HTTPException(
            422, "Unreadable, locked or oversized PDF. Check OCR setup."
        ) from exc
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = ROOT / (digest + ".pdf")
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as stream:
        stream.write(data)
    os.replace(stream.name, path)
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
    db.add(DocumentOwner(document_id=doc.id, org=org))
    if user:
        log(db, user, "upload", doc.id)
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

        user = db.info.get("identity")
        org = user.org if user else 1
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
                m.PointStruct(
                    id=c.id, vector=list(c.embedding), payload={"tid": tid, "org": org}
                )
                for c in rows
            ),
            wait=True,
        )
        db.commit()
        hits = client.query_points(
            COLLECTION,
            query=vectors[0],
            query_filter=m.Filter(
                must=[
                    m.FieldCondition(key="tid", match=m.MatchValue(value=tid)),
                    m.FieldCondition(key="org", match=m.MatchValue(value=org)),
                ]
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
