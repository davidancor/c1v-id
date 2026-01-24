# Code Conventions

## Language & Framework

This is a **Python 3** data engineering project using:
- **FastAPI** - API layer with Pydantic validation
- **Pandas** - Data manipulation and transformation
- **Streamlit** - Interactive UI for demos
- **scikit-learn** - Machine learning utilities
- **sentence-transformers** - Semantic matching
- **pytest** - Testing framework

## Naming Conventions

### Files
- **Module files**: `snake_case.py` (e.g., `uid.py`, `gate.py`, `mask.py`)
- **Config files**: `snake_case.yaml` (e.g., `gate_policy.yaml`, `unify_policy.yaml`, `rbac.yaml`)
- **Test files**: `test_<module_name>.py` (e.g., `test_uid.py`, `test_gate_policy.py`)
- **Data files**: CSV format with lowercase column names (e.g., `golden_contacts.csv`, `unify_events.csv`)

### Functions
- **Public functions**: `snake_case` (e.g., `norm_email()`, `uid_email()`, `apply_masking()`)
- **Helper functions**: `snake_case`, often prefixed with underscore if internal (e.g., `_infer_type()`)
- **Functions accepting optional values**: Use `Optional[Type]` from `typing` (e.g., `def norm_email(email: Optional[str]) -> Optional[str]`)
- **Boolean functions**: Prefix with `is_`, `has_`, or verb forms (e.g., `check_schema()`, `check_consent()`)

### Classes
- **Model classes**: `PascalCase` using Pydantic `BaseModel` (e.g., `MatchRequest`, `MatchResponse`, `SynthConfig`)
- **Not commonly used** - Most code favors functional/procedural patterns

### Variables
- **Local variables**: `snake_case` (e.g., `email_local`, `uid_phone`, `severity_map`)
- **Constants**: `UPPER_SNAKE_CASE` used rarely; configuration loaded from YAML instead (e.g., `EVENT_LOG`, `POLICY`)
- **Dataframe columns**: `snake_case` (e.g., `first_name`, `last_name`, `order_id`, `created_at`)
- **Config keys**: `snake_case` (e.g., `pii_view`, `max_null_pct`, `consent_scope`)

## Project Structure

```
src/
├── ask_data/              # NLP query interface
├── common/                # Shared utilities (mask.py)
├── dq_gate/               # Data quality validation
│   ├── __init__.py
│   ├── gate.py            # Core policy decisions
│   ├── runner.py          # Contract-based validation runner
│   ├── contract_scaffold.py
│   ├── alerting/          # Slack integration
│   └── ticketing/         # Jira integration
├── demo/                  # Streamlit UI
├── gen/                   # Synthetic data generation
├── identity/              # Identity resolution
│   ├── uid.py             # UID generation (email, phone, name+address)
│   ├── merge.py           # Record merging
│   ├── block_and_match.py # Blocking/matching logic
│   └── run_unify.py       # Orchestration
├── id_matcher/            # Fuzzy matching
├── serve/                 # FastAPI server
├── models.py              # Pydantic models (MatchRequest, MatchResponse)
└── __init__.py

tests/
├── identity/              # Identity tests
│   ├── test_uid.py
│   ├── test_mask.py
│   └── test_unify_min.py
├── dq_gate/               # Data quality tests
│   ├── test_gate_policy.py
│   └── test_runner_contracts.py
├── gen/                   # Generation tests
│   ├── test_synth_happy_path.py
│   └── test_pairs_quality.py
└── __init__.py

configs/
├── gate_policy.yaml       # DQ gate severity/action mapping
├── rbac.yaml              # Role-based access + masking rules
├── unify_policy.yaml      # Identity unification settings
├── alert_routes.yaml      # Alert routing config
├── contracts/             # Data contracts per source
└── schemas/               # JSON schemas for validation
```

## Code Patterns

