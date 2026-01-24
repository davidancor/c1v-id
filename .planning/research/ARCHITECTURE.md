# Architecture Research

> Research on how successful identity resolution and data processing libraries structure their public APIs, modules, and extensibility patterns.

---

## Public API Patterns

### 1. Flat Namespace with Clean Entry Points

Successful Python libraries expose a clean public interface via `__init__.py`, regardless of internal complexity.

**Pattern: Single Entry Point Class**
```python
# User-facing API
from c1v_identity import IdentityResolver

resolver = IdentityResolver()
result = resolver.resolve(records)
```

**Best Practices:**
- **Expose top-level items in `__init__.py`** so users interact with `import lib` and `lib.Thing()` rather than navigating nested submodules
- **Use `__all__` to declare public API** - explicit list of exported symbols
- **Keep names concise** - module name provides context (e.g., `resolver.match()` not `resolver.perform_identity_match_operation()`)
- **Flat is better than nested** - avoid `c1v.identity.resolution.core.matcher.IdentityMatcher`

**Example `__init__.py`:**
```python
# c1v_identity/__init__.py
from .resolver import IdentityResolver
from .config import Config
from .exceptions import (
    C1VError,
    ConfigurationError,
    ValidationError,
)

__all__ = [
    "IdentityResolver",
    "Config",
    "C1VError",
    "ConfigurationError",
    "ValidationError",
]

__version__ = "0.1.0"
```

### 2. Scikit-learn Style API (fit/transform/predict)

The most recognized pattern in Python data libraries. Users learn it once, apply everywhere.

| Method | Purpose | When to Use |
|--------|---------|-------------|
| `fit(X)` | Learn from training data | Build blocking rules, learn weights |
| `transform(X)` | Apply learned transformation | Normalize records |
| `predict(X)` | Make predictions | Match decision |
| `fit_transform(X)` | Combined convenience | One-shot processing |
| `fit_predict(X)` | Unsupervised clustering | Dedupe in one call |

**Applied to Identity Resolution:**
```python
class IdentityResolver:
    def fit(self, labeled_pairs=None):
        """Learn optimal weights from labeled data (optional)."""
        pass

    def resolve(self, records):
        """Main entry point: dedupe a list of records."""
        # Combines blocking, comparison, clustering, golden record
        pass

    def match(self, record, candidates):
        """Find best match for a single record against candidates."""
        pass

    def compare(self, record_a, record_b):
        """Return similarity score between two records."""
        pass
```

### 3. Pipeline/Builder Pattern

Used by recordlinkage, Splink for complex multi-step workflows.

**recordlinkage approach:**
```python
import recordlinkage

# Step 1: Create indexer
indexer = recordlinkage.Index()
indexer.block("last_name")
candidate_pairs = indexer.index(df_a, df_b)

# Step 2: Compare
compare = recordlinkage.Compare()
compare.string("first_name", "first_name", method="jarowinkler")
compare.exact("email", "email")
features = compare.compute(candidate_pairs, df_a, df_b)

# Step 3: Classify
classifier = recordlinkage.ECMClassifier()
matches = classifier.fit_predict(features)
```

**c1v-identity recommendation:** Offer both:
1. **Simple API** for 80% use case (10 lines)
2. **Pipeline API** for power users who need control

---

## Module Layout

### Recommended Structure

