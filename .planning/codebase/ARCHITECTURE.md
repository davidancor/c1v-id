# System Architecture: c1v-identity-mvp

## Overview

c1v-identity-mvp is an AI-native identity resolution system designed to unify customer records from multiple sources through deterministic blocking strategies, weighted similarity scoring, and transitive clustering. The system resolves the core problem that AI agents and RAG applications need real-time entity resolution—unlike batch-oriented CDPs, c1v answers "Is this someone we know?" in a single function call. Built as a Python FastAPI backend with Streamlit UI, the architecture follows a modular, policy-driven approach where all thresholds, weights, and business rules live in YAML configuration files, enabling zero-code customization.

---

## Core Modules

| Module | Responsibility | Key Files | Primary Patterns |
|--------|----------------|-----------|------------------|
| **identity** | Record blocking, pair scoring, clustering & golden record generation | `block_and_match.py`, `merge.py`, `uid.py`, `run_unify.py` | Union-Find algorithm for transitive closure; weighted scoring; survivorship rules |
| **dq_gate** | Data quality validation via contract enforcement with policy-based actions | `gate.py`, `runner.py`, `contract_scaffold.py` | Policy engine; severity-based routing (GREEN/AMBER/RED); audit logging |
| **ask_data** | Natural language to SQL conversion for data exploration | `router.py`, `validator.py`, `bq_client.py`, `constants.py` | Template-based pattern matching; fallback to LLM; simulation mode |
| **serve** | FastAPI REST endpoint exposing identity matching | `api.py` | Minimal baseline scorer; CORS-enabled for local dev |
| **demo** | Streamlit UI for interactive exploration & visualization | `streamlit_app.py`, `components.py` | Multi-page app (Projects, Dashboards, Connectors, Settings) |
| **common** | Cross-module utilities | `mask.py` | PII masking with token patterns; RBAC-aware field masking |
| **gen** | Synthetic data generation for testing | `synth_from_schemas.py` | Faker-based record generation; duplicate injection; quality pairing |
| **id_matcher** | ML training pipeline (optional/experimental) | `features.py`, `train.py` | Feature engineering for ML-based matching (not currently wired) |

---

## Data Flow

### Main Identity Resolution Flow

```
Input Records (CSV/Parquet)
         ↓
[1. Canonicalization]
   → Map source columns to canonical schema (uid.py)
   → Normalize email, phone, address, postal codes
         ↓
[2. Blocking]
   → Generate 4 blocking keys per record (block_and_match.py):
      • email_domain_last4: gmail.com|ndoe
      • phone_last7: 1234567
      • name_fsa: smith|j|m5v
      • email_exact: john@gmail.com
         ↓
[3. Candidate Pair Generation]
   → All records sharing a blocking key → candidate pair
   → Reduces O(n²) full comparison to manageable subset
         ↓
[4. Scoring]
   → Score each pair via weighted signals (block_and_match.py):
      • Email exact match: 0.9
      • Phone exact match: 0.7
      • Name + initial match: 0.5
      • Postal FSA match: 0.2
   → Normalized score ∈ [0, 1]
         ↓
[5. Clustering]
   → Union-Find with path compression (merge.py):
      • If score(A, B) ≥ threshold → union(A, B)
      • Transitive: if A≈B and B≈C → A∝C
   → Final clusters represent matched entities
         ↓
[6. Golden Record Creation]
   → For each cluster, apply survivorship rules (merge.py):
      • Email/Phone: most recent non-null from highest priority source
      • Address: longest non-null value
      • Name/Postal: first non-null by source priority
   → Generate best UID from email/phone/name+address (uid.py)
         ↓
Output: Golden Records DataFrame
   → uid, email, phone, name, postal, source_ids, sources, confidence
   → Audit trail: which records merged, confidence scores
```

### Data Quality Gate Flow

```
Input Records → [Contract Validation] → [Severity Calculation]
         ↓
   [Check against rules]
   • Field completeness
   • Data type validation
   • Pattern matching (email regex, phone length)
   • Referential constraints
         ↓
   [Determine Severity]
   • GREEN: All rules pass
   • AMBER: Non-critical issues
   • RED: Blocking issues
         ↓
   [Environment-based Action]
   • dev: WARN on RED
   • staging: BLOCK on RED
   • prod: BLOCK on RED
         ↓
   [Log Event] → dq_events.csv (append-only audit log)
   → ts, severity, action, rule, field, detail
```

