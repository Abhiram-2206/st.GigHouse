# AI / ML Architecture — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review  
**Core Principle:** Transparent, deterministic, locally executable hybrid matching (`0–100` profile-gig **fit** score — **never** misrepresented as hiring/selection probability).

---

## 1. Hybrid Scoring Formula (Configurable)

$$\text{Match Score} = (w_1 \cdot \text{Skill Coverage}) + (w_2 \cdot \text{Semantic Relevance}) + (w_3 \cdot \text{Availability Compatibility}) + (w_4 \cdot \text{Experience Compatibility})$$

### Initial Default Weights (Loaded from Settings / `.env`)
| Component | Weight | Env Key | Scale | Primary Engine / Rule |
| --- | :---: | --- | :---: | --- |
| **Skill Coverage** | `0.40` | `MATCH_WEIGHT_SKILL` | `0–100` | Exact canonical skill match + synonym normalization + proficiency check |
| **Semantic Relevance** | `0.30` | `MATCH_WEIGHT_SEMANTIC` | `0–100` | **Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`) embeddings + Cosine Similarity |
| **Availability Compatibility** | `0.15` | `MATCH_WEIGHT_AVAILABILITY` | `0–100` | Rule-based comparison of student `availability_hours_per_week` vs. gig `required_hours_per_week` |
| **Experience Compatibility** | `0.15` | `MATCH_WEIGHT_EXPERIENCE` | `0–100` | Rule-based tier alignment (`beginner=1`, `intermediate=2`, `advanced=3`) + beginner-friendly bonus safety |

*Validation Guard:* Backend settings validate that `w1 + w2 + w3 + w4` sums to `1.0` (within `1e-6`), and clamp final + component scores strictly to `[0.0, 100.0]` rounded to 2 decimal places.

---

## 2. Input Feature Representation

| Entity | Structured Features | Free-Text Document (Encoded by `all-MiniLM-L6-v2`) |
| --- | --- | --- |
| **Student Profile** | `skills[]` (canonicalized name + proficiency + `self_reported`/`assessed`), `availability_hours_per_week`, `experience_level`, `interests[]` | Concatenated: `"{branch} {academic_year} student. Bio: {bio}. Skills: {skill list}. Interests: {interests}. Projects: {project titles + descriptions}."` |
| **Gig Listing** | `required_skills[]` (canonicalized name + `min_proficiency` + `is_mandatory`), `required_hours_per_week`, `required_experience`, `is_beginner_friendly` | Concatenated: `"{title}. Category: {category}. Scope: {description}. Deliverables: {deliverables}. Required skills: {skill list}."` |

---

## 3. Processing Pipeline

```mermaid
flowchart LR
    A["Student & Gig Inputs"] --> B["1. Canonicalize & Synonym Normalize<br/>(skills table + alias map)"]
    B --> C["2. Skill Coverage Scorer (0–100)<br/>Matched / Missing / Insufficient"]
    B --> D["3. Semantic Scorer (0–100)<br/>all-MiniLM-L6-v2 + Cosine Sim"]
    B --> E["4. Availability Rule Scorer (0–100)"]
    B --> F["5. Experience Rule Scorer (0–100)"]
    C & D & E & F --> G["6. Weighted Aggregator<br/>Clamp [0, 100] • Tie-break by gig_id"]
    G --> H["7. Rule-Based Explanation Generator<br/>Bullets + Fit Label + Disclaimer"]