```
c1v_identity/
├── __init__.py              # Public API exports
├── resolver.py              # Main IdentityResolver class
├── config.py                # Configuration (dataclass/pydantic)
├── exceptions.py            # Custom exception hierarchy
│
├── blocking/                # Blocking strategies (reduce O(n^2))
│   ├── __init__.py          # Exports: BlockingRule, built-in strategies
│   ├── base.py              # Abstract BlockingRule class
│   ├── email.py             # email_domain_last4, email_exact
│   ├── phone.py             # phone_last7, phone_exact
│   ├── name.py              # name_fsa, soundex_name
│   └── composite.py         # Multi-attribute blocking
│
├── comparators/             # Similarity functions
│   ├── __init__.py          # Exports: Comparator, built-in comparators
│   ├── base.py              # Abstract Comparator class
│   ├── string.py            # jaro_winkler, levenshtein, exact
│   ├── phonetic.py          # soundex, metaphone, nysiis
│   ├── numeric.py           # gaussian, linear decay
│   └── date.py              # date_distance, year_match
│
├── clustering/              # Grouping matched records
│   ├── __init__.py
│   ├── union_find.py        # Current implementation
│   └── connected_components.py
│
├── golden/                  # Golden record creation
│   ├── __init__.py
│   ├── survivorship.py      # Field-level rules
│   └── uid.py               # Unique ID generation
│
├── normalizers/             # Data preprocessing
│   ├── __init__.py
│   ├── email.py             # Gmail dot removal, lowercase
│   ├── phone.py             # Country code, formatting
│   ├── name.py              # Titlecase, suffix removal
│   └── address.py           # FSA extraction, standardization
│
└── _compat.py               # Python version compatibility
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Flat top-level exports | Users shouldn't need to know internal structure |
| Separate `blocking/` and `comparators/` | Different extension points, clear responsibilities |
| Abstract base classes | Enable custom implementations |
| `_compat.py` for internals | Underscore prefix = private |

---

## Extensibility Patterns

| Pattern | Use Case | Example Libraries | Implementation |
|---------|----------|-------------------|----------------|
| **Abstract Base Class** | Custom blocking rules, comparators | recordlinkage, scikit-learn | Users subclass `BlockingRule`, implement `compute()` |
| **Registry/Plugin System** | Dynamic discovery of strategies | Splink, dedupe | `@register_blocker("my_rule")` decorator |
| **Callable Protocol** | Lightweight custom functions | pandas, recordlinkage | Accept any `Callable[[str, str], float]` |
| **Configuration Classes** | Complex options | Splink, pydantic | `SettingsCreator`, `BaseSettings` |
| **Adapter Pattern** | Wrap external libraries | recordlinkage classifiers | Wrap sklearn classifiers as adapters |

### Recommended: Abstract Base + Callable

**Abstract Base Class for complex extensions:**
```python
# c1v_identity/blocking/base.py
from abc import ABC, abstractmethod
from typing import Optional
import pandas as pd

class BlockingRule(ABC):
    """Base class for blocking strategies."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this rule."""
        pass

    @abstractmethod
    def compute(self, record: dict) -> Optional[str]:
        """Generate blocking key for a single record."""
        pass

    def compute_batch(self, df: pd.DataFrame) -> pd.Series:
        """Generate blocking keys for a DataFrame (override for performance)."""
        return df.apply(lambda row: self.compute(row.to_dict()), axis=1)
```

**User creates custom blocker:**
```python
from c1v_identity.blocking import BlockingRule

class CompanyDomainBlocker(BlockingRule):
    name = "company_domain"

    def compute(self, record: dict) -> Optional[str]:
        email = record.get("email", "")
        if "@" in email:
            domain = email.split("@")[1]
            # Skip common consumer domains
            if domain not in ["gmail.com", "yahoo.com", "hotmail.com"]:
                return domain
        return None

# Use it
resolver = IdentityResolver(
    blocking_rules=[
        "email_domain_last4",  # Built-in (string)
        CompanyDomainBlocker(),  # Custom (instance)
    ]
)
```

**Callable for simple one-off functions:**
```python
# User provides a simple function
def custom_phone_blocker(record: dict) -> Optional[str]:
    phone = record.get("phone", "")
    return phone[-4:] if len(phone) >= 4 else None

resolver = IdentityResolver(
    blocking_rules=[
        "email_exact",
        custom_phone_blocker,  # Just a function
    ]
)
```

### Comparator Extensibility

```python
# c1v_identity/comparators/base.py
from abc import ABC, abstractmethod
from typing import Any

