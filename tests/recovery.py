"""Run only through ops/recovery-test.sh."""

from contextlib import closing

import os, sys, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select
from backend import worker
from backend.database import engine, SessionLocal
from backend.models import Tender, Document, DocumentChunk
from backend.workspace_models import Run
from backend.evidence import COLLECTION, retrieve
from qdrant_client import QdrantClient

if (
    not re.fullmatch("worker_test_[a-f0-9]{16}", COLLECTION)
    or engine.url.database != COLLECTION
):
    raise RuntimeError("Requires disposable database and index")
if sys.argv[1:] == ["pause"]:

    def pause(*args):
        print("locked", flush=True)
        time.sleep(90)

    worker.advance = pause
    worker.step(1)
    sys.exit(1)

text = "Bidders must supply insurance."
with SessionLocal.begin() as db:
    db.add(Tender(id=1, title="Recovery"))
    db.flush()
    db.add(Document(id=1, tender_id=1, filename="synthetic.pdf"))
    db.flush()
    db.add(DocumentChunk(document_id=1, chunk_index=0, page_number=1, content=text))
    for i in range(1, 33):
        db.add(
            Run(
                id=i,
                tender_id=1,
                snapshot=dict(
                    skills=["insurance"],
                    evidence=[dict(id=1, page=1, document=1, text=text)],
                ),
            )
        )
assert worker.step(1) == 1
from threading import Event

progress = Event()


def drain():
    while worker.step():
        progress.set()


child = subprocess.Popen(
    [sys.executable, __file__, "pause"], stdout=subprocess.PIPE, text=True
)
try:
    assert child.stdout.readline().strip() == "locked"
    start = time.monotonic()
    with ThreadPoolExecutor(4) as pool:
        futures = [pool.submit(drain) for _ in range(4)]
        assert progress.wait(timeout=20)
        child.kill()
        child.wait(timeout=5)
        for f in futures:
            f.result(timeout=30)
finally:
    if child.poll() is None:
        child.kill()
        child.wait()
drain()
with SessionLocal() as db:
    runs = db.scalars(select(Run)).all()
    assert len(runs) == 32 and all(
        r.status == "review"
        and r.report["verified"]
        and len(r.report["requirements"]) == 1
        and r.attempts == 1
        for r in runs
    )
    print(
        "Recovered 32/32 reports, four concurrent workers, elapsed seconds",
        round(time.monotonic() - start, 2),
    )
    with closing(
        QdrantClient(url=os.environ["QDRANT_URL"], check_compatibility=False)
    ) as client:
        assert not client.collection_exists(COLLECTION)
        try:
            for i in range(2):
                if i:
                    client.delete_collection(COLLECTION)
                assert retrieve(db, 1, "insurance")[0]["page"] == 1
                assert client.count(COLLECTION).count == 1
            print("Rebuilt disposable vector collection from persisted embeddings")
        finally:
            if client.collection_exists(COLLECTION):
                client.delete_collection(COLLECTION)