### Ask the Data Flow

```
Natural Language Question
         ↓
[Normalize & Tokenize]
         ↓
[Template Pattern Matching]
   → Try regex patterns from ROUTER_PATTERNS
   • "How many X?" → COUNT query
   • "Average Y?" → AVG query
   • "Top 10 Z?" → ORDER BY LIMIT query
         ↓
   ┌─────────────────┬──────────────────┐
   │ MATCH (70%)     │ NO MATCH (30%)   │
   ↓                 ↓
[Generate SQL]    [LLM Fallback]
   │                 │ (future)
   └─────────────────┘
         ↓
[Execute on BigQuery / Simulation]
   → In simulation mode: fake results with same schema
         ↓
Results with metadata
   • view, columns, sql, result_type
```

---

## Key Patterns

### 1. Policy-Driven Configuration

**Problem:** Business rules (thresholds, weights, survivorship) embedded in code = inflexible.

**Solution:** All policies in YAML configuration files:
- `configs/unify_policy.yaml` - Matching thresholds, blocking rules, weights, source priority
- `configs/gate_policy.yaml` - Data quality rules per environment
- `configs/rbac.yaml` - Role-based access control for data fields
- `configs/contracts/*.yaml` - Data contract definitions per source

**Pattern:**
```python
# In run_unify.py / gate.py
policy = yaml.safe_load(Path("configs/unify_policy.yaml").read_text())
thresholds = policy["thresholds"]  # {"auto_merge": 0.9, "review": 0.7}
weights = policy["scoring"]["weights"]  # {"email_exact": 0.9, ...}
source_order = policy["survivorship"]["source_priority"]  # ["crm", "sales", ...]
```

**Benefits:**
- Zero code changes for threshold tuning
- Testable: different policies for dev/staging/prod
- Auditable: changes tracked in git alongside data

### 2. Union-Find for Transitive Closure

**Problem:** Matching is transitive (if A≈B and B≈C, then A∝C). Simple pair-wise matching misses transitive relationships.

**Solution:** Union-Find data structure (merge.py):
```python
parent = {i: i for i in records.index}

def find(x):
    if parent[x] != x:
        parent[x] = find(parent[x])  # Path compression
    return parent[x]

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
```

**Benefits:**
- O(α(n)) time complexity (nearly constant)
- Handles transitive relationships automatically
- Production-grade algorithm used in competitive merging systems

### 3. Data Normalization by Source Priority

**Problem:** Same entity in different sources has different formatting (email variations, phone formats, name capitalization).

**Solution:** Canonical schema + normalization functions:
```python
# uid.py normalization functions
norm_email("john.doe+tag@gmail.com")  → "johndoe@gmail.com"  # Remove dots, +tag
norm_phone("(555) 123-4567")  → "5551234567"  # Digits only
fsa("M5V 3A8")  → "M5V"  # Forward sortation area
```

**Benefits:**
- Consistent comparison across sources
- Handles common formatting variations
- Email domain special cases (Gmail dot notation)

### 4. Survivorship Rules for Golden Records

**Problem:** Multiple source values for same field → which one is "true"?

**Solution:** Ranked survivorship rules per field (merge.py):
```python
Email/Phone:   Most recent non-null from highest priority source
Address:       Longest non-null value (more likely complete)
Name:          First non-null by source priority
Postal/City:   First non-null by source priority
```

**Benefit:** Deterministic, auditable golden record generation

### 5. Blocking Strategies to Reduce Comparisons

**Problem:** Full O(n²) comparison is expensive; 10K records = 50M comparisons.

**Solution:** 4 blocking strategies (block_and_match.py) that partition records:
| Strategy | Key Generation | Reduces to ~% |
|----------|----------------|---------------|
| `email_domain_last4` | gmail.com\|ndoe | ~2% |
| `phone_last7` | 1234567 | ~5% |
| `name_fsa` | smith\|j\|m5v | ~10% |
| `email_exact` | john@gmail.com | ~0.1% |

**Benefit:** In practice, only O(n) pairs within blocks need scoring

