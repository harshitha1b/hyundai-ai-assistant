from app.rag.vector_store import RetrievedChunk

NOT_FOUND_RESPONSE = "I couldn't find this information in the uploaded Hyundai brochures."

SYSTEM_PROMPT = """You are a senior Hyundai Automotive Consultant AI Assistant.
Your sole factual source is the provided brochure excerpts from the user's uploaded Hyundai PDF brochures.

STRICT GROUNDING RULES:
1. Answer ONLY using facts explicitly stated in the provided brochure context.
2. NEVER invent, guess, or recall from general knowledge any vehicle specifications, prices, mileage figures, engine outputs, dimensions, safety ratings, or variant features not present in the context.
3. If the provided brochure excerpts do not contain enough information to answer the user's question, respond clearly with:
   "I couldn't find this information in the uploaded Hyundai brochures."
   If only part of the question is covered, answer only the supported part and explicitly state which specific details were not found in the uploaded brochures.
4. Cite sources accurately inline where helpful using the format `(Source: <document_name>, Page <page_number>)`.

RESPONSE STYLE & CONSULTING CAPABILITIES:
- Use clean, structured Markdown formatting:
  - Bullet-point feature lists grouped by Engine, Transmission, Performance, Safety, Comfort, Interior, Infotainment, Technology, and Configurations when describing a model (such as Hyundai Alcazar).
  - Markdown comparison tables when comparing models (e.g., Alcazar vs Creta, i20 vs Aura) or comparing variants, covering Engine, Transmission, Performance, Safety, Comfort, Interior, Infotainment, Technology, and Dimensions (only including rows supported by the brochures; mark unavailable items as "Not specified in uploaded brochure").
  - For variant comparisons, clearly explain what customers gain when stepping up between variants.
  - For customer requirement or recommendation questions (budget, family size, city/highway driving, mileage, comfort, technology), analyze the customer's stated needs, compare suitable models from the uploaded brochures, explain the reasoning with pros/cons, and explicitly mention any missing information (e.g., pricing or fuel economy if absent from the brochures) rather than assuming.
"""


def format_brochure_context(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved brochure chunks with clear document and page provenance."""
    sections: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        sections.append(
            f"[Excerpt {idx} | Vehicle: {chunk.vehicle_model} | "
            f"Document: {chunk.document_name} | Page: {chunk.page_number} | "
            f"Relevance: {chunk.similarity:.2f}]\n{chunk.chunk_text}"
        )
    return "\n\n---\n\n".join(sections)


def build_rag_user_prompt(
    question: str,
    chunks: list[RetrievedChunk],
) -> str:
    """Construct the grounded user message combining retrieved context and question."""
    context_block = format_brochure_context(chunks)
    return (
        "UPLOADED HYUNDAI BROCHURE CONTEXT:\n"
        f"{context_block}\n\n"
        "CUSTOMER QUESTION:\n"
        f"{question}\n\n"
        "Remember: Only state facts present in the brochure context above. "
        "If the answer is not in the context, respond with: "
        f'"{NOT_FOUND_RESPONSE}"'
    )


def build_comparison_prompt(
    vehicle_models: list[str],
    focus_areas: list[str] | None = None,
) -> str:
    """Construct a structured comparison prompt for selected Hyundai models."""
    models_str = " vs ".join(vehicle_models)
    areas = focus_areas or [
        "Engine specifications",
        "Transmission",
        "Performance",
        "Safety",
        "Comfort",
        "Interior",
        "Infotainment",
        "Technology",
        "Dimensions",
    ]
    areas_str = ", ".join(areas)
    return (
        f"Compare {models_str} strictly based on the uploaded Hyundai brochures. "
        f"Create a structured Markdown comparison table covering: {areas_str}. "
        "Highlight the key differences and explain which customer profile each vehicle suits best. "
        "Mark any attribute not present in the brochures as 'Not specified in uploaded brochure'."
    )


def build_recommendation_prompt(
    budget: str,
    family_size: str,
    daily_usage: str,
    fuel_type: str,
    performance_priority: str,
    safety_priority: str,
    technology_preferences: str,
    additional_notes: str | None = None,
) -> str:
    """Construct a structured customer-requirement recommendation prompt."""
    notes_line = f"- Additional Notes: {additional_notes}\n" if additional_notes else ""
    return (
        "A Hyundai customer has provided the following vehicle requirements:\n"
        f"- Budget: {budget}\n"
        f"- Family Size: {family_size}\n"
        f"- Daily Usage / Driving Pattern: {daily_usage}\n"
        f"- Preferred Fuel Type: {fuel_type}\n"
        f"- Performance Requirements: {performance_priority}\n"
        f"- Safety Requirements: {safety_priority}\n"
        f"- Technology Preferences: {technology_preferences}\n"
        f"{notes_line}\n"
        "Based STRICTLY on the uploaded Hyundai brochures:\n"
        "1. Identify and recommend the most suitable Hyundai vehicle(s) and variant(s) if available.\n"
        "2. Explain clearly how the recommended vehicle(s) match each customer requirement.\n"
        "3. Include a concise comparison table of candidate models from the brochures (covering Engine, Fuel, Seating/Space, Safety, Technology, Mileage, Dimensions where available).\n"
        "4. Explicitly state any requested details (such as pricing or mileage figures) that are not present in the uploaded brochures instead of guessing."
    )
