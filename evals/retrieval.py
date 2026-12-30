"""Local keyword and hybrid retrieval benchmark. One expected page per query."""

import os, json, sys, secrets
from contextlib import closing
from pathlib import Path
from statistics import median
from time import perf_counter

os.environ.update(
    DATABASE_URL="sqlite://",
    PYTHON_DOTENV_DISABLED="1",
    HF_HUB_OFFLINE="1",
    QDRANT_URL="http://127.0.0.1:6339",
    PILOT_COLLECTION="eval_" + secrets.token_hex(10),
)
from backend.database import engine, SessionLocal
from backend.models import Base, Tender, Document, DocumentChunk
from backend.evidence import COLLECTION, retrieve
from qdrant_client import QdrantClient

fixture = {
    "pages": [
        "Der Mindestumsatz beträgt 500.000 EUR pro Geschäftsjahr.",
        "Suppliers must provide evidence of professional indemnity insurance.",
        "Angebotsfrist ist der 24.03.2027 um 12 Uhr.",
        "The successful contractor shall host all records in Germany.",
        "Die Vertragslaufzeit beträgt zwei Jahre.",
        "A 5% penalty applies to late delivery.",
        "Eine ISO 27001 Zertifizierung ist wünschenswert.",
        "The bidder shall supply three customer references.",
    ],
    "queries": [
        ["Minimum annual revenue", 1],
        ["Berufshaftpflichtversicherung", 2],
        ["Submission deadline", 3],
        ["Wo werden Daten gespeichert?", 4],
        ["Contract duration", 5],
        ["Vertragsstrafe bei Verzug", 6],
        ["ISO 27001", 7],
        ["Kundenreferenzen", 8],
        ["Solar panel wattage", None],
        ["Kantinenöffnungszeiten", None],
    ],
}


def run(data):
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        db.add(Tender(id=1, title="Benchmark"))
        db.add(Document(id=1, tender_id=1, filename="fixture.pdf"))
        for i, text in enumerate(data["pages"], 1):
            db.add(
                DocumentChunk(document_id=1, content=text, page_number=i, chunk_index=i)
            )
    with (
        SessionLocal() as db,
        closing(
            QdrantClient(url=os.environ["QDRANT_URL"], check_compatibility=False)
        ) as client,
    ):
        if client.collection_exists(COLLECTION):
            raise RuntimeError("Unexpected existing benchmark collection")
        try:
            for semantic in [False, True]:
                ranks = []
                absent = []
                durations = []
                for query, expected in data["queries"]:
                    start = perf_counter()
                    pages = [p["page"] for p in retrieve(db, 1, query, semantic)]
                    durations.append((perf_counter() - start) * 1000)
                    if expected is None:
                        absent.append(not pages)
                    else:
                        ranks.append(
                            pages.index(expected) + 1 if expected in pages else 0
                        )
                print(
                    "Hybrid" if semantic else "Keyword",
                    "top1",
                    ranks.count(1),
                    "top5",
                    sum(bool(r) for r in ranks),
                    "of",
                    len(ranks),
                    "empty",
                    sum(absent),
                    "of",
                    len(absent),
                    "median ms",
                    round(median(durations), 2),
                    "first ms",
                    round(durations[0], 2),
                )
        finally:
            if client.collection_exists(COLLECTION):
                client.delete_collection(COLLECTION)


if __name__ == "__main__":
    run(json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fixture)
