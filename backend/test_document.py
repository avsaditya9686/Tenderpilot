
from backend.document_service import extract_pdf_text


PDF_PATH = (
    "storage/documents/"
    "2026-OJS249-00894496-de.pdf"
)


def main():

    print("Reading TenderPilot PDF...")

    result = extract_pdf_text(PDF_PATH)

    print("\nPDF extraction successful!")
    print("Filename:", result["filename"])
    print("Pages:", result["page_count"])
    print("Total characters:", result["total_characters"])

    print("\nFirst page preview:")
    print(result["pages"][0]["text"][:2000])


if __name__ == "__main__":
    main()
