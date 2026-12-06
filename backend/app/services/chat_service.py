from typing import Sequence

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message
from app.models.document import Document, ProcessingStatus
from app.rag.llm_client import get_llm_client
from app.rag.prompts import (
    NOT_FOUND_RESPONSE,
    SYSTEM_PROMPT,
    build_comparison_prompt,
    build_rag_user_prompt,
    build_recommendation_prompt,
)
from app.rag.vector_store import RetrievedChunk, retrieve_relevant_chunks
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    CompareRequest,
    ConversationResponse,
    MessageResponse,
    RecommendRequest,
    SourceCitation,
)


def _get_user_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> Conversation:
    """Fetch a conversation verifying ownership."""
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return conversation


def _build_retrieval_query(
    current_question: str,
    history_messages: Sequence[Message],
) -> str:
    """Combine recent user context with the current question for follow-up retrieval."""
    if len(current_question.split()) >= 10:
        return current_question
    recent_user_turns = [
        msg.message for msg in history_messages if msg.role == "user"
    ][-2:]
    if not recent_user_turns:
        return current_question
    return " ".join(recent_user_turns + [current_question])


def _deduplicate_sources(chunks: list[RetrievedChunk]) -> list[SourceCitation]:
    """Deduplicate retrieved chunks by (document_id, page_number), keeping best score."""
    by_page: dict[tuple[int, int], RetrievedChunk] = {}
    for chunk in chunks:
        key = (chunk.document_id, chunk.page_number)
        existing = by_page.get(key)
        if existing is None or chunk.similarity > existing.similarity:
            by_page[key] = chunk

    ordered = sorted(by_page.values(), key=lambda c: c.similarity, reverse=True)
    return [
        SourceCitation(
            document_id=item.document_id,
            document_name=item.document_name,
            vehicle_model=item.vehicle_model,
            page_number=item.page_number,
            similarity=round(item.similarity, 4),
            excerpt=item.chunk_text[:240]
            + ("..." if len(item.chunk_text) > 240 else ""),
        )
        for item in ordered
    ]


def _make_conversation_title(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    return cleaned[:77] + "..." if len(cleaned) > 80 else cleaned


def _execute_rag_turn(
    db: Session,
    user_id: int,
    question: str,
    conversation_id: int | None = None,
    target_models: list[str] | None = None,
    top_k: int = 8,
    display_user_message: str | None = None,
) -> ChatResponse:
    """Run retrieval, LLM generation, and conversation persistence for one turn."""
    if conversation_id is not None:
        conversation = _get_user_conversation(db, user_id, conversation_id)
    else:
        title_source = display_user_message or question
        conversation = Conversation(
            user_id=user_id,
            title=_make_conversation_title(title_source),
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    history = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        ).all()
    )

    retrieval_query = _build_retrieval_query(question, history)
    chunks = retrieve_relevant_chunks(
        db=db,
        user_id=user_id,
        query=retrieval_query,
        top_k=top_k,
        target_models=target_models,
    )

    if not chunks:
        answer = NOT_FOUND_RESPONSE
        sources: list[SourceCitation] = []
        grounded = False
    else:
        llm_messages: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        for past in history[-6:]:
            role = "assistant" if past.role == "assistant" else "user"
            llm_messages.append({"role": role, "content": past.message})

        llm_messages.append(
            {
                "role": "user",
                "content": build_rag_user_prompt(question=question, chunks=chunks),
            }
        )

        llm_client = get_llm_client()
        answer = llm_client.generate_chat_completion(llm_messages)
        if not answer:
            answer = NOT_FOUND_RESPONSE

        is_not_found = answer.strip().lower().startswith(
            NOT_FOUND_RESPONSE.lower().rstrip(".")
        )
        grounded = not is_not_found
        sources = _deduplicate_sources(chunks) if grounded else []

    user_msg = Message(
        conversation_id=conversation.id,
        role="user",
        message=display_user_message or question,
        sources=None,
    )
    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        message=answer,
        sources=[s.model_dump() for s in sources] if sources else [],
    )
    db.add_all([user_msg, assistant_msg])
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conversation.id,
        conversation_title=conversation.title,
        answer=answer,
        sources=sources,
        grounded=grounded,
        user_message=MessageResponse.model_validate(user_msg),
        assistant_message=MessageResponse.model_validate(assistant_msg),
    )


