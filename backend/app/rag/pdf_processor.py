import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class ExtractedChunk:
    """A single text chunk extracted from a PDF brochure page."""

    chunk_text: str
    page_number: int
    metadata: dict[str, Any]


@dataclass
class ProcessedPDF:
    """Result of extracting and splitting a PDF brochure."""

    page_count: int
    pdf_metadata: dict[str, Any]
    chunks: list[ExtractedChunk]


def _clean_page_text(raw_text: str) -> str:
    """Normalize whitespace while preserving paragraph and table line structure."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def infer_vehicle_model(filename: str) -> str:
    """Infer a Hyundai vehicle model name from a brochure filename when not supplied."""
    stem = Path(filename).stem
    cleaned = re.sub(r"[_\-]+", " ", stem)
    known_models = [
        "Alcazar",
        "Creta",
        "i20",
        "Aura",
        "Venue",
        "Verna",
        "Exter",
        "Tucson",
        "Ioniq 5",
        "Ioniq 6",
        "Kona",
        "Grand i10 Nios",
        "Santro",
    ]
    lowered = cleaned.lower()
    for model in known_models:
        if model.lower() in lowered:
            return f"Hyundai {model}"
    cleaned = re.sub(r"\bbrochure\b", "", cleaned, flags=re.IGNORECASE).strip()
    return cleaned or "Hyundai Vehicle"


def extract_and_chunk_pdf(
    file_path: Path,
    document_name: str,
    vehicle_model: str,
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> ProcessedPDF:
    """Extract text page-by-page with PyMuPDF and split into overlapping chunks."""
    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found at {file_path}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", " ", ""],
    )

    chunks: list[ExtractedChunk] = []
    with pymupdf.open(str(file_path)) as doc:
        page_count = doc.page_count
        raw_meta = doc.metadata or {}
        pdf_metadata: dict[str, Any] = {
            "title": raw_meta.get("title") or document_name,
            "author": raw_meta.get("author") or "",
            "subject": raw_meta.get("subject") or "",
            "page_count": page_count,
            "vehicle_model": vehicle_model,
        }

        for page_idx in range(page_count):
            page = doc.load_page(page_idx)
            cleaned_text = _clean_page_text(page.get_text("text"))
            if not cleaned_text:
                continue

            page_number = page_idx + 1
            split_texts = splitter.split_text(cleaned_text)
            for chunk_idx, text in enumerate(split_texts):
                trimmed = text.strip()
                if not trimmed:
                    continue
                chunks.append(
                    ExtractedChunk(
                        chunk_text=trimmed,
                        page_number=page_number,
                        metadata={
                            "document_name": document_name,
                            "vehicle_model": vehicle_model,
                            "page_number": page_number,
                            "chunk_index": chunk_idx,
                            "pdf_title": pdf_metadata["title"],
                        },
                    )
                )

    if not chunks:
        raise ValueError(
            "No extractable text was found in this PDF. "
            "Scanned image-only PDFs are not supported without OCR."
        )

    return ProcessedPDF(
        page_count=page_count,
        pdf_metadata=pdf_metadata,
        chunks=chunks,
    )
