
from sqlalchemy import select, delete

from backend.database import SessionLocal
from backend.document_service import extract_pdf_text
from backend.models import Document, DocumentChunk


def split_page_into_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[str]:

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size"
        )

    text = text.strip()
    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start + overlap:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def store_document_chunks(
    document_id: int,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict:

    db = SessionLocal()

    try:

        document = db.scalar(
            select(Document).where(
                Document.id == document_id
            )
        )

        if document is None:
            raise ValueError(
                f"Document ID {document_id} was not found."
            )

        if not document.extracted_text:
            raise ValueError(
                "Document has no extracted text."
            )

        if not document.storage_path:
            raise ValueError(
                "Document has no original PDF storage path."
            )

        # Extract individual PDF pages to preserve page numbers.
        extracted = extract_pdf_text(document.storage_path)

        if extracted["page_count"] == 0:
            raise ValueError("The PDF contains no pages.")

        # Prepare replacement chunks before changing the database.
        new_chunks = []
        chunk_index = 0

        for page in extracted["pages"]:

            page_chunks = split_page_into_chunks(
                page["text"],
                chunk_size=chunk_size,
                overlap=overlap,
            )

            for content in page_chunks:

                new_chunks.append(
                    DocumentChunk(
                        document_id=document_id,
                        chunk_index=chunk_index,
                        content=content,
                        page_number=page["page_number"],
                    )
                )

                chunk_index += 1

        if not new_chunks:
            raise ValueError(
                "No text chunks could be generated."
            )

        # Replace old chunks only after successful extraction.
        db.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document_id
            )
        )

        db.add_all(new_chunks)
        db.commit()

        return {
            "status": "success",
            "document_id": document_id,
            "filename": document.filename,
            "total_chunks": len(new_chunks),
            "pages_processed": extracted["page_count"],
            "chunk_size": chunk_size,
            "overlap": overlap,
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
