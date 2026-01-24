# Stack Research

> Research conducted 2026-01-24 for c1v-identity Python library

## Recommended Dependencies

| Package | Version | Purpose | Why This Choice |
|---------|---------|---------|-----------------|
| **polars** | >=1.0.0 | DataFrame operations | 10x faster than pandas, native lazy execution, better memory efficiency, modern typing support |
| **rapidfuzz** | >=3.0.0 | String similarity | MIT licensed, 40% faster than alternatives, C++ optimized, compatible with thefuzz API |
| **pydantic** | >=2.0.0 | Data validation & schemas | Industry standard for type-safe Python, excellent for config and model definitions |
| **numpy** | >=1.24.0 | Numerical operations | Foundation for ML/data ops, required by many downstream deps |
| **typing-extensions** | >=4.0.0 | Enhanced typing | Backport modern typing features for broader Python version support |

### Optional Dependencies (Extras)

| Extra | Packages | Purpose |
|-------|----------|---------|
| `[pandas]` | pandas>=2.0 | Compatibility layer for pandas users |
| `[ml]` | scikit-learn>=1.3, scipy>=1.10 | ML-based matching algorithms |
| `[embeddings]` | sentence-transformers, torch | Semantic/vector similarity |
| `[dev]` | pytest, ruff, mypy, pre-commit | Development tooling |

## Python Version Support

### Recommendation: Python >=3.10

**Rationale:**

1. **SPEC 0 Alignment**: The Scientific Python ecosystem's [SPEC 0](https://scientific-python.org/specs/spec-0000/) recommends 3-year support windows. Python 3.9 reaches end of SPEC 0 support in early 2025.

2. **Modern Typing Features**: Python 3.10+ provides:
   - Union types with `|` syntax (`str | None` instead of `Optional[str]`)
   - `match` statements for pattern matching
   - Better error messages
   - ParamSpec and TypeVarTuple in typing

3. **Ecosystem Alignment**:
   - Polars 1.37+ requires Python >=3.10
   - NumPy 2.0+ recommends Python 3.10+
   - Major libraries are dropping 3.9 support in 2025

4. **Target Audience**: AI/LLM builders typically use recent Python versions for access to modern async features and typing.

**Version Matrix:**

| Python | Support Status | Notes |
|--------|---------------|-------|
| 3.9 | Not supported | EOL per SPEC 0 schedule |
| 3.10 | Supported | Minimum version |
| 3.11 | Supported | Recommended for performance |
| 3.12 | Supported | Latest stable |
| 3.13 | Supported | Newest features |

## Packaging Best Practices (2025)

### pyproject.toml (Required)

The `pyproject.toml` is now the **single source of truth** for Python packages per [PEP 621](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/).

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "c1v-identity"
version = "0.1.0"
description = "Fast, accurate identity resolution for AI applications"
readme = "README.md"
license = "MIT"
requires-python = ">=3.10"
authors = [
    { name = "C1V Team", email = "team@example.com" }
]
keywords = ["identity-resolution", "entity-matching", "deduplication", "AI", "RAG"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
]
dependencies = [
    "polars>=1.0.0",
    "rapidfuzz>=3.0.0",
    "pydantic>=2.0.0",
    "numpy>=1.24.0",
]

[project.optional-dependencies]
pandas = ["pandas>=2.0.0"]
ml = ["scikit-learn>=1.3.0", "scipy>=1.10.0"]
embeddings = ["sentence-transformers>=2.2.0"]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "ruff>=0.1.0",
    "mypy>=1.0.0",
    "pre-commit>=3.0.0",
]
all = ["c1v-identity[pandas,ml,embeddings]"]

[project.urls]
Homepage = "https://github.com/c1v/c1v-identity"
Documentation = "https://c1v-identity.readthedocs.io"
Repository = "https://github.com/c1v/c1v-identity"
Changelog = "https://github.com/c1v/c1v-identity/blob/main/CHANGELOG.md"

[tool.hatch.build.targets.wheel]
packages = ["src/c1v_identity"]
```

### src Layout (Strongly Recommended)

The [src layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) is now the **recommended standard** per PyPA and pyOpenSci:

```
c1v-identity/
├── src/
│   └── c1v_identity/
│       ├── __init__.py
│       ├── py.typed           # PEP 561 marker
│       ├── matchers/
│       │   ├── __init__.py
│       │   ├── exact.py
│       │   ├── fuzzy.py
│       │   └── probabilistic.py
│       ├── blocking/
│       │   ├── __init__.py
│       │   └── strategies.py
│       └── models/
│           ├── __init__.py
│           └── schemas.py
├── tests/
│   ├── __init__.py
│   ├── test_matchers.py
│   └── test_blocking.py
├── pyproject.toml
├── README.md
├── LICENSE
└── CHANGELOG.md
```

**Benefits of src layout:**
- Tests run against installed package, not local files
- Prevents accidental imports of development code
- Smaller wheel (tests excluded automatically)
- Industry standard for professional libraries

### Build Backend Choice

**Recommendation: Hatchling**

| Backend | Speed | Features | Best For |
|---------|-------|----------|----------|
| **hatchling** | Fast | Plugins, versioning, flexible | Pure Python libraries |
| **uv_build** | Fastest (10-35x) | Minimal config | Simple projects |
| **setuptools** | Moderate | Maximum compatibility | Legacy/C extensions |
| **poetry-core** | Moderate | Poetry ecosystem | Poetry users |

Hatchling offers the best balance of speed, features, and ecosystem support. The uv_build backend is newer but lacks some advanced features like build hooks.

### Modern Development Tools

| Tool | Purpose | Config Location |
|------|---------|-----------------|
| **uv** | Package management, venv | N/A (CLI) |
| **ruff** | Linting + formatting | `[tool.ruff]` in pyproject.toml |
| **mypy** | Type checking | `[tool.mypy]` in pyproject.toml |
| **pytest** | Testing | `[tool.pytest.ini_options]` |
| **pre-commit** | Git hooks | `.pre-commit-config.yaml` |

```toml
# Add to pyproject.toml

