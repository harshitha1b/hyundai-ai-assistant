from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SourceCitation(BaseModel):
    """Source brochure reference backing an AI response."""

    document_id: int
    document_name: str
    vehicle_model: str
    page_number: int
    similarity: float
    excerpt: str


class ChatRequest(BaseModel):
    """User chat query payload."""

    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: int | None = None
    vehicle_models: list[str] | None = None

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class CompareRequest(BaseModel):
    """Structured vehicle comparison request grounded in uploaded brochures."""

    vehicle_models: list[str] = Field(..., min_length=2, max_length=4)
    focus_areas: list[str] | None = None
    conversation_id: int | None = None


class RecommendRequest(BaseModel):
    """Customer requirement questionnaire for brochure-grounded vehicle recommendations."""

    budget: str = Field(..., min_length=1, max_length=200)
    family_size: str = Field(..., min_length=1, max_length=120)
    daily_usage: str = Field(..., min_length=1, max_length=300)
    fuel_type: str = Field(..., min_length=1, max_length=120)
    performance_priority: str = Field(..., min_length=1, max_length=200)
    safety_priority: str = Field(..., min_length=1, max_length=200)
    technology_preferences: str = Field(..., min_length=1, max_length=300)
    additional_notes: str | None = Field(default=None, max_length=1000)
    conversation_id: int | None = None


class MessageResponse(BaseModel):
    """Single message within a conversation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    message: str
    sources: list[SourceCitation] | None = None
    created_at: datetime


class ConversationResponse(BaseModel):
    """Conversation summary item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime


class ChatResponse(BaseModel):
    """Response returned by the RAG chat endpoint."""

    conversation_id: int
    conversation_title: str
    answer: str
    sources: list[SourceCitation]
    grounded: bool
    user_message: MessageResponse
    assistant_message: MessageResponse
