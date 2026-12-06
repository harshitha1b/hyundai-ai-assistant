import pymupdf
from sqlalchemy import func, select

from app.models.document import DocumentChunk, ProcessingStatus
from tests.conftest import register_and_get_headers


def _build_pdf_bytes(pages: list[str]) -> bytes:
    """Create a real multi-page PDF document in memory using PyMuPDF."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_pdf_upload_extraction_detail_and_deletion(client, db_session, monkeypatch):
    from app.rag.embeddings import EmbeddingService

    def fake_embed_texts(self, texts):
        return [[0.1] * 384 for _ in texts]

    monkeypatch.setattr(EmbeddingService, "embed_texts", fake_embed_texts)

    headers = register_and_get_headers(client, email="owner@hyundai.com")
    pdf_bytes = _build_pdf_bytes(
        [
            "Hyundai Alcazar features a 1.5L Turbo GDi petrol engine and 7-speed DCT.",
            "Safety suite includes 6 airbags, ADAS Level 2, and 360-degree camera.",
        ]
    )

    upload_resp = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("Hyundai_Alcazar_Brochure.pdf", pdf_bytes, "application/pdf")},
        data={"vehicle_model": "Hyundai Alcazar"},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    doc_id = upload_resp.json()["id"]

    list_resp = client.get("/api/documents", headers=headers)
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["total_count"] == 1
    assert body["completed_count"] == 1
    doc_item = body["documents"][0]
    assert doc_item["processing_status"] == ProcessingStatus.COMPLETED.value
    assert doc_item["page_count"] == 2
    assert doc_item["chunk_count"] >= 2

    detail_resp = client.get(f"/api/documents/{doc_id}", headers=headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["vehicle_model"] == "Hyundai Alcazar"
    assert len(detail["sample_pages"]) >= 2

    # Duplicate upload should be rejected with 409 Conflict
    dup_resp = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("Hyundai_Alcazar_Brochure.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup_resp.status_code == 409

    # Delete document and verify chunks are also removed
    del_resp = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert del_resp.status_code == 204

    remaining_chunks = db_session.scalar(
        select(func.count(DocumentChunk.id)).where(
            DocumentChunk.document_id == doc_id
        )
    )
    assert remaining_chunks == 0


def test_reject_non_pdf_and_enforce_user_isolation(client, monkeypatch):
    from app.rag.embeddings import EmbeddingService

    monkeypatch.setattr(
        EmbeddingService,
        "embed_texts",
        lambda self, texts: [[0.2] * 384 for _ in texts],
    )

    user_a = register_and_get_headers(client, email="usera@example.com")
    user_b = register_and_get_headers(client, email="userb@example.com")

    bad_file = client.post(
        "/api/documents/upload",
        headers=user_a,
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert bad_file.status_code == 400

    fake_pdf = client.post(
        "/api/documents/upload",
        headers=user_a,
        files={"file": ("fake.pdf", b"not actually pdf bytes", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    valid_pdf = _build_pdf_bytes(["Hyundai Creta panoramic sunroof and Bose audio."])
    upload = client.post(
        "/api/documents/upload",
        headers=user_a,
        files={"file": ("Creta.pdf", valid_pdf, "application/pdf")},
        data={"vehicle_model": "Hyundai Creta"},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["id"]

    # User B must not see, inspect, or delete User A's brochure
    list_b = client.get("/api/documents", headers=user_b)
    assert list_b.status_code == 200
    assert list_b.json()["total_count"] == 0

    assert client.get(f"/api/documents/{doc_id}", headers=user_b).status_code == 404
    assert client.delete(f"/api/documents/{doc_id}", headers=user_b).status_code == 404
