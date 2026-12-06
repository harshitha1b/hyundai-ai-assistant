import re
from dataclasses import dataclass
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk, ProcessingStatus
from app.rag.embeddings import get_embedding_service
from app.rag.faiss_store import get_faiss_store


@dataclass
class RetrievedChunk:
    """A retrieved document chunk paired with its similarity score and provenance."""

    chunk_id: int
    document_id: int
    document_name: str
    vehicle_model: str
    page_number: int
    chunk_text: str
    similarity: float


def detect_mentioned_models(
    query: str,
    available_models: Sequence[str],
) -> list[str]:
    """Identify which uploaded vehicle models are explicitly referenced in a query."""
    lowered_query = query.lower()
    matched: list[str] = []
    for model in available_models:
        tokens = [t for t in re.split(r"\s+", model.lower()) if t and t != "hyundai"]
        if any(re.search(rf"\b{re.escape(token)}\b", lowered_query) for token in tokens):
            matched.append(model)
    return matched


def _search_chunks_single(
    db: Session,
    user_id: int,
    query_embedding: list[float],
    top_k: int,
    vehicle_model: str | None = None,
) -> list[RetrievedChunk]:
    """Search FAISS candidates and filter strictly by user ownership and model."""
    store = get_faiss_store()
    store.ensure_synced(db)

    candidate_pairs = store.search(query_embedding, top_k=max(top_k * 8, 60))
    if not candidate_pairs:
        return []

    score_by_id = dict(candidate_pairs)
    candidate_ids = list(score_by_id.keys())

    stmt = (
        select(DocumentChunk, Document)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.id.in_(candidate_ids),
            Document.user_id == user_id,
            Document.processing_status == ProcessingStatus.COMPLETED.value,
        )
    )
    if vehicle_model is not None:
        stmt = stmt.where(Document.vehicle_model == vehicle_model)

    rows = db.execute(stmt).all()
    results = [
        RetrievedChunk(
            chunk_id=chunk.id,
            document_id=doc.id,
            document_name=doc.document_name,
            vehicle_model=doc.vehicle_model,
            page_number=chunk.page_number,
            chunk_text=chunk.chunk_text,
            similarity=float(score_by_id.get(chunk.id, 0.0)),
        )
        for chunk, doc in rows
    ]
    results.sort(key=lambda item: item.similarity, reverse=True)
    return results[:top_k]


def retrieve_relevant_chunks(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 8,
    min_similarity: float = 0.20,
    target_models: Sequence[str] | None = None,
) -> list[RetrievedChunk]:
    """Retrieve the most relevant chunks across one or more Hyundai brochures using FAISS."""
    available_models = list(
        db.scalars(
            select(Document.vehicle_model)
            .where(
                Document.user_id == user_id,
                Document.processing_status == ProcessingStatus.COMPLETED.value,
            )
            .distinct()
        ).all()
    )
    if not available_models:
        return []

    embedding_service = get_embedding_service()
    query_embedding = embedding_service.embed_query(query)
    if not query_embedding:
        return []

    models_to_balance = (
        list(target_models)
        if target_models
        else detect_mentioned_models(query, available_models)
    )

    merged: dict[int, RetrievedChunk] = {}

    if len(models_to_balance) >= 2:
        per_model_k = max(3, top_k // len(models_to_balance) + 1)
        for model_name in models_to_balance:
            for item in _search_chunks_single(
                db, user_id, query_embedding, per_model_k, vehicle_model=model_name
            ):
                merged[item.chunk_id] = item
    elif len(models_to_balance) == 1:
        for item in _search_chunks_single(
            db, user_id, query_embedding, top_k, vehicle_model=models_to_balance[0]
        ):
            merged[item.chunk_id] = item

    # Always supplement with global search for cross-brochure & recommendation queries.
    if len(merged) < top_k or not models_to_balance:
        for item in _search_chunks_single(db, user_id, query_embedding, top_k):
            existing = merged.get(item.chunk_id)
            if existing is None or item.similarity > existing.similarity:
                merged[item.chunk_id] = item

    filtered = [
        item for item in merged.values() if item.similarity >= min_similarity
    ]
    filtered.sort(key=lambda item: item.similarity, reverse=True)
    return filtered[:top_k]
