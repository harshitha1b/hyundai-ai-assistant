from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.document import Document, ProcessingStatus
from app.models.user import User
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
)
from app.services.document_service import (
    create_document_from_upload,
    delete_user_document,
    get_user_document_detail,
    list_user_documents,
    process_document_pipeline,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    vehicle_model: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Upload a Hyundai PDF brochure and schedule extraction and vector indexing."""
    document = await create_document_from_upload(
        db=db,
        user_id=current_user.id,
        file=file,
        vehicle_model=vehicle_model,
    )
    bind = db.get_bind()
    background_tasks.add_task(process_document_pipeline, document.id, bind)
    return DocumentResponse.model_validate(document)


@router.get("", response_model=DocumentListResponse)
def get_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """List all uploaded brochures for the authenticated user."""
    return list_user_documents(db, current_user.id)


@router.get("/models", response_model=list[str])
def get_indexed_models(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[str]:
    """Return distinct Hyundai vehicle models from completed brochures."""
    models = db.scalars(
        select(Document.vehicle_model)
        .where(
            Document.user_id == current_user.id,
            Document.processing_status == ProcessingStatus.COMPLETED.value,
        )
        .distinct()
        .order_by(Document.vehicle_model.asc())
    ).all()
    return list(models)


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document_detail(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentDetailResponse:
    """Fetch details and sample indexed chunks for a specific document."""
    return get_user_document_detail(db, current_user.id, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a brochure and all of its associated chunks and embeddings."""
    delete_user_document(db, current_user.id, document_id)
