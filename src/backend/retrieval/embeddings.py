"""Embedding functions compatible with ChromaDB 1.5+."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

try:
    from chromadb.api.types import Documents, EmbeddingFunction, Embeddings, Space
except Exception:  # pragma: no cover - optional fallback when chromadb is omitted in serverless
    Documents = List[str]  # type: ignore[misc,assignment]
    Embeddings = List[Any]  # type: ignore[misc,assignment]
    Space = str  # type: ignore[misc,assignment]

    class EmbeddingFunction:  # type: ignore[no-redef]
        def __class_getitem__(cls, _item: Any) -> Any:
            return cls


class HashingDenseEmbeddingFunction(EmbeddingFunction[Documents]):
    """
    Deterministic, zero-download local dense embedding function using
    word + character n-gram HashingVectorizer projections (L2-normalized).
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim
        self._word_vec = HashingVectorizer(
            n_features=dim,
            ngram_range=(1, 2),
            analyzer="word",
            lowercase=True,
            alternate_sign=True,
            norm=None,
        )
        self._char_vec = HashingVectorizer(
            n_features=dim,
            ngram_range=(3, 5),
            analyzer="char_wb",
            lowercase=True,
            alternate_sign=True,
            norm=None,
        )

    @staticmethod
    def name() -> str:
        return "wasilah_hashing_dense"

    def default_space(self) -> Space:
        return "cosine"

    def get_config(self) -> Dict[str, Any]:
        return {"dim": self.dim}

    @staticmethod
    def build_from_config(config: Dict[str, Any]) -> "HashingDenseEmbeddingFunction":
        return HashingDenseEmbeddingFunction(dim=int(config.get("dim", 384)))

    def __call__(self, input: Documents) -> Embeddings:
        texts = [text if text and text.strip() else "kosong" for text in input]
        w_mat = self._word_vec.transform(texts).toarray().astype(np.float32)
        c_mat = self._char_vec.transform(texts).toarray().astype(np.float32)
        combined = (0.8 * w_mat) + (0.2 * c_mat)

        norms = np.linalg.norm(combined, axis=1, keepdims=True)
        zero_mask = (norms[:, 0] == 0.0)
        if np.any(zero_mask):
            combined[zero_mask, 0] = 1.0
            norms = np.linalg.norm(combined, axis=1, keepdims=True)

        normalized = combined / norms
        return [vec for vec in normalized]


def get_embedding_function() -> EmbeddingFunction[Documents]:
    """
    Select embedding backend via `EMBEDDING_BACKEND` env var.
    Defaults to deterministic local `HashingDenseEmbeddingFunction`.
    """
    backend = os.getenv("EMBEDDING_BACKEND", "hashing").strip().lower()
    if backend == "sentence_transformers":
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        model_name = os.getenv(
            "SENTENCE_TRANSFORMER_MODEL",
            "paraphrase-multilingual-MiniLM-L12-v2",
        )
        return SentenceTransformerEmbeddingFunction(model_name=model_name)
    return HashingDenseEmbeddingFunction(dim=384)
