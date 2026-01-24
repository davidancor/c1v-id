# c1v-id

> Identity resolution for AI applications

## What This Is

AI agents that interact with customers, CRMs, or any system of record face a critical decision point: *is this person already in our system, or should we create a new record?* Because both input and existing data are often messy, agents can confuse customer records, pollute data with duplicates, or deliver poor customer experiences.

**c1v-id** is an open-source identity resolution library that sits between the agent and the system of record, answering identity queries in milliseconds. It uses probabilistic record linkage with blocking strategies (~O(n) vs naive O(n²)), weighted multi-field scoring, and transitive clustering. Designed as a drop-in for LangChain agents, n8n workflows, and RAG pipelines. Zero ML dependencies. Configurable survivorship rules.

## Core Value

**The ONE thing that must work:** Given two records with partial/fuzzy data, determine if they represent the same entity with a confidence score.

```python
from c1v_identity import IdentityResolver

resolver = IdentityResolver()
golden = resolver.resolve([
    {"email": "john@gmail.com", "phone": "555-1234", "name": "John Doe"},
    {"email": "johnd@gmail.com", "phone": "555-1234", "name": "Johnny Doe"},
])
# → [{"uid": "abc123", "email": "john@gmail.com", "sources": 2, ...}]
```

## Why This Exists

### The Problem
- AI agents can't answer: "Is this person someone we already know?"
- Existing tools (Splink, dedupe) are complex or abandoned
- Enterprise CDPs cost $100K+/year
- No simple, maintained Python library for identity resolution

### The Opportunity
| Tool | Hello World | Status | Target |
|------|-------------|--------|--------|
| Splink | 50+ lines | Active | Data analysts |
| dedupe | 30+ lines | Stale (2+ years) | General |
| Zingg | 100+ lines | Enterprise | Java shops |
| **c1v-identity** | **10 lines** | **Active** | **AI builders** |

## Target Users

**Primary:** AI/LLM builders
- RAG applications needing entity disambiguation
- AI agents checking if leads/customers exist
- Chatbots recognizing returning users
- Personalization engines needing unified customer context

**Secondary:** Data engineers doing deduplication, backend devs building CRMs

## The Universal AI Agent Problem

Every AI agent that interacts with customer data hits the same wall: **"Is this person already in our system?"**

### Without Identity Resolution

```
Agent receives: "Hi, I'm John at john.doe@gmail.com"
       ↓
Agent checks CRM: SELECT * WHERE email = 'john.doe@gmail.com'
       ↓
No exact match! → Creates new record
       ↓
But you already have:
  - johndoe@gmail.com (typo from web form)
  - john.d@company.com (work email, same phone)
  - "John D." who called support last week
       ↓
Result: 4 records for 1 customer, fragmented context
```

### With c1v-identity

```python
# Before writing to ANY data store
from c1v_identity import IdentityResolver

resolver = IdentityResolver()
incoming = {"email": "john.doe@gmail.com", "name": "John", "phone": "555-1234"}

# Check against existing records (Supabase, Salesforce, HubSpot, anything)
existing = fetch_from_crm()
match = resolver.match(incoming, existing)

if match["found"]:
    customer_id = match["uid"]  # Agent gets FULL history
else:
    customer_id = create_new()  # Genuinely new customer
```

### Every Channel Has This Problem

| Channel | Agent Type | The Problem | c1v-identity Solves |
|---------|------------|-------------|---------------------|
| **Website chat** | Support bot | Customer says "I'm John" - which John? | Match against CRM before responding |
| **Voice/phone** | Vapi, Bland AI, Retell | Caller ID + name doesn't match exactly | Fuzzy match to find customer record |
| **n8n workflow** | Lead routing | New form submission - new or existing? | Dedupe before CRM write |
| **LangChain agent** | Sales SDR | Researching prospect - already in pipeline? | Check before outreach |
| **Email automation** | Outreach agent | Reply from different email address | Link to original contact |
| **Slack/Discord** | Community bot | User asks question - are they a customer? | Match username to customer DB |

### CRMs Don't Solve This

| CRM | Native Dedup | Reality |
|-----|--------------|---------|
| Salesforce | Basic exact-match rules | Still creates duplicates on fuzzy data |
| HubSpot | Manual merge suggestions | Agents can't use it programmatically |
| Pipedrive | Duplicate detection | Only catches obvious ones |
| Supabase/Custom | Unique constraints only | Fails on `john@` vs `johnd@` |

### The Integration Pattern

```
┌─────────────┐     ┌─────────────────┐     ┌──────────────┐
│  AI Agent   │────▶│  c1v-identity   │────▶│  Any CRM/DB  │
│             │     │                 │     │              │
│ - n8n       │     │ "Is this the    │     │ - Supabase   │
│ - LangChain │     │  same person?"  │     │ - Salesforce │
│ - Voice     │     │                 │     │ - HubSpot    │
│ - Chatbot   │     │ Returns: uid,   │     │ - Custom     │
│             │     │ confidence,     │     │              │
│             │     │ merged record   │     │              │
└─────────────┘     └─────────────────┘     └──────────────┘
```

