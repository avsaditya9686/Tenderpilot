"""Operator-only preview and explicit erasure of one organisation's case."""

import argparse
import re
import os
from sqlalchemy import select, delete
from backend.database import SessionLocal
from backend.models import Document, DocumentChunk, Tender
from backend.workspace_models import Run, DocumentOwner
from backend.identity import Identity, log
from backend.evidence import ROOT, COLLECTION


def purge(db, org, tid, confirm=False):
    user = Identity("operator", "ADMIN", org)
    db.info["identity"] = user
    if not db.get(Tender, tid, with_for_update=True):
        raise ValueError("Unknown case")
    runs = db.scalars(select(Run).filter_by(tender_id=tid).with_for_update()).all()
    docs = db.scalars(select(Document).filter_by(tender_id=tid).with_for_update()).all()
    ids = [d.id for d in docs]
    points = list(
        db.scalars(select(DocumentChunk.id).where(DocumentChunk.document_id.in_(ids)))
    )
    result = {"documents": len(ids), "chunks": len(points), "reports": len(runs)}
    if not confirm:
        return result
    if any(r.status == "queued" for r in runs):
        raise ValueError("Wait for queued runs to finish")
    if points and os.getenv("QDRANT_URL"):
        from qdrant_client import QdrantClient

        client = QdrantClient(url=os.environ["QDRANT_URL"], check_compatibility=False)
        if client.collection_exists(COLLECTION):
            client.delete(COLLECTION, points_selector=points, wait=True)
        client.close()
    for doc in docs:
        if not re.fullmatch("[0-9a-f]{64}", doc.content_hash or ""):
            raise ValueError("Review legacy document storage manually")
        (ROOT / (doc.content_hash + ".pdf")).unlink(missing_ok=True)
    for run in runs:
        db.delete(run)
    for model in (DocumentChunk, DocumentOwner):
        db.execute(delete(model).where(model.document_id.in_(ids)))
    for doc in docs:
        db.delete(doc)
    log(db, user, "case_purged", tid)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("org", type=int)
    parser.add_argument("tender_id", type=int)
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        print(purge(db, args.org, args.tender_id, args.confirm))
