import httpx

TED_API_URL = "https://api.ted.europa.eu/v3/notices/search"

TED_FIELDS = [
    "publication-number",
    "notice-title",
    "buyer-name",
    "buyer-country",
    "publication-date",
    "deadline-receipt-tender-date-lot",
    "classification-cpv",
    "deadline-receipt-tender-time-lot",
    "identifier-lot",
    "notice-identifier",
    "notice-version",
    "change-notice-version-identifier",
    "links",
]


def extract_text(value):
    """Extract readable text from TED multilingual fields."""

    if isinstance(value, dict):
        value = value.get("eng") or value.get("deu") or next(iter(value.values()), None)

    if isinstance(value, list):
        return ", ".join(str(item) for item in value)

    return str(value) if value is not None else None


async def search_german_tenders(
    limit: int = 5, page: int | None = 1, cursor: str | None = None
):

    payload = {
        "query": (
            "buyer-country=DEU "
            "AND (classification-cpv=72* OR classification-cpv=48*) "
            "SORT BY publication-date DESC"
        ),
        "fields": TED_FIELDS,
        "limit": limit,
        "scope": "ALL",
        "checkQuerySyntax": False,
        "paginationMode": "PAGE_NUMBER",
    }

    if page is None:
        payload["paginationMode"] = "ITERATION"
        if cursor:
            payload["iterationNextToken"] = cursor
    else:
        payload["page"] = page

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(TED_API_URL, json=payload)

        if response.is_error:
            print("\nTED API ERROR:")
            print("Status:", response.status_code)
            print("Details:", response.text)

        response.raise_for_status()

        data = response.json()
        if data.get("timedOut"):
            raise httpx.ReadTimeout("TED returned incomplete search results")

    normalized_notices = []

    for notice in data.get("notices", []):
        normalized_notices.append(
            {
                "notice_id": extract_text(notice.get("publication-number")),
                "title": extract_text(notice.get("notice-title")),
                "contracting_authority": extract_text(notice.get("buyer-name")),
                "country": extract_text(notice.get("buyer-country")),
                "publication_date": extract_text(notice.get("publication-date")),
                "deadline": extract_text(
                    notice.get("deadline-receipt-tender-date-lot")
                ),
                "source": {
                    "dates": notice.get("deadline-receipt-tender-date-lot") or [],
                    "times": notice.get("deadline-receipt-tender-time-lot") or [],
                    "lots": notice.get("identifier-lot") or [],
                    "identifier": notice.get("notice-identifier"),
                    "version": notice.get("notice-version"),
                    "amends": notice.get("change-notice-version-identifier"),
                },
                "cpv_codes": notice.get("classification-cpv"),
                "links": notice.get("links"),
            }
        )

    return {
        "cursor": data.get("iterationNextToken"),
        "total": data.get("totalNoticeCount"),
        "notices": normalized_notices,
    }
