"""Reproducible miniature evaluation. No API calls or production data."""

import os

os.environ["DATABASE_URL"] = "sqlite://"
from statistics import median
from time import perf_counter
from backend.assessment import assess, nodes, messages, route
from backend.evidence import retrieve
from backend.database import SessionLocal, engine
from backend.models import Base, Tender, Document, DocumentChunk

cases = [
    ("Anbieter müssen ISO 27001 nachweisen.", "ISO 27001", True),
    ("Cloud services are mandatory.", "Cloud", True),
    ("Mindestens drei Referenzen.", "Referenzen", True),
    ("Proof of insurance is required.", "insurance", True),
    ("Security audit is optional.", "audit", False),
    ("Die Haftung ist unbegrenzt.", "Haftung", False),
    ("Candidates need a security certificate.", "certificate", True),
    ("No training is required.", "training", False),
]
Base.metadata.create_all(engine)
with SessionLocal.begin() as db:
    db.add(Tender(id=1, title="Fixture"))
    db.add(Document(id=1, tender_id=1, filename="fixture.pdf"))
    for i, (text, _, _) in enumerate(cases, 1):
        db.add(DocumentChunk(document_id=1, content=text, page_number=i, chunk_index=i))
with SessionLocal() as db:
    passages = [retrieve(db, 1, q, False)[0] for _, q, _ in cases]
    print(
        "Keyword top-1 page hits",
        sum(p["page"] == i for i, p in enumerate(passages, 1)),
        "/",
        len(cases),
    )
    print("Absent query abstained", not retrieve(db, 1, "Kubernetes", False))
    snapshot = {"skills": ["Cloud"], "evidence": passages}


def sequential(snapshot):
    result = {}
    for fn in nodes.values():
        result.update(fn({**snapshot, **result}))
    result["recommendation"] = messages[route(result)]
    return result


for fn in [sequential, assess]:
    times = []
    for _ in range(30):
        start = perf_counter()
        result = fn(snapshot)
        times.append((perf_counter() - start) * 1000)
    found = {item["page"] for item in result["requirements"]}
    expected = {i for i, c in enumerate(cases, 1) if c[2]}
    print(
        fn.__name__,
        "median ms",
        round(median(times), 3),
        "recall",
        len(found & expected),
        "/",
        len(expected),
        "precision",
        len(found & expected),
        "/",
        len(found),
        "missed",
        expected - found,
        "false positives",
        found - expected,
    )
