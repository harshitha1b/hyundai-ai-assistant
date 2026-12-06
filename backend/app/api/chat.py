from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    CompareRequest,
    ConversationResponse,
    MessageResponse,
    RecommendRequest,
)
from app.services.chat_service import (
    delete_user_conversation,
    get_conversation_messages,
    handle_chat_message,
    handle_customer_recommendation,
    handle_vehicle_comparison,
    list_user_conversations,
)

router = APIRouter(prefix="/api", tags=["AI Chat & Conversations"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Answer a Hyundai automotive query using grounded RAG over uploaded brochures."""
    return handle_chat_message(db, current_user.id, payload)


@router.post("/chat/compare", response_model=ChatResponse)
def compare_vehicles(
    payload: CompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Generate a structured brochure-backed comparison between Hyundai models."""
    return handle_vehicle_comparison(db, current_user.id, payload)


@router.post("/chat/recommend", response_model=ChatResponse)
def recommend_vehicles(
    payload: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Recommend Hyundai vehicles matching customer requirements from brochures."""
    return handle_customer_recommendation(db, current_user.id, payload)


@router.get("/conversations", response_model=list[ConversationResponse])
def get_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationResponse]:
    """List all chat conversations owned by the authenticated user."""
    return list_user_conversations(db, current_user.id)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
def get_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MessageResponse]:
    """Fetch all messages in a conversation owned by the authenticated user."""
    return get_conversation_messages(db, current_user.id, conversation_id)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a conversation and its message history."""
    delete_user_conversation(db, current_user.id, conversation_id)
