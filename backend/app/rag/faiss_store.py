"""Deprecated FAISS module retained only as an empty placeholder.

Vector retrieval now runs directly via lightweight NumPy cosine + BM25 scoring
in `app.rag.vector_store` without requiring `faiss-cpu`, `torch`, or CUDA.
"""
