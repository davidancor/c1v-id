# Roadmap: c1v-id v1.0

## Overview

**4 phases** | **32 requirements** | **Goal: Extract existing code into a publishable PyPI package**

This is an **extraction project** — most core functionality exists in the codebase and needs to be packaged, polished, tested, and documented for open-source release.

---

## Phases

### Phase 1: Package Structure + Core Extraction
**Goal:** Create src layout package structure and extract all core algorithms from existing codebase.

**Requirements:**
- PKG-02: Package uses src layout with pyproject.toml
- PKG-04: Package has minimal dependencies (pandas, rapidfuzz, pyyaml)
- PKG-05: Package includes py.typed marker for type hints
- PKG-06: Package licensed under MIT
- BLOCK-01: Library provides email-based blocking strategy
- BLOCK-02: Library provides phone-based blocking strategy
- BLOCK-03: Library provides name-based blocking strategy
- BLOCK-04: User can combine multiple blocking strategies
- BLOCK-05: Blocking reduces comparison complexity from O(n²) to ~O(n)
- SCORE-01: Library provides exact match comparison
- SCORE-02: Library provides fuzzy string matching (Jaro-Winkler or Levenshtein)
- SCORE-03: Library provides weighted multi-field scoring
- CLUST-01: Library groups matching records into clusters using Union-Find
- CLUST-02: Transitive matches are handled (if A≈B and B≈C, then A∈C)
- CLUST-03: Each cluster gets a unique identifier (UID)
- GOLD-01: Library creates merged "golden" record from each cluster
- GOLD-02: User can configure survivorship rules
- NORM-01: Library normalizes email addresses
- NORM-02: Library normalizes phone numbers
- NORM-03: Library normalizes names

**Success Criteria:**
1. `src/c1v_id/` directory exists with all core modules extracted
2. `pyproject.toml` configured with correct metadata and dependencies
3. Package can be installed locally via `pip install -e .`
4. All extracted modules import without errors

---

### Phase 2: API Polish + Configuration
**Goal:** Create clean public API surface with IdentityResolver class and configurable options.

**Requirements:**
- CORE-01: User can resolve a list of records into deduplicated golden records
- CORE-02: User can match two individual records and get a confidence score
- CORE-03: User can configure matching thresholds (auto_merge, needs_review, no_match)
- CORE-04: User can configure attribute weights (email, phone, name, etc.)
- CORE-05: Results include explainable match reasoning
- SCORE-04: User can configure per-field weights via config
- GOLD-03: Golden record includes source count and confidence metadata

**Success Criteria:**
1. `IdentityResolver` class with `resolve()` and `match()` methods works
2. Configuration via dataclasses or YAML loads correctly
3. `from c1v_id import IdentityResolver` imports cleanly
4. 10-line quickstart example runs successfully

---

### Phase 3: Testing + Documentation
**Goal:** Comprehensive test suite and documentation for developer adoption.

**Requirements:**
- TEST-01: Test suite covers core resolver functionality
- TEST-02: Test suite covers blocking strategies
- TEST-03: Test suite covers scoring functions
- TEST-04: Tests run via pytest
- DOC-01: README includes problem statement and value proposition
- DOC-02: README includes 10-line quickstart example
- DOC-03: README includes installation instructions
- DOC-04: README includes comparison vs competitors (Splink, dedupe)
- DOC-05: All public functions have docstrings

**Success Criteria:**
1. `pytest` runs and all tests pass
2. Test coverage exceeds 80%
3. README.md complete with all required sections
4. All public API functions have docstrings

---

### Phase 4: PyPI Publishing + GitHub Setup
**Goal:** Package published to PyPI with professional GitHub repository setup.

**Requirements:**
- PKG-01: Package installable via `pip install c1v-id`
- PKG-03: Package supports Python 3.10, 3.11, 3.12, 3.13
- TEST-05: CI runs tests on Python 3.10-3.13
- REPO-01: GitHub repo has clear description
- REPO-02: GitHub repo has appropriate topics/tags
- REPO-03: GitHub repo has LICENSE file (MIT)
- REPO-04: GitHub repo has CI via GitHub Actions
- REPO-05: GitHub repo has issue templates

**Success Criteria:**
1. `pip install c1v-id` works from PyPI
2. GitHub Actions CI passes on all Python versions
3. Repository has LICENSE, README, and issue templates
4. Package metadata displays correctly on PyPI

---

## Requirement Count by Phase

| Phase | Count | Focus |
|-------|-------|-------|
| Phase 1 | 20 | Core extraction |
| Phase 2 | 7 | API polish |
| Phase 3 | 9 | Quality + docs |
| Phase 4 | 8 | Publishing |
| **Total** | **32** (some counted in multiple) | |

---

## Timeline Estimate

| Phase | Effort | Notes |
|-------|--------|-------|
| Phase 1 | 1-2 days | Most code exists, needs restructuring |
| Phase 2 | 1 day | API design, config cleanup |
| Phase 3 | 1-2 days | Tests + documentation |
| Phase 4 | 0.5 days | Publishing mechanics |
| **Total** | **3-5 days** | Quick depth, extraction project |

---

*Created: 2026-01-24*