| Pattern | Usage | Example Location | Notes |
|---------|-------|------------------|-------|
| **Config loading** | Load YAML at module level or function entry | `gate.py:load_policy()` | Uses `yaml.safe_load()` for safety |
| **Optional parameters** | Default to None, validate with `if not var:` | `uid.py:norm_email()` | Returns None for invalid inputs |
| **Error handling** | Fail gracefully, return None or empty result | `mask.py:mask_email()` | No exceptions, defensive programming |
| **Type hints** | All functions annotated with return type | `uid.py` | Uses `Optional[str]`, `Dict[str, Any]` |
| **Testing via pytest** | Each test is isolated, uses `assert` | `test_uid.py` | Descriptive docstrings in test functions |
| **DataFrame operations** | Pandas for data manipulation, copy() for safety | `run_unify.py` | Uses `.fillna()`, `.apply()`, column selection |
| **Path handling** | Use `pathlib.Path` for cross-platform safety | `gate.py:load_policy()` | `Path(path).read_text()` pattern |
| **CSV logging** | Append events to CSV audit trail | `gate.py:append_event()` | Creates headers on first write |
| **Policy-based routing** | Load policy dict, use for decision logic | `gate.py:decide_action()` | Environment-specific rules (staging/prod) |
| **Masking with patterns** | Use template strings for flexible PII redaction | `mask.py:mask_email()` | Pattern like `"x***@{domain}"` |

## Import Organization

### Order of imports (as seen in codebase):
1. **Standard library** (os, sys, json, yaml, etc.)
2. **Third-party packages** (pandas, numpy, pydantic, etc.)
3. **Local modules** (relative imports from `src/`)

### Example from `gate.py`:
```python
import csv, yaml, json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
```

### Example from `run_unify.py`:
```python
import yaml
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from .block_and_match import apply_canonical, generate_pairs
from .merge import build_golden, calculate_metrics
```

### Python path setup:
- Makefile sets `PYTHONPATH := src` to enable absolute imports from `src/`
- Tests use relative path insertion: `sys.path.insert(0, os.path.join(...))`
- Modules import from siblings: `from .uid import norm_email` (relative)

## Documentation Style

### Docstrings
- **Function level**: One-line summary (e.g., `"""Normalize email addresses"""`)
- **No parameter/return docs**: Type hints handle parameter documentation
- **Inline comments**: Explanatory comments above logic blocks

### Example from `uid.py`:
```python
def norm_email(email: Optional[str]) -> Optional[str]:
    """Normalize email addresses"""
    if not email or not isinstance(email, str):
        return None

    email = email.strip().lower()
    if "@" not in email:
        return None

    local, _, domain = email.partition("@")

    # Remove everything after + (gmail style)
    local = re.sub(r"\+.*$", "", local)
```

### Test docstrings
- Descriptive one-liner explaining test purpose
- Frequently uses "should" language (e.g., "RED should BLOCK in prod")

### Example from `test_gate_policy.py`:
```python
def test_red_block_in_prod():
    """RED should BLOCK in prod"""
    policy = load_policy()
    assert decide_action("RED", "prod", policy) == "BLOCK"
```

## Common Patterns Observed

### 1. YAML Configuration-driven logic
All major decisions loaded from configs:
- `gate_policy.yaml` - severity→action mappings per environment
- `rbac.yaml` - role permissions and PII masking rules
- `unify_policy.yaml` - data source mappings and thresholds

### 2. Defensive programming
- Functions return `None` for invalid inputs rather than raising exceptions
- Type checking: `if not var or not isinstance(var, str):`
- Safe field access: `.get("key", default_value)`

### 3. Dataframe-centric workflows
- Load CSV → transform columns → validate → save CSV
- Heavy use of Pandas operations: `.apply()`, `.fillna()`, `.nunique()`
- Column name standardization before merging multiple sources

### 4. Audit trail logging
- CSV-based event logging with timestamp tracking
- Human-readable columns: `ts`, `timestamp`, `env`, `source`, `severity`, `action`
- Immutable append-only pattern (writes never modify existing rows)

### 5. Principle: Policy external, logic internal
- Business rules in YAML (easy to update)
- Code implements the evaluation engine only
- Examples: severity policies, RBAC roles, masking templates

## Error Handling Philosophy

- **No exceptions for validation failures** - return `None` or empty result
- **Fail gracefully** - continue processing other records
- **Log to audit trail** - all decisions captured for compliance
- **Type safety** - rely on type hints and type checkers (mypy available)

## Key Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | latest | API framework |
| pydantic | ≥2 | Data validation |
| pandas | latest | Data manipulation |
| numpy | latest | Numerical operations |
| scikit-learn | latest | ML utilities |
| sentence-transformers | latest | Semantic embeddings |
| pytest | latest | Testing |
| pyyaml | latest | Configuration |
| streamlit | latest | UI demos |
| loguru | latest | Structured logging |

