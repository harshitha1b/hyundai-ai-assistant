import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk, ProcessingStatus
from app.rag.embeddings import get_embedding_service, tokenize_text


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


def _compute_bm25_scores(
    query_tokens: list[str],
    docs_tokens: list[list[str]],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    """Compute normalized BM25 lexical relevance scores across candidate chunks."""
    if not query_tokens or not docs_tokens:
        return [0.0] * len(docs_tokens)

    n_docs = len(docs_tokens)
    avg_dl = sum(len(t) for t in docs_tokens) / max(n_docs, 1)

    doc_freq: Counter[str] = Counter()
    for tokens in docs_tokens:
        for unique_tok in set(tokens):
            doc_freq[unique_tok] += 1

    unique_query_tokens = set(query_tokens)
    raw_scores: list[float] = []
    for tokens in docs_tokens:
        dl = len(tokens)
        if dl == 0:
            raw_scores.append(0.0)
            continue
        tf = Counter(tokens)
        score = 0.0
        for q_tok in unique_query_tokens:
            freq = tf.get(q_tok, 0)
            if freq == 0:
                continue
            df = doc_freq.get(q_tok, 0)
            idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            denom = freq + k1 * (1.0 - b + b * (dl / max(avg_dl, 1.0)))
            score += idf * ((freq * (k1 + 1.0)) / max(denom, 1e-9))
        raw_scores.append(score)

    max_score = max(raw_scores, default=0.0)
    if max_score <= 0.0:
        return [0.0] * len(docs_tokens)
    return [s / max_score for s in raw_scores]


def _search_chunks_single(
    db: Session,
    user_id: int,
    query: str,
    query_embedding: list[float],
    top_k: int,
    vehicle_model: str | None = None,
) -> list[RetrievedChunk]:
    """Score a user's completed chunks via CPU NumPy cosine similarity + BM25."""
    stmt = (
        select(DocumentChunk, Document)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            Document.user_id == user_id,
            Document.processing_status == ProcessingStatus.COMPLETED.value,
        )
    )
    if vehicle_model is not None:
        stmt = stmt.where(Document.vehicle_model == vehicle_model)

    rows = db.execute(stmt).all()
    if not rows:
        return []

    query_vec = np.asarray(query_embedding, dtype=np.float32)
    q_norm = float(np.linalg.norm(query_vec))
    if q_norm > 0.0:
        query_vec /= q_norm

    emb_matrix = np.asarray([chunk.embedding for chunk, _ in rows], dtype=np.float32)
    norms = np.linalg.norm(emb_matrix, axis=1, keepdims=True)
    norms = np.where(norms > 0.0, norms, 1.0)
    emb_matrix = emb_matrix / norms

    cosine_scores = np.clip(emb_matrix @ query_vec, 0.0, 1.0).tolist()

    query_tokens = tokenize_text(query)
    docs_tokens = [
        tokenize_text(f"{doc.vehicle_model} {chunk.chunk_text}")
        for chunk, doc in rows
    ]
    bm25_scores = _compute_bm25_scores(query_tokens, docs_tokens)

    results: list[RetrievedChunk] = []
    for (chunk, doc), cos_sim, bm25_sim in zip(rows, cosine_scores, bm25_scores):
        # Hybrid score: combine dense feature-hash cosine similarity and BM25 lexical match.
        if bm25_sim == 0.0 and cos_sim < 0.25:
            combined = cos_sim * 0.5
        else:
            combined = 0.60 * float(cos_sim) + 0.40 * float(bm25_sim)

        results.append(
            RetrievedChunk(
                chunk_id=chunk.id,
                document_id=doc.id,
                document_name=doc.document_name,
                vehicle_model=doc.vehicle_model,
                page_number=chunk.page_number,
                chunk_text=chunk.chunk_text,
                similarity=float(combined),
            )
        )

    results.sort(key=lambda item: item.similarity, reverse=True)
    return results[:top_k]


def retrieve_relevant_chunks(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 8,
    min_similarity: float = 0.16,
    target_models: Sequence[str] | None = None,
) -> list[RetrievedChunk]:
    """Retrieve the most relevant chunks across one or more Hyundai brochures."""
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
                db, user_id, query, query_embedding, per_model_k, vehicle_model=model_name
            ):
                merged[item.chunk_id] = item
    elif len(models_to_balance) == 1:
        for item in _search_chunks_single(
            db, user_id, query, query_embedding, top_k, vehicle_model=models_to_balance[0]
        ):
            merged[item.chunk_id] = item

    # Supplement with global search for cross-brochure & recommendation queries.
    if len(merged) < top_k or not models_to_balance:
        for item in _search_chunks_single(db, user_id, query, query_embedding, top_k):
            existing = merged.get(item.chunk_id)
            if existing is None or item.similarity > existing.similarity:
                merged[item.chunk_id] = item

    filtered = [
        item for item in merged.values() if item.similarity >= min_similarity
    ]
    filtered.sort(key=lambda item: item.similarity, reverse=True)
    return filtered[:top_k]
