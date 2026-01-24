# Testing Approach

## Framework

- **Testing Framework**: `pytest` (Python standard)
- **Test Discovery**: Automatic discovery of `test_*.py` files in `tests/` directory
- **Code Coverage**: `pytest-cov` available (not actively enforced in CI)
- **Linting**: `ruff` for code quality, `mypy` for type checking

## Test Organization

### Directory Structure
```
tests/
├── __init__.py           # Package marker
├── identity/             # Identity resolution tests
│   ├── __init__.py
│   ├── test_uid.py       # UID generation (email, phone, name+address)
│   ├── test_mask.py      # PII masking by role
│   └── test_unify_min.py # Identity unification workflow
├── dq_gate/              # Data quality gate tests
│   ├── __init__.py
│   ├── test_gate_policy.py      # Severity→action decision logic
│   └── test_runner_contracts.py # Contract-based validation
└── gen/                  # Synthetic data generation tests
    ├── test_synth_happy_path.py # Generator happy path
    └── test_pairs_quality.py    # Matching pairs quality
```

### Test Organization by Module

| Directory | What It Tests | Key Classes | Coverage |
|-----------|---------------|-------------|----------|
| `tests/identity/` | UID normalization, PII masking, record merging | `norm_email()`, `uid_phone()`, `apply_masking()`, `best_uid()` | ✅ High - core identity logic |
| `tests/dq_gate/` | Policy-based validation, data contracts, consent checking | `decide_action()`, `check_schema()`, `check_consent()`, `check_quality()` | ✅ High - gate decisions |
| `tests/gen/` | Synthetic data generation, pair building, validation | `SyntheticDataGenerator`, `build_pairs()`, `validate_data()` | ✅ High - generation pipeline |

## Test Types

### Unit Tests: Identity Normalization
**File**: `tests/identity/test_uid.py`

Tests individual normalization functions with various inputs:
- **Email normalization**: Gmail plus addressing, dot removal, case handling
- **Phone normalization**: Format stripping, country code handling, minimum length
- **Postal code extraction**: FSA (Forward Sortation Area) extraction
- **UID determinism**: Same input always produces same UID
- **UID priority**: Email > phone > name+address
- **Invalid inputs**: None, empty strings, malformed data

```bash
# Run identity tests
make test-identity
pytest tests/identity/ -q
```

### Unit Tests: PII Masking
**File**: `tests/identity/test_mask.py`

Tests masking functions with different roles:
- **Email masking**: Pattern-based redaction (e.g., `x***@domain.com`)
- **Phone masking**: Last 4 digits shown (e.g., `***-***-4567`)
- **Address masking**: City and state only
- **Name masking**: First initial only (e.g., `J***`)
- **SSN masking**: Last 4 digits with XXX prefix
- **Role-based access**: Admin sees full data, viewer sees masked data

### Unit Tests: Policy-Based Decisions
**File**: `tests/dq_gate/test_gate_policy.py`

Tests environment-specific gate policy logic:
- **RED severity**: BLOCK in prod, WARN in prod_week1
- **AMBER severity**: BLOCK in staging, WARN in prod
- **GREEN severity**: PASS everywhere
- **Policy loading**: Configuration properly loaded from YAML

### Integration Tests: Data Quality Validation
**File**: `tests/dq_gate/test_runner_contracts.py`

Tests contract-based validation with real data:
- **Missing consent**: PII fields without consent_scope trigger RED
- **Schema validation**: Required fields present, type compliance
- **Null percentage checks**: AMBER when null% exceeds threshold
- **No issues**: GREEN when all checks pass
- **Uses temporary files** (`tmp_path` fixture): Clean isolated test environment

### Integration Tests: Synthetic Data Generation
**File**: `tests/gen/test_synth_happy_path.py`

Tests end-to-end data generation pipeline:
- **Generator initialization**: Seed, locale, PII mode settings
- **Data generation**: Leads, sales, financial records with correct columns
- **Uniqueness**: All IDs are unique per dataset
- **Pair building**: Train/validation/test splits with class balance
- **Validation**: Data quality checks and summary statistics
- **Noise injection**: Case variations, whitespace changes, typos
- **Locale-specific**: US vs CA phone/postal formats
- **PII handling**: Plain or hashed PII modes

### Test Fixtures & Setup

**Class-based test organization** (in `test_synth_happy_path.py`):
```python
class TestSyntheticDataGenerator:
    def setup_method(self):
        """Initialize generator and temp directory"""
        self.temp_dir = tempfile.mkdtemp()
        self.generator = SyntheticDataGenerator(seed=42, locale="en_US", pii_mode="plain")

    def teardown_method(self):
        """Clean up temp files"""
        shutil.rmtree(self.temp_dir)
```

**Pytest fixtures** (temporary files):
```python
def test_missing_consent_is_red(tmp_path):
    # tmp_path is pytest's built-in temp directory fixture
    contract = tmp_path / "contract.yaml"
    contract.write_text(yaml.dump({...}))
```

## Running Tests

### All Tests
```bash
# Run entire test suite
make test
pytest tests/ -q

# With verbose output
pytest tests/ -v

# With coverage report
pytest tests/ --cov=src --cov-report=html
```