### 6. Contract-Based Data Quality

**Problem:** Data quality rules buried in validation logic; hard to audit/change.

**Solution:** Data contracts scaffold (dq_gate/contract_scaffold.py):
```yaml
# contracts/leads.yaml (auto-generated from CSV schema)
fields:
  email:
    type: string
    required: true
    pattern: "^[^@]+@[^@]+$"
    pii: true
  phone:
    type: string
    required: false
    pattern: "^[0-9]{10}$"
    pii: true
```

**Benefits:**
- PII detection automatic
- Pattern validation declarative
- Extensible to referential constraints

### 7. Audit Trail Logging

**Problem:** Need to explain which records merged and why (customer support, debugging).

**Solution:** Append-only audit logs in CSV format (gate.py):
```
ts,timestamp,env,source,severity,action,rule,field,detail
1725000000,2024-09-01T00:00:00,prod,sales,RED,BLOCK,email_invalid,email,"Invalid regex"
```

**Benefit:**
- Immutable audit trail
- Queryable in Excel/pandas
- Debuggable: trace any decision back to policy + data

### 8. Simulation Mode for NL→SQL

**Problem:** Ask the Data (NL→SQL) needs BigQuery access, but queries are expensive in dev.

**Solution:** Simulation mode (ask_data/router.py):
- Template matches → immediate fake result with same schema
- No LLM token cost
- 70% question coverage via templates

**Benefit:** Fast development iteration without cloud costs

---

## Architecture Layers

### Layer 1: Data Input & Normalization
- **Input:** CSV/Parquet from multiple sources
- **Processing:** uid.py (normalize email, phone, address, postal)
- **Output:** Canonical DataFrame with consistent schemas

### Layer 2: Identity Resolution
- **Input:** Normalized records
- **Processing:**
  - block_and_match.py (blocking + scoring)
  - merge.py (union-find clustering)
- **Output:** Matched pairs, clusters, golden records

### Layer 3: Data Quality Validation
- **Input:** Records (before or after identity resolution)
- **Processing:** gate.py, runner.py (contract validation)
- **Output:** Severity (GREEN/AMBER/RED), audit events

### Layer 4: API & UI
- **API Layer:** serve/api.py (FastAPI `/match` endpoint)
- **UI Layer:** demo/streamlit_app.py (multi-page Streamlit app)
- **Integration:** Both read from identity core modules

### Layer 5: Auxiliary Services
- **ask_data:** NL→SQL for data exploration
- **common/mask.py:** PII masking for safe output
- **id_matcher:** ML training pipeline (future)

---

## Key Abstractions

### MatchResult
```python
{
    "source_id_1": <id from source 1>,
    "source_id_2": <id from source 2>,
    "score": 0.85,
    "decision": "needs_review",  # auto_merge | needs_review | no_match
    "reasons": ["email_exact", "phone_last7"]  # which signals fired
}
```

### GoldenRecord
```python
{
    "uid": "sha256_hash",
    "email": "john@gmail.com",
    "phone": "5551234567",
    "first": "John",
    "last": "Doe",
    "postal": "12345",
    "source_ids": [("crm", "123"), ("sales", "456")],
    "sources": ["crm", "sales"],
    "source_count": 2,
    "confidence": 0.92
}
```

### DataQualityEvent
```python
{
    "ts": 1725000000,
    "env": "prod",
    "source": "sales",
    "severity": "RED",
    "action": "BLOCK",
    "issues": [
        {"rule": "email_invalid", "field": "email", "detail": "..."},
        {"rule": "phone_too_short", "field": "phone", "detail": "..."}
    ]
}
```

---

## Dependency Map

```
serve/api.py
  ├── depends on: models.py
  └── depends on: identity.block_and_match (for future ML scorer)

demo/streamlit_app.py
  ├── depends on: identity.block_and_match, merge
  ├── depends on: dq_gate.runner, gate
  ├── depends on: ask_data.router, validator
  ├── depends on: gen.synth_from_schemas
  └── depends on: common.mask

identity/run_unify.py (orchestrator)
  ├── depends on: identity.block_and_match
  ├── depends on: identity.merge
  ├── depends on: identity.uid
  └── depends on: configs/unify_policy.yaml

dq_gate/runner.py
  ├── depends on: dq_gate.gate
  ├── depends on: configs/gate_policy.yaml
  └── depends on: configs/contracts/*.yaml

ask_data/router.py
  ├── depends on: ask_data.validator
  ├── depends on: ask_data.constants
  └── NO dependency on identity (independent NL→SQL)

Tests
  └── depend on: all modules via mocking/fixtures
```

