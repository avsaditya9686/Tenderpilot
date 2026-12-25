
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    Query,
    Response,
)
from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Tender, Document
from backend.schemas import TenderCreate, TenderResponse


app = FastAPI(
    title="TenderPilot DE",
    description="AI-powered German and European public procurement intelligence platform",
    version="1.1.0",
)


# --------------------------------------------------
# 1. ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Welcome to TenderPilot DE",
        "status": "success",
    }


# --------------------------------------------------
# 2. HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "TenderPilot DE",
    }


# --------------------------------------------------
# 3. CREATE A TENDER
# --------------------------------------------------

@app.post(
    "/tenders",
    response_model=TenderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tender(
    tender_data: TenderCreate,
    db: Session = Depends(get_db),
):

    if tender_data.notice_id:
        existing_tender = db.scalar(
            select(Tender).where(
                Tender.notice_id == tender_data.notice_id
            )
        )

        if existing_tender:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A tender with this notice ID already exists.",
            )

    new_tender = Tender(**tender_data.model_dump())

    db.add(new_tender)
    db.commit()
    db.refresh(new_tender)

    return new_tender


# --------------------------------------------------
# 4. GET ALL TENDERS
# --------------------------------------------------

@app.get(
    "/tenders",
    response_model=list[TenderResponse],
)
def get_all_tenders(
    db: Session = Depends(get_db),
):

    statement = select(Tender).order_by(
        Tender.publication_date.desc().nullslast(), Tender.id.desc()
    )

    return db.scalars(statement).all()


# --------------------------------------------------
# 5. SEARCH AND FILTER TENDERS
# --------------------------------------------------

@app.get(
    "/tenders/search",
    response_model=list[TenderResponse],
)
def search_tenders(
    q: str | None = Query(
        default=None,
        description="Search tender title or description",
    ),
    country: str | None = Query(default=None),
    authority: str | None = Query(default=None),
    status: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):

    statement = select(Tender)

    if q:
        keyword = f"%{q}%"

        statement = statement.where(
            or_(
                Tender.title.ilike(keyword),
                Tender.description.ilike(keyword),
            )
        )

    if country:
        statement = statement.where(
            Tender.country.ilike(f"%{country}%")
        )

    if authority:
        statement = statement.where(
            Tender.contracting_authority.ilike(
                f"%{authority}%"
            )
        )

    if status:
        statement = statement.where(
            Tender.status == status
        )

    statement = (
        statement
        .order_by(
            Tender.publication_date.desc().nullslast(), Tender.id.desc()
        )
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


# --------------------------------------------------
# 6. GET A SINGLE TENDER
# --------------------------------------------------

@app.get(
    "/tenders/{tender_id}",
    response_model=TenderResponse,
)
def get_tender(
    tender_id: int,
    db: Session = Depends(get_db),
):

    tender = db.get(Tender, tender_id)

    if tender is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tender not found",
        )

    return tender


# --------------------------------------------------
# 7. DELETE A TENDER
# --------------------------------------------------

@app.delete(
    "/tenders/{tender_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tender(
    tender_id: int,
    db: Session = Depends(get_db),
):

    tender = db.get(Tender, tender_id)

    if tender is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tender not found",
        )

    db.delete(tender)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --------------------------------------------------
# 8. GET DOCUMENTS BELONGING TO A TENDER
# --------------------------------------------------

@app.get("/tenders/{tender_id}/documents")
def get_tender_documents(
    tender_id: int,
    db: Session = Depends(get_db),
):

    tender = db.get(Tender, tender_id)

    if tender is None:
        raise HTTPException(
            status_code=404,
            detail="Tender not found",
        )

    documents = db.scalars(
        select(Document).where(
            Document.tender_id == tender_id
        )
    ).all()

    return [
        {
            "id": document.id,
            "tender_id": document.tender_id,
            "filename": document.filename,
            "file_type": document.file_type,
            "page_count": document.page_count,
            "processing_status": document.processing_status,
            "created_at": document.created_at,
        }
        for document in documents
    ]


# --------------------------------------------------
# 9. GET DOCUMENT METADATA
# --------------------------------------------------

@app.get("/documents/{document_id}")
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
):

    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    return {
        "id": document.id,
        "tender_id": document.tender_id,
        "filename": document.filename,
        "file_type": document.file_type,
        "source_url": document.source_url,
        "storage_path": document.storage_path,
        "content_hash": document.content_hash,
        "page_count": document.page_count,
        "processing_status": document.processing_status,
        "created_at": document.created_at,
    }


# --------------------------------------------------
# 10. GET EXTRACTED DOCUMENT TEXT
# --------------------------------------------------

@app.get("/documents/{document_id}/text")
def get_document_text(
    document_id: int,
    db: Session = Depends(get_db),
):

    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=404,
            detail="Extracted text is not available",
        )

    return {
        "document_id": document.id,
        "filename": document.filename,
        "page_count": document.page_count,
        "processing_status": document.processing_status,
        "total_characters": len(document.extracted_text),
        "text": document.extracted_text,
    }
