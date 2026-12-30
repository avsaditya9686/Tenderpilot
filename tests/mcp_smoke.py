"""Test session-scoped MCP access and revocation on an isolated database."""

import asyncio
import os
import sys
import secrets
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    with tempfile.TemporaryDirectory() as folder:
        url = "sqlite:///" + folder + "/mcp.db"
        os.environ.update(DATABASE_URL=url, PYTHON_DOTENV_DISABLED="1")
        from backend.database import engine, SessionLocal
        from backend.workspace_models import Base, Login, TenderOwner
        from backend.models import Tender
        from backend.identity import (
            provision,
            register,
            login,
            Registration,
            Credentials,
            digest,
        )

        Base.metadata.create_all(engine)
        with SessionLocal.begin() as db:
            invitation = provision(db, "mcp-test", "ANALYST")
            db.add_all([Tender(id=1, title="IT local"), Tender(id=2, title="IT other")])
            db.flush()
            db.add_all(
                [TenderOwner(tender_id=1, org=1), TenderOwner(tender_id=2, org=2)]
            )
        password = secrets.token_urlsafe(24)
        register(
            Registration(username="mcp-test", invitation=invitation, password=password)
        )
        token = login(Credentials(username="mcp-test", password=password))["token"]
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "backend.mcp_server"],
            env={
                "DATABASE_URL": url,
                "PYTHON_DOTENV_DISABLED": "1",
                "PILOT_MCP_SESSION": token,
            },
        )
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                assert {t.name for t in (await session.list_tools()).tools} == {
                    "search_tenders",
                    "report",
                    "evidence",
                }
                result = await session.call_tool("search_tenders", {"keyword": "IT"})
                assert (
                    not result.isError
                    and "IT local" in str(result.content)
                    and "IT other" not in str(result.content)
                )
                with SessionLocal.begin() as db:
                    db.delete(db.get(Login, digest(token)))
                assert (
                    await session.call_tool("search_tenders", {"keyword": "IT"})
                ).isError
                print("MCP handshake, organisation scope and session revocation passed")
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
