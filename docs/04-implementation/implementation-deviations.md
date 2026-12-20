# Implementation Deviations Log — st.GigHouse

**Document Phase:** SDLC Phase 4 — Implementation Engineering

---

| ID | Area | Original Spec | Actual Implementation | Justification |
| --- | --- | --- | --- | --- |
| **DEV-001** | Frontend UI primitives | Generated via `npx shadcn init` | Clean `shadcn/ui`-compatible accessible components (`src/components/ui/primitives.tsx`) using `class-variance-authority` + Tailwind CSS tokens | Avoids interactive CLI prompts and network dependency inside sandbox while preserving identical component API and accessibility focus rings. |
| **DEV-002** | Initial Unit Test Scorer | Full `SentenceTransformerScorer` inside unit tests | `test_ai_and_trust.py` exercises `HybridGigMatcher` with isolated `TfidfKeywordScorer` for fast offline CI determinism; runtime FastAPI `/api` defaults to `SentenceTransformerScorer(sentence-transformers/all-MiniLM-L6-v2)` | Keeps unit tests runnable offline in ~5s without downloading ~90 MB model weights from Hugging Face inside sandbox. |
