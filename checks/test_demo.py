"""Only run against the disposable demo database on localhost."""
from uuid import uuid4
import httpx

def test_tender_roundtrip():
    data = {"notice_id": uuid4().hex, "title": "Köln cloud services"}
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10, trust_env=False) as c:
        assert "TenderPilot" in c.get("/ui/").raise_for_status().text
        assert c.get("/ui/app.js").raise_for_status().content
        assert c.get("/health").status_code == 200
        assert c.post("/tenders", json={}).status_code == 422
        result = c.post("/tenders", json=data)
        assert result.status_code == 201
        url = f"/tenders/{result.json()['id']}"
        try:
            assert c.post("/tenders", json=data).status_code == 409
            assert c.get(url).json()["title"] == data["title"]
            matches = c.get("/tenders/search", params={"q": "Köln"}).json()
            assert any(t["notice_id"] == data["notice_id"] for t in matches)
        finally:
            assert c.delete(url).status_code == 204
        assert c.get(url).status_code == 404
