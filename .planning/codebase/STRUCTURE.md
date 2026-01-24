# Directory Structure: c1v-identity-mvp

## Project Layout

```
c1v-identity/
│
├── src/                                 # Main Python source code
│   ├── __init__.py
│   ├── models.py                        # Pydantic data models (MatchRequest, MatchResponse)
│   │
│   ├── identity/                        # CORE: Identity resolution engine
│   │   ├── __init__.py
│   │   ├── uid.py                       # Email/phone/address normalization & UID generation
│   │   ├── block_and_match.py           # Blocking strategies & weighted pair scoring
│   │   ├── merge.py                     # Union-Find clustering & golden record creation
│   │   └── run_unify.py                 # Orchestrator: loads policy, runs full pipeline
│   │
│   ├── dq_gate/                         # Data quality validation & gating
│   │   ├── __init__.py
│   │   ├── gate.py                      # Policy engine: severity calculation, action routing
│   │   ├── runner.py                    # Contract-based validation executor
│   │   ├── contract_scaffold.py         # Auto-generate contracts from CSV schema
│   │   ├── alerting/
│   │   │   ├── __init__.py
│   │   │   └── slack.py                 # Slack notifications (optional integration)
│   │   └── ticketing/
│   │       ├── __init__.py
│   │       └── jira.py                  # Jira auto-ticketing (optional integration)
│   │
│   ├── ask_data/                        # Natural language → SQL conversion
│   │   ├── __init__.py
│   │   ├── router.py                    # NL question routing to SQL templates or LLM
│   │   ├── validator.py                 # SQL validation rules
│   │   ├── constants.py                 # Router patterns, default templates
│   │   └── bq_client.py                 # BigQuery client (optional, for real SQL execution)
│   │
│   ├── serve/                           # FastAPI REST API
│   │   ├── __init__.py
│   │   └── api.py                       # FastAPI app with /healthz and /match endpoints
│   │
│   ├── demo/                            # Streamlit interactive UI
│   │   ├── __init__.py
│   │   ├── streamlit_app.py             # Multi-page Streamlit app (main UI, 940+ LOC)
│   │   ├── components.py                # Reusable Streamlit components
│   │   └── openai_integration.py        # OpenAI API integration (optional)
│   │
│   ├── common/                          # Cross-module utilities
│   │   ├── __init__.py
│   │   └── mask.py                      # PII masking with token patterns & RBAC
│   │
│   ├── gen/                             # Synthetic data generation
│   │   └── synth_from_schemas.py        # Faker-based record generation with duplicates
│   │
│   └── id_matcher/                      # ML-based matching (experimental/future)
│       ├── features.py                  # Feature engineering
│       └── train.py                     # Model training pipeline
│
├── tests/                               # Test suite
│   ├── __init__.py
│   ├── identity/
│   │   ├── __init__.py
│   │   ├── test_unify_min.py            # E2E identity resolution test
│   │   ├── test_uid.py                  # Email/phone/address normalization tests
│   │   └── test_mask.py                 # PII masking tests
│   ├── dq_gate/
│   │   ├── __init__.py
│   │   ├── test_gate_policy.py          # Policy engine tests
│   │   └── test_runner_contracts.py     # Contract validation tests
│   └── gen/
│       ├── test_synth_happy_path.py     # Synthetic data generation tests
│       └── test_pairs_quality.py        # Training pair quality tests
│
├── configs/                             # YAML policy & configuration files
│   ├── unify_policy.yaml                # Identity resolution config: sources, weights, thresholds
│   ├── gate_policy.yaml                 # Data quality config: severity actions per env
│   ├── rbac.yaml                        # Role-based access control: field masking rules
│   ├── alert_routes.yaml                # Alerting: which events go where
│   ├── contracts/                       # Data contracts (auto-generated & manual)
│   │   ├── leads.yaml                   # Leads source schema & validation rules
│   │   ├── sales.yaml                   # Sales source schema & validation rules
│   │   └── financial.yaml               # Financial source schema & validation rules
│   └── schemas/
│       └── generic@1.0.0.json           # JSON Schema reference (optional)
│
├── data/                                # Sample & test data
│   ├── synth/                           # Synthetic data generated for demos
│   │   ├── leads.csv                    # Synthetic leads (with duplicates)
│   │   ├── sales.csv                    # Synthetic sales records
│   │   └── financial.csv                # Synthetic financial records
│   └── raw/                             # Raw input data (if using real data)
│
├── reports/                             # Output reports & audit logs
│   ├── golden_contacts.csv              # Main output: deduplicated golden records
│   ├── unify_events.csv                 # Match decisions & confidence scores
│   └── dq_events.csv                    # Data quality audit trail (append-only)
│
├── .streamlit/                          # Streamlit configuration
│   └── config.toml                      # Streamlit theme, layout, runtime settings
│
├── assets/                              # Static assets (logos, images)
│   └── [theme-related images]
│
├── .planning/                           # GSD/CLEO planning (auto-created)
│   └── codebase/
│       ├── ARCHITECTURE.md              # System architecture (THIS DOC)
│       └── STRUCTURE.md                 # Directory structure (THIS DOC)
│
├── .cleo/                               # CLEO task tracking
│   └── TASKS.json                       # Task definitions with validation state
│
├── .claude/                             # Claude configuration
│   └── settings.local.json              # Project-specific Claude settings
│
├── .github/                             # GitHub Actions & workflows
│   └── workflows/
│       ├── ci.yml                       # CI/CD pipeline (if configured)
│       └── [other workflows]
│
├── Makefile                             # Development convenience commands
├── requirements.txt                     # Python dependencies (pip)
├── pyproject.toml                       # Package metadata (if packaged)
├── setup.py                             # Package setup (if packaged)
├── pytest.ini                           # Pytest configuration
├── .gitignore                           # Git ignore rules
├── .env                                 # Environment variables (secret, not in repo)
│
├── README.md                            # [Future] Project README
├── CURRENT-STATUS.md                    # Executive summary & roadmap
├── CHANGELOG.md                         # Version history & features
│
├── ask-the-data.md                      # Feature docs: NL→SQL
├── back-end-guide.md                    # Developer guide (FastAPI, setup)
├── testing.md                           # Testing documentation & strategies
├── project-master-guideline.md          # Project guidelines & conventions
│
└── .venv/                               # Python virtual environment (not tracked)
    └── [poetry/pip dependencies]
```