class Comparator(ABC):
    """Base class for field comparators."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def compare(self, a: Any, b: Any) -> float:
        """Return similarity score between 0.0 and 1.0."""
        pass

    @property
    def weight(self) -> float:
        """Default weight for this comparator."""
        return 1.0

# Built-in comparators
class ExactMatch(Comparator):
    name = "exact"

    def compare(self, a: Any, b: Any) -> float:
        if a is None or b is None:
            return 0.0
        return 1.0 if a == b else 0.0

class JaroWinkler(Comparator):
    name = "jaro_winkler"

    def __init__(self, prefix_weight: float = 0.1):
        self.prefix_weight = prefix_weight

    def compare(self, a: str, b: str) -> float:
        from rapidfuzz import fuzz
        if not a or not b:
            return 0.0
        return fuzz.jaro_winkler_similarity(a, b) / 100.0
```

---

## Configuration Approaches

### 1. Dataclass-based Config (Recommended for v1)

Simple, type-safe, IDE-friendly. No additional dependencies.

```python
# c1v_identity/config.py
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class ThresholdConfig:
    """Match decision thresholds."""
    auto_merge: float = 0.9
    needs_review: float = 0.7
    no_match: float = 0.0  # Below needs_review

@dataclass
class WeightConfig:
    """Field weights for scoring."""
    email_exact: float = 0.9
    phone_exact: float = 0.7
    name_match: float = 0.5
    postal_match: float = 0.2

@dataclass
class SurvivorshipConfig:
    """Golden record field selection rules."""
    source_priority: List[str] = field(default_factory=list)
    prefer_longest: List[str] = field(default_factory=lambda: ["address"])
    prefer_most_recent: List[str] = field(default_factory=lambda: ["email", "phone"])

@dataclass
class Config:
    """Main configuration for IdentityResolver."""
    blocking_rules: List[str] = field(default_factory=lambda: [
        "email_domain_last4",
        "phone_last7",
    ])
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    weights: WeightConfig = field(default_factory=WeightConfig)
    survivorship: SurvivorshipConfig = field(default_factory=SurvivorshipConfig)

    # Field mapping for non-standard column names
    field_mapping: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: str) -> "Config":
        """Load configuration from YAML file."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        """Load configuration from dictionary."""
        return cls(**data)
```

### 2. YAML Configuration

For users who prefer declarative config files.

```yaml
# c1v_config.yaml
blocking_rules:
  - email_domain_last4
  - phone_last7
  - name_fsa

thresholds:
  auto_merge: 0.9
  needs_review: 0.7

weights:
  email_exact: 0.9
  phone_exact: 0.7
  name_match: 0.5
  postal_match: 0.2

survivorship:
  source_priority:
    - salesforce
    - hubspot
    - manual
  prefer_longest:
    - address
  prefer_most_recent:
    - email
    - phone

field_mapping:
  email: email_address
  phone: phone_number
  first: first_name
  last: last_name
```

### 3. Programmatic Override

```python
from c1v_identity import IdentityResolver, Config, ThresholdConfig

# Option A: Use defaults
resolver = IdentityResolver()

# Option B: Override specific settings
config = Config(
    thresholds=ThresholdConfig(auto_merge=0.85),
    blocking_rules=["email_exact", "phone_last7"],
)
resolver = IdentityResolver(config=config)

# Option C: Load from file
resolver = IdentityResolver(config=Config.from_yaml("config.yaml"))

# Option D: Builder pattern (future)
resolver = (
    IdentityResolver.builder()
    .with_threshold(auto_merge=0.85)
    .with_blocker("email_exact")
    .with_blocker("phone_last7")
    .with_weight(email=0.9, phone=0.8)
    .build()
)
```

---

## Recommendations for c1v-identity

### 1. Immediate Structure (v0.1.0)

Start minimal, expand based on user feedback.

```
c1v_identity/
├── __init__.py              # Exports: IdentityResolver, Config
├── resolver.py              # Main class (facade pattern)
├── config.py                # Dataclass configuration
├── exceptions.py            # C1VError, ConfigurationError
├── blocking.py              # All blocking strategies (single file for now)
├── comparators.py           # All comparators (single file for now)
├── clustering.py            # Union-Find implementation
├── golden.py                # Survivorship + UID generation
├── normalizers.py           # Email, phone, name normalization
└── py.typed                 # PEP 561 marker for type hints
```

**Why single files initially:**
- Easier to understand codebase
- Lower cognitive overhead for contributors
- Split when files exceed ~300 lines or need separate testing

### 2. Public API Surface

```python
# c1v_identity/__init__.py

# Primary
from .resolver import IdentityResolver

# Configuration
from .config import Config, ThresholdConfig, WeightConfig, SurvivorshipConfig

# Exceptions
from .exceptions import (
    C1VError,
    ConfigurationError,
    ValidationError,
    NoRecordsError,
)

# Extension points (for advanced users)
from .blocking import BlockingRule
from .comparators import Comparator

__all__ = [
    # Primary
    "IdentityResolver",
    # Config
    "Config",
    "ThresholdConfig",
    "WeightConfig",
    "SurvivorshipConfig",
    # Exceptions
    "C1VError",
    "ConfigurationError",
    "ValidationError",
    "NoRecordsError",
    # Extensions
    "BlockingRule",
    "Comparator",
]

__version__ = "0.1.0"
```

### 3. Error Handling Strategy

```python
# c1v_identity/exceptions.py

class C1VError(Exception):
    """Base exception for all c1v-identity errors."""
    pass

class ConfigurationError(C1VError):
    """Invalid configuration."""
    pass

class ValidationError(C1VError):
    """Input data validation failed."""
    pass

class NoRecordsError(C1VError):
    """No records provided for resolution."""
    pass

class BlockingError(C1VError):
    """Blocking strategy failed."""
    pass
```

### 4. Type Hints Throughout

```python
# c1v_identity/resolver.py
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
import pandas as pd

RecordType = Dict[str, Any]
RecordList = List[RecordType]

@dataclass
class MatchResult:
    """Result of matching a record against candidates."""
    found: bool
    uid: Optional[str] = None
    confidence: float = 0.0
    matched_record: Optional[RecordType] = None

@dataclass
class ResolveResult:
    """Result of resolving a list of records."""
    golden_records: List[RecordType]
    total_input: int
    total_output: int
    duplicate_rate: float
    pairs_evaluated: int

class IdentityResolver:
    """Main entry point for identity resolution."""

    def __init__(
        self,
        config: Optional[Config] = None,
        blocking_rules: Optional[List[Union[str, BlockingRule]]] = None,
        thresholds: Optional[ThresholdConfig] = None,
    ):
        ...

    def resolve(
        self,
        records: Union[RecordList, pd.DataFrame],
    ) -> ResolveResult:
        """Deduplicate and merge a list of records into golden records."""
        ...

    def match(
        self,
        record: RecordType,
        candidates: Union[RecordList, pd.DataFrame],
    ) -> MatchResult:
        """Find best match for a single record."""
        ...

    def compare(
        self,
        record_a: RecordType,
        record_b: RecordType,
    ) -> float:
        """Return similarity score between two records."""
        ...
```

### 5. Future Expansion Path

**v0.2.0: Separate modules when needed**
```
c1v_identity/
├── blocking/
│   ├── __init__.py
│   ├── base.py
│   ├── email.py
│   ├── phone.py
│   └── name.py
├── comparators/
│   ├── __init__.py
│   ├── base.py
│   ├── string.py
│   └── phonetic.py
```

**v0.3.0: Add ML support**
```
c1v_identity/
├── ml/
│   ├── __init__.py
│   ├── fellegi_sunter.py
│   └── embeddings.py
```

---

## Key Takeaways

| Aspect | Recommendation |
|--------|----------------|
| **Entry point** | Single `IdentityResolver` class |
| **Configuration** | Dataclass-based with YAML support |
| **Extensibility** | ABC + callable for blocking/comparators |
| **Thresholds** | `ThresholdConfig` dataclass with sensible defaults |
| **Module layout** | Start flat, split when files grow |
| **Type hints** | Full coverage on public API |
| **Exceptions** | Custom hierarchy under `C1VError` |
| **scikit-learn style** | `resolve()`, `match()`, `compare()` (not fit/predict for v1) |

---

## References

- [Python Record Linkage Toolkit](https://recordlinkage.readthedocs.io/) - Pipeline pattern, user-defined algorithms
- [dedupe](https://docs.dedupe.io/) - Custom data types, blocking rules
- [Splink](https://moj-analytical-services.github.io/splink/) - Settings dictionary, comparison levels
- [Designing Pythonic Library APIs](https://benhoyt.com/writings/python-api-design/) - Concise naming, flat namespaces
- [Scientific Python Exports Guide](https://learn.scientific-python.org/development/patterns/exports/) - `__all__` best practices
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) - Configuration management patterns
- [scikit-learn Estimator API](https://scikit-learn.org/stable/developers/develop.html) - fit/transform/predict pattern

---
*Last updated: 2025-01-24*
