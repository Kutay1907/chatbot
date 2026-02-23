from __future__ import annotations
"""
Shared utilities for the DPP & Wasabi Unified Platform.

Provides:
  - Mock embedding generation (simulates Bedrock Titan V2)
  - Cosine similarity
  - Hybrid scoring (Valkey-weight + RapidFuzz-weight)
  - Standard API response envelopes
"""

import hashlib
import math
import time
from typing import Any

from rapidfuzz import fuzz

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
EMBEDDING_DIM: int = 64
VALKEY_WEIGHT: float = 0.6      # primary: semantic (Valkey in prod, cosine in mock)
FUZZ_WEIGHT: float = 0.4        # secondary: technical codes
HYBRID_THRESHOLD: float = 0.45


# ---------------------------------------------------------------------------
# Mock Embedding Engine (simulates Bedrock Titan V2)
# ---------------------------------------------------------------------------

def make_embedding(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """
    Deterministic mock embedding using character trigram frequencies.

    Lexically similar strings produce similar vectors, mimicking real
    embedding behaviour. Each trigram is mapped to a fixed dimension
    via hash, and the frequency is accumulated. Result is L2-normalised.
    """
    text = text.lower().strip()
    vec = [0.0] * dim

    padded = f"  {text}  "
    for i in range(len(padded) - 2):
        trigram = padded[i : i + 3]
        idx = int(hashlib.md5(trigram.encode()).hexdigest()[:8], 16) % dim
        vec[idx] += 1.0

    for word in text.split():
        word_hash = int(hashlib.md5(word.encode()).hexdigest()[:8], 16)
        idx = word_hash % dim
        vec[idx] += 2.0

    mag = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / mag, 6) for v in vec]


def embed_query(query: str) -> list[float]:
    """Public wrapper for query embedding."""
    return make_embedding(query)


# ---------------------------------------------------------------------------
# Cosine Similarity
# ---------------------------------------------------------------------------

def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two vectors. Returns 0–1 (clamped)."""
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a)) or 1.0
    mag_b = math.sqrt(sum(x * x for x in b)) or 1.0
    sim = dot / (mag_a * mag_b)
    return max(0.0, min(1.0, sim))


# ---------------------------------------------------------------------------
# Hybrid Scoring
# ---------------------------------------------------------------------------

def hybrid_score(
    query: str,
    query_vec: list[float],
    target_name: str,
    target_vec: list[float],
) -> dict:
    """
    Hybrid score = VALKEY_WEIGHT × cosine + FUZZ_WEIGHT × fuzzy.

    The fuzz component uses the best of:
      - Full query vs target (token_set_ratio)
      - Each query word vs target (partial_ratio)
    """
    # Full query fuzzy
    full_fuzz = fuzz.token_set_ratio(query, target_name) / 100.0

    # Per-word fuzzy
    words = query.lower().split()
    word_scores = [
        fuzz.partial_ratio(w, target_name.lower()) / 100.0
        for w in words
        if len(w) >= 3
    ]
    best_word = max(word_scores) if word_scores else 0.0
    fuzz_raw = max(full_fuzz, best_word)

    cos_raw = cosine_similarity(query_vec, target_vec)
    total = round(VALKEY_WEIGHT * cos_raw + FUZZ_WEIGHT * fuzz_raw, 4)

    return {
        "fuzz_score": round(fuzz_raw, 4),
        "cosine_score": round(cos_raw, 4),
        "total": total,
    }


# ---------------------------------------------------------------------------
# Response Helpers
# ---------------------------------------------------------------------------

def success_response(
    data: Any,
    domain: str,
    customer_id: str = "",
    total_count: int | None = None,
) -> dict:
    """Wrap data in standard {success, data, meta} envelope."""
    meta: dict[str, Any] = {
        "domain": domain,
        "timestamp": time.time(),
    }
    if customer_id:
        meta["customer_id"] = customer_id
    if total_count is not None:
        meta["total_count"] = total_count
    return {"success": True, "data": data, "meta": meta}


def error_response(message: str, code: int = 400) -> dict:
    """Standard error envelope."""
    return {"success": False, "error": message, "code": code}
