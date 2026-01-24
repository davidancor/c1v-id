# Technology Stack

## Overview
C1V Identity is a Python-based Customer Data Platform (CDP) focused on identity resolution. The architecture combines FastAPI for the HTTP API layer with data processing and ML libraries for record matching and data quality management.

## Languages
- **Python** 3.11.6
- **SQL** (BigQuery dialect)
- **YAML** (configuration)
- **JSON** (data interchange)

## Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | Latest | Web framework for HTTP API |
| uvicorn[standard] | Latest | ASGI application server |
| pydantic | >=2 | Data validation and serialization |
| pandas | Latest | Data manipulation and analysis |
| numpy | Latest | Numerical computing |
| scikit-learn | Latest | Machine learning algorithms for matching |
| scipy | Latest | Scientific computing and statistics |
| sentence-transformers | Latest | Semantic similarity matching via embeddings |
| rapidfuzz | Latest | Fast fuzzy string matching |
| orjson | Latest | High-performance JSON serialization |
| structlog | Latest | Structured logging |
| loguru | Latest | Enhanced logging with rotation/formatting |
| python-dotenv | Latest | Environment variable management |
| httpx | Latest | HTTP client for API calls |
| faker | Latest | Synthetic data generation for testing |
| plotly | Latest | Interactive data visualization |
| altair | Latest | Declarative visualization grammar |
| streamlit | Latest | Data application web framework |
| openai | Latest | OpenAI API client for SQL generation |
| PyYAML | Latest | YAML parsing and serialization |

## Development Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| pytest | Latest | Testing framework |
| pytest-cov | Latest | Code coverage reporting |
| ruff | Latest | Fast Python linter |
| mypy | Latest | Static type checking |

## Optional Dependencies

| Package | Version | Purpose | Status |
|---------|---------|---------|--------|
| google-cloud-bigquery | Latest | BigQuery integration | Optional (graceful fallback if not installed) |

## Runtime Requirements

### Python Environment
- Python 3.11.6 minimum
- Virtual environment recommended (`.venv` or `venv` directory included)
- PYTHONPATH set to `src` directory

### System Dependencies
- None explicitly documented; all dependencies installed via pip

### Environment Variables Required
- `OPENAI_API_KEY` - For SQL generation from natural language queries (optional)
- `SLACK_WEBHOOK` - For Slack alerting (optional, stubbed in MVP)
- `JIRA_PROJECT` - JIRA project key for ticketing (optional, stubbed in MVP)
- `JIRA_ASSIGNEE_EMAIL` - JIRA assignee email (optional, stubbed in MVP)
- `APP_ENV` - Application environment (dev/staging/prod)
- `ASKDATA_SIMULATE` - Enable simulation mode for ask_data module

### Service Dependencies
- **OpenAI API** - For natural language to SQL conversion (gpt-4 model)
- **BigQuery API** - For query execution and dry-run (optional)
- **Slack Webhook** - For data quality alerts (optional, stubbed)
- **JIRA API** - For ticket creation (optional, stubbed)

## Core Architecture Components

### 1. API Layer (`src/serve/api.py`)
- FastAPI application with CORS middleware
- RESTful endpoints for record matching
- ORJSONResponse for high-performance JSON serialization
- Health check endpoint at `/healthz`
- Match endpoint at `/POST /match` for identity resolution

### 2. Identity Resolution (`src/identity/`)
- **block_and_match.py**: Blocking and record linkage algorithms
- **merge.py**: Golden record creation and merging logic
- **run_unify.py**: Orchestration of identity unification pipeline
- **uid.py**: Unique ID assignment and field normalization
- Supports field normalization (email, phone, address)

### 3. Data Quality Gate (`src/dq_gate/`)
- **gate.py**: Quality metric calculation and gating
- **runner.py**: DQ pipeline orchestration
- **alerting/slack.py**: Slack integration (stub for MVP)
- **ticketing/jira.py**: JIRA ticket creation (stub for MVP)
- **contract_scaffold.py**: Data contract generation

### 4. Ask the Data (`src/ask_data/`)
- **router.py**: Natural language query routing
- **validator.py**: SQL query validation
- **bq_client.py**: BigQuery integration with dry-run and row capping
- Graceful fallback if google-cloud-bigquery not available

### 5. ID Matcher (`src/id_matcher/`)
- **features.py**: Feature engineering for matching
- **train.py**: Model training for record matching

### 6. Synthetic Data Generation (`src/gen/`)
- **synth_from_schemas.py**: Generate test data from schema definitions

### 7. Demo Layer (`src/demo/`)
- **streamlit_app.py**: Interactive web UI for the platform
- **components.py**: Streamlit UI components
- **openai_integration.py**: LLM integration for SQL generation

### 8. Common Utilities (`src/common/`)
- **mask.py**: Data masking and PII protection

## Data Flow

```
API Request (Match)
  ↓
FastAPI Endpoint (/match)
  ↓
Identity Resolution Logic (block_and_match)
  ↓
Similarity Scoring (scikit-learn, sentence-transformers, rapidfuzz)
  ↓
Match Decision (confidence threshold 0.7)
  ↓
ORJSONResponse
```

## Deployment Configuration

### Local Development
- Streamlit UI: Port 8501
- FastAPI server: Typically port 8000 via Uvicorn
- Makefile targets for common tasks

### Production Deployment
- FastAPI server behind Uvicorn
- Optional Streamlit Cloud deployment
- Environment variables for secrets management
- Docker containerization supported (referenced in Makefile)

## Database & Storage

### Query Storage
- BigQuery integration for large-scale queries
- Dry-run capability to check query cost before execution
- Row capping at 10,000 rows per query (configurable)
- Safe stub mode when google-cloud-bigquery unavailable

### Synthetic Data
- File-based storage in `data/synth/` directory
- CSV format for test datasets
- Generated using Faker library

## Performance Considerations

- **ORJSONResponse**: High-performance JSON serialization
- **sentence-transformers**: Pre-cached embeddings for semantic matching
- **rapidfuzz**: Optimized C-based fuzzy matching
- **pandas**: Vectorized operations for batch processing
- **scikit-learn**: Efficient ML algorithms

## Testing Infrastructure

- pytest framework for unit and integration tests
- Test directories: `tests/dq_gate/`, `tests/identity/`
- Coverage tracking via pytest-cov
- Makefile targets: `make test`, `make test-dq`, `make test-identity`

## Code Quality Tools

- **ruff**: Fast linting
- **mypy**: Type checking for type safety
- Pre-commit friendly configuration

## Version Control & CI/CD

- Git repository at `.git/`
- GitHub Actions workflows at `.github/workflows/`
- Branch-based deployment strategies

## Documentation & Logging

- **structlog**: Structured logging for better observability
- **loguru**: Enhanced logging with rotation
- Markdown documentation in project root

## Monitoring & Analytics

- Data quality metrics export capability
- Event-based logging to audit trail
- Streamlit dashboard for visualization
