# Requirements: c1v-id v1.0

> Identity resolution for AI applications — in 10 lines of Python.
> Package: `pip install c1v-id` → `from c1v_id import IdentityResolver`

---

## v1 Requirements

### Core API

- [ ] **CORE-01**: User can resolve a list of records into deduplicated golden records with one function call
- [ ] **CORE-02**: User can match two individual records and get a confidence score
- [ ] **CORE-03**: User can configure matching thresholds (auto_merge, needs_review, no_match)
- [ ] **CORE-04**: User can configure attribute weights (email, phone, name, etc.)
- [ ] **CORE-05**: Results include explainable match reasoning (not just scores)

### Blocking (Performance)

- [ ] **BLOCK-01**: Library provides email-based blocking strategy (domain + last 4 chars)
- [ ] **BLOCK-02**: Library provides phone-based blocking strategy (last 7 digits)
- [ ] **BLOCK-03**: Library provides name-based blocking strategy (last name + first initial)
- [ ] **BLOCK-04**: User can combine multiple blocking strategies
- [ ] **BLOCK-05**: Blocking reduces comparison complexity from O(n²) to ~O(n)

### Scoring (Similarity)

- [ ] **SCORE-01**: Library provides exact match comparison
- [ ] **SCORE-02**: Library provides fuzzy string matching (Jaro-Winkler or Levenshtein)
- [ ] **SCORE-03**: Library provides weighted multi-field scoring
- [ ] **SCORE-04**: User can configure per-field weights via config

### Clustering

- [ ] **CLUST-01**: Library groups matching records into clusters using Union-Find algorithm
- [ ] **CLUST-02**: Transitive matches are handled (if A≈B and B≈C, then A∈C)
- [ ] **CLUST-03**: Each cluster gets a unique identifier (UID)

### Golden Records

- [ ] **GOLD-01**: Library creates merged "golden" record from each cluster
- [ ] **GOLD-02**: User can configure survivorship rules (most recent, longest, source priority)
- [ ] **GOLD-03**: Golden record includes source count and confidence metadata

### Normalization

- [ ] **NORM-01**: Library normalizes email addresses (lowercase, trim whitespace)
- [ ] **NORM-02**: Library normalizes phone numbers (extract digits, handle formats)
- [ ] **NORM-03**: Library normalizes names (case normalization, whitespace)

### Packaging

- [ ] **PKG-01**: Package installable via `pip install c1v-id`
- [ ] **PKG-02**: Package uses src layout with pyproject.toml
- [ ] **PKG-03**: Package supports Python 3.10, 3.11, 3.12, 3.13
- [ ] **PKG-04**: Package has minimal dependencies (pandas, rapidfuzz, pyyaml)
- [ ] **PKG-05**: Package includes py.typed marker for type hints
- [ ] **PKG-06**: Package licensed under MIT

### Documentation

- [ ] **DOC-01**: README includes problem statement and value proposition
- [ ] **DOC-02**: README includes 10-line quickstart example
- [ ] **DOC-03**: README includes installation instructions
- [ ] **DOC-04**: README includes comparison vs competitors (Splink, dedupe)
- [ ] **DOC-05**: All public functions have docstrings

### Testing

- [ ] **TEST-01**: Test suite covers core resolver functionality
- [ ] **TEST-02**: Test suite covers blocking strategies
- [ ] **TEST-03**: Test suite covers scoring functions
- [ ] **TEST-04**: Tests run via pytest
- [ ] **TEST-05**: CI runs tests on Python 3.10-3.13

### Repository

- [ ] **REPO-01**: GitHub repo has clear description
- [ ] **REPO-02**: GitHub repo has appropriate topics/tags
- [ ] **REPO-03**: GitHub repo has LICENSE file (MIT)
- [ ] **REPO-04**: GitHub repo has CI via GitHub Actions
- [ ] **REPO-05**: GitHub repo has issue templates

---

## Validated (Exists in Codebase)

These exist in current code and need extraction/cleanup:

