"""Read-only local stdio tools for trusted clients."""

import os
from backend.identity import identify, log
from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from backend.database import SessionLocal
from backend.models import Tender
from backend.evidence import retrieve
from backend.workspace_models import Run

mcp = FastMCP("TenderPilot")


@mcp.tool()
def search_tenders(keyword: str) -> list[dict]:
    with SessionLocal.begin() as db:
        user = identify(db, os.environ.get("PILOT_MCP_SESSION", ""))
        db.info["identity"] = user
        log(db, user, "mcp_read")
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
    with SessionLocal.begin() as db:
        user = identify(db, os.environ.get("PILOT_MCP_SESSION", ""))
        db.info["identity"] = user
        log(db, user, "mcp_read")
        return retrieve(db, tender_id, question, False)


@mcp.tool()
def report(version: int) -> dict:
    with SessionLocal.begin() as db:
        user = identify(db, os.environ.get("PILOT_MCP_SESSION", ""))
        db.info["identity"] = user
        log(db, user, "mcp_read")
        r = db.get(Run, version)
        return (
            {"status": r.status, "report": r.report, "decision": r.decision}
            if r
            else {}
        )


if __name__ == "__main__":
    mcp.run()