---

## Key Directories

| Directory | Purpose | Criticality | Notable Files |
|-----------|---------|-------------|---------------|
| **src/identity** | Core entity resolution logic | CRITICAL | `block_and_match.py`, `merge.py`, `uid.py` |
| **src/dq_gate** | Data quality enforcement | HIGH | `gate.py`, `runner.py` |
| **src/serve** | REST API exposure | MEDIUM | `api.py` (naive baseline scorer) |
| **src/demo** | Interactive Streamlit UI | MEDIUM | `streamlit_app.py` (940+ LOC) |
| **src/ask_data** | NL→SQL conversion | MEDIUM | `router.py`, `constants.py` |
| **configs** | Policy & business rules | CRITICAL | `unify_policy.yaml`, `gate_policy.yaml` |
| **tests** | Test suite | HIGH | Multiple test files per module |
| **data/synth** | Synthetic test data | MEDIUM | Pre-generated CSV files |
| **reports** | Output & audit logs | MEDIUM | Golden records, events, decisions |
| **.planning/codebase** | Architecture documentation | LOW | You are here |

---

## Important Files

| File | Purpose | Type | Key Content |
|------|---------|------|-------------|
| **src/identity/uid.py** | Normalization & UID generation | Module | 126 LOC • Email normalization • Phone normalization • Address normalization • FSA extraction • UID generation (SHA256) |
| **src/identity/block_and_match.py** | Blocking & pair scoring | Module | 150+ LOC • 4 blocking strategies • Weighted similarity scoring • Pair generation with thresholds |
| **src/identity/merge.py** | Clustering & golden records | Module | 120+ LOC • Union-Find algorithm • Transitive closure • Survivorship rules • Golden record assembly |
| **src/identity/run_unify.py** | Main orchestrator | Module | ~100 LOC • Policy loading • Full pipeline execution • Report generation |
| **src/dq_gate/gate.py** | Policy engine & audit | Module | 80+ LOC • Severity calculation • Action routing • Event logging |
| **src/dq_gate/runner.py** | Contract validator | Module | ~100 LOC • Schema validation • Pattern matching • Contract enforcement |
| **src/serve/api.py** | REST API | Module | 61 LOC • FastAPI app • `/healthz` liveness • `/match` endpoint • CORS config |
| **src/demo/streamlit_app.py** | Streamlit UI | Module | 940+ LOC • Multi-page app • Project management • Data exploration • Dark theme |
| **src/ask_data/router.py** | NL→SQL routing | Module | 150+ LOC • Template matching • Question normalization • SQL generation |
| **configs/unify_policy.yaml** | Identity policy | Config | Sources, blocking rules, weights, thresholds, survivorship, source priority |
| **configs/gate_policy.yaml** | DQ policy | Config | Environment-based actions (dev/staging/prod), severity mappings |
| **configs/rbac.yaml** | Access control | Config | Role-based field masking rules |
| **tests/identity/test_unify_min.py** | E2E test | Test | Minimal identity resolution workflow test |
| **requirements.txt** | Dependencies | Config | pandas, pyyaml, rapidfuzz, fastapi, streamlit, etc. |
| **Makefile** | Dev commands | Config | `make run-ui`, `make run-api`, `make test` |