| Requirement | Source File | Status |
|-------------|-------------|--------|
| BLOCK-01 | `block_and_match.py` | Extract |
| BLOCK-02 | `block_and_match.py` | Extract |
| BLOCK-03 | `block_and_match.py` | Extract |
| SCORE-03 | `block_and_match.py` | Extract |
| CLUST-01 | `merge.py` | Extract |
| CLUST-02 | `merge.py` | Extract |
| GOLD-01 | `merge.py` | Extract |
| GOLD-02 | `merge.py` | Extract |
| NORM-01 | `uid.py` | Extract |
| NORM-02 | `uid.py` | Extract |
| NORM-03 | `uid.py` | Extract |

---

## v2 (Deferred)

| Feature | Why Deferred |
|---------|--------------|
| LangChain `IdentityTool` | Validate core first |
| MCP server for Claude | Validate core first |
| Embedding-based matching | Requires sentence-transformers dep |
| ML-learned weights | Requires training pipeline |
| Async/streaming API | Complexity, validate sync first |
| Polars support | Keep pandas for v1 simplicity |

---

## Out of Scope

| Feature | Why Excluded |
|---------|--------------|
| GUI/Streamlit UI | Not a library concern |
| Database connectors | Users handle their own data |
| FastAPI wrapper | Users build their own API |
| Active learning | Too complex for v1 |
| Spark/Dask backends | Heavy deps, enterprise use case |
| n8n node | Requires ecosystem traction |

---

## Traceability

| Requirement | Phase | Description |
|-------------|-------|-------------|
| CORE-01 | Phase 2 | Resolve records to golden records |
| CORE-02 | Phase 2 | Match two records with confidence |
| CORE-03 | Phase 2 | Configure matching thresholds |
| CORE-04 | Phase 2 | Configure attribute weights |
| CORE-05 | Phase 2 | Explainable match reasoning |
| BLOCK-01 | Phase 1 | Email-based blocking strategy |
| BLOCK-02 | Phase 1 | Phone-based blocking strategy |
| BLOCK-03 | Phase 1 | Name-based blocking strategy |
| BLOCK-04 | Phase 1 | Combine multiple blocking strategies |
| BLOCK-05 | Phase 1 | O(n) blocking performance |
| SCORE-01 | Phase 1 | Exact match comparison |
| SCORE-02 | Phase 1 | Fuzzy string matching |
| SCORE-03 | Phase 1 | Weighted multi-field scoring |
| SCORE-04 | Phase 2 | Per-field weights via config |
| CLUST-01 | Phase 1 | Union-Find clustering |
| CLUST-02 | Phase 1 | Transitive match handling |
| CLUST-03 | Phase 1 | Cluster unique identifiers |
| GOLD-01 | Phase 1 | Golden record creation |
| GOLD-02 | Phase 1 | Survivorship rules |
| GOLD-03 | Phase 2 | Source count and confidence metadata |
| NORM-01 | Phase 1 | Email normalization |
| NORM-02 | Phase 1 | Phone normalization |
| NORM-03 | Phase 1 | Name normalization |
| PKG-01 | Phase 4 | pip install c1v-id |
| PKG-02 | Phase 1 | src layout with pyproject.toml |
| PKG-03 | Phase 4 | Python 3.10-3.13 support |
| PKG-04 | Phase 1 | Minimal dependencies |
| PKG-05 | Phase 1 | py.typed marker |
| PKG-06 | Phase 1 | MIT license |
| DOC-01 | Phase 3 | README problem statement |
| DOC-02 | Phase 3 | 10-line quickstart |
| DOC-03 | Phase 3 | Installation instructions |
| DOC-04 | Phase 3 | Competitor comparison |
| DOC-05 | Phase 3 | Public function docstrings |
| TEST-01 | Phase 3 | Core resolver tests |
| TEST-02 | Phase 3 | Blocking strategy tests |
| TEST-03 | Phase 3 | Scoring function tests |
| TEST-04 | Phase 3 | pytest runner |
| TEST-05 | Phase 4 | CI on Python 3.10-3.13 |
| REPO-01 | Phase 4 | GitHub description |
| REPO-02 | Phase 4 | GitHub topics/tags |
| REPO-03 | Phase 4 | LICENSE file |
| REPO-04 | Phase 4 | GitHub Actions CI |
| REPO-05 | Phase 4 | Issue templates |

---
*Last updated: 2026-01-24*