**c1v-identity sits between the agent and the data store** — answering the identity question before the agent reads or writes.

## Technical Approach

### What's Implemented (Rule-Based)
- **4 Blocking Strategies** — O(n) performance vs naive O(n²)
  - `email_domain_last4`: domain + last 4 chars of local part
  - `phone_last7`: last 7 digits
  - `name_fsa`: last name + first initial + postal FSA
  - `email_exact`: normalized full email
- **Weighted Scoring** — Configurable attribute weights
  - Email: 0.9, Phone: 0.7, Name: 0.5, Postal: 0.2
- **Union-Find Clustering** — Transitive closure in O(α(n))
  - If A≈B and B≈C, then A∈C (same cluster)
- **Golden Record Creation** — Survivorship rules for merged records
  - Most recent non-null from highest-priority source
  - Longest value for addresses
  - Configurable per field

### What's NOT Implemented (Future)
- Fellegi-Sunter probabilistic model
- ML-learned weights from labeled pairs
- Embedding-based semantic matching

### Decision Thresholds
| Score | Decision | Meaning |
|-------|----------|---------|
| ≥0.9 | `auto_merge` | High confidence match |
| 0.7-0.9 | `needs_review` | Possible match, human review |
| <0.7 | `no_match` | Different entities |

## Strategic Context

### Goals (Ranked)
1. **Developer love** — Get feedback, GitHub stars, PyPI downloads
2. **Portfolio piece** — Demonstrate technical depth + product sense + founder potential
3. **Company wedge** — Open source → paid platform (data centralization + enterprise AI agents)
4. **Distribution channels** — Future: LangChain tool, MCP server, n8n node

### Positioning
> "Keep Supabase. Add c1v-identity when you need identity resolution."

Not a database replacement. An add-on for what databases can't do.

### Launch Channels
| Channel | Headline |
|---------|----------|
| Hacker News | "Show HN: Identity resolution in 10 lines of Python" |
| r/MachineLearning | "Open-source entity resolution for AI applications" |
| r/Python | "Simple record deduplication without the complexity" |
| Twitter/X | "Your AI app has duplicate users. Here's the fix." |

## Constraints

- **Dependencies:** Minimal (pandas, rapidfuzz, pyyaml)
- **Python version:** 3.9+ (broad compatibility)
- **No ML in v1:** Ship rule-based first, add ML later
- **Honest positioning:** Don't claim probabilistic/ML until implemented

## Requirements

### Validated

- ✓ Blocking strategies (4 implemented) — existing in `block_and_match.py`
- ✓ Weighted scoring — existing in `block_and_match.py`
- ✓ Union-Find clustering — existing in `merge.py`
- ✓ Survivorship rules — existing in `merge.py`
- ✓ Email/phone normalization — existing in `uid.py`
- ✓ YAML-driven configuration — existing in `configs/`
- ✓ PII masking utilities — existing in `mask.py`

### Active

- [ ] Extract core into standalone PyPI package
- [ ] Clean public API (`IdentityResolver` class)
- [ ] Minimal dependencies (remove Streamlit, FastAPI, etc.)
- [ ] README with 10-line quickstart
- [ ] Examples (quickstart, custom_blocking)
- [ ] pytest test suite
- [ ] PyPI publishing (`pip install c1v-identity`)
- [ ] GitHub repo setup (CI, badges, LICENSE)

### Out of Scope (v1)

- LangChain tool — v2, after core validated
- MCP server — v2, after core validated
- n8n node — v3+, requires ecosystem traction
- ML-based matching — v2+, requires labeled data pipeline
- Hosted API — commercial phase
- Streamlit UI — demo only, not part of package
- FastAPI wrapper — users build their own

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Rule-based first, ML later | Ship honest, iterate with feedback | v1 = deterministic |
| Core only for v1 | Validate demand before adding integrations | No LangChain/MCP in v1 |
| MIT license | Maximum adoption, standard for dev tools | Open source friendly |
| Minimal deps | Easy install, no conflicts | pandas, rapidfuzz, pyyaml only |

## Success Metrics

| Metric | Target (30 days) | Stretch |
|--------|------------------|---------|
| GitHub stars | 100 | 500 |
| PyPI downloads | 500 | 2000 |
| Hacker News points | 50 | 200 |
| Contributors | 1 (you) | 3 |

## References

- Existing codebase: `~/coding/c1v-identity/`
- Codebase mapping: `.planning/codebase/`
- Market research: `CURRENT-STATUS.md`

---
*Last updated: 2025-01-24 after initialization*
