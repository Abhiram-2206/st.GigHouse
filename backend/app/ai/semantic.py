"""Semantic similarity strategies for st.GigHouse hybrid matching.

Primary engine: Sentence Transformers (sentence-transformers/all-MiniLM-L6-v2)
with cosine similarity and SHA-256 in-memory embedding cache.
Supplementary baseline: TF-IDF keyword scorer (diagnostic/baseline only).
"""

from __future__ import annotations

import hashlib
import logging
import os
from threading import Lock
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class SemanticScorer(Protocol):
    """Strategy interface returning normalized semantic similarity in [0, 100]."""

    model_name: str

    def score(self, student_text: str, gig_text: str) -> float: ...


class SentenceTransformerScorer:
    """Primary semantic matcher powered by sentence-transformers/all-MiniLM-L6-v2."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self._requested_model_name = model_name
        self.model_name = model_name
        self._model = None
        self._load_failed = False
        self._fallback = TfidfKeywordScorer()
        self._lock = Lock()
        self._cache: dict[str, np.ndarray] = {}

    def _get_model(self):
        if self._load_failed:
            return None
        if self._model is None:
            with self._lock:
                if self._model is None and not self._load_failed:
                    try:
                        from app.core.config import get_settings

                        settings = get_settings()
                        is_render = os.getenv("RENDER", "").strip().lower() == "true"
                        explicitly_enabled = os.getenv("ENABLE_MINILM", "").strip().lower() in {
                            "1",
                            "true",
                            "yes",
                        }
                        if not settings.enable_minilm or (is_render and not explicitly_enabled):
                            logger.info(
                                "Using lightweight TF-IDF scorer (MiniLM disabled or Render Free default)."
                            )
                            self.model_name = self._fallback.model_name
                            self._load_failed = True
                            return None
                        if settings.hf_hub_offline == 1 or os.getenv("HF_HUB_OFFLINE", "0") == "1":
                            os.environ["HF_HUB_OFFLINE"] = "1"
                        # Skip TensorFlow/Keras auto-import — st.GigHouse uses PyTorch only.
                        os.environ.setdefault("USE_TF", "0")
                        os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
                        from sentence_transformers import SentenceTransformer

                        # Prefer local cache first so requests never stall on Hugging Face checks.
                        try:
                            self._model = SentenceTransformer(
                                self.model_name, local_files_only=True
                            )
                        except Exception:
                            if os.getenv("HF_HUB_OFFLINE", "0") == "1":
                                raise
                            self._model = SentenceTransformer(self.model_name)
                    except Exception as exc:
                        logger.warning(
                            "Primary model '%s' unavailable (%s); falling back to TF-IDF scorer.",
                            self.model_name,
                            exc.__class__.__name__,
                        )
                        self._load_failed = True
                        return None
        return self._model

    def _embed(self, text: str) -> np.ndarray | None:
        key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        model = self._get_model()
        if model is None:
            return None
        vec = model.encode(text, normalize_embeddings=True, show_progress_bar=False)
        arr = np.asarray(vec, dtype=np.float32)
        self._cache[key] = arr
        return arr

    def warm_cache(self, texts: list[str]) -> None:
        """Batch-encode any uncached texts in one model forward pass."""
        if self._load_failed:
            return
        missing_pairs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for raw in texts:
            clean = raw.strip()
            if not clean:
                continue
            key = hashlib.sha256(clean.encode("utf-8")).hexdigest()
            if key not in self._cache and key not in seen:
                seen.add(key)
                missing_pairs.append((key, clean))
        if not missing_pairs:
            return
        model = self._get_model()
        if model is None:
            return
        vecs = model.encode(
            [t for _, t in missing_pairs],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        for (key, _), vec in zip(missing_pairs, vecs, strict=False):
            self._cache[key] = np.asarray(vec, dtype=np.float32)

    def score(self, student_text: str, gig_text: str) -> float:
        s_clean = student_text.strip()
        g_clean = gig_text.strip()
        if not s_clean or not g_clean:
            return 0.0
        v_student = self._embed(s_clean)
        v_gig = self._embed(g_clean)
        if v_student is None or v_gig is None:
            return self._fallback.score(s_clean, g_clean)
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
    if _primary_scorer is None or _primary_scorer._requested_model_name != model_name:
        with _scorer_lock:
            if _primary_scorer is None or _primary_scorer._requested_model_name != model_name:
                _primary_scorer = SentenceTransformerScorer(model_name=model_name)
    return _primary_scorer
