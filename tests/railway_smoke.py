"""Exercise a deployed synthetic demo without sending credentials or private data."""

import sys

import httpx
from playwright.sync_api import expect, sync_playwright


def smoke(base):
    with httpx.Client(base_url=base, timeout=30) as client:
        assert client.get("/health").raise_for_status().json()["status"] == "healthy"
        for path in (
            "/docs",
            "/openapi.json",
            "/profile",
            "/tenders",
            "/sync",
            "/pdf/1",
        ):
            assert client.get(path).status_code == 404, path
        for path in (
            "/tenders",
            "/sync",
            "/tenders/search",
            "/cases/1/pdf",
            "/runs/1/decision",
        ):
            assert client.post(path, json={}).status_code in (404, 405), path
        rows = client.get("/tenders/search").raise_for_status().json()
        assert [row["id"] for row in rows] == [1, 2, 3, 4, 5]
        assert all(
            set(row) == {"id", "title", "contracting_authority", "country"}
            for row in rows
        )
        assert client.get("/tenders/search", params={"limit": 21}).status_code == 422
        assert client.get("/tenders/search", params={"q": "Köln"}).json()[0]["id"] == 3
        print("Database, samples and route restrictions passed", flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (1280, 375):
            page = browser.new_page(viewport={"width": width, "height": 812})
            page.goto(base, timeout=60000)
            expect(page.locator("li")).to_have_count(5, timeout=20000)
            assert page.url == base + "/ui/"
            for q, title in [
                ("Cloud", "Cloud hosting for schools"),
                ("Köln", "Digitales Dokumentenmanagement"),
                ("no-such-tender", None),
                ("Cloud", "Cloud hosting for schools"),
            ]:
                page.get_by_label("Tender keyword").fill(q)
                page.get_by_role("button", name="Search").click()
                expect(page.locator("li")).to_have_count(
                    1 if title else 0, timeout=15000
                )
                if title:
                    expect(page.get_by_text(title, exact=True)).to_be_visible(
                        timeout=15000
                    )
                else:
                    expect(page.get_by_role("status")).to_contain_text("No matches")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            print("Browser verified", width, page.url, flush=True)
            page.close()
        browser.close()


if __name__ == "__main__":
    smoke(sys.argv[1].rstrip("/"))