```

### Component Formulas
1. **Skill Coverage (`0–100`):**
   - Map skill names via `normalized_name` + `synonyms_json` (e.g., `js` → `javascript`, `py` → `python`, `excel` → `microsoft excel`, `canva design` → `canva`).
   - For each required skill:
     - Full match (`proficiency >= min_proficiency`): weight `1.0` (add to `matched_skills`).
     - Partial match (`proficiency < min_proficiency`): weight `0.6` (add to `insufficient_skills`).
     - Missing: weight `0.0` (add to `missing_skills`).
   - Mandatory skills count `1.0` relative weight; optional skills count `0.5`.
   - If gig lists 0 required skills → return `50.0` neutral baseline (avoid division by zero).
2. **Semantic Relevance (`0–100`):**
   - Primary engine: **`sentence-transformers/all-MiniLM-L6-v2`** (384-dim dense vectors, L2-normalized).
   - Compute `cos_sim = dot(v_student, v_gig)` using **NumPy** / `scikit-learn`.
   - Linearly clamp/map `max(0.0, min(1.0, cos_sim)) * 100.0` (negative cosines for unrelated text clamp cleanly to `0.0`).
   - **Cold-start empty text guard:** If either text is empty/whitespace → return `0.0` and set `cold_start_prompt`.
   - **Supplementary Baseline (`Strategy` pattern):** `TfidfKeywordScorer` (using `scikit-learn` `TfidfVectorizer`) is isolated behind the same protocol **only** for optional baseline comparison or emergency diagnostic tests—never presented as the primary semantic matcher.
3. **Availability Compatibility (`0–100`):**
   - If `student_hours >= gig_hours` → `100.0`.
   - Else if `gig_hours > 0` → `round(max(0.0, (student_hours / gig_hours) * 100.0), 2)`.
   - If student hasn't specified hours (`0`) → `0.0` with prompt to update availability.
4. **Experience Compatibility (`0–100`):**
   - Map `beginner=1, intermediate=2, advanced=3`.
   - `diff = student_lvl - gig_lvl`:
     - `diff == 0` → `100.0` (exact tier fit).
     - `diff > 0` → `90.0` if `diff == 1` else `80.0` (slightly overqualified still fits well without blocking).
     - `diff == -1` → `65.0` if `is_beginner_friendly` else `50.0` (stretch opportunity).
     - `diff <= -2` → `25.0`.

### Fit Labels (Display Only)
- `>= 75`: `Strong Fit`
- `>= 55`: `Good Fit`
- `>= 35`: `Partial Fit`
- `< 35`: `Low Fit — Skill Gaps`

---

## 4. Caching & No-Overengineering Choice
- **No Vector Database** (e.g., no Pinecone/Qdrant/Chroma) — ~15–25 demo gigs fit effortlessly in RAM.
- Load `all-MiniLM-L6-v2` **once** as a lazy singleton (`lru_cache` / module holder).
- Cache computed normalized embeddings in an in-memory dictionary keyed by `SHA-256(text)` so repeat requests take `< 5 ms`.
- Support `HF_HUB_OFFLINE=1` after initial download so live hackathon demos work cleanly with flaky Wi-Fi.

---

## 5. Gig Trust & Fraud-Risk Intelligence (`app/trust/rules.py`, P1)

Separate, transparent rule-based module returning `risk_level` (`low` / `caution` / `high`) + neutral indicator list (never asserts "scam" or "fraud"):
1. **Upfront fee keywords** (`registration fee`, `security deposit`, `pay to apply`, `joining fee`) → high indicator.
2. **Unsafe payment requests** (`share otp`, `upi pin`, `cvv`, `bank login`, `crypto only`) → high indicator.
3. **Unrealistic compensation heuristic** (e.g., `budget_inr / max(1, duration_days * required_hours_per_week / 7)` excessively high for beginner micro-gig) → caution indicator.
4. **Missing employer completeness** (blank description or `contact_info_present == 0`) → caution indicator.
5. **Unverified simulated employer** (`verification_status == 'unverified'`) → informational/caution indicator.

---

## 6. Limitations & Evaluation Methodology
- **No Hiring Ground Truth:** Because this is a hackathon prototype with synthetic demo data, **no statistical accuracy / precision / AUC claims** are made.
- **Deterministic Validation Plan (Phase 5):** Verify exact matches, partial matches, unrelated pairs, synonyms (`js`/`javascript`, `canva design`/`canva`), beginner vs. advanced tiers, availability shortfalls, empty cold-start profiles, score bounds `[0, 100]`, reproducibility (`≤ 1e-4` variance), and explanation-to-score alignment.