[tool.ruff]
target-version = "py310"
line-length = 88
select = ["E", "F", "I", "N", "W", "UP", "B", "C4", "SIM"]

[tool.ruff.isort]
known-first-party = ["c1v_identity"]

[tool.mypy]
python_version = "3.10"
strict = true
warn_return_any = true
warn_unused_ignores = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra -q --cov=c1v_identity"
```

## Competitor Analysis

| Library | Python | Key Dependencies | Approach | Scale | Notes |
|---------|--------|------------------|----------|-------|-------|
| **[Splink](https://github.com/moj-analytical-services/splink)** | >=3.9 | DuckDB, pandas | Probabilistic (Fellegi-Sunter) | 100M+ records | Government-backed, multiple backends |
| **[recordlinkage](https://github.com/J535D165/recordlinkage)** | >=3.8 | pandas, numpy, scipy, scikit-learn | Multiple classifiers | Small-medium | Research-focused, comprehensive |
| **[dedupe](https://github.com/dedupeio/dedupe)** | >=3.8 | numpy, scikit-learn, affinegap | ML with active learning | Medium | Inactive maintenance (no releases since Aug 2024) |

### Key Observations

1. **Splink is the market leader** - Used by Australian Bureau of Statistics, Harvard Medical School, UK government. Won Civil Service Awards 2025 and OpenUK Awards 2025.

2. **DuckDB is the modern choice** for SQL-based processing - Splink defaults to DuckDB for Python, with optional Spark/Athena for scale.

3. **recordlinkage provides solid algorithms** but is pandas-centric and designed for smaller datasets.

4. **dedupe appears unmaintained** - Last release August 2024, classified as "inactive" by Snyk analysis.

5. **No library targets AI/RAG use cases directly** - Opportunity for c1v-identity to fill this niche.

## Recommendations for c1v-identity

### 1. Core Architecture

```
c1v-identity
├── Core (zero heavy deps)
│   ├── Exact matching
│   ├── Fuzzy matching (rapidfuzz)
│   └── Blocking strategies
├── ML Extension [ml]
│   ├── Probabilistic matching
│   └── Learned blocking
└── Embeddings Extension [embeddings]
    ├── Semantic similarity
    └── Vector-based dedup
```

### 2. Differentiation Strategy

| Feature | Splink | recordlinkage | c1v-identity |
|---------|--------|---------------|--------------|
| AI/RAG focus | No | No | **Yes** |
| Streaming support | No | No | **Yes** |
| LLM integration | No | No | **Yes** |
| Lightweight core | No (DuckDB) | No (pandas) | **Yes** |
| Modern Python | 3.9+ | 3.8+ | **3.10+** |

### 3. Dependency Philosophy

**Minimal Core:**
- Only `rapidfuzz`, `pydantic`, `numpy` for core functionality
- No pandas/polars in core - support both via adapters
- Type hints everywhere (`py.typed` marker)

**Optional Heavyweights:**
- `[polars]` for high-performance DataFrame operations
- `[pandas]` for compatibility with existing pipelines
- `[ml]` for probabilistic/learned matching
- `[embeddings]` for semantic similarity

### 4. API Design for AI Builders

```python
from c1v_identity import IdentityResolver

# Simple API for common use cases
resolver = IdentityResolver()

# Single pair matching
score = resolver.match(record_a, record_b)

# Batch deduplication
clusters = resolver.dedupe(records)

# Streaming for RAG pipelines
async for match in resolver.stream_match(incoming_records, existing_records):
    yield match

# LLM-friendly output
explanation = resolver.explain_match(record_a, record_b)
```

### 5. Testing & Quality

- **pytest** with coverage requirements (>90%)
- **Property-based testing** with Hypothesis for edge cases
- **Benchmark suite** comparing against Splink/recordlinkage
- **Type checking** with mypy strict mode
- **CI/CD** with GitHub Actions testing all supported Python versions

### 6. Documentation

- **Docstrings** in NumPy format
- **Sphinx** or **MkDocs** for documentation site
- **Jupyter notebooks** with examples
- **API reference** auto-generated from docstrings

---

## Sources

- [Python Packaging User Guide - pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- [Python Packaging - src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- [SPEC 0 - Minimum Supported Dependencies](https://scientific-python.org/specs/spec-0000/)
- [Splink GitHub Repository](https://github.com/moj-analytical-services/splink)
- [recordlinkage Documentation](https://recordlinkage.readthedocs.io/en/latest/about.html)
- [RapidFuzz Documentation](https://rapidfuzz.github.io/RapidFuzz/)
- [Python Build Backends in 2025](https://medium.com/@dynamicy/python-build-backends-in-2025-what-to-use-and-why-uv-build-vs-hatchling-vs-poetry-core-94dd6b92248f)
- [Polars vs Pandas 2025](https://dev.to/dataformathub/pandas-vs-polars-why-the-2025-evolution-changes-everything-5ad1)
