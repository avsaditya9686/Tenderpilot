
import asyncio
from backend.ted_service import search_german_tenders


async def main():
    print("Connecting to TED API...")

    result = await search_german_tenders(limit=5)

    print(f"\nTotal matching notices: {result['total']}")

    for index, tender in enumerate(result["notices"], start=1):
        print(f"\nTender {index}")
        print("Notice ID:", tender["notice_id"])
        print("Title:", tender["title"])
        print("Authority:", tender["contracting_authority"])
        print("Country:", tender["country"])
        print("Publication date:", tender["publication_date"])


if __name__ == "__main__":
    asyncio.run(main())