---

## File Organization Principles

### 1. Module-Based Organization
- Each major feature gets a directory: `identity/`, `dq_gate/`, `ask_data/`, `serve/`, `demo/`
- Each directory has `__init__.py` (imports key functions for external use)
- Files within directory are focused (not god objects)

### 2. Config-Driven Design
- YAML configs live in `configs/` at project root
- Code imports & uses configs, doesn't embed rules
- Enables zero-code policy changes (A/B testing, tuning)

### 3. Test Mirroring
- `tests/` mirrors `src/` structure
- `tests/identity/` tests all modules in `src/identity/`
- Named as `test_*.py` (pytest auto-discovery)

### 4. Data Separation
- `data/synth/` = generated test data (should be reproducible)
- `data/raw/` = real customer data (not in repo)
- `reports/` = output artifacts (CSV reports, audit logs)

### 5. Clear Boundaries
- **Identity core** (src/identity/) is independent (no FastAPI, no Streamlit)
- **API** (src/serve/) imports identity core, adds HTTP wrapper
- **UI** (src/demo/) imports identity core & DQ gate, adds Streamlit wrapper
- **Ask Data** is independent (can be tested separately)

---

## Data Flow Through Directories

```
inputs: data/synth/*.csv
  ↓
pipeline: src/identity/run_unify.py reads from configs/unify_policy.yaml
  ├── calls: src/identity/uid.py (normalize)
  ├── calls: src/identity/block_and_match.py (block & score)
  └── calls: src/identity/merge.py (cluster & golden)
  ↓
output: reports/golden_contacts.csv
  ↓
consumption:
  ├── src/serve/api.py → exposes via FastAPI
  ├── src/demo/streamlit_app.py → displays in UI
  └── tests/identity/test_*.py → validates correctness
```

---

## Configuration Inheritance

```
Global defaults (code hardcoded)
  ↓
configs/unify_policy.yaml (identity rules)
configs/gate_policy.yaml (DQ rules)
configs/rbac.yaml (access control)
  ↓
Environment variables (override, e.g., PYTHONPATH)
  ↓
Runtime arguments (CLI, API params)
```

**Example:** Threshold can be tuned via:
1. Default: threshold in code (0.7)
2. Config: `configs/unify_policy.yaml` thresholds section
3. CLI arg: `python run_unify.py --threshold 0.8`

---

## Build & Deployment Artifacts

```
Development:
  .venv/                  # Virtual env (local only)
  src/                    # Source code

Testing:
  tests/                  # Test code
  reports/                # Test reports & coverage
  pytest.ini              # Pytest config

Deployment:
  src/                    # Package source
  configs/                # Shipped configs
  requirements.txt        # Pinned dependencies
  Dockerfile              # (if containerized)
```

---

## Git Tracking

**Tracked:**
- `src/` - All source code
- `tests/` - All test code
- `configs/` - Policy YAML files (business rules)
- `README.md`, `CHANGELOG.md` - Documentation
- `Makefile`, `requirements.txt` - Build config

