"""
Embedder utility with automatic offline fallback.

Priority:
  1. SentenceTransformer (all-MiniLM-L6-v2) — requires internet / cached model
  2. HashingVectorizer (sklearn) — always works offline, fixed 128-dim output
"""

import hashlib
import logging
import numpy as np
from typing import List

logger = logging.getLogger(__name__)

FALLBACK_DIM = 128


class HashEmbedder:
    """
    Offline fallback embedder using feature hashing.
    Produces fixed 128-dimensional float32 vectors — no downloads needed.
    """

    def __init__(self, dim: int = FALLBACK_DIM):
        from sklearn.feature_extraction.text import HashingVectorizer
        self.dim = dim
        self.vectorizer = HashingVectorizer(
            n_features=dim * 4,   # start wide, then reduce via mean-pooling
            norm="l2",
            alternate_sign=False,
            analyzer="word",
            ngram_range=(1, 2),
        )

    def encode(self, texts: List[str], show_progress_bar: bool = False) -> np.ndarray:
        sparse = self.vectorizer.transform(texts)
        dense = sparse.toarray().astype(np.float32)
        # Reduce to self.dim by mean-pooling groups of 4 features
        n = dense.shape[0]
        reshaped = dense.reshape(n, self.dim, -1)
        pooled = reshaped.mean(axis=2)
        # L2 normalise
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return (pooled / norms).astype(np.float32)


def build_embedder():
    """Return the best available embedder."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        model.encode(["warmup"], show_progress_bar=False)
        logger.info("Using SentenceTransformer (all-MiniLM-L6-v2, dim=384)")
        return model
    except Exception as exc:
        logger.warning(
            "SentenceTransformer unavailable (%s). Falling back to HashEmbedder (dim=%d).",
            exc,
            FALLBACK_DIM,
        )
        return HashEmbedder()
