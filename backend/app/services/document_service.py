import hashlib
import logging
import re
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.models.document import Document, DocumentChunk, ProcessingStatus
from app.rag.embeddings import get_embedding_service
from app.rag.faiss_store import get_faiss_store
from app.rag.pdf_processor import extract_and_chunk_pdf, infer_vehicle_model
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
)

logger = logging.getLogger(__name__)
settings = get_settings()

PDF_MAGIC_HEADER = b"%PDF-"


def _sanitize_filename(filename: str) -> str:
    """Keep only safe filename characters while preserving .pdf extension."""
    base_name = Path(filename or "brochure.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base_name).strip()
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned or "brochure.pdf"


async def create_document_from_upload(
    db: Session,
    user_id: int,
    file: UploadFile,
    vehicle_model: str | None = None,
) -> Document:
    """Validate and persist an uploaded Hyundai brochure PDF, returning a Pending document."""
    original_name = Path(file.filename or "").name
    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) brochure files are supported.",
        )

    allowed_types = {"application/pdf", "application/x-pdf", "application/octet-stream", ""}
    if file.content_type and file.content_type.lower() not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file content type. Please upload a valid PDF document.",
        )

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB.",
        )
    if not raw_bytes.lstrip().startswith(PDF_MAGIC_HEADER):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file does not appear to be a valid PDF.",
        )

    content_hash = hashlib.sha256(raw_bytes).hexdigest()
    duplicate = db.scalar(
        select(Document).where(
            Document.user_id == user_id,
            Document.content_hash == content_hash,
            Document.processing_status.in_(
                [
                    ProcessingStatus.PENDING.value,
                    ProcessingStatus.PROCESSING.value,
                    ProcessingStatus.COMPLETED.value,
                ]
            ),
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"This brochure ('{duplicate.document_name}') is already uploaded.",
        )

    safe_name = _sanitize_filename(original_name)
    resolved_model = (vehicle_model or "").strip() or infer_vehicle_model(safe_name)

    user_upload_dir = Path(settings.UPLOAD_DIR) / f"user_{user_id}"
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    stored_path = user_upload_dir / f"{uuid4().hex}_{safe_name}"
    stored_path.write_bytes(raw_bytes)

    document = Document(
        user_id=user_id,
        document_name=safe_name,
        vehicle_model=resolved_model,
        file_path=str(stored_path),
        file_size=len(raw_bytes),
        page_count=0,
        content_hash=content_hash,
        processing_status=ProcessingStatus.PENDING.value,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def process_document_pipeline(document_id: int, bind: Engine) -> None:
    """Extract text, chunk, embed, and index a document into SQLite and FAISS."""
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=bind)
    db = SessionFactory()
    try:
        document = db.get(Document, document_id)
        if document is None:
            return

        document.processing_status = ProcessingStatus.PROCESSING.value
        document.error_message = None
        db.commit()

        # Remove any stale chunks before re-indexing to avoid partial duplicates.
        stale_ids = list(
            db.scalars(
                select(DocumentChunk.id).where(DocumentChunk.document_id == document.id)
            ).all()
        )
        if stale_ids:
            get_faiss_store().remove_ids(stale_ids)
            db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
            db.commit()

        processed = extract_and_chunk_pdf(
            file_path=Path(document.file_path),
            document_name=document.document_name,
            vehicle_model=document.vehicle_model,
        )

        embedding_service = get_embedding_service()
        chunk_texts = [chunk.chunk_text for chunk in processed.chunks]
        vectors = embedding_service.embed_texts(chunk_texts)

        chunk_models = [
            DocumentChunk(
                document_id=document.id,
                chunk_text=chunk.chunk_text,
                page_number=chunk.page_number,
                embedding=vector,
                chunk_metadata=chunk.metadata,
            )
            for chunk, vector in zip(processed.chunks, vectors)
        ]
        db.add_all(chunk_models)
        db.flush()

        chunk_ids = [chunk.id for chunk in chunk_models]
        get_faiss_store().add_vectors(chunk_ids, vectors)

        document.page_count = processed.page_count
        document.processing_status = ProcessingStatus.COMPLETED.value
        document.error_message = None
        db.commit()
        logger.info(
            "Indexed document %s (%s): %d pages, %d chunks.",
            document.id,
            document.document_name,
            processed.page_count,
            len(chunk_models),
        )
    except Exception as exc:
        logger.exception("Failed to process document %s: %s", document_id, exc)
        db.rollback()
        failed_doc = db.get(Document, document_id)
        if failed_doc is not None:
            failed_doc.processing_status = ProcessingStatus.FAILED.value
            failed_doc.error_message = str(exc)[:1000]
            db.commit()
    finally:
        db.close()


def _get_chunk_counts(db: Session, document_ids: list[int]) -> dict[int, int]:
    """Fetch chunk counts keyed by document_id in one aggregate query."""
    if not document_ids:
        return {}
    rows = db.execute(
        select(DocumentChunk.document_id, func.count(DocumentChunk.id))
        .where(DocumentChunk.document_id.in_(document_ids))
        .group_by(DocumentChunk.document_id)
    ).all()
    return {doc_id: int(count) for doc_id, count in rows}


def list_user_documents(db: Session, user_id: int) -> DocumentListResponse:
    """Return all brochures owned by the given user along with status counts."""
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.upload_date.desc(), Document.id.desc())
        ).all()
    )
    counts = _get_chunk_counts(db, [doc.id for doc in docs])

    items = [
        DocumentResponse(
            id=doc.id,
            user_id=doc.user_id,
            document_name=doc.document_name,
            vehicle_model=doc.vehicle_model,
            file_size=doc.file_size,
            page_count=doc.page_count,
            upload_date=doc.upload_date,
            processing_status=doc.processing_status,
            error_message=doc.error_message,
            chunk_count=counts.get(doc.id, 0),
        )
        for doc in docs
    ]

    completed = sum(1 for d in items if d.processing_status == ProcessingStatus.COMPLETED.value)
    processing = sum(
        1
        for d in items
        if d.processing_status
        in {ProcessingStatus.PENDING.value, ProcessingStatus.PROCESSING.value}
    )
    failed = sum(1 for d in items if d.processing_status == ProcessingStatus.FAILED.value)

    return DocumentListResponse(
        documents=items,
        total_count=len(items),
        completed_count=completed,
        processing_count=processing,
        failed_count=failed,
    )