**Ignored (.gitignore):**
- `.venv/` - Virtual environment
- `data/raw/` - Real customer data (PII sensitive)
- `reports/` - Generated outputs (regenerable)
- `*.pyc`, `__pycache__/` - Python artifacts
- `.env` - Secrets & local settings
- `.DS_Store`, `.vscode/` - IDE artifacts

**Sensitive (should use secrets):**
- BigQuery credentials
- Slack webhook URL (in alert_routes.yaml)
- Jira API key (in dq_gate/ticketing/)
- OpenAI API key (in demo/openai_integration.py)

---

## Module Dependency Graph

```
src/models.py (leaf - no deps on other src modules)
  ↑
  ├── src/identity/uid.py (leaf)
  ├── src/identity/block_and_match.py
  │   └── imports uid.py
  ├── src/identity/merge.py
  │   └── imports uid.py
  ├── src/identity/run_unify.py (orchestrator)
  │   ├── imports block_and_match.py
  │   ├── imports merge.py
  │   └── imports uid.py
  ├── src/dq_gate/gate.py (leaf - policy only)
  ├── src/dq_gate/runner.py
  │   └── imports gate.py
  ├── src/ask_data/router.py (leaf - no deps)
  ├── src/ask_data/validator.py
  │   └── imports router.py
  ├── src/common/mask.py (leaf)
  ├── src/serve/api.py
  │   ├── imports models.py
  │   └── (future: imports identity scorer)
  ├── src/demo/streamlit_app.py
  │   ├── imports block_and_match.py
  │   ├── imports merge.py
  │   ├── imports runner.py
  │   ├── imports router.py
  │   └── imports mask.py
  ├── src/gen/synth_from_schemas.py (leaf)
  └── src/id_matcher/{features,train}.py (leaf - future)
```

**Key insight:** Core modules (`identity/`, `dq_gate/`) have minimal dependencies on each other. This allows:
- Testing each module independently
- Extracting modules into separate packages
- Using modules in different contexts (API, UI, CLI)

---

## Configuration Files Reference

| File | Format | Purpose | Example Content |
|------|--------|---------|-----------------|
| `configs/unify_policy.yaml` | YAML | Identity config | sources, blocking_rules, weights, thresholds |
| `configs/gate_policy.yaml` | YAML | DQ config | environment policies (dev/staging/prod) |
| `configs/rbac.yaml` | YAML | Access control | role-to-fields mapping |
| `configs/alert_routes.yaml` | YAML | Alert routing | event type → Slack/email destination |
| `configs/contracts/*.yaml` | YAML | Data contracts | field types, patterns, PII flags |
| `.streamlit/config.toml` | TOML | Streamlit settings | theme, layout, runtime config |
| `requirements.txt` | TXT | Python deps | pandas==2.0.3, pyyaml>=6.0, etc. |
| `pytest.ini` | INI | Pytest config | test paths, markers, coverage |
| `Makefile` | Makefile | Dev commands | targets for dev, test, deploy |

---

## Scaling Considerations

### Current Limitations
- **Single machine:** All processing in memory (CSV → DataFrame)
- **File-based:** No persistence (outputs to CSV)
- **Blocking:** 4 fixed strategies (tuning not dynamic)

### Scaling Opportunities
1. **Distributed Processing:** Spark job that partitions by blocking key
2. **Persistent Storage:** PostgreSQL backend instead of CSV
3. **Caching:** Redis for normalized records, block indices
4. **Model Serving:** ML scorer as separate service (id_matcher → TensorFlow Serving)
5. **Async API:** Queue-based architecture for large datasets

---

## Quick Navigation

| Task | Where to Look |
|------|---------------|
| Add a new blocking strategy | `src/identity/block_and_match.py` line 6-42 |
| Change matching thresholds | `configs/unify_policy.yaml` |
| Add data quality rule | `configs/contracts/[source].yaml` |
| Extend Streamlit UI | `src/demo/streamlit_app.py` |
| Add REST endpoint | `src/serve/api.py` |
| Write new test | `tests/[module]/test_*.py` |
| Add natural language template | `src/ask_data/constants.py` |
| Change survivorship logic | `src/identity/merge.py` survivorship() |
| Add field masking rule | `configs/rbac.yaml` + `src/common/mask.py` |

