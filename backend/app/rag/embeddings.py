import math
import re
import threading
import zlib
from collections import Counter
from typing import Sequence

import numpy as np

from app.core.config import get_settings

settings = get_settings()

STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "its",
        "me",
        "my",
        "of",
        "on",
        "or",
        "should",
        "tell",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "what",
        "which",
        "who",
        "with",
        "would",
        "you",
        "your",
    }
)

CONCEPT_GROUPS: dict[str, frozenset[str]] = {
    "concept:safety": frozenset(
        {
            "safety",
            "airbag",
            "airbags",
            "adas",
            "esc",
            "abs",
            "ebd",
            "tpms",
            "isofix",
            "camera",
            "sensor",
            "sensors",
            "collision",
            "blind",
            "lane",
            "brake",
            "braking",
        }
    ),
    "concept:mileage": frozenset(
        {
            "mileage",
            "efficiency",
            "economy",
            "kmpl",
            "fuel",
            "petrol",
            "diesel",
            "cng",
            "ev",
            "range",
            "consumption",
        }
    ),
    "concept:engine": frozenset(
        {
            "engine",
            "powertrain",
            "turbo",
            "gdi",
            "mpi",
            "crdi",
            "bhp",
            "ps",
            "torque",
            "power",
            "performance",
            "acceleration",
            "displacement",
        }
    ),
    "concept:transmission": frozenset(
        {
            "transmission",
            "gearbox",
            "dct",
            "ivt",
            "cvt",
            "automatic",
            "manual",
            "paddle",
            "shifter",
            "speed",
        }
    ),
    "concept:comfort": frozenset(
        {
            "comfort",
            "seat",
            "seats",
            "seater",
            "ventilated",
            "sunroof",
            "panoramic",
            "climate",
            "ac",
            "captain",
            "legroom",
            "space",
            "spacious",
            "family",
            "cushion",
        }
    ),
    "concept:technology": frozenset(
        {
            "technology",
            "tech",
            "infotainment",
            "touchscreen",
            "display",
            "carplay",
            "android",
            "bluelink",
            "bose",
            "speaker",
            "speakers",
            "wireless",
            "digital",
            "cluster",
            "connected",
        }
    ),
    "concept:dimensions": frozenset(
        {
            "dimensions",
            "length",
            "width",
            "height",
            "wheelbase",
            "boot",
            "luggage",
            "clearance",
            "capacity",
        }
    ),
    "concept:variants": frozenset(
        {
            "variant",
            "variants",
            "trim",
            "trims",
            "executive",
            "prestige",
            "platinum",
            "signature",
            "era",
            "magna",
            "sportz",
            "asta",
            "sx",
            "knight",
        }
    ),
}

_TOKEN_CONCEPT_LOOKUP: dict[str, list[str]] = {}
for _concept, _terms in CONCEPT_GROUPS.items():
    for _term in _terms:
        _TOKEN_CONCEPT_LOOKUP.setdefault(_term, []).append(_concept)


def tokenize_text(text: str) -> list[str]:
    """Extract normalized domain tokens from automotive text."""
    raw_tokens = re.findall(r"[a-z0-9]+(?:[./-][a-z0-9]+)*", text.lower())
    tokens: list[str] = []
    for tok in raw_tokens:
        if len(tok) <= 1 or tok in STOPWORDS:
            continue
        tokens.append(tok)
        if any(sep in tok for sep in (".", "-", "/")):
            for sub in re.split(r"[./-]+", tok):
                if len(sub) > 1 and sub not in STOPWORDS:
                    tokens.append(sub)
    return tokens


def _hash_feature(feature: str, dimension: int) -> tuple[int, float]:
    """Deterministically map a feature string to (bucket_index, sign)."""
    encoded = feature.encode("utf-8")
    idx = zlib.crc32(encoded) % dimension
    sign = 1.0 if (zlib.adler32(encoded) & 1) == 0 else -1.0
    return idx, sign


class EmbeddingService:
    """Lightweight CPU-only deterministic feature-hashing + domain embedding service."""

    _instance: "EmbeddingService | None" = None
    _lock = threading.Lock()

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension

    @classmethod
    def get_instance(cls) -> "EmbeddingService":
        current_dim = get_settings().EMBEDDING_DIMENSION
        if cls._instance is None or cls._instance.dimension != current_dim:
            with cls._lock:
                if cls._instance is None or cls._instance.dimension != current_dim:
                    cls._instance = cls(current_dim)
        return cls._instance

    def _encode_single(self, text: str) -> list[float]:
        tokens = tokenize_text(text)
        if not tokens:
            return [0.0] * self.dimension

        feature_weights: Counter[str] = Counter()

        # 1. Word unigrams
        for tok in tokens:
            feature_weights[f"w:{tok}"] += 1.0
            for concept in _TOKEN_CONCEPT_LOOKUP.get(tok, ()):
                feature_weights[concept] += 0.45

        # 2. Word bigrams
        for idx in range(len(tokens) - 1):
            feature_weights[f"bg:{tokens[idx]}_{tokens[idx + 1]}"] += 0.85

        # 3. Character 3- and 4-grams for morphological resilience
        for tok in tokens:
            if len(tok) >= 4:
                padded = f"<{tok}>"
                for n in (3, 4):
                    for i in range(len(padded) - n + 1):
                        feature_weights[f"c:{padded[i : i + n]}"] += 0.30

        vec = np.zeros(self.dimension, dtype=np.float32)
        for feature, raw_weight in feature_weights.items():
            tf_weight = 1.0 + math.log(raw_weight) if raw_weight > 1.0 else raw_weight
            bucket, sign = _hash_feature(feature, self.dimension)
            vec[bucket] += sign * tf_weight

        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec.tolist()

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Generate normalized lightweight embedding vectors for a batch of texts."""
        if not texts:
            return []
        return [self._encode_single(text) for text in texts]

    def embed_query(self, query: str) -> list[float]:
        """Generate a normalized embedding vector for a single search query."""
        vectors = self.embed_texts([query])
        return vectors[0] if vectors else []


def get_embedding_service() -> EmbeddingService:
    """Return the singleton EmbeddingService instance."""
    return EmbeddingService.get_instance()
