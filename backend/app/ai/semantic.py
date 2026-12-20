"""Semantic similarity strategies for st.GigHouse hybrid matching.

Primary engine: Sentence Transformers (sentence-transformers/all-MiniLM-L6-v2)
with cosine similarity and SHA-256 in-memory embedding cache.
Supplementary baseline: TF-IDF keyword scorer (diagnostic/baseline only).
"""

from __future__ import annotations

import hashlib
import os
from threading import Lock
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class SemanticScorer(Protocol):
    """Strategy interface returning normalized semantic similarity in [0, 100]."""

    model_name: str

    def score(self, student_text: str, gig_text: str) -> float: ...


class SentenceTransformerScorer:
    """Primary semantic matcher powered by sentence-transformers/all-MiniLM-L6-v2."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None
        self._lock = Lock()
        self._cache: dict[str, np.ndarray] = {}

    def _get_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    # Respect offline flag if weights are pre-cached locally.
                    if os.getenv("HF_HUB_OFFLINE", "0") == "1":
                        os.environ["HF_HUB_OFFLINE"] = "1"
                    from sentence_transformers import SentenceTransformer

                    self._model = SentenceTransformer(self.model_name)
        return self._model

    def _embed(self, text: str) -> np.ndarray:
        key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        model = self._get_model()
        vec = model.encode(text, normalize_embeddings=True, show_progress_bar=False)
        arr = np.asarray(vec, dtype=np.float32)
        self._cache[key] = arr
        return arr

    def score(self, student_text: str, gig_text: str) -> float:
        s_clean = student_text.strip()
        g_clean = gig_text.strip()
        if not s_clean or not g_clean:
            return 0.0
        v_student = self._embed(s_clean)
        v_gig = self._embed(g_clean)
        cos_sim = float(np.dot(v_student, v_gig))
        clamped = max(0.0, min(1.0, cos_sim))
        return round(clamped * 100.0, 2)


class TfidfKeywordScorer:
    """Supplementary keyword-overlap baseline (NOT the primary semantic engine)."""

    def __init__(self) -> None:
        self.model_name = "tfidf-keyword-baseline"

    def score(self, student_text: str, gig_text: str) -> float:
        s_clean = student_text.strip()
        g_clean = gig_text.strip()
        if not s_clean or not g_clean:
            return 0.0
        vectorizer = TfidfVectorizer(stop_words="english")
        try:
            matrix = vectorizer.fit_transform([s_clean, g_clean])
        except ValueError:
            return 0.0
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)) * 100.0, 2)


_primary_scorer: SentenceTransformerScorer | None = None
_scorer_lock = Lock()


def get_primary_semantic_scorer(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> SentenceTransformerScorer:
    global _primary_scorer
    if _primary_scorer is None or _primary_scorer.model_name != model_name:
        with _scorer_lock:
            if _primary_scorer is None or _primary_scorer.model_name != model_name:
                _primary_scorer = SentenceTransformerScorer(model_name=model_name)
    return _primary_scorer
