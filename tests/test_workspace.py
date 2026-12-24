"""Run in a fresh process using python -m pytest tests."""

import os

os.environ.update(
    DATABASE_URL="sqlite://",
    ANALYST_TOKEN="a" * 40,
    REVIEWER_TOKEN="r" * 40,
    PYTHON_DOTENV_DISABLED="1",
)
import pytest
import pymupdf
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from backend.database import SessionLocal
from backend.workspace_models import Base
from backend.private import app
from backend.worker import process
from backend.chunk_storage import split_page_into_chunks
from backend.chunking_service import split_text_into_chunks
from backend import evidence, private
from backend.mcp_server import report, search_tenders
from backend.ted_sync import sync_german_tenders


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SessionLocal.configure(bind=engine)
    Base.metadata.create_all(engine)
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    monkeypatch.setattr(private, "ROOT", tmp_path)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)
    with TestClient(app) as c:
        yield c
    engine.dispose()


def pdf(*pages):
    with pymupdf.open() as doc:
        for text in pages:
            doc.new_page().insert_text((30, 50), text)
        return doc.tobytes()


@pytest.mark.parametrize("split", [split_page_into_chunks, split_text_into_chunks])
def test_overlap(split):
    assert split("a " + "b" * 30, 10, 5)[-1].endswith("b")
    assert not split("")
    with pytest.raises(ValueError):
        split("abc", 4, 4)


def test_review(client):
    c = client
    assert c.get("/tenders").status_code == 401
    c.headers["Authorization"] = "Bearer " + "a" * 40
    tid = c.post("/tenders", json={"title": "Cloud"}).json()["id"]
    assert search_tenders("Cloud")[0]["id"] == tid
    base = f"/cases/{tid}"
    profile = {"name": "Example", "capabilities": "Cloud, ISO 27001"}
    assert c.put("/profile", json=profile).is_success
    assert c.post(base + "/runs").status_code == 422
    path = base + "/pdf?name=source.pdf"
    assert c.post(path, content=pdf("")).status_code == 422
    data = pdf("Unlimited liability.", "Anbieter müssen ISO 27001 nachweisen.")
    for _ in range(2):
        assert c.post(path, content=data).json() == {"id": 1}
    assert c.get("/pdf/1").content == data
    assert len(c.get(f"/tenders/{tid}/documents").json()) == 1
    assert c.get(base + "/ask?q=ISO&semantic=false").json()["sources"][0]["page"] == 2
    assert not c.get("/cases/99/ask?q=ISO&semantic=false").json()["sources"]
    for _ in range(2):
        assert c.post(base + "/runs").status_code == 202
        assert process()
    assert not process()
    r = report(2)["report"]
    assert r["risks"][0]["page"] == 1
    assert r["eligibility"][0]["status"] == "unknown"
    decision = {"outcome": "revise", "reason": "Check policy"}
    url = "/runs/2/decision"
    assert c.post(url, json=decision).status_code == 403
    c.headers["Authorization"] = "Bearer " + "r" * 40
    assert c.put("/profile", json=profile).status_code == 403
    assert c.post("/runs/1/decision", json=decision).status_code == 409
    assert c.post(url, json=decision).json()["version"] == 2
    assert c.post(url, json=decision).status_code == 409


def test_sync(client, monkeypatch):
    import asyncio

    async def fake(limit):
        return {
            "total": 1,
            "notices": [
                dict(
                    notice_id="unit",
                    title="IT",
                    cpv_codes=["72000000"],
                    deadline="2027-04-02+01:00",
                )
            ],
        }

    monkeypatch.setattr("backend.ted_sync.search_german_tenders", fake)
    assert asyncio.run(sync_german_tenders())["inserted"] == 1
    assert asyncio.run(sync_german_tenders())["skipped"] == 1


@pytest.mark.parametrize(
    "status,expiry,expected",
    [
        ("met", "2000-01-01", "unmet"),
        ("met", "2099-12-31", "met"),
        ("unknown", None, "unknown"),
    ],
)
def test_proof(client, status, expiry, expected):
    c = client
    c.headers["Authorization"] = "Bearer " + "a" * 40
    c.post("/tenders", json={"title": "test"})
    c.put("/profile", json={"name": "Example", "capabilities": "ISO"})
    c.post("/cases/1/pdf?name=spec.pdf", content=pdf("Must provide ISO certification."))
    c.post("/cases/1/runs")
    assert process()
    assert (
        c.post(
            "/runs/1/proofs",
            json=[dict(reference="record 12", expiry=expiry, status=status)],
        ).status_code
        == 202
    )
    assert process()
    r = c.get("/runs/2/report").json()["report"]
    assert r["eligibility"][0]["status"] == expected
    c.headers["Authorization"] = "Bearer " + "r" * 40
    assert c.post(
        "/runs/2/decision", json=dict(outcome="bid", reason="verified")
    ).status_code == (200 if expected == "met" else 409)
