# External Integrations

## APIs & Services

| Service | Purpose | Config Location | Status | Auth Method |
|---------|---------|-----------------|--------|------------|
| OpenAI API (GPT-4) | Convert natural language queries to SQL | `src/demo/openai_integration.py` | Active | API Key (env var) |
| Google BigQuery | Query execution, data analysis, dry-run | `src/ask_data/bq_client.py` | Optional | Service Account |
| Slack Webhooks | Data quality alerts | `src/dq_gate/alerting/slack.py` | Stub (MVP) | Webhook URL (env var) |
| JIRA API | Create tickets for data quality issues | `src/dq_gate/ticketing/jira.py` | Stub (MVP) | API Token (env var) |

## Detailed Integration Specifications

### 1. OpenAI API Integration

**File**: `src/demo/openai_integration.py`

**Purpose**: Generate SQL queries from natural language questions

**Configuration**:
- Environment Variable: `OPENAI_API_KEY`
- Model: GPT-4
- Temperature: 0.3 (deterministic)
- Max Tokens: 500

**Database Schema Context**:
```
Table: golden_records
Columns: id, email, phone, first_name, last_name, address, city, state, zip, source, created_at, updated_at
```

**Usage**:
```python
from demo.openai_integration import generate_sql_from_query
sql = generate_sql_from_query("Find all customers from California created in 2024")
```

**Graceful Degradation**: Returns `None` if API key missing or library unavailable

**Status**: Production-ready but used in Streamlit demo layer

---

### 2. Google BigQuery Integration

**File**: `src/ask_data/bq_client.py`

**Purpose**: Execute SQL queries, validate query costs, and retrieve results

**Configuration**:
- Project ID: Via constructor parameter or default credentials
- Max Bytes for Dry-Run: 10 GB (configurable via `DRY_RUN_MAX_BYTES`)
- Row Cap: 10,000 rows per query (configurable via `ROW_CAP`)

**Features**:
- Dry-run validation before query execution
- Cost estimation (bytes processed)
- Pandas DataFrame conversion
- Connection testing capability

**Key Methods**:
```python
client = BigQueryClient(project_id="my-project")

# Dry-run to check cost
dr = client.dry_run("SELECT * FROM table LIMIT 1")
# Returns: {"success": bool, "bytes_processed": int, "within_limits": bool}

# Execute query
result = client.execute("SELECT * FROM table LIMIT 100")
# Returns: {"success": bool, "dataframe": DataFrame, "rows_returned": int}

# Test connection
is_connected = client.test_connection()
```

**Graceful Degradation**: Stub responses if google-cloud-bigquery not installed

**Authentication**: Uses Application Default Credentials (ADC) from Google Cloud

**Status**: Optional, safe fallback mode if credentials unavailable

---

### 3. Slack Integration

**File**: `src/dq_gate/alerting/slack.py`

**Purpose**: Send data quality alerts to Slack channels

**Configuration**:
- Environment Variable: `SLACK_WEBHOOK`
- Fallback: Streamlit secrets if available

**Function Signature**:
```python
def send(webhook: str | None, channel: str, text: str, severity: str = "INFO")
```

**Severity Levels**:
- `RED`: 🔴 Critical alert
- `AMBER`: 🟡 Warning
- `GREEN`: 🟢 Success
- `INFO`: ℹ️ Informational

**Current Status**: **MVP Stub** - Prints to console instead of posting to Slack

**Implementation Notes**:
- Real implementation would use `requests.post(webhook, json={...})`
- Currently disabled to avoid external dependencies in early stages
- Ready for full implementation when needed

---

### 4. JIRA Integration

**File**: `src/dq_gate/ticketing/jira.py`

**Purpose**: Create tickets for data quality issues requiring human intervention

**Configuration**:
- Environment Variables:
  - `JIRA_PROJECT`: Project key (default: "DQ")
  - `JIRA_ASSIGNEE_EMAIL`: Assignee email (default: "owner@company.com")
- Fallback: Streamlit secrets if available

**Function Signature**:
```python
def create(project_key: str | None, summary: str, description: str,
           assignee_email: str | None, priority: str = "Medium") -> str
```

**Return**: Ticket ID (e.g., "STUB-DQ-001" in MVP)

**Priority Levels**: Medium (default), High, Low, Critical

**Current Status**: **MVP Stub** - Prints ticket details to console

**Implementation Notes**:
- Real implementation would use JIRA REST API
- Requires JIRA cloud/server authentication
- Ready for full implementation with jira-python library

---

## Database & Storage

### PostgreSQL (Planned)
- Not currently integrated in MVP
- Referenced in monorepo architecture for future integration
- Would store identity resolution results and metrics

### BigQuery (Active, Optional)
- Primary data warehouse for query execution
- Supports large-scale analytics
- Integration is gracefully optional

### File-Based Storage (Current)
- **Location**: `data/synth/` directory
- **Format**: CSV files
- **Purpose**: Test and sample datasets
- **Examples**:
  - `data/synth/financial.csv`
  - `data/synth/leads.csv`
  - `data/synth/sales.csv`