def handle_chat_message(
    db: Session,
    user_id: int,
    payload: ChatRequest,
) -> ChatResponse:
    """Process a conversational user query through the grounded RAG pipeline."""
    return _execute_rag_turn(
        db=db,
        user_id=user_id,
        question=payload.message,
        conversation_id=payload.conversation_id,
        target_models=payload.vehicle_models,
        top_k=8,
    )


def handle_vehicle_comparison(
    db: Session,
    user_id: int,
    payload: CompareRequest,
) -> ChatResponse:
    """Compare selected Hyundai models strictly using uploaded brochures."""
    completed_models = set(
        db.scalars(
            select(Document.vehicle_model).where(
                Document.user_id == user_id,
                Document.processing_status == ProcessingStatus.COMPLETED.value,
            )
        ).all()
    )
    missing = [m for m in payload.vehicle_models if m not in completed_models]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "No completed brochure found for: "
                + ", ".join(missing)
                + ". Please upload and process their brochures first."
            ),
        )

    prompt = build_comparison_prompt(
        vehicle_models=payload.vehicle_models,
        focus_areas=payload.focus_areas,
    )
    display_label = f"Compare {' vs '.join(payload.vehicle_models)}"
    return _execute_rag_turn(
        db=db,
        user_id=user_id,
        question=prompt,
        conversation_id=payload.conversation_id,
        target_models=payload.vehicle_models,
        top_k=12,
        display_user_message=display_label,
    )


def handle_customer_recommendation(
    db: Session,
    user_id: int,
    payload: RecommendRequest,
) -> ChatResponse:
    """Recommend Hyundai models matching customer needs strictly from uploaded brochures."""
    completed_models = list(
        db.scalars(
            select(Document.vehicle_model)
            .where(
                Document.user_id == user_id,
                Document.processing_status == ProcessingStatus.COMPLETED.value,
            )
            .distinct()
        ).all()
    )
    if not completed_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "No completed Hyundai brochures found. "
                "Please upload and process at least one brochure first."
            ),
        )

    prompt = build_recommendation_prompt(
        budget=payload.budget,
        family_size=payload.family_size,
        daily_usage=payload.daily_usage,
        fuel_type=payload.fuel_type,
        performance_priority=payload.performance_priority,
        safety_priority=payload.safety_priority,
        technology_preferences=payload.technology_preferences,
        additional_notes=payload.additional_notes,
    )
    display_label = (
        f"Recommendation for {payload.family_size}, {payload.fuel_type}, "
        f"{payload.daily_usage} (Budget: {payload.budget})"
    )
    return _execute_rag_turn(
        db=db,
        user_id=user_id,
        question=prompt,
        conversation_id=payload.conversation_id,
        target_models=completed_models,
        top_k=12,
        display_user_message=display_label,
    )


def list_user_conversations(
    db: Session,
    user_id: int,
) -> list[ConversationResponse]:
    """List all conversations belonging to the authenticated user."""
    rows = list(
        db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        ).all()
    )
    return [ConversationResponse.model_validate(row) for row in rows]


def get_conversation_messages(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> list[MessageResponse]:
    """Return ordered messages for a user's conversation."""
    conversation = _get_user_conversation(db, user_id, conversation_id)
    messages = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        ).all()
    )
    return [MessageResponse.model_validate(m) for m in messages]


def delete_user_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> None:
    """Delete a conversation and all of its messages."""
    conversation = _get_user_conversation(db, user_id, conversation_id)
    db.delete(conversation)
    db.commit()
