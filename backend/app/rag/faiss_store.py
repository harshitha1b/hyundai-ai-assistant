import logging
import threading
from pathlib import Path
from typing import Sequence

import faiss
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.document import Document, DocumentChunk, ProcessingStatus

logger = logging.getLogger(__name__)


class FAISSVectorStore:
    """Thread-safe local FAISS vector store backed by disk serialization."""

    def __init__(self, index_path: str, dimension: int) -> None:
        self.index_path = Path(index_path)
        self.dimension = dimension
        self._lock = threading.Lock()
        self._index = self._load_or_create()

    def _create_empty_index(self) -> faiss.IndexIDMap2:
        base_index = faiss.IndexFlatIP(self.dimension)
        return faiss.IndexIDMap2(base_index)

    def _load_or_create(self) -> faiss.IndexIDMap2:
        if self.index_path.exists():
            try:
                raw = np.frombuffer(self.index_path.read_bytes(), dtype=np.uint8)
                loaded = faiss.deserialize_index(raw)
                if isinstance(loaded, faiss.IndexIDMap2):
                    return loaded
                return faiss.IndexIDMap2(loaded)
            except Exception as exc:
                logger.warning(
                    "Could not load FAISS index at %s (%s); creating a new index.",
                    self.index_path,
                    exc,
                )
        return self._create_empty_index()

    def _save(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = faiss.serialize_index(self._index)
        self.index_path.write_bytes(serialized.tobytes())

    @staticmethod
    def _to_normalized_matrix(vectors: Sequence[Sequence[float]]) -> np.ndarray:
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        faiss.normalize_L2(arr)
        return arr

    def add_vectors(
        self,
        chunk_ids: Sequence[int],
        vectors: Sequence[Sequence[float]],
    ) -> None:
        """Add or replace chunk embeddings in the FAISS index."""
        if not chunk_ids or not vectors:
            return
        ids_arr = np.asarray(chunk_ids, dtype=np.int64)
        mat = self._to_normalized_matrix(vectors)

        with self._lock:
            if self._index.ntotal > 0:
                self._index.remove_ids(ids_arr)
            self._index.add_with_ids(mat, ids_arr)
            self._save()

    def remove_ids(self, chunk_ids: Sequence[int]) -> None:
        """Remove chunk IDs from the FAISS index when a brochure is deleted."""
        if not chunk_ids:
            return
        ids_arr = np.asarray(chunk_ids, dtype=np.int64)
        with self._lock:
            if self._index.ntotal > 0:
                self._index.remove_ids(ids_arr)
                self._save()

    def search(
        self,
        query_vector: Sequence[float],
        top_k: int = 30,
    ) -> list[tuple[int, float]]:
        """Search the FAISS index and return (chunk_id, cosine_similarity) pairs."""
        with self._lock:
            if self._index.ntotal == 0:
                return []
            q_mat = self._to_normalized_matrix([query_vector])
            k = min(top_k, int(self._index.ntotal))
            scores, ids = self._index.search(q_mat, k)

        results: list[tuple[int, float]] = []
        for chunk_id, score in zip(ids[0].tolist(), scores[0].tolist()):
            if chunk_id != -1:
                results.append((int(chunk_id), float(score)))
        return results

    def rebuild_from_db(self, db: Session) -> None:
        """Rebuild the FAISS index from all completed DocumentChunk rows in SQLite."""
        rows = db.execute(
            select(DocumentChunk.id, DocumentChunk.embedding)
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(Document.processing_status == ProcessingStatus.COMPLETED.value)
        ).all()

        with self._lock:
            self._index = self._create_empty_index()
            if rows:
                chunk_ids = [int(row.id) for row in rows]
                vectors = [row.embedding for row in rows]
                ids_arr = np.asarray(chunk_ids, dtype=np.int64)
                mat = self._to_normalized_matrix(vectors)
                self._index.add_with_ids(mat, ids_arr)
            self._save()

    def ensure_synced(self, db: Session) -> None:
        """Rebuild from SQLite if the FAISS index is empty while chunks exist in DB."""
        with self._lock:
            is_empty = self._index.ntotal == 0
        if is_empty:
            has_chunk = db.scalar(
                select(DocumentChunk.id)
                .join(Document, Document.id == DocumentChunk.document_id)
                .where(Document.processing_status == ProcessingStatus.COMPLETED.value)
                .limit(1)
            )
            if has_chunk is not None:
                self.rebuild_from_db(db)


_store_lock = threading.Lock()
_cached_store: FAISSVectorStore | None = None
_cached_path: str | None = None


def get_faiss_store() -> FAISSVectorStore:
    """Return the active FAISSVectorStore instance for the configured index path."""
    global _cached_store, _cached_path
    settings = get_settings()
    target_path = str(Path(settings.FAISS_INDEX_PATH).resolve())

    with _store_lock:
        if _cached_store is None or _cached_path != target_path:
            _cached_store = FAISSVectorStore(
                index_path=target_path,
                dimension=settings.EMBEDDING_DIMENSION,
            )
            _cached_path = target_path
        return _cached_store
