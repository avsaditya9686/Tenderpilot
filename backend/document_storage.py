
import hashlib
from pathlib import Path

from sqlalchemy import select

from backend.database import SessionLocal
from backend.document_service import extract_pdf_text
from backend.models import Document, Tender


def calculate_sha256(file_path: Path) -> str:
    """Calculate the SHA-256 hash of a PDF file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def save_document(
    tender_id: int,
    file_path: str,
    source_url: str | None = None,
) -> dict:

    pdf_path = Path(file_path).resolve()

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    content_hash = calculate_sha256(pdf_path)

    db = SessionLocal()

    try:

        tender = db.get(Tender, tender_id)

        if tender is None:
            raise ValueError(
                f"Tender ID {tender_id} does not exist."
            )

        existing_document = db.scalar(
            select(Document).where(
                Document.content_hash == content_hash
            )
        )

        if existing_document:
            if existing_document.tender_id != tender_id:
                raise ValueError(
                    "This PDF is already associated with "
                    "another tender."
                )

            return {
                "status": "already_exists",
                "document_id": existing_document.id,
                "filename": existing_document.filename,
            }

        document = Document(
            tender_id=tender_id,
            filename=pdf_path.name,
            file_type="application/pdf",
            source_url=source_url,
            storage_path=str(pdf_path),
            content_hash=content_hash,
            processing_status="processing",
        )

        db.add(document)
        db.flush()

        try:

            extracted = extract_pdf_text(str(pdf_path))

            document.extracted_text = extracted["text"]
            document.page_count = extracted["page_count"]
            document.processing_status = "completed"

            db.commit()
            db.refresh(document)

            return {
                "status": "success",
                "document_id": document.id,
                "tender_id": document.tender_id,
                "filename": document.filename,
                "page_count": document.page_count,
                "characters": len(document.extracted_text),
                "sha256": document.content_hash,
                "processing_status": document.processing_status,
            }

        except Exception:
            db.rollback()
            raise

    finally:
        db.close()
