import pymupdf

from app.rag.prompts import NOT_FOUND_RESPONSE
from tests.conftest import register_and_get_headers


def _make_pdf(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _keyword_embedding(text: str) -> list[float]:
    """Deterministic unit-test embedding reflecting Hyundai domain keywords."""
    lower = text.lower()
    dims = [
        float("alcazar" in lower),
        float("creta" in lower),
        float("safety" in lower or "airbag" in lower or "adas" in lower),
        float("engine" in lower or "turbo" in lower or "dct" in lower),
        float("sunroof" in lower or "infotainment" in lower or "bose" in lower),
        float("family" in lower or "6-seater" in lower or "7-seater" in lower),
        float("i20" in lower or "aura" in lower or "city" in lower or "budget" in lower),
    ]
    return dims + [0.01] * (384 - len(dims))


def test_rag_chat_citations_unsupported_question_and_isolation(client, monkeypatch):
    from app.rag.embeddings import EmbeddingService
    from app.rag.llm_client import GroqLLMClient

    monkeypatch.setattr(
        EmbeddingService,
        "embed_texts",
        lambda self, texts: [_keyword_embedding(t) for t in texts],
    )

    captured_prompts = []

    def fake_llm(self, messages, temperature=0.1, max_tokens=1800):
        captured_prompts.append(messages)
        return (
            "### Hyundai Alcazar Safety\n"
            "- Equipped with 6 airbags and ADAS Level 2 "
            "(Source: Alcazar.pdf, Page 2)."
        )

    monkeypatch.setattr(GroqLLMClient, "generate_chat_completion", fake_llm)

    user_a = register_and_get_headers(client, email="chata@example.com")
    user_b = register_and_get_headers(client, email="chatb@example.com")

    alcazar_pdf = _make_pdf(
        [
            "Hyundai Alcazar offers 6-seater and 7-seater configurations for families.",
            "Hyundai Alcazar safety includes 6 airbags, ESC, and ADAS Level 2.",
        ]
    )
    upload = client.post(
        "/api/documents/upload",
        headers=user_a,
        files={"file": ("Alcazar.pdf", alcazar_pdf, "application/pdf")},
        data={"vehicle_model": "Hyundai Alcazar"},
    )
    assert upload.status_code == 201

    chat_resp = client.post(
        "/api/chat",
        headers=user_a,
        json={"message": "What safety features does Alcazar have?"},
    )
    assert chat_resp.status_code == 200, chat_resp.text
    data = chat_resp.json()
    assert data["grounded"] is True
    assert "6 airbags" in data["answer"]
    assert len(data["sources"]) >= 1
    assert data["sources"][0]["document_name"] == "Alcazar.pdf"
    assert any(src["page_number"] == 2 for src in data["sources"])
    assert "Alcazar.pdf" in captured_prompts[0][-1]["content"]

    conv_id = data["conversation_id"]

    # User B has no brochures -> must receive NOT_FOUND_RESPONSE and cannot access User A's conversation
    chat_b = client.post(
        "/api/chat",
        headers=user_b,
        json={"message": "What safety features does Alcazar have?"},
    )
    assert chat_b.status_code == 200
    assert chat_b.json()["answer"] == NOT_FOUND_RESPONSE
    assert chat_b.json()["grounded"] is False
    assert chat_b.json()["sources"] == []

    assert (
        client.get(f"/api/conversations/{conv_id}/messages", headers=user_b).status_code
        == 404
    )
    assert (
        client.delete(f"/api/conversations/{conv_id}", headers=user_b).status_code
        == 404
    )


def test_vehicle_comparison_and_customer_recommendation(client, monkeypatch):
    from app.rag.embeddings import EmbeddingService
    from app.rag.llm_client import GroqLLMClient

    monkeypatch.setattr(
        EmbeddingService,
        "embed_texts",
        lambda self, texts: [_keyword_embedding(t) for t in texts],
    )
    monkeypatch.setattr(
        GroqLLMClient,
        "generate_chat_completion",
        lambda self, messages, temperature=0.1, max_tokens=1800: (
            "| Feature | Hyundai Alcazar | Hyundai Creta |\n"
            "| --- | --- | --- |\n"
            "| Engine | 1.5L Turbo GDi | 1.5L MPi / Turbo |\n"
        ),
    )

    headers = register_and_get_headers(client, email="compare@example.com")

    alcazar_pdf = _make_pdf(["Hyundai Alcazar 1.5L Turbo GDi engine and 7-seater family cabin."])
    creta_pdf = _make_pdf(["Hyundai Creta 1.5L MPi engine with panoramic sunroof and 6 airbags."])

    assert (
        client.post(
            "/api/documents/upload",
            headers=headers,
            files={"file": ("Alcazar.pdf", alcazar_pdf, "application/pdf")},
            data={"vehicle_model": "Hyundai Alcazar"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/documents/upload",
            headers=headers,
            files={"file": ("Creta.pdf", creta_pdf, "application/pdf")},
            data={"vehicle_model": "Hyundai Creta"},
        ).status_code
        == 201
    )

    compare_resp = client.post(
        "/api/chat/compare",
        headers=headers,
        json={"vehicle_models": ["Hyundai Alcazar", "Hyundai Creta"]},
    )
    assert compare_resp.status_code == 200, compare_resp.text
    comp_data = compare_resp.json()
    assert comp_data["grounded"] is True
    source_models = {s["vehicle_model"] for s in comp_data["sources"]}
    assert "Hyundai Alcazar" in source_models
    assert "Hyundai Creta" in source_models

    recommend_resp = client.post(
        "/api/chat/recommend",
        headers=headers,
        json={
            "budget": "Moderate",
            "family_size": "Family of 5",
            "daily_usage": "City and weekend trips",
            "fuel_type": "Petrol",
            "performance_priority": "Turbo performance",
            "safety_priority": "6 airbags",
            "technology_preferences": "Infotainment",
        },
    )
    assert recommend_resp.status_code == 200, recommend_resp.text
    rec_data = recommend_resp.json()
    assert rec_data["grounded"] is True
    assert len(rec_data["sources"]) >= 1
