"""Read-only local stdio tools for trusted clients."""

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from backend.database import SessionLocal
from backend.models import Tender
from backend.evidence import retrieve
from backend.workspace_models import Run

mcp = FastMCP("TenderPilot")


@mcp.tool()
def search_tenders(keyword: str) -> list[dict]:
    with SessionLocal() as db:
        return [
            {"id": r.id, "title": r.title}
            for r in db.scalars(
                select(Tender)
                .where(Tender.title.icontains(keyword, autoescape=True))
                .limit(20)
            )
        ]


@mcp.tool()
def evidence(tender_id: int, question: str) -> list[dict]:
    with SessionLocal() as db:
        return retrieve(db, tender_id, question, False)


@mcp.tool()
def report(version: int) -> dict:
    with SessionLocal() as db:
        r = db.get(Run, version)
        return (
            {"status": r.status, "report": r.report, "decision": r.decision}
            if r
            else {}
        )


if __name__ == "__main__":
    mcp.run()