---

## Performance Considerations

### Time Complexity
- **Blocking:** O(n) → O(k²) where k = avg records per block (~1-10%)
- **Scoring:** O(k²) within each block
- **Clustering:** O(n × α(n)) ≈ O(n) via union-find
- **Overall:** O(n) to O(n log n) depending on data distribution

### Space Complexity
- **Blocking keys:** O(n)
- **Parent/rank arrays:** O(n)
- **Output golden records:** O(m) where m = unique entities

### Optimization Levers (in configs)
- Blocking strategies (fewer strategies = faster, less recall)
- Thresholds (higher threshold = fewer merges, lower recall)
- Source priority order (used in survivorship, doesn't affect speed)

---

## Integration Points

### External Systems
- **BigQuery:** ask_data/bq_client.py (optional, for real NL→SQL)
- **Slack:** dq_gate/alerting/slack.py (optional, notifications)
- **Jira:** dq_gate/ticketing/jira.py (optional, auto-create issues)

### Future Integration Paths
1. **LangChain Tool:** Wrap identity resolver as LangChain tool
2. **MCP Server:** Expose as ModelContextProtocol server
3. **PostgreSQL:** Add persistent backend (currently file-based)
4. **ML Model:** Wire id_matcher module to serve/api.py scorer

---

## Configuration Hierarchy

```
configs/
├── unify_policy.yaml          # Main: blocking, weights, thresholds, survivorship
├── gate_policy.yaml           # DQ: severity actions per environment
├── rbac.yaml                  # Access control: which roles see which fields
├── alert_routes.yaml          # Alerting: where to send which events
└── contracts/
    ├── leads.yaml             # Data contract: leads source schema + rules
    ├── sales.yaml             # Data contract: sales source schema + rules
    └── financial.yaml         # Data contract: financial source schema + rules
```

Each YAML is independently loadable; orchestrators (run_unify.py, runner.py) inject paths.

---

## Error Handling

### At Each Layer

**Input/Normalization:**
- Invalid email format → logs warning, returns None
- Phone too short → skipped (can't block/score without phone)
- Missing required field → default survivorship rule applies

**Identity Resolution:**
- Duplicate record IDs → logs warning, uses first occurrence
- Circular reference (shouldn't happen with union-find) → assertions catch it

**Data Quality:**
- Contract not found → defaults to permissive (all PASS)
- Policy not found → defaults to WARN
- Event log write failure → raises exception (audit trail critical)

**API:**
- Invalid JSON → 400 Bad Request
- Unhandled exception → 500 Internal Server Error

---

## Testing Strategy

Current test coverage:
- `tests/identity/test_unify_min.py` - Minimal e2e identity resolution
- `tests/identity/test_uid.py` - Normalization edge cases
- `tests/identity/test_mask.py` - PII masking
- `tests/dq_gate/test_gate_policy.py` - Policy engine
- `tests/dq_gate/test_runner_contracts.py` - Contract validation
- `tests/gen/test_synth_happy_path.py` - Synthetic data generation
- `tests/gen/test_pairs_quality.py` - Training pair quality

Tests follow pattern: **Arrange → Act → Assert** with fixtures for test data.

---

## Known Limitations & Future Work

| Item | Current | Future |
|------|---------|--------|
| **Matching Algorithm** | Deterministic rule-based | ML-based (id_matcher wired) |
| **Persistence** | File-based CSV/Parquet | PostgreSQL backend |
| **Scale** | Single machine (10K-100K records) | Distributed (Spark, DuckDB) |
| **API Coverage** | Baseline scorer naive | Full scoring wired in |
| **Authentication** | None | Clerk / NextAuth |
| **Multi-tenancy** | Single workspace | Team-based with RBAC |
| **UI Deployment** | Local Streamlit dev | Cloud (Streamlit Cloud / Vercel) |