## Third-Party Libraries & Usage

### Machine Learning & Matching
| Library | Purpose | Usage |
|---------|---------|-------|
| scikit-learn | Record matching algorithms | Similarity scoring, feature extraction |
| sentence-transformers | Semantic similarity | Embedding-based entity matching |
| rapidfuzz | Fuzzy string matching | Fast string similarity (Levenshtein, Jaro-Winkler) |
| scipy | Scientific computing | Statistical functions, distance metrics |
| numpy | Numerical operations | Array operations for matching scores |

### Data Processing
| Library | Purpose | Usage |
|---------|---------|-------|
| pandas | Data manipulation | Loading/transforming records, metrics calculation |
| yaml | Configuration files | Data contracts, pipeline definitions |
| faker | Synthetic data | Test data generation for development |

### Web & API
| Library | Purpose | Usage |
|---------|---------|-------|
| fastapi | Web framework | HTTP API for record matching |
| uvicorn[standard] | ASGI server | Running FastAPI application |
| httpx | HTTP client | Making requests to external APIs |
| orjson | JSON serialization | Fast JSON responses in FastAPI |

### Visualization & UI
| Library | Purpose | Usage |
|---------|---------|-------|
| streamlit | Interactive web UI | Dashboard for data exploration |
| plotly | Interactive charts | Data quality visualizations |
| altair | Declarative visualization | Statistical graphics |

### Utilities
| Library | Purpose | Usage |
|---------|---------|-------|
| structlog | Structured logging | JSON/formatted log output |
| loguru | Enhanced logging | Rotating logs with timestamps |
| python-dotenv | Environment vars | Loading .env configuration |
| pydantic | Data validation | Request/response schemas |

### Development Tools
| Library | Purpose | Usage |
|---------|---------|-------|
| pytest | Testing | Unit and integration tests |
| pytest-cov | Coverage analysis | Code coverage reporting |
| ruff | Linting | Fast code quality checks |
| mypy | Type checking | Static type analysis |

## Integration Patterns

### Ask the Data Pipeline
```
Natural Language Query
  ↓
OpenAI (GPT-4)
  ↓
Generated SQL
  ↓
SQLValidator (src/ask_data/validator.py)
  ↓
BigQuery Client (with dry-run)
  ↓
Query Execution (if within limits)
  ↓
Pandas DataFrame
  ↓
Streamlit UI
```

### Data Quality Gate Pipeline
```
Data Ingestion
  ↓
Quality Metrics (src/dq_gate/gate.py)
  ↓
Decision Engine
  ↓
Alert Distribution
  ├─ Slack (if severity >= threshold)
  ├─ JIRA (if escalation needed)
  └─ Event Log (always)
```

### Identity Resolution Pipeline
```
Input Records (CSV/API)
  ↓
Normalization (src/identity/uid.py)
  ↓
Blocking (src/identity/block_and_match.py)
  ↓
Matching
  ├─ scikit-learn models
  ├─ sentence-transformers
  └─ rapidfuzz
  ↓
Scoring (threshold: 0.7)
  ↓
Golden Record (src/identity/merge.py)
  ↓
Unique ID Assignment
```

## Security Considerations

### Secrets Management
- Environment variables for all API keys
- Streamlit secrets integration for cloud deployment
- No hardcoded credentials in codebase

### Data Protection
- Masking utilities available (`src/common/mask.py`)
- BigQuery row capping to prevent data exfiltration
- Dry-run validation before query execution

### API Rate Limiting
- BigQuery: Enforced via project quotas
- OpenAI: Standard GPT-4 rate limits apply
- Slack/JIRA: No documented limits in MVP

## Deployment Considerations

### Environment Setup
```bash
export OPENAI_API_KEY="sk-..."
export SLACK_WEBHOOK="https://hooks.slack.com/..."
export JIRA_PROJECT="DQ"
export JIRA_ASSIGNEE_EMAIL="owner@company.com"
export PYTHONPATH=src
```

### Streamlit Cloud Deployment
- Required Secrets: `OPENAI_API_KEY`, `SLACK_WEBHOOK`, `JIRA_PROJECT`, `JIRA_ASSIGNEE_EMAIL`
- Environment Variables: `PYTHONPATH=src`, `ASKDATA_SIMULATE=1`
- Repository: c1v-ai/c1v-identity-mvp
- Main file: src/demo/streamlit_app.py

### Docker Deployment
- Dockerfile exists but not yet integrated (referenced in Makefile)
- All dependencies in requirements.txt

## Future Integration Opportunities

- Vector database (Pinecone/Supabase pgvector) for semantic search
- PostgreSQL for operational data store
- Data warehouse (Snowflake/Redshift) for analytics
- ML pipeline orchestration (Airflow/Dagster)
- Enterprise data catalog (Collibra/Alation)
- Kubernetes deployment with Helm charts
