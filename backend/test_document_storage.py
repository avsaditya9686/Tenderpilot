
from backend.document_storage import save_document


PDF_PATH = (
    "storage/documents/"
    "2026-OJS249-00894496-de.pdf"
)

TED_SOURCE_URL = (
    "https://ted.europa.eu/en/notice/894496-2026"
)


def main():

    print("Saving TED document into PostgreSQL...")

    result = save_document(
        tender_id=8,
        file_path=PDF_PATH,
        source_url=TED_SOURCE_URL,
    )

    print("\nDocument storage result:")

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
