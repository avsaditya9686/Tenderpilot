
from pathlib import Path

import pymupdf


def extract_pdf_text(file_path: str) -> dict:
    """
    Extract text from a PDF document page by page.
    """

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {pdf_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("The provided file is not a PDF.")

    pages = []
    full_text = []

    try:
        with pymupdf.open(pdf_path) as pdf:

            if pdf.is_encrypted:
                raise ValueError("The PDF is password-protected.")

            metadata = pdf.metadata

            for page_number, page in enumerate(pdf, start=1):

                page_text = page.get_text("text").strip()

                pages.append({
                    "page_number": page_number,
                    "text": page_text,
                    "character_count": len(page_text),
                })

                full_text.append(page_text)

            combined_text = "\n\n".join(full_text)

            return {
                "filename": pdf_path.name,
                "page_count": len(pdf),
                "title": metadata.get("title"),
                "author": metadata.get("author"),
                "total_characters": len(combined_text),
                "text": combined_text,
                "pages": pages,
            }

    except pymupdf.FileDataError as error:
        raise ValueError("The PDF file is invalid or corrupted.") from error
