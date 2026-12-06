from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    """Summary representation of an uploaded Hyundai brochure."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    document_name: str
    vehicle_model: str
    file_size: int
    page_count: int
    upload_date: datetime
    processing_status: str
    error_message: str | None = None
    chunk_count: int = 0


class DocumentListResponse(BaseModel):
    """List of user documents with summary counters."""

    documents: list[DocumentResponse]
    total_count: int
    completed_count: int
    processing_count: int
    failed_count: int


class DocumentDetailResponse(DocumentResponse):
    """Detailed brochure view including indexed page preview."""

    sample_pages: list[dict[str, str | int]] = []
