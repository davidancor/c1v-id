---
wave: 2
depends_on:
  - 01-package-setup-PLAN.md
files_modified:
  - src/c1v_id/normalize.py
  - src/c1v_id/blocking.py
  - src/c1v_id/scoring.py
  - src/c1v_id/clustering.py
  - src/c1v_id/golden.py
  - src/c1v_id/__init__.py
autonomous: true
agent: general-purpose
---

# Plan: Core Extraction

## Objective
Extract all core identity resolution algorithms from the existing codebase into clean, focused modules within the c1v-id package. This involves reorganizing code from `src/identity/uid.py`, `src/identity/block_and_match.py`, and `src/identity/merge.py` into a well-structured package.

## Requirements Addressed

### Normalization (NORM-01, NORM-02, NORM-03)
- NORM-01: Library normalizes email addresses
- NORM-02: Library normalizes phone numbers
- NORM-03: Library normalizes names

### Blocking (BLOCK-01, BLOCK-02, BLOCK-03, BLOCK-04, BLOCK-05)
- BLOCK-01: Library provides email-based blocking strategy
- BLOCK-02: Library provides phone-based blocking strategy
- BLOCK-03: Library provides name-based blocking strategy
- BLOCK-04: User can combine multiple blocking strategies
- BLOCK-05: Blocking reduces comparison complexity from O(n^2) to ~O(n)

### Scoring (SCORE-01, SCORE-02, SCORE-03)
- SCORE-01: Library provides exact match comparison
- SCORE-02: Library provides fuzzy string matching (Jaro-Winkler or Levenshtein)
- SCORE-03: Library provides weighted multi-field scoring

### Clustering (CLUST-01, CLUST-02, CLUST-03)
- CLUST-01: Library groups matching records into clusters using Union-Find
- CLUST-02: Transitive matches are handled (if A~B and B~C, then A in C)
- CLUST-03: Each cluster gets a unique identifier (UID)

### Golden Records (GOLD-01, GOLD-02)
- GOLD-01: Library creates merged "golden" record from each cluster
- GOLD-02: User can configure survivorship rules

## Source Files Reference
- Normalization: `/Users/davidancor/coding/c1v-identity/src/identity/uid.py` (lines 1-126)
- Blocking: `/Users/davidancor/coding/c1v-identity/src/identity/block_and_match.py` (lines 1-69)
- Scoring: `/Users/davidancor/coding/c1v-identity/src/identity/block_and_match.py` (lines 70-143)
- Clustering: `/Users/davidancor/coding/c1v-identity/src/identity/merge.py` (lines 71-118)
- Golden Records: `/Users/davidancor/coding/c1v-identity/src/identity/merge.py` (lines 1-70)

## Tasks

<task id="1">
<title>Create normalize.py - Data normalization functions</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/src/c1v_id/normalize.py` by extracting normalization functions from `src/identity/uid.py`.

Include these functions with proper type hints and docstrings:
- `norm_email(email: str | None) -> str | None` - Normalize email (lowercase, remove +tags, Gmail dot handling)
- `norm_phone(phone: str | None) -> str | None` - Normalize phone (digits only, remove country code 1)
- `norm_name(name: str | None) -> str | None` - NEW: Normalize name (lowercase, strip whitespace)
- `norm_address(address: str | None) -> str | None` - Normalize address (lowercase, standardize abbreviations)
- `fsa(postal: str | None) -> str | None` - Extract Forward Sortation Area (first 3 chars)

Extract the implementation from `/Users/davidancor/coding/c1v-identity/src/identity/uid.py` lines 1-106.

Add a new `norm_name` function:
```python
def norm_name(name: str | None) -> str | None:
    """Normalize a name: lowercase, strip whitespace, collapse multiple spaces."""
    if not name or not isinstance(name, str):
        return None
    return re.sub(r"\s+", " ", name.strip().lower())
```

Each function should have a docstring explaining:
1. What it does
2. What transformations are applied
3. When it returns None
</action>
<verification>
- File exists at `/Users/davidancor/coding/c1v-identity/src/c1v_id/normalize.py`
- Contains functions: norm_email, norm_phone, norm_name, norm_address, fsa
- All functions have type hints
- All functions have docstrings
- `python -c "from c1v_id.normalize import norm_email, norm_phone, norm_name"` succeeds
</verification>
</task>

<task id="2">
<title>Create blocking.py - Blocking strategies</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/src/c1v_id/blocking.py` by extracting blocking logic from `src/identity/block_and_match.py`.

Include these functions:
- `email_domain_last4(email: str | None) -> str | None` - Blocking key: domain|last4chars
- `phone_last7(phone: str | None) -> str | None` - Blocking key: last 7 digits
- `name_fsa(first: str | None, last: str | None, postal: str | None) -> str | None` - Blocking key: last|first_initial|fsa
- `email_exact(email: str | None) -> str | None` - Blocking key: normalized email