def get_user_document_detail(
    db: Session,
    user_id: int,
    document_id: int,
) -> DocumentDetailResponse:
    """Fetch a single document owned by the user with chunk count and sample page previews."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    counts = _get_chunk_counts(db, [document.id])
    sample_chunks = list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.page_number.asc(), DocumentChunk.id.asc())
            .limit(8)
        ).all()
    )

    sample_pages = [
        {
            "page_number": chunk.page_number,
            "preview": chunk.chunk_text[:280] + ("..." if len(chunk.chunk_text) > 280 else ""),
        }
        for chunk in sample_chunks
    ]

    return DocumentDetailResponse(
        id=document.id,
        user_id=document.user_id,
        document_name=document.document_name,
        vehicle_model=document.vehicle_model,
        file_size=document.file_size,
        page_count=document.page_count,
        upload_date=document.upload_date,
        processing_status=document.processing_status,
        error_message=document.error_message,
        chunk_count=counts.get(document.id, 0),
        sample_pages=sample_pages,
    )


def delete_user_document(db: Session, user_id: int, document_id: int) -> None:
    """Delete a user's document, its FAISS vectors, SQLite chunks, and PDF file."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    chunk_ids = list(
        db.scalars(
            select(DocumentChunk.id).where(DocumentChunk.document_id == document.id)
        ).all()
    )
    if chunk_ids:
        get_faiss_store().remove_ids(chunk_ids)

    file_path = Path(document.file_path)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
    db.delete(document)
    db.commit()

    try:
        file_path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete stored file %s: %s", file_path, exc)
