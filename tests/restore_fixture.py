"""Synthetic two-organisation recovery check, restricted to disposable databases."""

from pathlib import Path
from hashlib import sha256
import sys, re
import pymupdf
from sqlalchemy import select
from backend.database import engine, SessionLocal
from backend.models import Document, DocumentChunk, Tender
from backend.workspace_models import Account, Login, Run, DocumentOwner, TenderOwner

mode, folder = sys.argv[1:]
seed = mode == "seed"
prefix = "fixture" if seed else "rehearsal"
if not re.fullmatch(prefix + "_[0-9a-f]{16}", engine.url.database):
    raise RuntimeError("Expected disposable database")
with SessionLocal.begin() as db:
    for org in (1, 2):
        text = f"Supplier {org} must provide insurance."
        if seed:
            with pymupdf.open() as pdf:
                pdf.new_page().insert_text((50, 50), text)
                data = pdf.tobytes()
            key = "1" if org == 1 else "2:2"
            digest = sha256(key.encode() + b":" + data).hexdigest()
            (Path(folder) / (digest + ".pdf")).write_bytes(data)
            db.add(Tender(id=org, title="Fixture"))
            db.add(Account(username=f"user{org}", role="ANALYST", org=org, expires=0))
            db.flush()
            db.add(
                Login(username=f"user{org}", digest=str(org) * 64, expires=2100000000)
            )
            db.add(TenderOwner(tender_id=org, org=org))
            db.add(
                Document(
                    id=org, tender_id=org, filename="test.pdf", content_hash=digest
                )
            )
            db.flush()
            db.add(DocumentOwner(document_id=org, org=org))
            db.add(
                DocumentChunk(
                    id=org, document_id=org, content=text, page_number=1, chunk_index=0
                )
            )
            db.add(Run(id=org, tender_id=org, org=org, snapshot={"fixture": text}))
        else:
            doc = db.get(Document, org)
            assert (
                db.get(DocumentOwner, org).org
                == db.get(TenderOwner, doc.tender_id).org
                == org
            )
            assert (
                db.get(Run, org).snapshot["fixture"]
                == db.get(DocumentChunk, org).content
                == text
            )
            with pymupdf.open(Path(folder) / (doc.content_hash + ".pdf")) as pdf:
                assert pdf[0].get_text().strip() == text
    assert bool(db.scalar(select(Login.digest))) == seed