Also include:
- `BlockingStrategy` - Enum or literal type for strategy names
- `make_blocks(df: pd.DataFrame, strategies: list[str]) -> pd.DataFrame` - Apply blocking strategies to DataFrame
- `generate_pairs(df: pd.DataFrame, block_col: str) -> list[tuple[int, int]]` - Generate candidate pairs within blocks (extracted from source's generate_pairs function)

Extract from `/Users/davidancor/coding/c1v-identity/src/identity/block_and_match.py` lines 1-69.

Import normalize functions from `.normalize` module.
</action>
<verification>
- File exists at `/Users/davidancor/coding/c1v-identity/src/c1v_id/blocking.py`
- Contains: email_domain_last4, phone_last7, name_fsa, email_exact, make_blocks
- Imports from `.normalize` work correctly
- `python -c "from c1v_id.blocking import email_domain_last4, make_blocks"` succeeds
</verification>
</task>

<task id="3">
<title>Create scoring.py - Similarity scoring functions</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/src/c1v_id/scoring.py` with scoring logic.

Include these functions:
- `exact_match(a: str | None, b: str | None) -> bool` - Check exact string match
- `fuzzy_score(a: str | None, b: str | None, method: str = "jaro_winkler") -> float` - Fuzzy string similarity using rapidfuzz
- `score_pair(record_a: dict, record_b: dict, weights: dict[str, float]) -> float` - Weighted multi-field scoring

Extract core logic from `/Users/davidancor/coding/c1v-identity/src/identity/block_and_match.py` lines 70-95.

Add fuzzy matching using rapidfuzz (new, addresses SCORE-02):
```python
from rapidfuzz import fuzz

def fuzzy_score(a: str | None, b: str | None, method: str = "jaro_winkler") -> float:
    """Calculate fuzzy similarity between two strings.

    Args:
        a: First string
        b: Second string
        method: Similarity method - "jaro_winkler" (default), "levenshtein", "ratio"

    Returns:
        Similarity score between 0.0 and 1.0
    """
    if not a or not b:
        return 0.0

    if method == "jaro_winkler":
        return fuzz.WRatio(a, b) / 100.0
    elif method == "levenshtein":
        return fuzz.ratio(a, b) / 100.0
    else:
        return fuzz.ratio(a, b) / 100.0
```

The `score_pair` function should:
1. Use exact_match for deterministic fields (email, phone)
2. Use fuzzy_score for name comparison if configured
3. Sum weighted scores and cap at 1.0
</action>
<verification>
- File exists at `/Users/davidancor/coding/c1v-identity/src/c1v_id/scoring.py`
- Contains: exact_match, fuzzy_score, score_pair
- fuzzy_score uses rapidfuzz
- `python -c "from c1v_id.scoring import exact_match, fuzzy_score, score_pair"` succeeds
</verification>
</task>

<task id="4">
<title>Create clustering.py - Union-Find clustering</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/src/c1v_id/clustering.py` with the Union-Find implementation.

Include:
- `UnionFind` class with:
  - `__init__(self, elements: Iterable[int])` - Initialize with element IDs
  - `find(self, x: int) -> int` - Find root with path compression
  - `union(self, a: int, b: int) -> None` - Merge two clusters
  - `get_clusters(self) -> dict[int, list[int]]` - Return cluster_id -> member_ids mapping

- `cluster_records(pairs: pd.DataFrame, record_ids: list[int], threshold: float) -> dict[int, list[int]]` - Cluster records based on scored pairs

Extract from `/Users/davidancor/coding/c1v-identity/src/identity/merge.py` lines 71-95.

Refactor into a proper class:
```python
class UnionFind:
    """Union-Find data structure with path compression for transitive clustering."""

    def __init__(self, elements: Iterable[int]) -> None:
        """Initialize Union-Find with element IDs."""
        self.parent: dict[int, int] = {x: x for x in elements}
        self.rank: dict[int, int] = {x: 0 for x in elements}

    def find(self, x: int) -> int:
        """Find root of element with path compression."""
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a: int, b: int) -> None:
        """Merge clusters containing a and b using union by rank."""
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if self.rank[ra] < self.rank[rb]:
                ra, rb = rb, ra
            self.parent[rb] = ra
            if self.rank[ra] == self.rank[rb]:
                self.rank[ra] += 1

    def get_clusters(self) -> dict[int, list[int]]:
        """Return mapping of cluster root -> member IDs."""
        clusters: dict[int, list[int]] = {}
        for x in self.parent:
            root = self.find(x)
            if root not in clusters:
                clusters[root] = []
            clusters[root].append(x)
        return clusters
```
</action>
<verification>
- File exists at `/Users/davidancor/coding/c1v-identity/src/c1v_id/clustering.py`
- Contains: UnionFind class, cluster_records function
- UnionFind has find, union, get_clusters methods
- `python -c "from c1v_id.clustering import UnionFind; uf = UnionFind([1,2,3])"` succeeds
</verification>
</task>

<task id="5">
<title>Create golden.py - Golden record creation</title>
<action>
Create `/Users/davidancor/coding/c1v-identity/src/c1v_id/golden.py` with survivorship rules and golden record assembly.

Include:
- `SurvivorshipRule` - Enum for rule types: MOST_RECENT, LONGEST, SOURCE_PRIORITY, FIRST_NON_NULL
- `survivorship(group: pd.DataFrame, rules: dict[str, str], source_priority: list[str]) -> dict` - Apply survivorship rules
- `build_golden_record(cluster: pd.DataFrame, rules: dict[str, str], source_priority: list[str]) -> dict` - Build single golden record
- `build_golden_records(df: pd.DataFrame, clusters: dict[int, list[int]], rules: dict, source_priority: list) -> pd.DataFrame` - Build all golden records

Extract from `/Users/davidancor/coding/c1v-identity/src/identity/merge.py` lines 1-70.

Add configurable survivorship rules (addresses GOLD-02):
```python
from enum import Enum

class SurvivorshipRule(str, Enum):
    """Survivorship rule types for golden record field selection."""
    MOST_RECENT = "most_recent"
    LONGEST = "longest"
    SOURCE_PRIORITY = "source_priority"
    FIRST_NON_NULL = "first_non_null"

DEFAULT_SURVIVORSHIP_RULES = {
    "email": SurvivorshipRule.MOST_RECENT,
    "phone": SurvivorshipRule.MOST_RECENT,
    "first": SurvivorshipRule.FIRST_NON_NULL,
    "last": SurvivorshipRule.FIRST_NON_NULL,
    "address": SurvivorshipRule.LONGEST,
    "postal": SurvivorshipRule.FIRST_NON_NULL,
    "city": SurvivorshipRule.FIRST_NON_NULL,
}
```
</action>
<verification>
- File exists at `/Users/davidancor/coding/c1v-identity/src/c1v_id/golden.py`
- Contains: SurvivorshipRule enum, survivorship function, build_golden_records
- SurvivorshipRule has MOST_RECENT, LONGEST, SOURCE_PRIORITY, FIRST_NON_NULL
- `python -c "from c1v_id.golden import SurvivorshipRule, build_golden_records"` succeeds
</verification>
</task>

<task id="6">
<title>Update __init__.py with public exports</title>
<action>
Update `/Users/davidancor/coding/c1v-identity/src/c1v_id/__init__.py` to export the public API:

```python
"""
c1v-id: Identity resolution for AI applications.

Resolve duplicate records into unified golden records in 10 lines of Python.
"""

__version__ = "0.1.0"

# Normalization functions
from c1v_id.normalize import (
    norm_email,
    norm_phone,
    norm_name,
    norm_address,
    fsa,
)

# Blocking strategies
from c1v_id.blocking import (
    email_domain_last4,
    phone_last7,
    name_fsa,
    email_exact,
    make_blocks,
)

# Scoring functions
from c1v_id.scoring import (
    exact_match,
    fuzzy_score,
    score_pair,
)

# Clustering
from c1v_id.clustering import (
    UnionFind,
    cluster_records,
)

# Golden records
from c1v_id.golden import (
    SurvivorshipRule,
    survivorship,
    build_golden_records,
)

__all__ = [
    # Version
    "__version__",
    # Normalization
    "norm_email",
    "norm_phone",
    "norm_name",
    "norm_address",
    "fsa",
    # Blocking
    "email_domain_last4",
    "phone_last7",
    "name_fsa",
    "email_exact",
    "make_blocks",
    # Scoring
    "exact_match",
    "fuzzy_score",
    "score_pair",
    # Clustering
    "UnionFind",
    "cluster_records",
    # Golden records
    "SurvivorshipRule",
    "survivorship",
    "build_golden_records",
]
```
</action>
<verification>
- `__init__.py` updated with all exports
- `python -c "from c1v_id import norm_email, UnionFind, SurvivorshipRule"` succeeds
- `python -c "import c1v_id; print(c1v_id.__version__)"` prints "0.1.0"
</verification>
</task>

## must_haves
- [ ] src/c1v_id/normalize.py exists with norm_email, norm_phone, norm_name, norm_address, fsa
- [ ] src/c1v_id/blocking.py exists with email_domain_last4, phone_last7, name_fsa, make_blocks
- [ ] src/c1v_id/scoring.py exists with exact_match, fuzzy_score (using rapidfuzz), score_pair
- [ ] src/c1v_id/clustering.py exists with UnionFind class implementing path compression
- [ ] src/c1v_id/golden.py exists with SurvivorshipRule enum and build_golden_records
- [ ] src/c1v_id/__init__.py exports all public API functions
- [ ] All modules import without errors
