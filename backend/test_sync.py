
import asyncio

from backend.ted_sync import sync_german_tenders


async def main():

    print("Starting TenderPilot database sync...")

    result = await sync_german_tenders(limit=5)

    print("\nSync completed!")

    print("Total retrieved:", result["total_from_ted"])
    print("Inserted into database:", result["inserted"])
    print("Skipped:", result["skipped"])
    print("Total matching TED notices:", result["ted_matching_total"])


if __name__ == "__main__":
    asyncio.run(main())