### Specific Test Suites
```bash
# Only data quality gate tests
make test-dq
pytest tests/dq_gate/ -q

# Only identity tests
make test-identity
pytest tests/identity/ -q

# Only synthetic generation tests
pytest tests/gen/ -q
```

### Individual Tests
```bash
# Single test file
pytest tests/identity/test_uid.py -v

# Single test function
pytest tests/identity/test_uid.py::test_norm_email_gmail_plus -v

# Tests matching pattern
pytest tests/ -k "email" -v
```

## Coverage Areas

### Well Tested (High Coverage)

✅ **Identity Resolution** (`src/identity/uid.py`)
- All normalization functions (email, phone, postal)
- UID generation and determinism
- Priority-based UID selection
- Edge cases (None, empty strings, invalid formats)

✅ **Data Quality Gate** (`src/dq_gate/gate.py`)
- Policy loading and caching
- Environment-specific action decisions
- Event logging and audit trail
- Severity mapping (RED/AMBER/GREEN)

✅ **Contract-based Validation** (`src/dq_gate/runner.py`)
- Schema compliance checks
- Required field validation
- Null percentage rules
- PII consent verification
- Type inference

✅ **PII Masking** (`src/common/mask.py`)
- All masking functions (email, phone, address, name, SSN)
- Role-based access control
- Pattern-based redaction
- Dataframe masking operations

✅ **Synthetic Data Generation** (`src/gen/synth_from_schemas.py`)
- Lead/sales/financial record generation
- Pair building with balanced classes
- Noise injection (case, whitespace, typos)
- Locale-specific generation (US, CA)
- PII hashing mode
- Validation and statistics

### Partially Tested

⚠️ **Record Merging** (`src/identity/merge.py`)
- Basic merge logic tested via `test_unify_min.py`
- Golden record generation covered
- Metrics calculation included

⚠️ **Blocking & Matching** (`src/identity/block_and_match.py`)
- Covered indirectly in integration tests
- Pair generation tested
- Scoring logic partially validated

### Not Currently Tested (Low Coverage)

❌ **Streamlit UI** (`src/demo/streamlit_app.py`)
- No automated tests; UI testing typically manual
- Requires browser automation or Streamlit test runner

❌ **FastAPI Server** (`src/serve/`)
- No endpoint tests in current test suite
- Would require pytest-asyncio or httpx client tests

❌ **Alerting Integration** (`src/dq_gate/alerting/slack.py`)
- No mock tests for Slack webhooks
- Would require mock API responses

❌ **Ticketing Integration** (`src/dq_gate/ticketing/jira.py`)
- No mock tests for Jira API
- Would require mocked HTTP client

❌ **Ask Data NLP** (`src/ask_data/`)
- No current tests; depends on external ML models

❌ **ID Matching** (`src/id_matcher/`)
- Fuzzy matching logic not directly tested
- Tested indirectly through identity resolution

## Test Execution Environment

### Python Version
- Python 3.10+ required by codebase
- Type hints use modern syntax (`Optional[]`, `Dict[]`, etc.)

### PYTHONPATH Setup
Makefile sets:
```bash
export PYTHONPATH := src
```

This allows tests to import from `src/`:
```python
from identity.uid import norm_email  # Works because PYTHONPATH=src
```

### Test Dependencies (from requirements.txt)
```
pytest          # Test runner
pytest-cov      # Coverage reporting
mypy            # Type checking
ruff            # Linting
```

## Test Quality Metrics

### Current State
- **Total test files**: 6 test modules
- **Total test functions**: 40+ test functions
- **Coverage focus**: Identity, DQ gate, synthetic generation
- **Test style**: Descriptive docstrings on each test

### Test Characteristics
- ✅ All tests are deterministic (use fixed seeds: `seed=42`)
- ✅ Tests are isolated (no shared state between tests)
- ✅ Tests use `tmp_path` fixture for file isolation
- ✅ Temporary resources cleaned up (setup/teardown)
- ✅ Mock external systems (YAML config, CSV I/O)
- ❌ No performance benchmarks
- ❌ No load/stress testing
- ❌ No end-to-end cross-module tests

## Recommended Test Additions

### Priority 1 (High Impact)
1. **FastAPI endpoint tests** - Mock `POST /match` endpoint with `MatchRequest`
2. **End-to-end workflow tests** - Run full `unify` pipeline with synthetic data
3. **Performance regression tests** - Benchmark critical path (matching speed)

### Priority 2 (Medium Impact)
4. **Alerting tests** - Mock Slack/Jira webhooks, test routing logic
5. **Error handling tests** - Test graceful degradation on malformed data
6. **Configuration validation tests** - Ensure all required config keys present

### Priority 3 (Nice to Have)
7. **UI component tests** - Streamlit component isolation testing
8. **Database integration tests** - If adding persistence layer
9. **Parallel execution tests** - Multi-source processing correctness

## CI/CD Integration

Currently no automated CI/CD, but ready for GitHub Actions:

```yaml
# Suggested .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install -r requirements.txt
      - run: make test
      - run: pytest tests/ --cov=src --cov-report=xml
      - uses: codecov/codecov-action@v3
```

