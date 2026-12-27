"""Railway entry point. Only synthetic search, health and compiled public assets."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if url.get_backend_name() not in {"postgres", "postgresql"}:
    raise RuntimeError("A dedicated demo PostgreSQL database is required")
engine = create_engine(
    url.set(drivername="postgresql+psycopg"),
    pool_size=2,
    max_overflow=2,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 6},
)

SAMPLES = [
    (
        1,
        "Cloud hosting for schools",
        "Example City",
        "Managed cloud infrastructure for public schools",
    ),
    (
        2,
        "Cybersecurity assessment",
        "Example University",
        "Network and identity security review",
    ),
    (
        3,
        "Digitales Dokumentenmanagement",
        "Beispielstadt Köln",
        "Archivierung und digitale Verwaltung",
    ),
    (
        4,
        "Accessible transport portal",
        "Sample Transit Authority",
        "Multilingual passenger information website",
    ),
    (
        5,
        "Data centre modernisation",
        "Example District",
        "Server and network equipment",
    ),
]


@asynccontextmanager
async def lifespan(app):
    with engine.begin() as db:
        if db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_available_extensions WHERE name='vector')"
            )
        ):
            db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            print("pgvector enabled")
        else:
            print("pgvector unavailable. Keyword search only.")
        db.execute(
            text("""CREATE TABLE IF NOT EXISTS pilot_demo_samples (
            id integer PRIMARY KEY, title text NOT NULL, buyer text NOT NULL, description text NOT NULL
        )""")
        )
        db.execute(
            text("""INSERT INTO pilot_demo_samples VALUES (:id,:title,:buyer,:description)
            ON CONFLICT (id) DO UPDATE SET title=excluded.title, buyer=excluded.buyer,
            description=excluded.description"""),
            [
                {"id": i, "title": t, "buyer": b, "description": d}
                for i, t, b, d in SAMPLES
            ],
        )
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.get("/")
def home():
    return RedirectResponse("/ui/")


@app.get("/health")
def health(response: Response):
    with engine.connect() as db:
        count = db.scalar(
            text("SELECT count(*) FROM pilot_demo_samples WHERE id BETWEEN 1 AND 5")
        )
    if count != len(SAMPLES):
        response.status_code = 503
        return {"status": "unavailable"}
    return {"status": "healthy", "application": "TenderPilot DE"}


@app.get("/tenders/search")
def search(q: str = Query("", max_length=160), limit: int = Query(20, ge=1, le=20)):
    with engine.connect() as db:
        return [
            dict(row)
            for row in db.execute(
                text("""
            SELECT id, title, buyer AS contracting_authority, 'Germany' AS country
            FROM pilot_demo_samples WHERE id BETWEEN 1 AND 5
            AND strpos(lower(title || ' ' || description || ' ' || buyer),lower(:q))>0
            ORDER BY id LIMIT :limit
        """),
                {"q": q.strip(), "limit": limit},
            ).mappings()
        ]


app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")
